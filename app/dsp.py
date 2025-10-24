import numpy as np
from obspy import read
from obspy.core.stream import Stream
from obspy.signal.filter import bandpass
from matplotlib import pyplot as plt
from pathlib import Path

def load_stream(path_or_bytes) -> Stream:
    return read(path_or_bytes)

def preprocess(st: Stream, freqmin=1.0, freqmax=20.0, resample_hz=100.0):
    st = st.copy().merge(fill_value='interpolate')
    st.detrend("linear"); st.taper(0.02, type="cosine")
    if st[0].stats.sampling_rate != resample_hz:
        st.resample(resample_hz)
    st.filter("bandpass", freqmin=freqmin, freqmax=freqmax, corners=4, zerophase=True)
    return st

def spectrogram_png(tr, out_path: Path, p_pick=None, s_pick=None):
    from matplotlib.mlab import specgram
    x = tr.data.astype(np.float32)
    sr = tr.stats.sampling_rate
    plt.figure(figsize=(12, 5))
    Pxx, freqs, bins = specgram(x, NFFT=256, Fs=sr, noverlap=128)
    plt.imshow(10*np.log10(Pxx+1e-12), aspect='auto', origin='lower',
               extent=[bins[0], bins[-1], freqs[0], freqs[-1]])
    plt.xlabel("Time (s)"); plt.ylabel("Hz"); plt.title("Spectrogram with Phase Picks")
    
    # Add P/S pick indicators with better styling
    if p_pick is not None:
        plt.axvline(x=p_pick, color='red', linestyle='-', linewidth=2.5, alpha=0.9, 
                   label=f'P-pick ({p_pick:.2f}s)')
    if s_pick is not None:
        plt.axvline(x=s_pick, color='blue', linestyle='--', linewidth=2.5, alpha=0.9,
                   label=f'S-pick ({s_pick:.2f}s)')
    
    # Add legend if we have picks
    if p_pick is not None or s_pick is not None:
        plt.legend(loc='upper right', fontsize=9, framealpha=0.8)
    
    plt.colorbar(label="dB")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.tight_layout(); plt.savefig(out_path, dpi=150, bbox_inches='tight'); plt.close()
    return str(out_path)

def waveform_plot(tr, out_path: Path, p_pick=None, s_pick=None):
    """Create a waveform plot with P/S pick overlays"""
    x = tr.data.astype(np.float32)
    sr = tr.stats.sampling_rate
    t = np.arange(len(x)) / sr
    
    plt.figure(figsize=(12, 4))
    plt.plot(t, x, 'k-', linewidth=0.8, alpha=0.8)
    plt.xlabel("Time (s)")
    plt.ylabel("Amplitude")
    plt.title(f"Waveform - {tr.stats.station}.{tr.stats.channel}")
    plt.grid(True, alpha=0.3)
    
    # Add P/S pick indicators
    if p_pick is not None:
        plt.axvline(x=p_pick, color='red', linestyle='-', linewidth=2.5, alpha=0.9,
                   label=f'P-pick ({p_pick:.2f}s)')
    if s_pick is not None:
        plt.axvline(x=s_pick, color='blue', linestyle='--', linewidth=2.5, alpha=0.9,
                   label=f'S-pick ({s_pick:.2f}s)')
    
    # Add legend if we have picks
    if p_pick is not None or s_pick is not None:
        plt.legend(loc='upper right', fontsize=9, framealpha=0.8)
    
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.tight_layout(); plt.savefig(out_path, dpi=150, bbox_inches='tight'); plt.close()
    return str(out_path)
