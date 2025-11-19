# 🎬 WatermarkMaster v2.0 - Complete Guide

A unified, advanced watermark management system that combines detection, removal, and verification in one powerful tool.

---

## 📋 Table of Contents

- [Quick Start](#quick-start)
- [Features](#features)
- [Commands](#commands)
- [Examples](#examples)
- [System Requirements](#system-requirements)

---

## ⚡ Quick Start

### 1️⃣ Check System Status
```bash
python watermark_master.py status
```
Verifies GPU availability, PyTorch version, and EasyOCR setup.

### 2️⃣ Add Watermark (Test)
```bash
python watermark_master.py add -i test_video.mp4 -o marked.mp4 -t "NotebookLM"
```

### 3️⃣ Detect Watermark
```bash
python watermark_master.py detect -i marked.mp4 -j detection.json
```

### 4️⃣ Remove Watermark
```bash
python watermark_master.py remove -i marked.mp4 -o cleaned.mp4
```

### 5️⃣ Verify Removal
```bash
python watermark_master.py verify -i marked.mp4 -c cleaned.mp4 -j verification.json
```

### 🚀 Full Pipeline (One Command!)
```bash
python watermark_master.py pipeline -i input.mp4 -o output_cleaned.mp4 -j results.json
```

---

## 🎯 Features

### ✅ Module 1: Watermark Addition
- Add text watermarks to any video
- Customize position: bottom-right (default), top-right, center
- Adjustable font size and color
- Maintains video quality and properties

**Class:** `WatermarkAdder`

### ✅ Module 2: Watermark Detection
- GPU-accelerated OCR using EasyOCR
- Automatically finds watermark text
- Reports confidence levels
- Identifies most common watermark
- **3-5x faster with GPU acceleration**

**Class:** `WatermarkDetector`

### ✅ Module 3: Watermark Removal
- Advanced temporal-based removal algorithm
- Builds dynamic background patches from video frames
- Gaussian blending for seamless edges
- Fallback inpainting for residues
- Processes all frames with progress tracking

**Class:** `WatermarkRemover`

### ✅ Module 4: Removal Verification
- Compares original vs cleaned videos
- Frame-by-frame OCR analysis
- Calculates removal success rate
- Detailed JSON reporting

**Class:** `WatermarkVerifier`

### ✅ Module 5: End-to-End Pipeline
- Single command for complete workflow
- Detection → Removal → Verification
- Comprehensive JSON report
- Progress tracking at each stage

---

## 📖 Commands Reference

### Command: `status`
Check system configuration and GPU availability.

```bash
python watermark_master.py status
```

**Output:**
- PyTorch version
- CUDA availability
- GPU device name (if available)
- EasyOCR status

---

### Command: `add`
Add a watermark to a video.

```bash
python watermark_master.py add [OPTIONS]
```

**Required Options:**
- `-i, --input` : Input video file
- `-o, --output` : Output video file
- `-t, --text` : Watermark text

**Example:**
```bash
python watermark_master.py add -i video.mp4 -o watermarked.mp4 -t "MyMark"
```

---

### Command: `detect`
Detect and extract watermark information.

```bash
python watermark_master.py detect [OPTIONS]
```

**Required Options:**
- `-i, --input` : Input video file

**Optional Options:**
- `-j, --json` : Save results to JSON file
- `-s, --samples` : Number of frames to sample (default: 5)
- `--no-gpu` : Use CPU instead of GPU

**Example:**
```bash
python watermark_master.py detect -i marked.mp4 -j detection.json -s 10
```

**JSON Output Structure:**
```json
{
  "status": "success",
  "video_file": "marked.mp4",
  "video_info": {
    "total_frames": 10082,
    "width": 1280,
    "height": 720,
    "fps": 24
  },
  "detection_method": "EasyOCR (GPU-accelerated)",
  "frames_scanned": 5,
  "most_common_watermark": "NotebookLM",
  "total_texts_found": 8,
  "detections": [...]
}
```

---

### Command: `remove`
Remove watermarks from video using temporal analysis.

```bash
python watermark_master.py remove [OPTIONS]
```

**Required Options:**
- `-i, --input` : Input video file (with watermark)
- `-o, --output` : Output video file (cleaned)

**Optional Options:**
- `--no-gpu` : Use CPU instead of GPU

**Example:**
```bash
python watermark_master.py remove -i marked.mp4 -o cleaned.mp4
```

**Algorithm:**
1. Detects watermark ROI using OCR
2. Builds aggregated mask across samples frames
3. Constructs temporal background from video frames
4. Blends background into watermark region
5. Applies Gaussian blur for seamless blending
6. Uses inpainting fallback for residues

---

### Command: `verify`
Verify watermark removal effectiveness.

```bash
python watermark_master.py verify [OPTIONS]
```

**Required Options:**
- `-i, --input` : Original video (with watermark)
- `-c, --cleaned` : Cleaned video (watermark removed)

**Optional Options:**
- `-j, --json` : Save results to JSON file
- `-s, --samples` : Number of frames to sample (default: 5)

**Example:**
```bash
python watermark_master.py verify -i original.mp4 -c cleaned.mp4 -j verify.json -s 10
```

**JSON Output Structure:**
```json
{
  "status": "success",
  "frames_checked": 5,
  "watermark_in_original": 5,
  "watermark_in_cleaned": 0,
  "successfully_removed": 5,
  "success_rate_percent": 100.0,
  "details": [...]
}
```

---

### Command: `pipeline`
Run complete workflow: Detect → Remove → Verify

```bash
python watermark_master.py pipeline [OPTIONS]
```

**Required Options:**
- `-i, --input` : Input video file
- `-o, --output` : Output cleaned video file

**Optional Options:**
- `-j, --json` : Save comprehensive report to JSON
- `-s, --samples` : Number of frames to sample (default: 5)
- `--no-gpu` : Use CPU instead of GPU

**Example:**
```bash
python watermark_master.py pipeline -i input.mp4 -o output_cleaned.mp4 -j report.json -s 10
```

**Pipeline Steps:**
1. **Detect** - Find and identify watermarks
2. **Remove** - Apply temporal-based removal
3. **Verify** - Compare and validate results

**Output:**
- Cleaned video (output_cleaned.mp4)
- Comprehensive JSON report with all three modules' data

---

## 💡 Examples

### Example 1: Basic Watermark Workflow
```bash
# 1. Add watermark for testing
python watermark_master.py add -i test_video.mp4 -o marked.mp4 -t "TEST"

# 2. Detect what was added
python watermark_master.py detect -i marked.mp4 -j detect.json

# 3. Remove it
python watermark_master.py remove -i marked.mp4 -o cleaned.mp4

# 4. Verify success
python watermark_master.py verify -i marked.mp4 -c cleaned.mp4 -j verify.json
```

### Example 2: Full Production Pipeline
```bash
python watermark_master.py pipeline \
  -i From_Idea_to_Impact.mp4 \
  -o From_Idea_to_Impact_CLEANED.mp4 \
  -j pipeline_results.json \
  -s 10
```

### Example 3: CPU-Only Mode (No GPU)
```bash
python watermark_master.py pipeline \
  -i video.mp4 \
  -o cleaned.mp4 \
  --no-gpu
```

### Example 4: Deep Analysis (More Samples)
```bash
python watermark_master.py detect -i video.mp4 -j results.json -s 20
```

### Example 5: Check System Before Running
```bash
# Always check system first
python watermark_master.py status

# If GPU available, use pipeline
python watermark_master.py pipeline -i input.mp4 -o output.mp4
```

---

## 🖥️ System Requirements

### Minimum Requirements:
- Python 3.7+
- OpenCV 4.5+
- PyTorch 1.9+
- NumPy 1.19+
- EasyOCR 1.6+

### Recommended (for GPU acceleration):
- NVIDIA GPU with 4GB+ VRAM
- NVIDIA CUDA 11.0+
- cuDNN 8.0+
- PyTorch with CUDA support

### Installation:
```bash
# Install dependencies
pip install opencv-python torch easyocr numpy tqdm

# For CUDA support (Windows):
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124
```

---

## 📊 Performance

### With GPU (NVIDIA RTX 4060):
- **Detection**: ~5-10 seconds per 5 sample frames
- **Removal**: ~3.0 frames/second (10,000+ frames in 55 minutes)
- **Verification**: ~2-5 seconds per 5 frames

### With CPU:
- **Detection**: ~30-60 seconds per 5 sample frames
- **Removal**: ~0.5 frames/second (10,000+ frames in 5-6 hours)
- **Verification**: ~10-20 seconds per 5 frames

**GPU acceleration provides 3-5x speedup!**

---

## 🎓 Understanding the Algorithms

### Detection Algorithm (EasyOCR)
1. Extracts sample frames from video
2. Runs optical character recognition on each frame
3. Collects all detected text and confidence scores
4. Reports most common watermark text
5. **Confidence: 80-100% typical**

### Removal Algorithm (Temporal Reconstruction)
1. **ROI Detection**: Uses OCR to find watermark location
2. **Mask Building**: Creates binary mask of watermark region
3. **Background Modeling**: Samples ~100 frames to build median background
4. **Patch Blending**: Replaces watermark with temporal background
5. **Seam Smoothing**: Gaussian blur on edges for seamless blend
6. **Fallback Inpainting**: OpenCV Telea for residual artifacts

### Verification Algorithm
1. Compares original and cleaned videos frame-by-frame
2. Runs OCR on both versions
3. Identifies where watermark was removed
4. Calculates success rate
5. Reports detailed per-frame analysis

---

## 🔧 Advanced Options

### Modify Detection Parameters
Edit variables in `watermark_master.py`:
```python
SAMPLE_FRAME_POSITIONS = [0, 2016, 4032, 6049, 8065]  # Which frames to sample
BRIGHT_THRESH = 200  # Brightness threshold for text detection
TEMPORAL_WINDOW = 7  # Frames on each side for background
```

### Custom Watermark Position
```python
# Add watermark at different positions
result = WatermarkAdder.add_watermark(
    "input.mp4", 
    "output.mp4", 
    "TEXT",
    position="top-right"  # or "center"
)
```

---

## 📝 JSON Output Examples

### Detection Results
```json
{
  "status": "success",
  "most_common_watermark": "NotebookLM",
  "total_texts_found": 8,
  "frames_scanned": 5,
  "detections": [
    {
      "frame": 0,
      "timestamp_seconds": 0.0,
      "texts_found": [
        {"text": "NotebookLM", "confidence": 0.95}
      ]
    }
  ]
}
```

### Verification Results
```json
{
  "status": "success",
  "success_rate_percent": 100.0,
  "frames_checked": 5,
  "watermark_in_original": 5,
  "watermark_in_cleaned": 0,
  "details": [
    {
      "frame": 0,
      "original_text": "NotebookLM",
      "cleaned_text": "(None)",
      "watermark_removed": true
    }
  ]
}
```

---

## ⚠️ Common Issues

### Issue: "EasyOCR not installed"
**Solution:**
```bash
pip install easyocr
```

### Issue: GPU not detected
**Solution:**
```bash
# Check NVIDIA driver
nvidia-smi

# Reinstall PyTorch with CUDA
pip install torch --index-url https://download.pytorch.org/whl/cu124
```

### Issue: Out of Memory
**Solution:**
- Use `--no-gpu` flag
- Reduce sample frames with `-s 3`
- Process shorter videos first

### Issue: Watermark not detected
**Solution:**
- Increase sample frames: `-s 20`
- Check if watermark is in expected region
- Try detecting manually on first frame

---

## 🎯 Next Steps

1. ✅ Run `status` to verify system setup
2. ✅ Try `add` command to create test watermark
3. ✅ Try `detect` to identify watermarks
4. ✅ Try `remove` to clean videos
5. ✅ Try `verify` to validate results
6. ✅ Use `pipeline` for production workflows

---

**Made with ❤️ for watermark professionals**
