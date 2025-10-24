# QuakeScribe: Seismic Waveform Analysis Pipeline

[![Python 3.11](https://img.shields.io/badge/python-3.11-blue.svg)](https://www.python.org/downloads/)
[![Gradio UI](https://img.shields.io/badge/UI-Gradio-green.svg)](https://gradio.app/)
[![MIT License](https://img.shields.io/badge/license-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

An end-to-end seismic analysis system that transforms raw miniSEED waveforms into structured reports using signal processing, phase picking, and large language models. Bridges traditional seismology with modern AI to automate earthquake interpretation.

## What This Project Does (in Plain English)

Earthquake sensors record vibrations as raw waveform data. However, interpreting these signals requires identifying when the P-wave and S-wave arrive, measuring the shaking intensity, and summarizing the findings clearly.

QuakeScribe automates this process:

1. Takes a raw miniSEED waveform
2. Cleans and filters the data
3. Detects P and S wave arrival times
4. Extracts earthquake features (S-P time, amplitude, rough magnitude)
5. Evaluates data quality and confidence
6. Uses an AI language model to generate a clear, human-readable seismic report

## The Problem It Solves

Traditional seismic analysis requires domain expertise to manually interpret waveforms, identify phase arrivals, and write technical reports. This process is:
- **Time-consuming**: Hours of manual analysis per event
- **Error-prone**: Subjective interpretation varies between analysts  
- **Inconsistent**: Different reporting formats and quality levels
- **Requires expertise**: Deep seismological knowledge needed

QuakeScribe eliminates these barriers by automating the entire pipeline from raw data to professional reports.

## Overview

```
Raw Waveform → Preprocessing → Phase Picking → Feature Extraction → Quality Assessment → LLM Report
     ↓              ↓              ↓              ↓              ↓              ↓
  miniSEED      Filtering      STA/LTA        Amplitudes     QC Flags      Human Text
   Files       Resampling      Detection      S-P Times      Validation    + JSON Output
```

## Key Features

### Signal Processing
- Multi-band filtering (1-20 Hz) and 100 Hz resampling
- Gap interpolation and high-resolution spectrograms

### Phase Picking
- Adaptive STA/LTA and PhaseNet ensemble
- Confidence scoring with P/S visual markers
- Automatic QC and validation

### Machine Learning Integration
- Local LLM (Qwen2.5-3B-Instruct)
- Faithfulness checker prevents hallucinations
- Run provenance via Git commit tracking

### Quality Control System
- **Excellent**: High confidence picks, clean data
- **Good**: Moderate confidence, minor issues
- **Poor**: Low confidence, missing picks
- **Failed**: QC warnings, invalid measurements

## Usage

### Web Interface
```bash
python -m app.ui
```
Open http://localhost:7860 in your browser

### Command Line Analysis
```bash
# Analyze a single file
python -m app.pipeline test_data/sample.mseed

# Run evaluation suite
python -c "from app.evaluation import run_evaluation_suite; run_evaluation_suite()"

# Demo with test data
python demo.py
```

### Batch Processing
```bash
# Process multiple files
python -m app.batch_processor --glob "samples/*.mseed" --workers 4

# Process with file limit
python -m app.batch_processor --glob "samples/*.mseed" --max-files 10 --output outputs/
```

### Docker Deployment
```bash
# Build and run with GPU support
docker-compose up --build

# CPU-only version
docker build -t quakescribe .
docker run -p 7860:7860 quakescribe
```

## Performance & Evaluation

| Metric | Value | Description |
|--------|-------|-------------|
| Detection Rate | 100% (5/5) | P/S picks detected in all test files |
| Quality Distribution | Good: 5 files | All files achieved good quality rating |
| Processing Time | ~2-5 seconds | Per 60-second waveform window |
| Model Performance | Qwen2.5-3B-Instruct | Running on Apple Silicon (MPS) |
| Ensemble Picker | PhaseNet + STA/LTA | ML + classical signal processing |
| Batch Processing | Parallel execution | Multi-file processing with progress tracking |

**Tested on 5 synthetic events (100% detection, all rated Good).**  
**Typical runtime: 2-5s per 60s waveform on Apple Silicon (MPS).**  
**Outputs: waveform + spectrogram + JSON + report + QC summary.**

## Applications

- Real-time seismic monitoring and microseismic analysis
- Oil & Gas and geotechnical ground-motion studies
- Academic research on phase picking and seismic AI

## Project Structure

```
QuakeScribe/
├── app/                    # Core application modules
│   ├── schemas.py          # Data models
│   ├── dsp.py              # Signal processing
│   ├── pickers.py          # Phase picking
│   ├── features.py         # Feature extraction
│   ├── quality.py          # QC validation
│   ├── enhanced_llm.py     # LLM integration
│   ├── faithfulness.py     # Data consistency
│   ├── provenance.py       # Run tracking
│   ├── ensemble_picker.py  # ML ensemble
│   ├── scedc_selector.py   # SCEDC UI
│   ├── batch_processor.py  # Batch processing
│   ├── pipeline.py         # Main pipeline
│   ├── data_fetcher.py     # SCEDC integration
│   ├── evaluation.py       # Evaluation framework
│   └── ui.py               # Gradio interface
├── samples/                # Test data files
├── samples_raw/            # Raw example files
├── outputs/                # Analysis results
├── Dockerfile              # Docker config
├── docker-compose.yml      # Docker Compose
└── requirements.txt        # Dependencies
```

## Installation

```bash
# Clone the repository
git clone https://github.com/kushalX13/QuakeScribe.git
cd QuakeScribe

# Install dependencies
pip install -r requirements.txt
```

## Technical Specifications

- **LLM Model**: Qwen/Qwen2.5-3B-Instruct
- **Device Support**: CUDA, MPS (Apple Silicon), CPU
- **ML Framework**: SeisBench + PhaseNet
- **Data Format**: miniSEED, JSON, CSV

---

*QuakeScribe represents a modern approach to seismic analysis, combining traditional seismological methods with cutting-edge machine learning and natural language processing technologies.*

