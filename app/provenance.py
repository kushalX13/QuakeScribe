"""
Run provenance tracking for reproducibility and credibility
"""
import json
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, Any

def get_git_commit() -> str:
    """Get current git commit hash"""
    try:
        result = subprocess.run(['git', 'rev-parse', 'HEAD'], 
                              capture_output=True, text=True, cwd=Path.cwd())
        return result.stdout.strip()[:8]  # First 8 characters
    except:
        return "unknown"

def create_run_metadata(model_name: str, device: str, dtype: str, 
                       sampling_rate: float, band: str, picker: str) -> Dict[str, Any]:
    """Create metadata for a run"""
    return {
        "timestamp": datetime.utcnow().isoformat(),
        "git_commit": get_git_commit(),
        "model": model_name,
        "device": device,
        "dtype": dtype,
        "sampling_rate_hz": sampling_rate,
        "band": band,
        "picker": picker,
        "version": "1.0.0"
    }

def save_run_metadata(metadata: Dict[str, Any], output_dir: str = "results"):
    """Save run metadata to file"""
    output_path = Path(output_dir) / "run_metadata.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w') as f:
        json.dump(metadata, f, indent=2)
    
    return str(output_path)
