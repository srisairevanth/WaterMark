#!/usr/bin/env python3
"""
run_temporal_removal.py

Helper script to run the temporal watermark removal with GPU acceleration.
Includes automatic verification after processing.

Usage:
    python run_temporal_removal.py
"""

import subprocess
import sys
import json
from pathlib import Path

def get_venv_python():
    """Get the path to the Python executable in the virtual environment"""
    base_dir = Path(__file__).parent
    venv_python = base_dir / ".venv" / "Scripts" / "python.exe"
    if venv_python.exists():
        return str(venv_python)
    # Fallback to sys.executable
    return sys.executable

def run_command(cmd, description):
    """Run a command and report status"""
    print(f"\n{'='*60}")
    print(f"▶ {description}")
    print(f"{'='*60}")
    print(f"Command: {' '.join(cmd)}\n")
    
    result = subprocess.run(cmd, cwd=Path(__file__).parent)
    
    if result.returncode != 0:
        print(f"\n✗ {description} FAILED (exit code: {result.returncode})")
        return False
    print(f"\n✓ {description} completed successfully")
    return True

def main():
    base_dir = Path(__file__).parent
    venv_python = get_venv_python()
    
    print("\n" + "="*60)
    print("TEMPORAL WATERMARK REMOVAL WITH GPU ACCELERATION")
    print("="*60)
    print(f"Using Python: {venv_python}\n")
    
    # Step 1: Check GPU
    print("Step 1: Checking GPU availability...")
    cmd = [venv_python, "check_gpu.py"]
    result = subprocess.run(cmd, cwd=base_dir)
    
    if result.returncode != 0:
        print("\n⚠ GPU check failed. Continuing with CPU (slower)...")
    
    # Step 2: Run temporal removal
    print("\nStep 2: Running temporal watermark removal...")
    input_video = "From_Idea_to_Impact.mp4"
    output_video = "From_Idea_to_Impact_TEMPORAL.mp4"
    
    if not (base_dir / input_video).exists():
        print(f"✗ Input video not found: {input_video}")
        return False
    
    cmd = [venv_python, "detect_and_temporal_remove.py", input_video, output_video]
    if not run_command(cmd, "Temporal watermark removal"):
        return False
    
    # Step 3: Verify removal
    print("\nStep 3: Verifying watermark removal...")
    cmd = [
        venv_python,
        "verify_removal.py",
        "-o", input_video,
        "-c", output_video,
        "-j", "temporal_verification.json",
        "-s", "6"
    ]
    if not run_command(cmd, "Removal verification"):
        return False
    
    # Step 4: Report results
    print("\nStep 4: Generating summary report...")
    
    # Try multiple possible JSON file names
    verify_file = None
    possible_files = [
        base_dir / "temporal_verification.json",
        base_dir / "verification_report_temporal.json",
        base_dir / "verification_report.json"
    ]
    
    for pfile in possible_files:
        if pfile.exists():
            verify_file = pfile
            break
    
    if verify_file and verify_file.exists():
        with open(verify_file) as f:
            results = json.load(f)
        
        print("\n" + "="*60)
        print("SUMMARY")
        print("="*60)
        print(f"Total frames processed: {results.get('total_frames', 'N/A')}")
        print(f"Frames with watermark detected: {len(results.get('frames_with_detected_watermark_post', []))}")
        
        watermark_frames = len(results.get('frames_with_detected_watermark_post', []))
        total_frames = results.get('total_frames', 1)
        
        if watermark_frames == 0:
            print("\n✓ SUCCESS! Watermark appears to be fully removed!")
        else:
            removal_rate = 100 * (1 - watermark_frames / total_frames)
            print(f"Removal success rate: {removal_rate:.1f}%")
            if removal_rate > 80:
                print("✓ Good removal - watermark largely eliminated")
            elif removal_rate > 50:
                print("⚠ Partial removal - watermark partially visible")
            else:
                print("⚠ Limited removal - watermark still largely visible")
        
        output_video = "From_Idea_to_Impact_TEMPORAL.mp4"
        print(f"\nOutput video: {output_video}")
        print(f"Verification report: {verify_file.name}")
    else:
        print("⚠ Could not find verification JSON file")
    print("\n" + "="*60)
    print("✓ PIPELINE COMPLETE")
    print("="*60 + "\n")
    return True

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
