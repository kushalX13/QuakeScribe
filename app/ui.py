import gradio as gr
from app.pipeline import run_pipeline
from app.data_fetcher import SCEDCDataFetcher
from app.evaluation import run_evaluation_suite, create_evaluation_report
from app.quality import get_quality_color
from app.scedc_selector import create_scedc_ui
import os
import json

def analyze(file):
    if file is None:
        return None, "Please upload a file first", ""
    
    # Check if it's a JSON file (earthquake metadata)
    if file.name.endswith('.json'):
        try:
            with open(file.name, 'r') as f:
                earthquake_data = json.load(f)
            
            # Extract key information
            origin = earthquake_data.get('origin', {})
            magnitude = origin.get('magnitude', 'Unknown')
            time_str = origin.get('time', 'Unknown')
            latitude = origin.get('latitude', 'Unknown')
            longitude = origin.get('longitude', 'Unknown')
            
            report = f"""Earthquake Metadata Analysis:
            
Event ID: {earthquake_data.get('id', 'Unknown')}
Time: {time_str}
Location: {latitude}, {longitude}
Magnitude: {magnitude}
Depth: {origin.get('depth', 'Unknown')} km

This is earthquake metadata. To analyze waveforms, please upload a .mseed file instead."""
            
            return None, report, json.dumps(earthquake_data, indent=2)
            
        except Exception as e:
            return None, f"Error reading JSON file: {str(e)}", ""
    
    # Handle miniSEED files
    elif file.name.endswith('.mseed'):
        spec, report, feat = run_pipeline(file.name)
        return spec, report, feat.model_dump_json(indent=2)
    
    else:
        return None, "Please upload a .mseed or .json file", ""

def run_evaluation():
    """Run evaluation suite on test data"""
    try:
        print("Starting evaluation suite...")
        csv_path = run_evaluation_suite()
        
        if csv_path:
            # Create markdown report
            report_path = create_evaluation_report(csv_path)
            
            # Read CSV for display
            import pandas as pd
            df = pd.read_csv(csv_path)
            
            # Create summary with clearer metrics
            processed = len(df)
            detected = len(df[(df['p_pick_s'].notna()) | (df['s_pick_s'].notna())])
            failed = len(df[(df['p_pick_s'].isna()) & (df['s_pick_s'].isna())])
            
            summary = f"""**Evaluation Complete!**

**Processed:** {processed} files
**Detected:** {detected} files with P/S picks  
**Failed:** {failed} files with no reliable picks

**Quality Distribution:**
"""
            
            quality_counts = df['quality_status'].value_counts()
            for status, count in quality_counts.items():
                color = get_quality_color(status)
                summary += f"• {color} {status.title()}: {count}\n"
            
            summary += f"\n**Results saved to:**\n• CSV: `{csv_path}`\n"
            if report_path:
                summary += f"• Report: `{report_path}`"
            
            return summary, csv_path
        else:
            return "Evaluation failed - no files processed", ""
            
    except Exception as e:
        return f"Evaluation error: {str(e)}", ""

def fetch_real_data():
    """Fetch real Southern California earthquake data"""
    try:
        fetcher = SCEDCDataFetcher()
        test_files = fetcher.create_test_dataset(num_events=3)
        
        if test_files:
            # Return the first file for immediate analysis
            first_file = test_files[0]
            spec, report, feat = run_pipeline(first_file)
            
            # Create a list of available files
            file_list = "\n".join([f"• {os.path.basename(f)}" for f in test_files])
            
            return (spec, 
                   report, 
                   feat.model_dump_json(indent=2),
                   f"Fetched {len(test_files)} real earthquake files:\n{file_list}")
        else:
            return (None, "No data available", "", "Could not fetch real data")
            
    except Exception as e:
        return (None, f"Error: {str(e)}", "", f"Error fetching data: {str(e)}")

def app():
    with gr.Blocks(title="QuakeScribe") as demo:
        gr.Markdown("# QuakeScribe: Seismic Waveform Analysis with LLM")
        gr.Markdown("Upload a miniSEED file or fetch real Southern California earthquake data.")
        gr.Markdown("**Test Files:** Check the `samples/` folder for sample .mseed and .json files to upload.")
        
        with gr.Tabs():
            with gr.Tab("File Upload"):
                with gr.Row():
                    with gr.Column():
                        gr.Markdown("### Upload Your Data")
                        inp = gr.File(label="Upload miniSEED (.mseed) or JSON (.json) file")
                        btn_analyze = gr.Button("Analyze Uploaded File", variant="primary")
                        
                    with gr.Column():
                        gr.Markdown("### Real Earthquake Data")
                        btn_fetch = gr.Button("Fetch Southern California Data", variant="secondary")
                        status = gr.Textbox(label="Status", lines=3, interactive=False)
            
            with gr.Tab("SCEDC Selector"):
                scedc_ui = create_scedc_ui()
            
            with gr.Tab("Research Tools"):
                gr.Markdown("### Research Tools")
                btn_eval = gr.Button("Run Evaluation Suite", variant="primary")
                eval_status = gr.Textbox(label="Evaluation Results", lines=6, interactive=False)
        
        gr.Markdown("### Results")
        with gr.Row():
            spec = gr.Image(label="Spectrogram")
            with gr.Column():
                report = gr.Textbox(label="Draft Report", lines=8)
                json_out = gr.Code(label="Event JSON", language="json", lines=10)
        
        # Event handlers
        btn_analyze.click(analyze, inputs=inp, outputs=[spec, report, json_out])
        btn_fetch.click(fetch_real_data, outputs=[spec, report, json_out, status])
        btn_eval.click(run_evaluation, outputs=[eval_status])
        
        gr.Markdown("---")
        gr.Markdown("**Tip:** Try the 'Fetch Southern California Data' button to analyze real earthquake waveforms.")
        
    return demo

if __name__ == "__main__":
    app().launch()
