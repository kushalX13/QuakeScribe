#!/usr/bin/env python3
"""
QuakeScribe Demo Script
Shows off the seismic analysis pipeline with real data integration
"""
import os
from app.data_fetcher import SCEDCDataFetcher
from app.pipeline import run_pipeline

def main():
    print("QuakeScribe Demo: Seismic Waveform Analysis with LLM")
    print("=" * 60)
    
    # Initialize data fetcher
    print("\nInitializing Southern California Earthquake Data Center connection...")
    fetcher = SCEDCDataFetcher()
    
    # Show available stations
    print("\nAvailable Stations:")
    stations = fetcher.get_station_list("CI")
    print(f"   Found {len(stations)} stations in CI network")
    if stations:
        print(f"   Example: {stations[0]['network']}.{stations[0]['station']} "
              f"({stations[0]['latitude']:.3f}, {stations[0]['longitude']:.3f})")
    
    # Create test dataset
    print("\nCreating test dataset...")
    test_files = fetcher.create_test_dataset(num_events=3)
    
    print(f"\nGenerated {len(test_files)} test files:")
    for i, file_path in enumerate(test_files, 1):
        print(f"   {i}. {os.path.basename(file_path)}")
    
    # Analyze each file
    print("\nRunning Analysis Pipeline:")
    print("-" * 40)
    
    for i, file_path in enumerate(test_files, 1):
        print(f"\nAnalyzing {os.path.basename(file_path)}...")
        
        try:
            spec_path, report, feat = run_pipeline(
                file_path, 
                station_name=f"DEMO_STATION_{i:02d}",
                band="1-20 Hz"
            )
            
            print(f"   Analysis complete!")
            print(f"   Spectrogram: {os.path.basename(spec_path)}")
            print(f"   Report: {report[:80]}...")
            print(f"   P-pick: {feat.p_pick.t:.2f}s (conf: {feat.p_pick.conf:.2f})" if feat.p_pick.t else "   P-pick: Not detected")
            print(f"   S-pick: {feat.s_pick.t:.2f}s (conf: {feat.s_pick.conf:.2f})" if feat.s_pick.t else "   S-pick: Not detected")
            print(f"   S-P time: {feat.s_minus_p:.2f}s" if feat.s_minus_p else "   S-P time: N/A")
            print(f"   Magnitude estimate: {feat.mag_ml_est:.2f}" if feat.mag_ml_est else "   Magnitude: N/A")
            
        except Exception as e:
            print(f"   Error analyzing {file_path}: {e}")
    
    print("\n" + "=" * 60)
    print("Demo complete! Check the 'outputs/' directory for outputs.")
    print("Run 'python -m app.ui' to launch the web interface!")
    print("=" * 60)

if __name__ == "__main__":
    main()
