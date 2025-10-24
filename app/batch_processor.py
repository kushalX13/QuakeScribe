#!/usr/bin/env python3
"""
QuakeScribe Batch Processing Mode
Process multiple miniSEED files in batch with parallel processing
"""
import argparse
import glob
import os
import sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime
import pandas as pd
from typing import List, Dict, Any
import json

from app.pipeline import run_pipeline
from app.quality import get_quality_color

def process_single_file(file_path: str, output_dir: str = "results") -> Dict[str, Any]:
    """Process a single miniSEED file"""
    try:
        print(f"Processing: {Path(file_path).name}")
        
        # Create unique output directory for this file
        file_stem = Path(file_path).stem
        file_output_dir = Path(output_dir) / f"batch_{file_stem}"
        
        # Run pipeline
        spec_path, report, feat = run_pipeline(
            file_path, 
            station_name=f"BATCH_{file_stem}", 
            band="1-20 Hz", 
            outdir=str(file_output_dir)
        )
        
        # Return results
        return {
            "file": Path(file_path).name,
            "status": "SUCCESS",
            "p_pick": feat.p_pick.t,
            "p_confidence": feat.p_pick.conf,
            "s_pick": feat.s_pick.t,
            "s_confidence": feat.s_pick.conf,
            "s_minus_p": feat.s_minus_p,
            "magnitude": feat.mag_ml_est,
            "quality": feat.qc.quality_status.value,
            "warnings": len(feat.qc.warnings),
            "output_dir": str(file_output_dir)
        }
        
    except Exception as e:
        print(f"Error processing {file_path}: {e}")
        return {
            "file": Path(file_path).name,
            "status": "FAILED",
            "error": str(e),
            "p_pick": None,
            "p_confidence": None,
            "s_pick": None,
            "s_confidence": None,
            "s_minus_p": None,
            "magnitude": None,
            "quality": "failed",
            "warnings": 1,
            "output_dir": None
        }

def batch_process(files: List[str], output_dir: str = "results", max_workers: int = 4) -> pd.DataFrame:
    """Process multiple files in batch"""
    
    print(f"Starting batch processing of {len(files)} files...")
    print(f"Output directory: {output_dir}")
    print(f"Max workers: {max_workers}")
    
    # Create output directory
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    results = []
    start_time = datetime.now()
    
    # Process files in parallel
    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        # Submit all jobs
        future_to_file = {
            executor.submit(process_single_file, file_path, output_dir): file_path 
            for file_path in files
        }
        
        # Collect results as they complete
        for future in as_completed(future_to_file):
            file_path = future_to_file[future]
            try:
                result = future.result()
                results.append(result)
                
                # Print progress
                status_icon = "SUCCESS" if result["status"] == "SUCCESS" else "FAILED"
                print(f"{status_icon} Completed: {result['file']}")
                
            except Exception as e:
                print(f"Future failed for {file_path}: {e}")
                results.append({
                    "file": Path(file_path).name,
                    "status": "FAILED",
                    "error": str(e),
                    "p_pick": None,
                    "p_confidence": None,
                    "s_pick": None,
                    "s_confidence": None,
                    "s_minus_p": None,
                    "magnitude": None,
                    "quality": "failed",
                    "warnings": 1,
                    "output_dir": None
                })
    
    end_time = datetime.now()
    processing_time = (end_time - start_time).total_seconds()
    
    # Create DataFrame
    df = pd.DataFrame(results)
    
    # Save results
    csv_path = Path(output_dir) / "batch_results.csv"
    df.to_csv(csv_path, index=False)
    
    # Generate summary
    summary = generate_batch_summary(df, processing_time)
    summary_path = Path(output_dir) / "batch_summary.txt"
    summary_path.write_text(summary)
    
    # Print summary
    print("\n" + "="*60)
    print("BATCH PROCESSING SUMMARY")
    print("="*60)
    print(summary)
    print("="*60)
    
    return df

def generate_batch_summary(df: pd.DataFrame, processing_time: float) -> str:
    """Generate batch processing summary"""
    
    total_files = len(df)
    successful = len(df[df['status'] == 'SUCCESS'])
    failed = len(df[df['status'] == 'FAILED'])
    
    # Detection statistics
    detected_p = len(df[df['p_pick'].notna()])
    detected_s = len(df[df['s_pick'].notna()])
    detected_both = len(df[(df['p_pick'].notna()) & (df['s_pick'].notna())])
    
    # Quality distribution
    quality_counts = df['quality'].value_counts()
    
    # Performance metrics
    files_per_second = total_files / processing_time if processing_time > 0 else 0
    
    summary = f"""QuakeScribe Batch Processing Summary
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

PROCESSING STATISTICS:
   Total Files: {total_files}
   Successful: {successful} ({successful/total_files*100:.1f}%)
   Failed: {failed} ({failed/total_files*100:.1f}%)

DETECTION STATISTICS:
   P-picks detected: {detected_p} ({detected_p/total_files*100:.1f}%)
   S-picks detected: {detected_s} ({detected_s/total_files*100:.1f}%)
   Both P&S detected: {detected_both} ({detected_both/total_files*100:.1f}%)

🎨 QUALITY DISTRIBUTION:"""
    
    for quality, count in quality_counts.items():
        color = get_quality_color(quality)
        summary += f"\n   {color} {quality.title()}: {count} ({count/total_files*100:.1f}%)"
    
    summary += f"""

PERFORMANCE METRICS:
   Processing Time: {processing_time:.1f} seconds
   Files per Second: {files_per_second:.2f}
   Average per File: {processing_time/total_files:.2f} seconds

OUTPUT FILES:
   CSV Results: batch_results.csv
   Summary: batch_summary.txt
   Individual Results: batch_*/ directories
"""
    
    return summary

def main():
    """Main batch processing entry point"""
    parser = argparse.ArgumentParser(description="QuakeScribe Batch Processing")
    parser.add_argument("--glob", required=True, help="Glob pattern for miniSEED files")
    parser.add_argument("--output", default="results", help="Output directory")
    parser.add_argument("--workers", type=int, default=4, help="Number of parallel workers")
    parser.add_argument("--max-files", type=int, help="Maximum number of files to process")
    
    args = parser.parse_args()
    
    # Find files
    files = glob.glob(args.glob)
    if not files:
        print(f"No files found matching pattern: {args.glob}")
        sys.exit(1)
    
    # Limit files if specified
    if args.max_files and len(files) > args.max_files:
        files = files[:args.max_files]
        print(f"⚠️  Limited to first {args.max_files} files")
    
    print(f"Found {len(files)} files to process")
    
    # Process files
    try:
        df = batch_process(files, args.output, args.workers)
        print(f"\nBatch processing completed! Results saved to {args.output}/")
        
    except KeyboardInterrupt:
        print("\n⚠️  Batch processing interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\nBatch processing failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
