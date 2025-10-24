from pydantic import BaseModel, Field
from typing import Optional, Dict
from enum import Enum

class QualityStatus(str, Enum):
    EXCELLENT = "excellent"  # All picks good, high confidence
    GOOD = "good"          # Picks detected, moderate confidence  
    POOR = "poor"          # Low confidence or missing picks
    FAILED = "failed"      # QC warnings, negative S-P, high noise

class Pick(BaseModel):
    t: Optional[float] = Field(None, description="Seconds from window start")
    conf: Optional[float] = Field(None, ge=0.0, le=1.0)

class QC(BaseModel):
    noise_band_6_10Hz: Optional[str] = None
    gaps: int = 0
    notes: Optional[str] = None
    quality_status: QualityStatus = QualityStatus.GOOD
    warnings: list[str] = []

class EventFeatures(BaseModel):
    station: str
    t_start_iso: str
    sampling_rate: float
    band: str
    p_pick: Pick
    s_pick: Pick
    s_minus_p: Optional[float] = None
    amp_rms: float
    amp_peak: float
    mag_ml_est: Optional[float] = None
    qc: QC
    extras: Dict[str, float] = {}
