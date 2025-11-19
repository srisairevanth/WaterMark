#!/usr/bin/env python3
"""
WatermarkMaster Quick Command Reference
Fast lookup for all available commands
"""

def print_reference():
    ref = """
╔══════════════════════════════════════════════════════════════════════════════╗
║                    WATERMARK MASTER v2.0 - QUICK REFERENCE                  ║
╚══════════════════════════════════════════════════════════════════════════════╝

┌─ SYSTEM CHECK ──────────────────────────────────────────────────────────────┐
│ python watermark_master.py status                                           │
│ → Checks GPU, CUDA, PyTorch, EasyOCR availability                          │
└─────────────────────────────────────────────────────────────────────────────┘

┌─ ADD WATERMARK ─────────────────────────────────────────────────────────────┐
│ python watermark_master.py add -i <input> -o <output> -t "<text>"         │
│                                                                              │
│ Example:                                                                     │
│   python watermark_master.py add \\                                         │
│     -i test_video.mp4 \\                                                    │
│     -o marked.mp4 \\                                                        │
│     -t "NotebookLM"                                                         │
│                                                                              │
│ Output:                                                                      │
│   • marked.mp4 with watermark in bottom-right corner                        │
│   • Frame count and status report                                           │
└─────────────────────────────────────────────────────────────────────────────┘

┌─ DETECT WATERMARK ──────────────────────────────────────────────────────────┐
│ python watermark_master.py detect \\                                        │
│   -i <input> [-j <json_output>] [-s <samples>] [--no-gpu]                 │
│                                                                              │
│ Example:                                                                     │
│   python watermark_master.py detect \\                                      │
│     -i marked.mp4 \\                                                        │
│     -j detection.json \\                                                    │
│     -s 10                                                                    │
│                                                                              │
│ Options:                                                                     │
│   -j, --json FILE      Save results as JSON (optional)                      │
│   -s, --samples N      Number of frames to scan (default: 5)               │
│   --no-gpu            Use CPU instead of GPU                                │
│                                                                              │
│ Output:                                                                      │
│   • Detected watermark text                                                 │
│   • Confidence scores                                                       │
│   • JSON report (if specified)                                              │
│   • 3-5x FASTER with GPU! ⚡                                                │
└─────────────────────────────────────────────────────────────────────────────┘

┌─ REMOVE WATERMARK ──────────────────────────────────────────────────────────┐
│ python watermark_master.py remove -i <input> -o <output> [--no-gpu]       │
│                                                                              │
│ Example:                                                                     │
│   python watermark_master.py remove \\                                      │
│     -i marked.mp4 \\                                                        │
│     -o cleaned.mp4                                                          │
│                                                                              │
│ Algorithm:                                                                   │
│   1. Detects watermark region using OCR                                     │
│   2. Builds temporal background from video frames                           │
│   3. Blends background into watermark area                                  │
│   4. Gaussian blur for seamless edges                                       │
│   5. Inpainting fallback for artifacts                                      │
│                                                                              │
│ Output:                                                                      │
│   • cleaned.mp4 (watermark removed)                                         │
│   • Frame count and processing time                                         │
│   • Progress bar during processing                                          │
└─────────────────────────────────────────────────────────────────────────────┘

┌─ VERIFY REMOVAL ────────────────────────────────────────────────────────────┐
│ python watermark_master.py verify \\                                        │
│   -i <original> -c <cleaned> [-j <json_output>] [-s <samples>]            │
│                                                                              │
│ Example:                                                                     │
│   python watermark_master.py verify \\                                      │
│     -i marked.mp4 \\                                                        │
│     -c cleaned.mp4 \\                                                       │
│     -j verification.json \\                                                 │
│     -s 10                                                                    │
│                                                                              │
│ Options:                                                                     │
│   -i, --input FILE     Original video with watermark (required)             │
│   -c, --cleaned FILE   Cleaned video to verify (required)                  │
│   -j, --json FILE      Save verification report as JSON                    │
│   -s, --samples N      Number of frames to check (default: 5)              │
│                                                                              │
│ Output:                                                                      │
│   • Success rate percentage                                                 │
│   • Watermark count before/after                                            │
│   • Frame-by-frame analysis                                                 │
│   • JSON report with details                                                │
└─────────────────────────────────────────────────────────────────────────────┘

┌─ FULL PIPELINE (Recommended) ───────────────────────────────────────────────┐
│ python watermark_master.py pipeline \\                                      │
│   -i <input> -o <output> [-j <json_report>] [-s <samples>] [--no-gpu]    │
│                                                                              │
│ Example:                                                                     │
│   python watermark_master.py pipeline \\                                    │
│     -i From_Idea_to_Impact.mp4 \\                                          │
│     -o From_Idea_to_Impact_CLEANED.mp4 \\                                  │
│     -j pipeline_report.json \\                                              │
│     -s 10                                                                    │
│                                                                              │
│ What it does (All in one command!):                                         │
│   [STEP 1/3] Detect watermark                                               │
│   [STEP 2/3] Remove watermark                                               │
│   [STEP 3/3] Verify removal success                                         │
│                                                                              │
│ Options:                                                                     │
│   -i, --input FILE     Input video (required)                               │
│   -o, --output FILE    Output cleaned video (required)                     │
│   -j, --json FILE      Save comprehensive report as JSON                   │
│   -s, --samples N      Frames to use per step (default: 5)                 │
│   --no-gpu            Use CPU (slower but works everywhere)                 │
│                                                                              │
│ Output:                                                                      │
│   • Cleaned video                                                           │
│   • Detection results                                                       │
│   • Removal results                                                         │
│   • Verification results                                                    │
│   • Comprehensive JSON report                                               │
│   • Success rate and statistics                                             │
└─────────────────────────────────────────────────────────────────────────────┘

╔══════════════════════════════════════════════════════════════════════════════╗
║                              QUICK WORKFLOWS                                 ║
╚══════════════════════════════════════════════════════════════════════════════╝

WORKFLOW 1: Test on Sample Video
────────────────────────────────
1. python watermark_master.py add -i test_video.mp4 -o test_marked.mp4 -t "TEST"
2. python watermark_master.py detect -i test_marked.mp4 -j test_detect.json
3. python watermark_master.py remove -i test_marked.mp4 -o test_cleaned.mp4
4. python watermark_master.py verify -i test_marked.mp4 -c test_cleaned.mp4 -j test_verify.json

WORKFLOW 2: Production Processing (Recommended)
────────────────────────────────────────────────
python watermark_master.py pipeline \\
  -i From_Idea_to_Impact.mp4 \\
  -o From_Idea_to_Impact_CLEANED.mp4 \\
  -j results.json \\
  -s 10

WORKFLOW 3: Deep Analysis (More Samples)
─────────────────────────────────────────
python watermark_master.py pipeline \\
  -i video.mp4 \\
  -o cleaned.mp4 \\
  -j report.json \\
  -s 20

WORKFLOW 4: CPU Only (No GPU)
──────────────────────────────
python watermark_master.py pipeline \\
  -i input.mp4 \\
  -o output.mp4 \\
  --no-gpu

╔══════════════════════════════════════════════════════════════════════════════╗
║                           JSON OUTPUT EXAMPLES                               ║
╚══════════════════════════════════════════════════════════════════════════════╝

DETECTION OUTPUT (detection.json):
──────────────────────────────────
{
  "status": "success",
  "most_common_watermark": "NotebookLM",
  "total_texts_found": 8,
  "frames_scanned": 5,
  "detection_method": "EasyOCR (GPU-accelerated)",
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

VERIFICATION OUTPUT (verification.json):
────────────────────────────────────────
{
  "status": "success",
  "success_rate_percent": 85.5,
  "frames_checked": 5,
  "watermark_in_original": 5,
  "watermark_in_cleaned": 2,
  "successfully_removed": 3,
  "details": [
    {
      "frame": 0,
      "original_text": "NotebookLM",
      "cleaned_text": "(None)",
      "watermark_removed": true
    }
  ]
}

╔══════════════════════════════════════════════════════════════════════════════╗
║                            PERFORMANCE METRICS                               ║
╚══════════════════════════════════════════════════════════════════════════════╝

With GPU (NVIDIA RTX 4060):
──────────────────────────
Detection:    ~5-10 seconds for 5 frames
Removal:      ~3.0 frames/second (10K frames = ~55 min)
Verification: ~2-5 seconds for 5 frames
TOTAL:        3-5x FASTER ⚡

With CPU:
─────────
Detection:    ~30-60 seconds for 5 frames
Removal:      ~0.5 frames/second (10K frames = ~5-6 hours)
Verification: ~10-20 seconds for 5 frames
TOTAL:        Slower but compatible everywhere

╔══════════════════════════════════════════════════════════════════════════════╗
║                          TROUBLESHOOTING QUICK HELP                          ║
╚══════════════════════════════════════════════════════════════════════════════╝

Problem: "GPU not detected"
Solution: 
  → Check: python watermark_master.py status
  → If CUDA not available, use: --no-gpu flag
  → Reinstall PyTorch with CUDA:
     pip install torch --index-url https://download.pytorch.org/whl/cu124

Problem: "EasyOCR not installed"
Solution:
  → pip install easyocr

Problem: "Out of memory"
Solution:
  → Use --no-gpu flag
  → Reduce samples: -s 3
  → Process shorter video first

Problem: "Watermark not detected"
Solution:
  → Increase samples: -s 20
  → Check watermark is in bottom-right area
  → Try manual detection on first frame

╔══════════════════════════════════════════════════════════════════════════════╗
║                         NEXT STEPS                                           ║
╚══════════════════════════════════════════════════════════════════════════════╝

1. Run: python watermark_master.py status
2. Read: WATERMARK_MASTER_GUIDE.md for detailed documentation
3. Try: One of the Quick Workflows above
4. Check: Results in JSON output files

Need help?
→ Read WATERMARK_MASTER_GUIDE.md for full documentation
→ Check scripts/ folder for individual modules
→ Review results/ folder for previous analyses

═══════════════════════════════════════════════════════════════════════════════

                    🎬 Ready to process your videos! 🎬
                            
═══════════════════════════════════════════════════════════════════════════════
"""
    print(ref)

if __name__ == "__main__":
    print_reference()
