"""
Quality assessment and validation for seismic analysis
"""
from app.schemas import QC, QualityStatus, Pick
from typing import List

def assess_quality(p_pick: Pick, s_pick: Pick, s_minus_p: float, amp_rms: float) -> QC:
    """Assess the quality of seismic picks and generate warnings"""
    warnings = []
    quality_status = QualityStatus.GOOD
    
    # Check P-pick quality
    if p_pick.t is None:
        warnings.append("No P-pick detected")
        quality_status = QualityStatus.POOR
    elif p_pick.conf is not None and p_pick.conf < 0.2:  # Lowered threshold
        warnings.append(f"Low P-pick confidence ({p_pick.conf:.2f})")
        quality_status = QualityStatus.POOR
    
    # Check S-pick quality  
    if s_pick.t is None:
        warnings.append("No S-pick detected")
        if quality_status == QualityStatus.POOR:
            quality_status = QualityStatus.FAILED
    elif s_pick.conf is not None and s_pick.conf < 0.2:  # Lowered threshold
        warnings.append(f"Low S-pick confidence ({s_pick.conf:.2f})")
        if quality_status == QualityStatus.POOR:
            quality_status = QualityStatus.FAILED
    
    # Check S-P time consistency
    if s_minus_p is not None:
        if s_minus_p < 0:
            warnings.append(f"Negative S-P time ({s_minus_p:.2f}s) - invalid")
            quality_status = QualityStatus.FAILED
        elif s_minus_p < 1.0:
            warnings.append(f"Very short S-P time ({s_minus_p:.2f}s) - check picks")
            if quality_status == QualityStatus.GOOD:
                quality_status = QualityStatus.POOR
        elif s_minus_p > 30.0:
            warnings.append(f"Very long S-P time ({s_minus_p:.2f}s) - check picks")
            if quality_status == QualityStatus.GOOD:
                quality_status = QualityStatus.POOR
    
    # Check amplitude levels
    if amp_rms < 1e-6:
        warnings.append("Very low amplitude - possible noise")
        if quality_status == QualityStatus.GOOD:
            quality_status = QualityStatus.POOR
    
    # Upgrade to excellent if everything is good
    if not warnings and p_pick.conf and s_pick.conf and p_pick.conf > 0.7 and s_pick.conf > 0.7:
        quality_status = QualityStatus.EXCELLENT
    
    return QC(
        noise_band_6_10Hz="unknown",
        gaps=0,
        notes=f"Quality assessment: {quality_status.value}",
        quality_status=quality_status,
        warnings=warnings
    )

def get_quality_color(status: QualityStatus) -> str:
    """Get color code for quality status"""
    color_map = {
        QualityStatus.EXCELLENT: "🟢",  # Green
        QualityStatus.GOOD: "🟡",       # Yellow  
        QualityStatus.POOR: "🟠",       # Orange
        QualityStatus.FAILED: "🔴"      # Red
    }
    return color_map.get(status, "⚪")

def validate_numbers(feat) -> List[str]:
    """Validate numerical consistency to prevent hallucinations"""
    errors = []
    
    # Check S-P time consistency
    if feat.p_pick.t is not None and feat.s_pick.t is not None:
        calculated_s_p = feat.s_pick.t - feat.p_pick.t
        if feat.s_minus_p is not None:
            if abs(calculated_s_p - feat.s_minus_p) > 0.01:  # Allow small floating point errors
                errors.append(f"S-P time mismatch: calculated {calculated_s_p:.3f}s vs stored {feat.s_minus_p:.3f}s")
    
    # Check amplitude consistency
    if feat.amp_rms < 0:
        errors.append("Negative RMS amplitude")
    if feat.amp_peak < feat.amp_rms:
        errors.append("Peak amplitude smaller than RMS")
    
    # Check magnitude estimate
    if feat.mag_ml_est is not None:
        if feat.mag_ml_est < 0 or feat.mag_ml_est > 10:
            errors.append(f"Unrealistic magnitude estimate: {feat.mag_ml_est}")
    
    return errors
