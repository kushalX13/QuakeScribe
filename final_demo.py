#!/usr/bin/env python3
"""
QuakeScribe Final Demo - Showcasing All Features
Demonstrates the complete seismic analysis pipeline with LLM integration
"""
import os
from app.pipeline import run_pipeline
from app.evaluation import run_evaluation_suite, create_evaluation_report
from app.enhanced_llm import get_enhanced_llm
from app.data_fetcher import SCEDCDataFetcher

def main():
    print("QuakeScribe: Complete Seismic Analysis Pipeline")
    print("=" * 60)
    print("Featuring: Signal Processing + ML + LLM + Real Data Integration")
    print("=" * 60)
    
    # 1. Test Enhanced LLM
    print("\nTesting Enhanced LLM Integration...")
    try:
        llm = get_enhanced_llm()
        print("Enhanced LLM loaded successfully!")
        print(f"Device: {llm.device}")
        print(f"Model: {llm.model_name}")
    except Exception as e:
        print(f"LLM Error: {e}")
    
    # 2. Test Individual Analysis
    print("\nTesting Individual Waveform Analysis...")
    test_files = [f for f in os.listdir("test_data") if f.endswith(".mseed")]
    
    if test_files:
        test_file = f"test_data/{test_files[0]}"
        print(f"Analyzing: {test_file}")
        
        try:
            spec_path, report, feat = run_pipeline(test_file, "DEMO_STATION", "1-20 Hz")
            print("Analysis completed!")
            print(f"Quality: {feat.qc.quality_status.value}")
            print(f"P-pick: {feat.p_pick.t:.2f}s" if feat.p_pick.t else "P-pick: Not detected")
            print(f"S-pick: {feat.s_pick.t:.2f}s" if feat.s_pick.t else "S-pick: Not detected")
            print(f"Magnitude: {feat.mag_ml_est:.2f}" if feat.mag_ml_est else "Magnitude: N/A")
            print(f" Warnings: {len(feat.qc.warnings)}")
            
            print("\n LLM-Generated Report Preview:")
            print("-" * 40)
            print(report[:200] + "..." if len(report) > 200 else report)
            
        except Exception as e:
            print(f"Analysis Error: {e}")
    
    # 3. Test Evaluation Suite
    print("\nRunning Complete Evaluation Suite...")
    try:
        csv_path = run_evaluation_suite()
        if csv_path:
            print("Evaluation suite completed!")
            
            # Create markdown report
            report_path = create_evaluation_report(csv_path)
            if report_path:
                print(f"Evaluation report: {report_path}")
            
            # Show summary
            import pandas as pd
            df = pd.read_csv(csv_path)
            print(f"\nEvaluation Summary:")
            print(f"   Files processed: {len(df)}")
            print(f"   Successful: {len(df[df['status'] == 'SUCCESS'])}")
            
            quality_counts = df['quality_status'].value_counts()
            print(f"\nQuality Distribution:")
            for status, count in quality_counts.items():
                emoji = {"excellent": "🟢", "good": "🟡", "poor": "🟠", "failed": "🔴"}.get(status, "⚪")
                print(f"   {emoji} {status.title()}: {count}")
                
        else:
            print("Evaluation suite failed")
            
    except Exception as e:
        print(f"Evaluation Error: {e}")
    
    # 4. Test Data Integration
    print("\nTesting Southern California Data Integration...")
    try:
        fetcher = SCEDCDataFetcher()
        stations = fetcher.get_station_list("CI")
        print(f"Connected to SCEDC!")
        print(f"Available stations: {len(stations)}")
        if stations:
            print(f"Example station: {stations[0]['network']}.{stations[0]['station']}")
    except Exception as e:
        print(f"Data Integration Error: {e}")
    
    # 5. Show File Structure
    print("\nProject Structure:")
    print("QuakeScribe/")
    print("├── app/")
    print("│   ├── enhanced_llm.py      # Local LLM integration")
    print("│   ├── quality.py            # Quality assessment")
    print("│   ├── evaluation.py         # Evaluation framework")
    print("│   ├── data_fetcher.py       # SCEDC integration")
    print("│   ├── pipeline.py           # Main processing")
    print("│   └── ui.py                 # Gradio interface")
    print("├── samples/                # Sample files")
    print("├── outputs/                # Output files")
    print("└── README.md                 #  Documentation")
    
    print("\n" + "=" * 60)
    print("QuakeScribe Demo Complete!")
    print("=" * 60)
    print("Ready for GitHub and portfolio showcase!")
    print("Launch web interface: python -m app.ui")
    print("Run evaluation: python -c \"from app.evaluation import run_evaluation_suite; run_evaluation_suite()\"")
    print("=" * 60)

if __name__ == "__main__":
    main()
