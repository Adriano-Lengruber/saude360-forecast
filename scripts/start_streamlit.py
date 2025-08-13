#!/usr/bin/env python3
"""Script para iniciar o Streamlit."""

import subprocess
import sys
import os
from pathlib import Path

# Adicionar src ao path
project_root = Path(__file__).parent.parent
src_path = project_root / 'src'
os.environ['PYTHONPATH'] = str(src_path)

if __name__ == "__main__":
    subprocess.run([
        sys.executable, '-m', 'streamlit', 'run',
        str(src_path / 'frontend' / 'app.py'),
        '--server.port=8501',
        '--server.address=0.0.0.0'
    ])
