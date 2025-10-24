# Start with a safe, offline "LLM" that just templates facts (no hallucinations).
# Later you can swap in a small instruct model from transformers.
from app.schemas import EventFeatures

def draft_report(feat: EventFeatures) -> str:
    p = feat.p_pick.t
    s = feat.s_pick.t
    sminusp = feat.s_minus_p
    mag = feat.mag_ml_est
    noise = feat.qc.noise_band_6_10Hz

    lines = []
    lines.append(f"Station {feat.station} window starting {feat.t_start_iso} ({feat.band})")
    if p is not None:
        lines.append(f"High-likelihood P arrival at ~{p:.2f}s.")
    else:
        lines.append("No reliable P arrival detected.")
    if s is not None:
        lines.append(f"S arrival at ~{s:.2f}s (confidence {feat.s_pick.conf or 0:.2f}).")
    if sminusp is not None:
        lines.append(f"S–P ≈ {sminusp:.2f}s (local distance proxy).")
    lines.append(f"RMS amplitude {feat.amp_rms:.2e}, peak {feat.amp_peak:.2e}.")
    if mag is not None:
        lines.append(f"Very rough Ml estimate ≈ {mag:.2f} (for demo only).")
    if noise:
        lines.append(f"QC: elevated noise in 6–10 Hz band: {noise}.")
    return " ".join(lines)
