"""
Local LLM integration for seismic report generation
Uses lightweight transformer models for intelligent report generation
"""
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
from typing import Optional, Dict, Any
import json
from app.schemas import EventFeatures
import warnings
warnings.filterwarnings("ignore")

class SeismicLLM:
    """Local LLM for generating seismic reports"""
    
    def __init__(self, model_name: str = "microsoft/DialoGPT-small"):
        self.model_name = model_name
        self.tokenizer = None
        self.model = None
        self.pipeline = None
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self._load_model()
    
    def _load_model(self):
        """Load the transformer model"""
        try:
            print(f"Loading LLM model: {self.model_name}")
            print(f"Device: {self.device}")
            
            # Load tokenizer and model
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            self.model = AutoModelForCausalLM.from_pretrained(
                self.model_name,
                torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
                device_map="auto" if self.device == "cuda" else None
            )
            
            # Create text generation pipeline
            self.pipeline = pipeline(
                "text-generation",
                model=self.model,
                tokenizer=self.tokenizer,
                device=0 if self.device == "cuda" else -1,
                max_length=512,
                do_sample=True,
                temperature=0.7,
                top_p=0.9,
                pad_token_id=self.tokenizer.eos_token_id
            )
            
            print("LLM model loaded successfully!")
            
        except Exception as e:
            print(f"Error loading LLM model: {e}")
            print("Falling back to template-based generation")
            self.pipeline = None
    
    def generate_report(self, feat: EventFeatures) -> str:
        """Generate seismic report using LLM"""
        
        if self.pipeline is None:
            return self._template_report(feat)
        
        try:
            # Create structured prompt
            prompt = self._create_prompt(feat)
            
            # Generate text
            response = self.pipeline(
                prompt,
                max_new_tokens=200,
                num_return_sequences=1,
                temperature=0.7,
                do_sample=True,
                pad_token_id=self.tokenizer.eos_token_id
            )
            
            # Extract generated text
            generated_text = response[0]['generated_text']
            
            # Clean up the response
            report = self._clean_response(generated_text, prompt)
            
            return report
            
        except Exception as e:
            print(f"⚠️ LLM generation failed: {e}")
            return self._template_report(feat)
    
    def _create_prompt(self, feat: EventFeatures) -> str:
        """Create a structured prompt for the LLM"""
        
        # Extract key information
        station = feat.station
        p_time = feat.p_pick.t
        s_time = feat.s_pick.t
        s_p = feat.s_minus_p
        magnitude = feat.mag_ml_est
        rms_amp = feat.amp_rms
        peak_amp = feat.amp_peak
        quality = feat.qc.quality_status.value
        
        # Create structured prompt
        prompt = f"""Seismic Analysis Report:

Station: {station}
P-wave arrival: {p_time:.2f}s (confidence: {feat.p_pick.conf:.2f}) if p_time else "Not detected"
S-wave arrival: {s_time:.2f}s (confidence: {feat.s_pick.conf:.2f}) if s_time else "Not detected"
S-P time: {s_p:.2f}s if s_p else "N/A"
Magnitude estimate: {magnitude:.2f} if magnitude else "N/A"
RMS amplitude: {rms_amp:.2e}
Peak amplitude: {peak_amp:.2e}
Quality status: {quality}

Analysis:"""
        
        return prompt
    
    def _clean_response(self, generated_text: str, prompt: str) -> str:
        """Clean and format the LLM response"""
        
        # Remove the prompt from the response
        if prompt in generated_text:
            response = generated_text.replace(prompt, "").strip()
        else:
            response = generated_text.strip()
        
        # Ensure it starts with proper formatting
        if not response.startswith("Station"):
            response = f"Station {response}"
        
        # Add quality indicator
        if "Quality status:" in prompt:
            quality = prompt.split("Quality status:")[-1].strip()
            response += f"\n\nQuality Assessment: {quality.title()}"
        
        return response
    
    def _template_report(self, feat: EventFeatures) -> str:
        """Fallback template-based report generation"""
        p = feat.p_pick.t
        s = feat.s_pick.t
        sminusp = feat.s_minus_p
        mag = feat.mag_ml_est
        noise = feat.qc.noise_band_6_10Hz

        lines = []
        lines.append(f"Station {feat.station} window starting {feat.t_start_iso} ({feat.band})")
        if p is not None:
            lines.append(f"High-likelihood P arrival at ~{p:.2f}s.")
        else:
            lines.append("No reliable P arrival detected.")
        if s is not None:
            lines.append(f"S arrival at ~{s:.2f}s (confidence {feat.s_pick.conf or 0:.2f}).")
        if sminusp is not None:
            lines.append(f"S–P ≈ {sminusp:.2f}s (local distance proxy).")
        lines.append(f"RMS amplitude {feat.amp_rms:.2e}, peak {feat.amp_peak:.2e}.")
        if mag is not None:
            lines.append(f"Very rough Ml estimate ≈ {mag:.2f} (for demo only).")
        if noise:
            lines.append(f"QC: elevated noise in 6–10 Hz band: {noise}.")
        return " ".join(lines)

# Global LLM instance
_seismic_llm = None

def get_seismic_llm() -> SeismicLLM:
    """Get or create the global LLM instance"""
    global _seismic_llm
    if _seismic_llm is None:
        _seismic_llm = SeismicLLM()
    return _seismic_llm

def draft_report(feat: EventFeatures) -> str:
    """Generate seismic report using LLM or template fallback"""
    llm = get_seismic_llm()
    return llm.generate_report(feat)
