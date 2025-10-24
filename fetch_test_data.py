#!/usr/bin/env python3
"""
Fetch individual earthquake JSON files for testing
"""
import requests
import json
from datetime import datetime, timedelta
from pathlib import Path

def fetch_earthquake_json(event_id, output_dir="test_data"):
    """Fetch a specific earthquake event as JSON"""
    url = f"https://service.scedc.caltech.edu/fdsnws/event/1/query"
    params = {
        "eventid": event_id,
        "format": "json"
    }
    
    try:
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
        
        # Save to file
        output_path = Path(output_dir) / f"earthquake_{event_id}.json"
        with open(output_path, 'w') as f:
            json.dump(data, f, indent=2)
        
        print(f"Saved earthquake {event_id} to {output_path}")
        return str(output_path)
        
    except Exception as e:
        print(f"Error fetching earthquake {event_id}: {e}")
        return None

def fetch_recent_earthquakes_json(days=30, min_magnitude=2.0, output_dir="test_data"):
    """Fetch recent earthquakes and save as individual JSON files"""
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(days=days)
    
    url = "https://service.scedc.caltech.edu/fdsnws/event/1/query"
    params = {
        "starttime": start_time.strftime("%Y-%m-%dT%H:%M:%S"),
        "endtime": end_time.strftime("%Y-%m-%dT%H:%M:%S"),
        "minmagnitude": min_magnitude,
        "format": "json",
        "limit": 10  # Get up to 10 events
    }
    
    try:
        print(f"Fetching earthquakes from {start_time.strftime('%Y-%m-%d')} to {end_time.strftime('%Y-%m-%d')}")
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
        
        events = data.get('events', [])
        print(f"Found {len(events)} earthquakes")
        
        saved_files = []
        for i, event in enumerate(events[:5]):  # Save first 5
            try:
                # Extract event ID
                event_id = event.get('id', f"event_{i+1}")
                
                # Save individual event
                output_path = Path(output_dir) / f"earthquake_{i+1:02d}.json"
                with open(output_path, 'w') as f:
                    json.dump(event, f, indent=2)
                
                # Extract key info
                origin = event.get('origin', {})
                magnitude = origin.get('magnitude', 'Unknown')
                time_str = origin.get('time', 'Unknown')
                
                print(f"Saved earthquake {i+1}: Mag {magnitude} at {time_str}")
                saved_files.append(str(output_path))
                
            except Exception as e:
                print(f"Error saving earthquake {i+1}: {e}")
        
        return saved_files
        
    except Exception as e:
        print(f"Error fetching earthquake catalog: {e}")
        return []

def create_synthetic_earthquake_json(output_dir="test_data"):
    """Create synthetic earthquake JSON files for testing"""
    import random
    from datetime import datetime, timedelta
    
    synthetic_events = []
    
    for i in range(5):
        # Generate random earthquake parameters
        base_time = datetime.utcnow() - timedelta(days=random.randint(1, 30))
        magnitude = round(random.uniform(2.5, 4.5), 1)
        latitude = round(random.uniform(32.0, 36.0), 4)  # Southern California range
        longitude = round(random.uniform(-121.0, -114.0), 4)
        depth = round(random.uniform(5.0, 25.0), 1)
        
        event = {
            "id": f"synthetic_event_{i+1:02d}",
            "origin": {
                "time": base_time.strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
                "latitude": latitude,
                "longitude": longitude,
                "depth": depth,
                "magnitude": magnitude,
                "magnitudeType": "ML"
            },
            "description": {
                "text": f"Synthetic earthquake {i+1} for testing QuakeScribe",
                "type": "earthquake name"
            },
            "preferredMagnitude": {
                "magnitude": magnitude,
                "magnitudeType": "ML"
            },
            "preferredOrigin": {
                "time": base_time.strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
                "latitude": latitude,
                "longitude": longitude,
                "depth": depth
            }
        }
        
        # Save to file
        output_path = Path(output_dir) / f"synthetic_earthquake_{i+1:02d}.json"
        with open(output_path, 'w') as f:
            json.dump(event, f, indent=2)
        
        print(f"Created synthetic earthquake {i+1}: Mag {magnitude} at {base_time.strftime('%Y-%m-%d %H:%M')}")
        synthetic_events.append(str(output_path))
    
    return synthetic_events

def main():
    print("Fetching Earthquake Test Data")
    print("=" * 50)
    
    # Try to fetch real data first
    print("\nAttempting to fetch real earthquake data...")
    real_files = fetch_recent_earthquakes_json(days=60, min_magnitude=1.5)
    
    if not real_files:
        print("\nReal data unavailable, creating synthetic earthquake data...")
        synthetic_files = create_synthetic_earthquake_json()
        print(f"\nCreated {len(synthetic_files)} synthetic earthquake JSON files")
    else:
        print(f"\nSuccessfully fetched {len(real_files)} real earthquake JSON files")
    
    # List all files
    test_dir = Path("test_data")
    json_files = list(test_dir.glob("*.json"))
    
    print(f"\nTest data directory contains {len(json_files)} files:")
    for i, file_path in enumerate(json_files, 1):
        print(f"   {i}. {file_path.name}")
    
    print(f"\nYou can now upload these JSON files in the Gradio interface!")
    print(f"📂 Test data location: {test_dir.absolute()}")

if __name__ == "__main__":
    main()
