# CAD Multi-Agent Pipeline

A production-ready Desktop App that transforms natural language into parametric 3D models using PySide6, CadQuery, and a 4-stage Multi-Agent pipeline.

## Features
- **4-Stage Multi-Agent Pipeline**: Architect, Engineer, Inspector, and Technician agents work together to generate and refine CAD code.
- **Parametric 3D Modeling**: Generates CadQuery code that uses a `params` dictionary, enabling real-time UI updates.
- **Interactive 3D Viewer**: Uses PyVista and QtInteractor for high-performance 3D rendering.
- **Dynamic Parameter Editor**: Automatically generates UI sliders/spinboxes for model parameters.

## Setup
1. Create a virtual environment:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Set your API keys:
   ```bash
   export OPENAI_API_KEY='your-key'
   # or
   export ANTHROPIC_API_KEY='your-key'
   # or
   export NVIDIA_API_KEY='your-key'
   ```
4. Run the application:
   ```bash
   python3 src/main.py
   ```
