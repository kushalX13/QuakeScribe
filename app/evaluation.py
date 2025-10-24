"""
Evaluation suite for QuakeScribe
Runs analysis on multiple files and generates evaluation metrics
"""
import pandas as pd
from pathlib import Path
from app.pipeline import run_pipeline
from app.quality import get_quality_color
import os

def run_evaluation_suite(test_dir="samples", output_file="outputs/evaluation.csv"):
    """Run evaluation on all test files and generate CSV report"""
    
    test_path = Path(test_dir)
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Find all miniSEED files
    mseed_files = list(test_path.glob("*.mseed"))
    
    if not mseed_files:
        print(f"No miniSEED files found in {test_dir}")
        return None
    
    print(f"Running evaluation on {len(mseed_files)} files...")
    
    results = []
    
    for i, file_path in enumerate(mseed_files, 1):
        print(f"Processing {i}/{len(mseed_files)}: {file_path.name}")
        
        try:
            # Run pipeline
            spec_path, report, feat = run_pipeline(
                str(file_path), 
                station_name=f"EVAL_{i:02d}",
                band="1-20 Hz",
                outdir=f"results/eval_{i:02d}"
            )
            
            # Extract results
            result = {
                "file": file_path.name,
                "station": feat.station,
                "p_pick_s": feat.p_pick.t,
                "p_confidence": feat.p_pick.conf,
                "s_pick_s": feat.s_pick.t,
                "s_confidence": feat.s_pick.conf,
                "s_minus_p_s": feat.s_minus_p,
                "rms_amplitude": feat.amp_rms,
                "peak_amplitude": feat.amp_peak,
                "magnitude_est": feat.mag_ml_est,
                "quality_status": feat.qc.quality_status.value,
                "quality_color": get_quality_color(feat.qc.quality_status),
                "warnings_count": len(feat.qc.warnings),
                "warnings": "; ".join(feat.qc.warnings) if feat.qc.warnings else "",
                "status": "SUCCESS"
            }
            
            results.append(result)
            p_time = f"{feat.p_pick.t:.2f}" if feat.p_pick.t is not None else "N/A"
            s_time = f"{feat.s_pick.t:.2f}" if feat.s_pick.t is not None else "N/A"
            print(f"   {feat.qc.quality_status.value.upper()} - P:{p_time}s S:{s_time}s")
            
        except Exception as e:
            print(f"   Error: {e}")
            results.append({
                "file": file_path.name,
                "station": f"EVAL_{i:02d}",
                "p_pick_s": None,
                "p_confidence": None,
                "s_pick_s": None,
                "s_confidence": None,
                "s_minus_p_s": None,
                "rms_amplitude": None,
                "peak_amplitude": None,
                "magnitude_est": None,
                "quality_status": "failed",
                "quality_color": "🔴",
                "warnings_count": 1,
                "warnings": f"Processing error: {str(e)}",
                "status": "FAILED"
            })
    
    # Create DataFrame and save
    df = pd.DataFrame(results)
    df.to_csv(output_path, index=False)
    
    # Print summary with clearer metrics
    processed = len(results)
    detected = len([r for r in results if r['p_pick_s'] is not None or r['s_pick_s'] is not None])
    failed = len([r for r in results if r['p_pick_s'] is None and r['s_pick_s'] is None])
    
    print(f"\nEvaluation Summary:")
    print(f"   Processed: {processed} files")
    print(f"   Detected: {detected} files with P/S picks")
    print(f"   Failed: {failed} files with no reliable picks")
    
    # Quality breakdown
    quality_counts = df['quality_status'].value_counts()
    print(f"\nQuality Distribution:")
    for status, count in quality_counts.items():
        color = get_quality_color(status)
        print(f"   {color} {status}: {count}")
    
    print(f"\nResults saved to: {output_path}")
    return str(output_path)

def create_evaluation_report(csv_path="outputs/evaluation.csv"):
    """Create a markdown evaluation report"""
    try:
        df = pd.read_csv(csv_path)
        
        report_path = Path(csv_path).parent / "evaluation_report.md"
        
        with open(report_path, 'w') as f:
            f.write("# QuakeScribe Evaluation Report\n\n")
            f.write(f"**Generated:** {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            
            f.write("## Summary\n\n")
            f.write(f"- **Total Files:** {len(df)}\n")
            f.write(f"- **Successful:** {len(df[df['status'] == 'SUCCESS'])}\n")
            f.write(f"- **Failed:** {len(df[df['status'] == 'FAILED'])}\n\n")
            
            f.write("## Quality Distribution\n\n")
            quality_counts = df['quality_status'].value_counts()
            for status, count in quality_counts.items():
                color = get_quality_color(status)
                f.write(f"- {color} **{status.title()}:** {count}\n")
            
            f.write("\n## Detailed Results\n\n")
            f.write("| File | P-pick (s) | S-pick (s) | S-P (s) | Quality | Status |\n")
            f.write("|------|------------|------------|---------|---------|--------|\n")
            
            for _, row in df.iterrows():
                p_pick = f"{row['p_pick_s']:.2f}" if pd.notna(row['p_pick_s']) else "N/A"
                s_pick = f"{row['s_pick_s']:.2f}" if pd.notna(row['s_pick_s']) else "N/A"
                s_p = f"{row['s_minus_p_s']:.2f}" if pd.notna(row['s_minus_p_s']) else "N/A"
                quality = f"{row['quality_color']} {row['quality_status']}"
                
                f.write(f"| {row['file']} | {p_pick} | {s_pick} | {s_p} | {quality} | {row['status']} |\n")
        
        print(f"Evaluation report saved to: {report_path}")
        return str(report_path)
        
    except Exception as e:
        print(f"Error creating report: {e}")
        return None
