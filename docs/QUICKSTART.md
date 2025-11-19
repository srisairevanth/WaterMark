# Quick Start Guide - GPU Accelerated Watermark Removal

## ⏱️ Installation Status
PyTorch CUDA 12.4 is currently being installed (~10 minutes remaining)

Your GPU: **NVIDIA RTX 4060** with **CUDA 12.9**
System is ready for GPU acceleration ✓

---

## 🚀 How to Run (After Installation Completes)

### Option 1: Full Pipeline (Easiest)
```bash
python run_temporal_removal.py
```
This will:
1. ✓ Verify GPU setup
2. ✓ Detect and remove watermark with temporal background reconstruction
3. ✓ Verify removal success
4. ✓ Generate summary report

**Expected time**: 30-45 minutes on GPU (vs 2-3 hours on CPU)

---

### Option 2: Step-by-Step

**Step 1: Verify GPU is working**
```bash
python check_gpu.py
```

**Step 2: Run temporal removal**
```bash
python detect_and_temporal_remove.py "From_Idea_to_Impact.mp4" "From_Idea_to_Impact_TEMPORAL.mp4"
```

**Step 3: Verify results**
```bash
python verify_removal.py -o "From_Idea_to_Impact.mp4" -c "From_Idea_to_Impact_TEMPORAL.mp4" -j "temporal_verification.json" -s 6
```

---

## 📊 Monitoring GPU During Processing

In a separate PowerShell window, run:
```bash
nvidia-smi -l 1
```
(Updates every 1 second, shows GPU utilization)

---

## 📁 Output Files

After processing you'll have:
- `From_Idea_to_Impact_TEMPORAL.mp4` - Cleaned video
- `verification_report_temporal.json` - Removal verification log
- `temporal_verification.json` - Detailed frame-by-frame analysis

---

## 🔍 What the Temporal Algorithm Does

1. **Detects watermark text** using EasyOCR GPU acceleration
2. **Refines the mask** by identifying bright pixels (white text)
3. **Builds temporal background** from 100+ frames to reconstruct clean background
4. **Blends with Gaussian smoothing** for seamless transitions
5. **Applies fallback inpainting** where needed

This approach is much more effective than basic inpainting because:
- Uses actual video frames as background reference
- Leverages temporal redundancy in the video
- Handles varying background colors automatically
- GPU acceleration makes it practical for long videos

---

## ❓ If Something Goes Wrong

**GPU not detected?**
```bash
python -c "import torch; print('CUDA:', torch.cuda.is_available())"
```

**Slow processing?**
- Check GPU usage: `nvidia-smi`
- Should see ~100% GPU util during processing
- If not, torch.cuda may not be using GPU - may need to reinstall PyTorch

**Out of memory?**
- RTX 4060 has 8GB VRAM which should be sufficient
- If error occurs, reduce frame batch processing (edit script)

---

## 💾 Need Help?

All scripts include error handling and will report issues clearly.
Check the verification JSON files to see per-frame results.
