import numpy as np

def amplitude_stats(tr):
    x = tr.data.astype(float)
    return float(np.sqrt(np.mean(x*x))), float(np.max(np.abs(x)))

def s_minus_p(p_t, s_t):
    if p_t is None or s_t is None: return None
    return float(s_t - p_t)

def ml_estimate(peak_amp, dist_km=None):
    # Super rough placeholder Ml ~ log10(A) + K; keep None if amplitude too small
    if peak_amp is None or peak_amp <= 0: return None
    return float(np.log10(peak_amp + 1e-12) + 3.0)  # purely illustrative
