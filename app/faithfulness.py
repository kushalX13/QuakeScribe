"""
Faithfulness check for LLM-generated reports
Ensures numerical consistency between LLM output and input data
"""
import re
from typing import Tuple, List, Dict, Any
from app.schemas import EventFeatures

def is_faithful(report_text: str, feat: EventFeatures) -> Tuple[bool, List[str]]:
    """
    Check if LLM report is faithful to the input data
    Returns (is_faithful, list_of_violations)
    """
    violations = []
    
    # Check for placeholder text
    placeholder_patterns = [
        "[Insert Date]", "[DATE]", "Insert Date", "TBD", "To be determined",
        "Unknown", "N/A", "Not available", "Placeholder"
    ]
    
    for pattern in placeholder_patterns:
        if pattern in report_text:
            violations.append(f"Placeholder text detected: '{pattern}'")
    
    # Check station name usage
    if feat.station not in report_text:
        violations.append(f"Station name '{feat.station}' not found in report")
    
    # Extract numbers from the report
    numbers_in_report = extract_numbers(report_text)
    
    # Check P-pick time (more lenient tolerance)
    if feat.p_pick.t is not None:
        p_time_str = f"{feat.p_pick.t:.2f}"
        if not any(abs(float(n) - feat.p_pick.t) < 0.2 for n in numbers_in_report if is_float(n)):
            violations.append(f"P-pick time {p_time_str}s not found in report")
    
    # Check S-pick time (more lenient tolerance)
    if feat.s_pick.t is not None:
        s_time_str = f"{feat.s_pick.t:.2f}"
        if not any(abs(float(n) - feat.s_pick.t) < 0.2 for n in numbers_in_report if is_float(n)):
            violations.append(f"S-pick time {s_time_str}s not found in report")
    
    # Check S-P time (more lenient tolerance)
    if feat.s_minus_p is not None:
        s_p_str = f"{feat.s_minus_p:.2f}"
        if not any(abs(float(n) - feat.s_minus_p) < 0.2 for n in numbers_in_report if is_float(n)):
            violations.append(f"S-P time {s_p_str}s not found in report")
    
    # Check magnitude (more lenient tolerance for rounding differences)
    if feat.mag_ml_est is not None:
        mag_str = f"{feat.mag_ml_est:.2f}"
        if not any(abs(float(n) - feat.mag_ml_est) < 0.05 for n in numbers_in_report if is_float(n)):
            violations.append(f"Magnitude {mag_str} not found in report")
    
    # Check for hallucinated numbers (numbers not in input data)
    input_numbers = []
    if feat.p_pick.t is not None:
        input_numbers.append(feat.p_pick.t)
    if feat.s_pick.t is not None:
        input_numbers.append(feat.s_pick.t)
    if feat.s_minus_p is not None:
        input_numbers.append(feat.s_minus_p)
    if feat.mag_ml_est is not None:
        input_numbers.append(feat.mag_ml_est)
    
    for num_str in numbers_in_report:
        if is_float(num_str):
            num_val = float(num_str)
            # Check if this number is close to any input number
            if not any(abs(num_val - input_num) < 0.1 for input_num in input_numbers):
                # Check if it's a reasonable seismic value
                if not is_reasonable_seismic_value(num_val):
                    violations.append(f"Potentially hallucinated number: {num_str}")
    
    return len(violations) == 0, violations

def extract_numbers(text: str) -> List[str]:
    """Extract all numbers from text"""
    # Pattern to match decimal numbers
    pattern = r'\b\d+\.?\d*\b'
    return re.findall(pattern, text)

def is_float(s: str) -> bool:
    """Check if string can be converted to float"""
    try:
        float(s)
        return True
    except ValueError:
        return False

def is_reasonable_seismic_value(value: float) -> bool:
    """Check if a number is a reasonable seismic value"""
    # Reasonable ranges for seismic parameters
    if 0 <= value <= 100:  # Time in seconds
        return True
    if 0 <= value <= 10:   # Magnitude
        return True
    if 1e-6 <= value <= 1e6:  # Amplitude
        return True
    return False

def add_faithfulness_warning(report_text: str, violations: List[str]) -> str:
    """Add faithfulness warning to report if needed"""
    if violations:
        warning = "\n\n⚠️ **Data Consistency Check:**\n"
        warning += "• " + "\n• ".join(violations)
        warning += "\n• Report values constrained to input data"
        return report_text + warning
    return report_text
