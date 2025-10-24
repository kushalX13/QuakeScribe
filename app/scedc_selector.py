"""
SCEDC UI Selector for interactive data selection
Allows users to select network, station, channel, and time range
"""
import gradio as gr
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta
from app.data_fetcher import SCEDCDataFetcher
import json

class SCEDCSelector:
    """Interactive SCEDC data selector"""
    
    def __init__(self):
        self.fetcher = SCEDCDataFetcher()
        self.stations_cache = {}
        self.events_cache = {}
    
    def get_networks(self) -> List[str]:
        """Get available networks"""
        return ["CI", "NC", "BK", "AZ", "NN"]  # Common networks
    
    def get_stations(self, network: str) -> List[str]:
        """Get stations for a network"""
        if network not in self.stations_cache:
            try:
                stations = self.fetcher.get_station_list(network)
                self.stations_cache[network] = [s["station"] for s in stations[:50]]  # Limit for UI
            except:
                self.stations_cache[network] = []
        return self.stations_cache[network]
    
    def get_channels(self) -> List[str]:
        """Get available channels"""
        return ["BHZ", "BHE", "BHN", "HHZ", "HHE", "HHN"]
    
    def get_recent_events(self, days: int = 7, min_magnitude: float = 2.0) -> List[Dict]:
        """Get recent earthquake events"""
        cache_key = f"{days}_{min_magnitude}"
        if cache_key not in self.events_cache:
            try:
                events = self.fetcher.get_recent_earthquakes(days, min_magnitude)
                self.events_cache[cache_key] = events[:20]  # Limit for UI
            except:
                self.events_cache[cache_key] = []
        return self.events_cache[cache_key]
    
    def create_selector_ui(self) -> gr.Blocks:
        """Create the SCEDC selector UI"""
        with gr.Blocks(title="SCEDC Data Selector") as demo:
            gr.Markdown("# SCEDC Data Selector")
            gr.Markdown("Select network, station, channel, and time range for data fetching")
            
            with gr.Row():
                with gr.Column():
                    gr.Markdown("### Station Selection")
                    network_dropdown = gr.Dropdown(
                        choices=self.get_networks(),
                        label="Network",
                        value="CI",
                        interactive=True
                    )
                    station_dropdown = gr.Dropdown(
                        choices=[],
                        label="Station",
                        interactive=True
                    )
                    channel_dropdown = gr.Dropdown(
                        choices=self.get_channels(),
                        label="Channel",
                        value="BHZ",
                        interactive=True
                    )
                
                with gr.Column():
                    gr.Markdown("### Time Selection")
                    start_time = gr.Textbox(
                        label="Start Time",
                        value=(datetime.now() - timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%S"),
                        placeholder="YYYY-MM-DDTHH:MM:SS"
                    )
                    end_time = gr.Textbox(
                        label="End Time", 
                        value=datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
                        placeholder="YYYY-MM-DDTHH:MM:SS"
                    )
                    duration_minutes = gr.Slider(
                        minimum=1,
                        maximum=60,
                        value=10,
                        step=1,
                        label="Duration (minutes)"
                    )
            
            with gr.Row():
                with gr.Column():
                    gr.Markdown("### Recent Earthquakes")
                    days_slider = gr.Slider(
                        minimum=1,
                        maximum=30,
                        value=7,
                        step=1,
                        label="Days back"
                    )
                    min_mag_slider = gr.Slider(
                        minimum=1.0,
                        maximum=5.0,
                        value=2.0,
                        step=0.1,
                        label="Minimum magnitude"
                    )
                    refresh_events_btn = gr.Button("Refresh Events")
                    events_dropdown = gr.Dropdown(
                        choices=[],
                        label="Select Event",
                        interactive=True
                    )
                
                with gr.Column():
                    gr.Markdown("### Actions")
                    fetch_data_btn = gr.Button("Fetch Waveform Data", variant="primary")
                    analyze_btn = gr.Button("Analyze Selected Data", variant="secondary")
                    status_text = gr.Textbox(
                        label="Status",
                        lines=3,
                        interactive=False
                    )
            
            # Event handlers
            network_dropdown.change(
                self.update_stations,
                inputs=[network_dropdown],
                outputs=[station_dropdown]
            )
            
            refresh_events_btn.click(
                self.update_events,
                inputs=[days_slider, min_mag_slider],
                outputs=[events_dropdown, status_text]
            )
            
            fetch_data_btn.click(
                self.fetch_waveform_data,
                inputs=[network_dropdown, station_dropdown, channel_dropdown, 
                       start_time, end_time, duration_minutes],
                outputs=[status_text]
            )
            
            analyze_btn.click(
                self.analyze_selected_data,
                inputs=[network_dropdown, station_dropdown, channel_dropdown,
                       start_time, end_time, duration_minutes],
                outputs=[status_text]
            )
        
        return demo
    
    def update_stations(self, network: str) -> List[str]:
        """Update station dropdown when network changes"""
        stations = self.get_stations(network)
        return gr.Dropdown(choices=stations)
    
    def update_events(self, days: int, min_magnitude: float) -> Tuple[List[str], str]:
        """Update events dropdown"""
        events = self.get_recent_events(days, min_magnitude)
        
        if not events:
            return [], "No recent events found"
        
        event_choices = []
        for event in events:
            origin = event.get('origin', {})
            time_str = origin.get('time', 'Unknown')
            magnitude = origin.get('magnitude', 'Unknown')
            event_id = event.get('id', 'Unknown')
            
            choice_text = f"{time_str} | Mag {magnitude} | {event_id}"
            event_choices.append(choice_text)
        
        status = f"Found {len(events)} recent events"
        return event_choices, status
    
    def fetch_waveform_data(self, network: str, station: str, channel: str,
                           start_time: str, end_time: str, duration_minutes: int) -> str:
        """Fetch waveform data from SCEDC"""
        try:
            from obspy import UTCDateTime
            
            # Parse times
            start_dt = UTCDateTime(start_time)
            end_dt = UTCDateTime(end_time)
            
            # Fetch waveform
            st = self.fetcher.get_station_waveform(
                network, station, channel, start_dt, end_dt, duration_minutes
            )
            
            if st and len(st) > 0:
                # Save to test_data directory
                filename = f"samples/scedc_{network}_{station}_{channel}_{start_dt.strftime('%Y%m%d_%H%M%S')}.mseed"
                st.write(filename, format="MSEED")
                
                return f"Waveform data saved to {filename}"
            else:
                return "No waveform data available for selected parameters"
                
        except Exception as e:
            return f"Error fetching data: {str(e)}"
    
    def analyze_selected_data(self, network: str, station: str, channel: str,
                            start_time: str, end_time: str, duration_minutes: int) -> str:
        """Analyze the selected data"""
        try:
            from app.pipeline import run_pipeline
            
            # First fetch the data
            fetch_result = self.fetch_waveform_data(network, station, channel, 
                                                  start_time, end_time, duration_minutes)
            
            if "saved to" in fetch_result:
                # Extract filename from result
                filename = fetch_result.split("saved to ")[1]
                
                # Run analysis
                station_name = f"{network}.{station}"
                spec_path, report, feat = run_pipeline(filename, station_name, "1-20 Hz")
                
                return f"Analysis complete!\n\n{report[:200]}..."
            else:
                return fetch_result
                
        except Exception as e:
            return f"Error analyzing data: {str(e)}"

# Global selector instance
_scedc_selector = None

def get_scedc_selector() -> SCEDCSelector:
    """Get or create the global SCEDC selector"""
    global _scedc_selector
    if _scedc_selector is None:
        _scedc_selector = SCEDCSelector()
    return _scedc_selector

def create_scedc_ui() -> gr.Blocks:
    """Create the SCEDC selector UI"""
    selector = get_scedc_selector()
    return selector.create_selector_ui()
