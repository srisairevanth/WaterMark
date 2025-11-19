#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WATERMARK MASTER v2.0 - COMMAND CHEAT SHEET
Print this and keep it handy!
"""

def print_cheat_sheet():
    sheet = """

WATERMARK MASTER v2.0 - COMMAND CHEAT SHEET
Print this and keep it handy!


🔧 SETUP & VERIFICATION
════════════════════════════════════════════════════════════════════════════════

1. Check System Ready
   Command:  python scripts/watermark_master.py status
   What it does: Verifies GPU, CUDA, PyTorch, EasyOCR
   Time: 5 seconds
   Output: System diagnostics


🎯 SINGLE OPERATIONS
════════════════════════════════════════════════════════════════════════════════

2. ADD Watermark to Video
   Command:  python scripts/watermark_master.py add \\
             -i input.mp4 -o output.mp4 -t "TEXT"
   
   What it does: Adds watermark to bottom-right corner
   Time: Real-time (video length)
   Output: marked.mp4

   Example:
   python scripts/watermark_master.py add \\
     -i test.mp4 \\
     -o test_marked.mp4 \\
     -t "NotebookLM"


3. DETECT Watermark in Video
   Command:  python scripts/watermark_master.py detect \\
             -i video.mp4 [-j output.json] [-s 5] [--no-gpu]
   
   What it does: Finds watermark text using GPU-accelerated OCR
   Time: 5-10 sec (GPU) or 30-60 sec (CPU)
   Output: Watermark text, confidence scores, JSON report
   Speed: 3-5x faster with GPU

   Example:
   python scripts/watermark_master.py detect \\
     -i marked.mp4 \\
     -j detection.json \\
     -s 10              # Scan 10 frames


4. REMOVE Watermark from Video
   Command:  python scripts/watermark_master.py remove \\
             -i input.mp4 -o output.mp4 [--no-gpu]
   
   What it does: Removes watermark using temporal reconstruction
   Time: 55 min (GPU) or 5-6 hours (CPU) for 10K frames
   Output: cleaned.mp4
   Method: Temporal median blending + inpainting

   Example:
   python scripts/watermark_master.py remove \\
     -i marked.mp4 \\
     -o cleaned.mp4


5. VERIFY Removal Success
   Command:  python scripts/watermark_master.py verify \\
             -i original.mp4 -c cleaned.mp4 \\
             [-j output.json] [-s 5]
   
   What it does: Compares original vs cleaned videos
   Time: 2-5 sec (GPU) or 10-20 sec (CPU)
   Output: Success rate %, frame-by-frame analysis, JSON report

   Example:
   python scripts/watermark_master.py verify \\
     -i marked.mp4 \\
     -c cleaned.mp4 \\
     -j verification.json \\
     -s 10


🚀 RECOMMENDED: FULL PIPELINE
════════════════════════════════════════════════════════════════════════════════

6. PIPELINE: Detect → Remove → Verify (ONE COMMAND!)
   Command:  python scripts/watermark_master.py pipeline \\
             -i input.mp4 -o output.mp4 \\
             [-j report.json] [-s 5] [--no-gpu]
   
   What it does:
     • STEP 1: Detect watermark
     • STEP 2: Remove watermark
     • STEP 3: Verify removal
   
   Time: 55-60 min (GPU) for 10K frames
   Output: 
     • Cleaned video
     • Detection results
     • Removal metrics
     • Verification results
     • Combined JSON report

   Example:
   python scripts/watermark_master.py pipeline \\
     -i From_Idea_to_Impact.mp4 \\
     -o From_Idea_to_Impact_CLEANED.mp4 \\
     -j final_report.json \\
     -s 10

   ⭐ THIS IS THE RECOMMENDED APPROACH! ⭐


📊 COMPLETE WORKFLOWS
════════════════════════════════════════════════════════════════════════════════

WORKFLOW A: Test & Develop
─────────────────────────────────────────────────────────────────────────────
# 1. Add watermark for testing
python scripts/watermark_master.py add \\
  -i test_video.mp4 -o test_marked.mp4 -t "TEST"

# 2. Detect what was added
python scripts/watermark_master.py detect \\
  -i test_marked.mp4 -j test_detect.json -s 5

# 3. Try to remove
python scripts/watermark_master.py remove \\
  -i test_marked.mp4 -o test_cleaned.mp4

# 4. Verify success
python scripts/watermark_master.py verify \\
  -i test_marked.mp4 -c test_cleaned.mp4 -j test_verify.json


WORKFLOW B: Production Processing (Recommended)
─────────────────────────────────────────────────────────────────────────────
# ONE COMMAND = Everything!
python scripts/watermark_master.py pipeline \\
  -i From_Idea_to_Impact.mp4 \\
  -o From_Idea_to_Impact_CLEANED.mp4 \\
  -j final_report.json \\
  -s 10

# Result:
# • output_cleaned.mp4 (watermark removed)
# • final_report.json (detailed results)


WORKFLOW C: Detailed Analysis (More Samples)
─────────────────────────────────────────────────────────────────────────────
# Use more sample frames for better accuracy
python scripts/watermark_master.py pipeline \\
  -i video.mp4 \\
  -o cleaned.mp4 \\
  -j report.json \\
  -s 20          # Scan 20 frames instead of 5


WORKFLOW D: CPU-Only Mode
─────────────────────────────────────────────────────────────────────────────
# For systems without GPU (slower but works everywhere)
python scripts/watermark_master.py pipeline \\
  -i input.mp4 \\
  -o output.mp4 \\
  -j report.json \\
  --no-gpu


📋 COMMAND OPTIONS SUMMARY
════════════════════════════════════════════════════════════════════════════════

Universal Options:
  -i, --input FILE         Input video file (most commands)
  -o, --output FILE        Output video file (add/remove)
  -t, --text TEXT          Watermark text (add command)
  -j, --json FILE          Save JSON output
  -c, --cleaned FILE       Cleaned video for verification
  -s, --samples N          Number of frames to sample (default: 5)
  --no-gpu                 Use CPU instead of GPU (slower)
  -h, --help               Show help message


📈 TYPICAL TIMINGS
════════════════════════════════════════════════════════════════════════════════

With GPU (NVIDIA RTX 4060):
  Add:       1 min (test video) → Real-time processing
  Detect:    10 sec (5 frames)
  Remove:    55 min (10,082 frames) → 3.0 fps
  Verify:    5 sec (5 frames)
  Pipeline:  60 min (full workflow)

With CPU:
  Add:       5 min (test video) → Real-time processing
  Detect:    60 sec (5 frames)
  Remove:    6 hours (10,082 frames) → 0.5 fps
  Verify:    20 sec (5 frames)
  Pipeline:  6+ hours (full workflow)

⚡ GPU is 3-5x FASTER!


🎯 EXAMPLES BY USE CASE
════════════════════════════════════════════════════════════════════════════════

Use Case 1: Quick Test
─────────────────────────────────────────────────────────────────────────────
python scripts/watermark_master.py add -i test.mp4 -o marked.mp4 -t "TEST"
python scripts/watermark_master.py detect -i marked.mp4 -j results.json


Use Case 2: Production Processing
─────────────────────────────────────────────────────────────────────────────
python scripts/watermark_master.py pipeline \\
  -i From_Idea_to_Impact.mp4 \\
  -o clean.mp4 \\
  -j report.json


Use Case 3: Manual Step-by-Step Control
─────────────────────────────────────────────────────────────────────────────
python scripts/watermark_master.py detect -i video.mp4 -j detect.json
python scripts/watermark_master.py remove -i video.mp4 -o output.mp4
python scripts/watermark_master.py verify -i video.mp4 -c output.mp4


Use Case 4: Performance Testing
─────────────────────────────────────────────────────────────────────────────
python scripts/watermark_master.py status
python scripts/watermark_master.py pipeline -i test.mp4 -o test_clean.mp4 --no-gpu


🔍 JSON OUTPUT EXAMPLES
════════════════════════════════════════════════════════════════════════════════

Detection Result (detection.json):
{
  "status": "success",
  "most_common_watermark": "NotebookLM",
  "total_texts_found": 15,
  "frames_scanned": 5
}

Verification Result (verification.json):
{
  "status": "success",
  "success_rate_percent": 85.5,
  "watermark_in_original": 5,
  "watermark_in_cleaned": 1,
  "successfully_removed": 4
}


⚠️ TROUBLESHOOTING QUICK FIXES
════════════════════════════════════════════════════════════════════════════════

Problem: GPU not detected
Fix 1:    python scripts/watermark_master.py status
Fix 2:    nvidia-smi (check NVIDIA driver)
Fix 3:    pip install torch --index-url https://download.pytorch.org/whl/cu124

Problem: "EasyOCR not installed"
Fix:      pip install easyocr

Problem: Out of memory
Fix 1:    Use --no-gpu flag
Fix 2:    Reduce samples: -s 3
Fix 3:    Process shorter videos first

Problem: Watermark not detected
Fix 1:    Increase samples: -s 20
Fix 2:    Check watermark location
Fix 3:    Verify video quality


💡 PRO TIPS
════════════════════════════════════════════════════════════════════════════════

Tip 1: Always run STATUS first
  python scripts/watermark_master.py status

Tip 2: Use more samples for better accuracy
  python scripts/watermark_master.py detect -i video.mp4 -s 20

Tip 3: Save JSON reports for documentation
  python scripts/watermark_master.py pipeline -i in.mp4 -o out.mp4 -j report.json

Tip 4: Test on small video first
  python scripts/watermark_master.py add -i small.mp4 -o marked.mp4 -t "TEST"
  python scripts/watermark_master.py remove -i marked.mp4 -o cleaned.mp4

Tip 5: GPU is worth it!
  GPU: 55 min for 10K frames
  CPU: 5-6 hours for 10K frames


📚 MORE HELP
════════════════════════════════════════════════════════════════════════════════

Full Help:            python scripts/watermark_master.py -h
Detailed Guide:       Read WATERMARK_MASTER_GUIDE.md
Quick Reference:      python QUICK_REFERENCE.py
Start Here:           Read START_HERE_v2.md


═══════════════════════════════════════════════════════════════════════════════

                           READY TO START!

                  python scripts/watermark_master.py status

═══════════════════════════════════════════════════════════════════════════════

    Save this cheat sheet for quick reference!

═══════════════════════════════════════════════════════════════════════════════
"""
    print(sheet)

if __name__ == "__main__":
    print_cheat_sheet()
