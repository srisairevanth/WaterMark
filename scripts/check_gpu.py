#!/usr/bin/env python3
"""Check GPU availability and CUDA setup"""

import sys
import torch
import easyocr

print("=" * 60)
print("GPU & CUDA Configuration Check")
print("=" * 60)

print("\n[PyTorch]")
print(f"  Version: {torch.__version__}")
print(f"  CUDA available: {torch.cuda.is_available()}")

if torch.cuda.is_available():
    print(f"  CUDA device count: {torch.cuda.device_count()}")
    for i in range(torch.cuda.device_count()):
        print(f"  Device {i}: {torch.cuda.get_device_name(i)}")
        cap = torch.cuda.get_device_capability(i)
        print(f"    Capability: {cap[0]}.{cap[1]}")
    print(f"  Current device: {torch.cuda.current_device()}")
else:
    print("  ⚠ CUDA not available - defaulting to CPU")
    print("  Install NVIDIA CUDA Toolkit: https://developer.nvidia.com/cuda-downloads")

print("\n[EasyOCR]")
try:
    print("  Initializing EasyOCR with GPU...")
    reader = easyocr.Reader(['en'], gpu=torch.cuda.is_available())
    print("  ✓ EasyOCR initialized successfully with GPU acceleration")
except Exception as e:
    print(f"  ✗ Error: {e}")

print("\n" + "=" * 60)
if torch.cuda.is_available():
    print("✓ GPU acceleration is ENABLED and ready to use!")
else:
    print("⚠ GPU acceleration is NOT available - using CPU (slower)")
print("=" * 60)

