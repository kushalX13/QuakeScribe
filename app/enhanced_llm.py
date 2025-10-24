"""
Enhanced Local LLM integration for seismic report generation
Supports multiple model sizes and intelligent fallbacks
"""
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
from typing import Optional, Dict, Any, List
import json
from app.schemas import EventFeatures
from app.faithfulness import is_faithful, add_faithfulness_warning

def pick_device():
    """Clean device selection without warnings"""
    if torch.cuda.is_available():
        return "cuda"
    if hasattr(torch.backends, 'mps') and torch.backends.mps.is_available():
        return "mps"
    return "cpu"

class EnhancedSeismicLLM:
    """Enhanced LLM for generating intelligent seismic reports"""
    
    def __init__(self, model_name: str = None):
        self.model_name = model_name or self._select_best_model()
        self.tokenizer = None
        self.model = None
        self.pipeline = None
        self.device = pick_device()
        self.dtype = torch.float16 if self.device != "cpu" else torch.float32
        self.model_loaded = False
        self._load_model()
    
    def _select_best_model(self) -> str:
        """Select the best instruct model based on available resources"""
        if torch.cuda.is_available():
            # GPU available - use larger instruct model
            return "Qwen/Qwen2.5-7B-Instruct"
        elif hasattr(torch.backends, 'mps') and torch.backends.mps.is_available():
            # Apple Silicon - use medium instruct model
            return "Qwen/Qwen2.5-3B-Instruct"
        else:
            # CPU only - use small instruct model
            return "Qwen/Qwen2.5-1.5B-Instruct"
    
    def _load_model(self):
        """Load the transformer model with error handling"""
        try:
            print(f"Loading LLM model: {self.model_name}")
            print(f"Device: {self.device}")
            
            # Load tokenizer
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            
            # Add padding token if not present
            if self.tokenizer.pad_token is None:
                self.tokenizer.pad_token = self.tokenizer.eos_token
            
            # Load model with clean device handling
            self.model = AutoModelForCausalLM.from_pretrained(
                self.model_name,
                torch_dtype=self.dtype,
                device_map=None
            ).to(self.device)
            
            # Create text generation pipeline
            self.pipeline = pipeline(
                "text-generation",
                model=self.model,
                tokenizer=self.tokenizer,
                device=0 if self.device == "cuda" else -1,
                max_length=400,
                do_sample=True,
                temperature=0.8,
                top_p=0.9,
                top_k=50,
                repetition_penalty=1.1,
                pad_token_id=self.tokenizer.eos_token_id
            )
            
            self.model_loaded = True
            print("LLM model loaded successfully!")
            
        except Exception as e:
            print(f"Error loading LLM model: {e}")
            print("Falling back to template-based generation")
            self.model_loaded = False
            self.pipeline = None
    
    def generate_report(self, feat: EventFeatures) -> str:
        """Generate intelligent seismic report"""
        
        if not self.model_loaded:
            return self._template_report(feat)
        
        try:
            # Create structured prompt
            prompt = self._create_structured_prompt(feat)
            
            # Generate text with the LLM
            response = self.pipeline(
                prompt,
                max_new_tokens=150,
                num_return_sequences=1,
                temperature=0.8,
                do_sample=True,
                pad_token_id=self.tokenizer.eos_token_id,
                eos_token_id=self.tokenizer.eos_token_id
            )
            
            # Extract and clean the response
            generated_text = response[0]['generated_text']
            report = self._clean_and_format_response(generated_text, prompt, feat)
            
            # Check faithfulness
            is_faithful_report, violations = is_faithful(report, feat)
            if not is_faithful_report:
                print(f"⚠️ Faithfulness violations detected: {violations}")
                print("Falling back to template-based report...")
                return self._template_report(feat)
            
            return report
            
        except Exception as e:
            print(f"⚠️ LLM generation failed: {e}")
            return self._template_report(feat)
    
    def _create_structured_prompt(self, feat: EventFeatures) -> str:
        """Create an instruction-focused prompt for the LLM"""
        
        # Extract all relevant information
        station = feat.station
        p_time = feat.p_pick.t
        s_time = feat.s_pick.t
        s_p = feat.s_minus_p
        magnitude = feat.mag_ml_est
        rms_amp = feat.amp_rms
        peak_amp = feat.amp_peak
        quality = feat.qc.quality_status.value
        warnings_list = feat.qc.warnings
        
        # Create instruction-focused prompt with strict data requirements
        prompt = f"""You are a seismic analyst. Generate a professional earthquake analysis report using ONLY the exact data provided below. Do NOT use placeholder text or generic values.

EXACT DATA TO USE:
Station: {station}
P-wave arrival: {f"{p_time:.2f}s (confidence: {feat.p_pick.conf:.2f})" if p_time else "Not detected"}
S-wave arrival: {f"{s_time:.2f}s (confidence: {feat.s_pick.conf:.2f})" if s_time else "Not detected"}
S-P time: {f"{s_p:.2f}s" if s_p else "N/A"}
Magnitude estimate: {f"{magnitude:.2f}" if magnitude else "N/A"}
RMS amplitude: {rms_amp:.2e}
Peak amplitude: {peak_amp:.2e}
Quality status: {quality}
Warnings: {"; ".join(warnings_list) if warnings_list else "None"}

REQUIREMENTS:
- Use the EXACT station name: {station}
- Use the EXACT P-wave time: {f"{p_time:.2f}s" if p_time else "Not detected"}
- Use the EXACT S-wave time: {f"{s_time:.2f}s" if s_time else "Not detected"}
- Use the EXACT magnitude: {f"{magnitude:.2f}" if magnitude else "N/A"}
- Do NOT use placeholder text like "[Insert Date]" or generic values
- Do NOT round numbers - use the exact values provided
- Generate a concise, professional seismic analysis report using ONLY the data above:"""
        
        return prompt
    
    def _clean_and_format_response(self, generated_text: str, prompt: str, feat: EventFeatures) -> str:
        """Clean and format the LLM response with quality indicators"""
        
        # Remove the prompt from the response
        if prompt in generated_text:
            response = generated_text.replace(prompt, "").strip()
        else:
            response = generated_text.strip()
        
        # Ensure proper formatting
        if not response:
            return self._template_report(feat)
        
        # Add quality indicator at the top
        quality_color = self._get_quality_color(feat.qc.quality_status.value)
        formatted_response = f"{quality_color} **Quality: {feat.qc.quality_status.value.upper()}**\n\n"
        
        # Clean up the response
        response = response.replace("Detailed Analysis:", "").strip()
        
        # Ensure it starts properly
        if not response.startswith("Station"):
            response = f"Station {feat.station} analysis: {response}"
        
        formatted_response += response
        
        # Add warnings if any
        if feat.qc.warnings:
            warnings_text = "\n\n⚠️ **Quality Warnings:**\n" + "\n".join([f"• {w}" for w in feat.qc.warnings])
            formatted_response += warnings_text
        
        return formatted_response
    
    def _get_quality_color(self, status: str) -> str:
        """Get emoji color for quality status"""
        color_map = {
            "excellent": "🟢",
            "good": "🟡", 
            "poor": "🟠",
            "failed": "🔴"
        }
        return color_map.get(status, "⚪")
    
    def _template_report(self, feat: EventFeatures) -> str:
        """Fallback template-based report generation"""
        p = feat.p_pick.t
        s = feat.s_pick.t
        sminusp = feat.s_minus_p
        mag = feat.mag_ml_est
        quality_color = self._get_quality_color(feat.qc.quality_status.value)

        lines = []
        lines.append(f"{quality_color} **Quality: {feat.qc.quality_status.value.upper()}**\n")
        lines.append(f"**Seismic Analysis Report - Station {feat.station}**")
        lines.append("")
        lines.append(f"**Station:** {feat.station}")
        lines.append(f"**Analysis Window:** {feat.t_start_iso} ({feat.band})")
        lines.append("")
        
        if p is not None:
            lines.append(f"**P-wave Arrival:** {p:.2f}s (confidence: {feat.p_pick.conf:.2f})")
        else:
            lines.append("**P-wave Arrival:** Not detected")
            
        if s is not None:
            lines.append(f"**S-wave Arrival:** {s:.2f}s (confidence: {feat.s_pick.conf:.2f})")
        else:
            lines.append("**S-wave Arrival:** Not detected")
            
        if sminusp is not None:
            lines.append(f"**S-P Time:** {sminusp:.2f}s")
        else:
            lines.append("**S-P Time:** N/A")
            
        lines.append(f"**RMS Amplitude:** {feat.amp_rms:.2e}")
        lines.append(f"**Peak Amplitude:** {feat.amp_peak:.2e}")
        
        if mag is not None:
            lines.append(f"**Magnitude Estimate:** {mag:.2f}")
        else:
            lines.append("**Magnitude Estimate:** N/A")
        
        # Add warnings
        if feat.qc.warnings:
            lines.append(f"\n⚠️ **Warnings:**")
            for warning in feat.qc.warnings:
                lines.append(f"• {warning}")
        
        return "\n".join(lines)

# Global LLM instance
_enhanced_llm = None

def get_enhanced_llm() -> EnhancedSeismicLLM:
    """Get or create the global enhanced LLM instance"""
    global _enhanced_llm
    if _enhanced_llm is None:
        _enhanced_llm = EnhancedSeismicLLM()
    return _enhanced_llm

def draft_report(feat: EventFeatures) -> str:
    """Generate seismic report using enhanced LLM or template fallback"""
    llm = get_enhanced_llm()
    return llm.generate_report(feat)
