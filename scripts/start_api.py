#!/usr/bin/env python3
"""Script para iniciar a API FastAPI."""

import uvicorn
import os
from pathlib import Path

# Adicionar src ao path
project_root = Path(__file__).parent.parent
src_path = project_root / 'src'
os.sys.path.insert(0, str(src_path))

if __name__ == "__main__":
    uvicorn.run(
        "api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
