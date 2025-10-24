"""
PhaseNet ensemble picker via SeisBench
Combines PhaseNet ML picker with STA/LTA for robust phase detection
"""
import numpy as np
import torch
from typing import Optional, Tuple, List, Dict
from obspy import Trace
import warnings
warnings.filterwarnings("ignore")

try:
    import seisbench
    from seisbench.models import PhaseNet
    PHASENET_AVAILABLE = True
except ImportError:
    PHASENET_AVAILABLE = False
    print("⚠️ SeisBench not available. Install with: pip install seisbench")

class EnsemblePicker:
    """Ensemble picker combining PhaseNet and STA/LTA"""
    
    def __init__(self):
        self.phasenet_model = None
        self.device = self._get_device()
        self._load_phasenet()
    
    def _get_device(self) -> str:
        """Get the best available device"""
        if torch.cuda.is_available():
            return "cuda"
        elif hasattr(torch.backends, 'mps') and torch.backends.mps.is_available():
            return "mps"
        return "cpu"
    
    def _load_phasenet(self):
        """Load PhaseNet model"""
        if not PHASENET_AVAILABLE:
            print("⚠️ PhaseNet not available - using STA/LTA only")
            return
        
        try:
            print(f"Loading PhaseNet model on {self.device}...")
            self.phasenet_model = PhaseNet.from_pretrained("original")
            self.phasenet_model.eval()
            
            # Move to device
            if self.device == "cuda":
                self.phasenet_model = self.phasenet_model.cuda()
            elif self.device == "mps":
                self.phasenet_model = self.phasenet_model.to("mps")
            
            print("PhaseNet model loaded successfully!")
            
        except Exception as e:
            print(f"Error loading PhaseNet: {e}")
            self.phasenet_model = None
    
    def phasenet_picks(self, tr: Trace) -> Tuple[Optional[float], Optional[float], Optional[float], Optional[float]]:
        """Get picks using PhaseNet"""
        if self.phasenet_model is None:
            return None, None, None, None
        
        try:
            # Prepare data for PhaseNet
            data = tr.data.astype(np.float32)
            sr = tr.stats.sampling_rate
            
            # PhaseNet expects specific input format
            if len(data) < 3000:  # Too short
                return None, None, None, None
            
            # Resample to 100 Hz if needed
            if sr != 100.0:
                from scipy import signal
                new_length = int(len(data) * 100.0 / sr)
                data = signal.resample(data, new_length)
                sr = 100.0
            
            # Convert to tensor
            data_tensor = torch.tensor(data, dtype=torch.float32).unsqueeze(0).unsqueeze(0)
            
            if self.device == "cuda":
                data_tensor = data_tensor.cuda()
            elif self.device == "mps":
                data_tensor = data_tensor.to("mps")
            
            # Run PhaseNet
            with torch.no_grad():
                predictions = self.phasenet_model(data_tensor)
            
            # Extract P and S probabilities
            p_prob = predictions[0, 0, :].cpu().numpy()  # P-wave probability
            s_prob = predictions[0, 1, :].cpu().numpy()   # S-wave probability
            
            # Find peaks in probabilities
            p_pick, p_conf = self._find_peak(p_prob, sr, threshold=0.3)
            s_pick, s_conf = self._find_peak(s_prob, sr, threshold=0.3)
            
            return p_pick, p_conf, s_pick, s_conf
            
        except Exception as e:
            print(f"⚠️ PhaseNet prediction failed: {e}")
            return None, None, None, None
    
    def _find_peak(self, prob_series: np.ndarray, sr: float, threshold: float = 0.3) -> Tuple[Optional[float], Optional[float]]:
        """Find peak in probability series"""
        # Find peaks above threshold
        peaks = []
        for i in range(1, len(prob_series) - 1):
            if prob_series[i] > threshold and prob_series[i] > prob_series[i-1] and prob_series[i] > prob_series[i+1]:
                peaks.append((i, prob_series[i]))
        
        if not peaks:
            return None, None
        
        # Return the highest peak
        best_peak = max(peaks, key=lambda x: x[1])
        time = best_peak[0] / sr
        confidence = min(best_peak[1], 1.0)
        
        return time, confidence
    
    def ensemble_picks(self, tr: Trace, sta_lta_picks: Tuple) -> Tuple[Optional[float], Optional[float], Optional[float], Optional[float]]:
        """Combine PhaseNet and STA/LTA picks using ensemble method"""
        
        # Get PhaseNet picks
        pn_p_t, pn_p_conf, pn_s_t, pn_s_conf = self.phasenet_picks(tr)
        
        # Get STA/LTA picks
        sta_p_t, sta_p_conf, sta_s_t, sta_s_conf = sta_lta_picks
        
        # Ensemble logic
        p_t, p_conf = self._ensemble_pick(
            (pn_p_t, pn_p_conf), (sta_p_t, sta_p_conf), "P"
        )
        
        s_t, s_conf = self._ensemble_pick(
            (pn_s_t, pn_s_conf), (sta_s_t, sta_s_conf), "S"
        )
        
        return p_t, p_conf, s_t, s_conf
    
    def _ensemble_pick(self, phasenet_pick: Tuple, sta_lta_pick: Tuple, phase_type: str) -> Tuple[Optional[float], Optional[float]]:
        """Ensemble logic for combining picks"""
        pn_time, pn_conf = phasenet_pick
        sta_time, sta_conf = sta_lta_pick
        
        # If only one method has a pick, use it
        if pn_time is None and sta_time is None:
            return None, None
        elif pn_time is None:
            return sta_time, sta_conf
        elif sta_time is None:
            return pn_time, pn_conf
        
        # Both methods have picks - check agreement
        time_diff = abs(pn_time - sta_time)
        
        if time_diff <= 0.5:  # Good agreement (within 0.5 seconds)
            # Use weighted average
            if pn_conf and sta_conf:
                total_conf = pn_conf + sta_conf
                avg_time = (pn_time * pn_conf + sta_time * sta_conf) / total_conf
                avg_conf = min((pn_conf + sta_conf) / 2, 1.0)
                return avg_time, avg_conf
            else:
                # Use PhaseNet if available (generally more accurate)
                return pn_time, pn_conf
        else:
            # Poor agreement - use the more confident pick
            if pn_conf and sta_conf:
                if pn_conf > sta_conf:
                    return pn_time, pn_conf
                else:
                    return sta_time, sta_conf
            else:
                # Use PhaseNet as default
                return pn_time, pn_conf

# Global ensemble picker instance
_ensemble_picker = None

def get_ensemble_picker() -> EnsemblePicker:
    """Get or create the global ensemble picker"""
    global _ensemble_picker
    if _ensemble_picker is None:
        _ensemble_picker = EnsemblePicker()
    return _ensemble_picker

def ensemble_picks(tr: Trace, sta_lta_picks: Tuple) -> Tuple[Optional[float], Optional[float], Optional[float], Optional[float]]:
    """Get ensemble picks combining PhaseNet and STA/LTA"""
    picker = get_ensemble_picker()
    return picker.ensemble_picks(tr, sta_lta_picks)
