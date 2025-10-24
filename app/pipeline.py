from datetime import datetime, timezone
from pathlib import Path
from app.schemas import EventFeatures, Pick, QC
from app import dsp, pickers, features
from app.enhanced_llm import draft_report
from app.quality import assess_quality, validate_numbers
from app.provenance import create_run_metadata, save_run_metadata
from app.ensemble_picker import ensemble_picks

def run_pipeline(mseed_path: str, station_name="XX.TEST", band="1-20 Hz", outdir="outputs"):
    outdir = Path(outdir)
    st = dsp.load_stream(mseed_path)
    stp = dsp.preprocess(st, 1.0, 20.0, 100.0)
    tr = stp[0]

    # Get STA/LTA picks first
    sta_lta_p_t, sta_lta_p_conf, sta_lta_s_t, sta_lta_s_conf = pickers.sta_lta_picks(tr)
    
    # If STA/LTA failed, try amplitude-based picking
    if sta_lta_p_t is None and sta_lta_s_t is None:
        print("STA/LTA failed, trying amplitude-based picking...")
        sta_lta_p_t, sta_lta_p_conf, sta_lta_s_t, sta_lta_s_conf = pickers.simple_amplitude_picks(tr)
    
    # Use ensemble picker (PhaseNet + STA/LTA)
    sta_lta_picks = (sta_lta_p_t, sta_lta_p_conf, sta_lta_s_t, sta_lta_s_conf)
    p_t, p_conf, s_t, s_conf = ensemble_picks(tr, sta_lta_picks)
    
    spec_path = outdir / "spectrogram.png"
    waveform_path = outdir / "waveform.png"
    dsp.spectrogram_png(tr, spec_path, p_pick=p_t, s_pick=s_t)
    dsp.waveform_plot(tr, waveform_path, p_pick=p_t, s_pick=s_t)
    amp_rms, amp_peak = features.amplitude_stats(tr)
    s_p = features.s_minus_p(p_t, s_t)
    ml = features.ml_estimate(amp_peak)

    # Create picks
    p_pick = Pick(t=p_t, conf=p_conf)
    s_pick = Pick(t=s_t, conf=s_conf)
    
    # Assess quality
    qc = assess_quality(p_pick, s_pick, s_p, amp_rms)
    
    feat = EventFeatures(
        station=station_name,
        t_start_iso=datetime.now(timezone.utc).isoformat(),
        sampling_rate=float(tr.stats.sampling_rate),
        band=band,
        p_pick=p_pick,
        s_pick=s_pick,
        s_minus_p=s_p,
        amp_rms=amp_rms,
        amp_peak=amp_peak,
        mag_ml_est=ml,
        qc=qc,
        extras={}
    )
    
    # Validate numbers for faithfulness
    validation_errors = validate_numbers(feat)
    if validation_errors:
        print(f"⚠️  Validation warnings: {validation_errors}")
        # Add validation errors to QC warnings
        feat.qc.warnings.extend(validation_errors)

    report = draft_report(feat)
    (outdir / "report.txt").write_text(report)
    (outdir / "features.json").write_text(feat.model_dump_json(indent=2))
    
    # Save run metadata for provenance
    from app.enhanced_llm import get_enhanced_llm
    llm = get_enhanced_llm()
    metadata = create_run_metadata(
        model_name=llm.model_name,
        device=llm.device,
        dtype=str(llm.dtype),
        sampling_rate=feat.sampling_rate,
        band=band,
        picker="STA/LTA-adaptive"
    )
    save_run_metadata(metadata, str(outdir))
    
    return str(spec_path), report, feat
