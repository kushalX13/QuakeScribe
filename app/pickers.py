import numpy as np
from obspy.signal.trigger import classic_sta_lta, trigger_onset

def sta_lta_picks(tr, sr=None, sta=1.0, lta=10.0, on=3.5, off=1.0):
    sr = sr or tr.stats.sampling_rate
    data = tr.data.astype(np.float64)
    
    # Try multiple STA/LTA configurations for robustness
    configs = [
        {"sta": 0.5, "lta": 5.0, "on": 2.0, "off": 0.5},   # Sensitive
        {"sta": 1.0, "lta": 10.0, "on": 3.5, "off": 1.0}, # Standard
        {"sta": 2.0, "lta": 20.0, "on": 5.0, "off": 2.0}, # Conservative
    ]
    
    best_picks = None
    best_score = 0
    
    for config in configs:
        try:
            cft = classic_sta_lta(data, int(config["sta"]*sr), int(config["lta"]*sr))
            onoff = trigger_onset(cft, config["on"], config["off"])
            
            if len(onoff) >= 1:
                # Score based on number of picks and confidence
                score = len(onoff) * 0.5
                if len(onoff) >= 1:
                    score += np.max(cft[:onoff[0,0]]) / config["on"] / 10.0
                if len(onoff) >= 2:
                    score += np.max(cft[onoff[0,1]:onoff[1,0]]) / config["on"] / 10.0
                
                if score > best_score:
                    best_score = score
                    best_picks = onoff
                    best_config = config
        except:
            continue
    
    # Extract picks from best configuration
    p_t, s_t = None, None
    p_conf, s_conf = None, None
    
    if best_picks is not None and len(best_picks) >= 1:
        p_t = best_picks[0,0] / sr
        # Better confidence calculation
        p_peak = np.max(cft[:best_picks[0,0]]) if best_picks[0,0] > 0 else 0
        p_conf = float(np.clip(p_peak / best_config["on"] / 1.5, 0.3, 1.0))  # More generous
        
        if len(best_picks) >= 2:
            s_t = best_picks[1,0] / sr
            s_peak = np.max(cft[best_picks[0,1]:best_picks[1,0]]) if best_picks[1,0] > best_picks[0,1] else 0
            s_conf = float(np.clip(s_peak / best_config["on"] / 1.5, 0.3, 1.0))  # More generous
    
    return p_t, p_conf, s_t, s_conf

def simple_amplitude_picks(tr, threshold_factor=3.0):
    """Fallback picker based on amplitude thresholds"""
    data = np.abs(tr.data)
    sr = tr.stats.sampling_rate
    
    # Calculate running statistics
    window = int(1.0 * sr)  # 1 second window
    if len(data) < window * 2:
        return None, None, None, None
    
    # Find peaks above threshold
    mean_amp = np.mean(data)
    std_amp = np.std(data)
    threshold = mean_amp + threshold_factor * std_amp
    
    # Find peaks
    peaks = []
    for i in range(window, len(data) - window):
        if data[i] > threshold and data[i] > data[i-window:i].max() and data[i] > data[i+1:i+window].max():
            peaks.append((i, data[i]))
    
    # Sort by amplitude and take first two
    peaks.sort(key=lambda x: x[1], reverse=True)
    
    p_t, s_t = None, None
    p_conf, s_conf = None, None
    
    if len(peaks) >= 1:
        p_t = peaks[0][0] / sr
        p_conf = min(peaks[0][1] / threshold / 2.0, 1.0)
    
    if len(peaks) >= 2:
        s_t = peaks[1][0] / sr
        s_conf = min(peaks[1][1] / threshold / 2.0, 1.0)
    
    return p_t, p_conf, s_t, s_conf
