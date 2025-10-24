"""
Southern California Earthquake Data Center (SCEDC) Integration
Pulls real earthquake data from SCEDC for testing and analysis
"""
import requests
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional
import obspy
from obspy import UTCDateTime
from obspy.clients.fdsn import Client

class SCEDCDataFetcher:
    """Fetches earthquake data from Southern California Earthquake Data Center"""
    
    def __init__(self, cache_dir: str = "data/scedc"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.client = Client("SCEDC")
        
    def get_recent_earthquakes(self, days: int = 7, min_magnitude: float = 3.0) -> List[Dict]:
        """Get recent earthquakes from SCEDC catalog"""
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(days=days)
        
        # SCEDC catalog query (returns XML format)
        catalog_url = "https://service.scedc.caltech.edu/fdsnws/event/1/query"
        params = {
            "starttime": start_time.strftime("%Y-%m-%dT%H:%M:%S"),
            "endtime": end_time.strftime("%Y-%m-%dT%H:%M:%S"),
            "minmagnitude": min_magnitude
            # Note: SCEDC doesn't support format=json, returns XML by default
        }
        
        try:
            response = requests.get(catalog_url, params=params, timeout=30)
            response.raise_for_status()
            
            # Parse XML response
            import xml.etree.ElementTree as ET
            root = ET.fromstring(response.text)
            
            events = []
            # Parse QuakeML XML format
            for event in root.findall('.//{http://quakeml.org/xmlns/quakeml/1.2}event'):
                event_data = self._parse_quakeml_event(event)
                if event_data:
                    events.append(event_data)
            
            print(f"Found {len(events)} recent earthquakes")
            return events
            
        except Exception as e:
            print(f"Error fetching earthquake catalog: {e}")
            return []
    
    def _parse_quakeml_event(self, event_element) -> Dict:
        """Parse a QuakeML event element into a dictionary"""
        try:
            # Extract event ID
            event_id = event_element.get('publicID', 'unknown')
            
            # Find origin (preferred or first available)
            origin = event_element.find('.//{http://quakeml.org/xmlns/bed/1.2}origin')
            if origin is None:
                return None
            
            # Extract origin data
            time_elem = origin.find('.//{http://quakeml.org/xmlns/bed/1.2}time/{http://quakeml.org/xmlns/bed/1.2}value')
            time_str = time_elem.text if time_elem is not None else None
            
            lat_elem = origin.find('.//{http://quakeml.org/xmlns/bed/1.2}latitude/{http://quakeml.org/xmlns/bed/1.2}value')
            latitude = float(lat_elem.text) if lat_elem is not None else None
            
            lon_elem = origin.find('.//{http://quakeml.org/xmlns/bed/1.2}longitude/{http://quakeml.org/xmlns/bed/1.2}value')
            longitude = float(lon_elem.text) if lon_elem is not None else None
            
            depth_elem = origin.find('.//{http://quakeml.org/xmlns/bed/1.2}depth/{http://quakeml.org/xmlns/bed/1.2}value')
            depth = float(depth_elem.text) if depth_elem is not None else None
            
            # Find magnitude
            magnitude = None
            mag_elem = event_element.find('.//{http://quakeml.org/xmlns/bed/1.2}magnitude/{http://quakeml.org/xmlns/bed/1.2}mag/{http://quakeml.org/xmlns/bed/1.2}value')
            if mag_elem is not None:
                magnitude = float(mag_elem.text)
            
            return {
                "id": event_id,
                "origin": {
                    "time": time_str,
                    "latitude": latitude,
                    "longitude": longitude,
                    "depth": depth,
                    "magnitude": magnitude
                }
            }
            
        except Exception as e:
            print(f"Error parsing event: {e}")
            return None
    
    def _get_historical_earthquakes(self) -> List[Dict]:
        """Get some known historical Southern California earthquakes"""
        # Some notable Southern California earthquakes for demo purposes
        historical_events = [
            {
                "id": "scedc_2019_ridgecrest_1",
                "origin": {
                    "time": "2019-07-04T17:33:49.000Z",
                    "latitude": 35.766,
                    "longitude": -117.605,
                    "depth": 8.0,
                    "magnitude": 6.4
                }
            },
            {
                "id": "scedc_2019_ridgecrest_2", 
                "origin": {
                    "time": "2019-07-06T03:19:53.000Z",
                    "latitude": 35.705,
                    "longitude": -117.507,
                    "depth": 7.0,
                    "magnitude": 7.1
                }
            },
            {
                "id": "scedc_2010_el_mayor",
                "origin": {
                    "time": "2010-04-04T22:40:42.000Z",
                    "latitude": 32.259,
                    "longitude": -115.287,
                    "depth": 10.0,
                    "magnitude": 7.2
                }
            },
            {
                "id": "scedc_1994_northridge",
                "origin": {
                    "time": "1994-01-17T12:30:55.000Z",
                    "latitude": 34.213,
                    "longitude": -118.537,
                    "depth": 18.4,
                    "magnitude": 6.7
                }
            },
            {
                "id": "scedc_1987_whittier",
                "origin": {
                    "time": "1987-10-01T14:42:20.000Z",
                    "latitude": 34.049,
                    "longitude": -118.080,
                    "depth": 14.0,
                    "magnitude": 5.9
                }
            }
        ]
        
        print(f"Using {len(historical_events)} historical Southern California earthquakes")
        return historical_events
    
    def get_station_waveform(self, network: str, station: str, channel: str,
                           start_time: UTCDateTime, end_time: UTCDateTime,
                           duration_minutes: int = 10) -> Optional[obspy.Stream]:
        """Fetch waveform data for a specific station and time window"""
        
        # Extend time window to get more context
        buffer_minutes = 2
        fetch_start = start_time - timedelta(minutes=buffer_minutes)
        fetch_end = end_time + timedelta(minutes=duration_minutes + buffer_minutes)
        
        cache_file = self.cache_dir / f"{network}_{station}_{channel}_{start_time.strftime('%Y%m%d_%H%M%S')}.mseed"
        
        # Check cache first
        if cache_file.exists():
            print(f"Loading from cache: {cache_file}")
            try:
                return obspy.read(str(cache_file))
            except Exception as e:
                print(f"Error loading cached file: {e}")
                cache_file.unlink()  # Remove corrupted cache file
        
        try:
            print(f"Fetching waveform: {network}.{station}.{channel}")
            st = self.client.get_waveforms(
                network=network,
                station=station,
                location="*",
                channel=channel,
                starttime=fetch_start,
                endtime=fetch_end,
                attach_response=False
            )
            
            # Cache the data
            st.write(str(cache_file), format="MSEED")
            print(f"Cached to: {cache_file}")
            
            return st
            
        except Exception as e:
            print(f"Error fetching waveform: {e}")
            return None
    
    def get_station_list(self, network: str = "CI") -> List[Dict]:
        """Get list of stations in the network"""
        try:
            inventory = self.client.get_stations(network=network, level="station")
            stations = []
            for net in inventory:
                for sta in net:
                    stations.append({
                        "network": net.code,
                        "station": sta.code,
                        "latitude": sta.latitude,
                        "longitude": sta.longitude,
                        "elevation": sta.elevation,
                        "channels": [ch.code for ch in sta]
                    })
            return stations
        except Exception as e:
            print(f"Error fetching station list: {e}")
            return []
    
    def create_test_dataset(self, num_events: int = 5) -> List[str]:
        """Create a test dataset with real earthquake data"""
        print("Fetching recent earthquakes...")
        
        # Try multiple time periods and magnitudes to find real data
        events = []
        for days, min_mag in [(7, 2.0), (30, 1.5), (90, 1.0)]:
            events = self.get_recent_earthquakes(days=days, min_magnitude=min_mag)
            if events:
                print(f"Found {len(events)} earthquakes in last {days} days (mag >= {min_mag})")
                break
        
        if not events:
            print("No recent earthquakes found, using known historical events...")
            events = self._get_historical_earthquakes()
        
        if not events:
            print("No historical earthquakes available, creating synthetic data...")
            return self._create_synthetic_dataset()
        
        # Get some good stations
        stations = self.get_station_list("CI")
        if not stations:
            print("No stations found, using default...")
            stations = [{"network": "CI", "station": "PAS", "channels": ["BHZ"]}]
        
        test_files = []
        events_to_process = events[:num_events]
        
        for i, event in enumerate(events_to_process):
            try:
                # Parse event time
                event_time = UTCDateTime(event['origin']['time'])
                station = stations[i % len(stations)]
                
                print(f"Processing event {i+1}/{len(events_to_process)}: {event_time}")
                
                # Fetch waveform
                st = self.get_station_waveform(
                    network=station["network"],
                    station=station["station"], 
                    channel="BHZ",
                    start_time=event_time,
                    end_time=event_time + timedelta(minutes=5)
                )
                
                if st and len(st) > 0:
                    # Save as test file
                    test_file = f"examples/real_event_{i+1}.mseed"
                    st.write(test_file, format="MSEED")
                    test_files.append(test_file)
                    print(f"Saved: {test_file}")
                else:
                    print(f"No data for event {i+1}")
                    
            except Exception as e:
                print(f"Error processing event {i+1}: {e}")
                continue
        
        if not test_files:
            print("No real data available, creating synthetic dataset...")
            return self._create_synthetic_dataset()
            
        return test_files
    
    def _create_synthetic_dataset(self) -> List[str]:
        """Create synthetic dataset if real data unavailable"""
        import numpy as np
        from obspy import Stream, Trace
        from obspy.core import UTCDateTime
        
        test_files = []
        for i in range(3):
            # Create synthetic seismic trace
            dt = 0.01  # 100 Hz sampling
            npts = 2000  # 20 seconds
            t = np.arange(npts) * dt
            
            # Create synthetic P and S waves
            p_arrival = 3.0 + i * 0.5
            s_arrival = 6.0 + i * 0.5
            noise = np.random.normal(0, 0.1, npts)
            
            # P wave
            p_wave = np.zeros(npts)
            p_start = int(p_arrival / dt)
            p_wave[p_start:p_start+100] = np.exp(-np.arange(100) * 0.05) * np.sin(2 * np.pi * 10 * np.arange(100) * dt)
            
            # S wave
            s_wave = np.zeros(npts)
            s_start = int(s_arrival / dt)
            s_wave[s_start:s_start+200] = np.exp(-np.arange(200) * 0.03) * np.sin(2 * np.pi * 5 * np.arange(200) * dt) * 2
            
            # Combine signals
            data = noise + p_wave + s_wave
            
            # Create ObsPy trace
            tr = Trace(data=data)
            tr.stats.sampling_rate = 1.0 / dt
            tr.stats.starttime = UTCDateTime('2024-01-01T00:00:00') + i * 3600
            tr.stats.station = f'SYN{i+1:02d}'
            tr.stats.channel = 'BHZ'
            tr.stats.network = 'XX'
            
            # Save as miniSEED
            test_file = f'examples/synthetic_event_{i+1}.mseed'
            st = Stream([tr])
            st.write(test_file, format='MSEED')
            test_files.append(test_file)
            print(f'Created synthetic: {test_file}')
        
        return test_files
