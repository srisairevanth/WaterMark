import cv2
import argparse
import json
import sys
from pathlib import Path


def verify_watermark_removal(original_video, cleaned_video, sample_frames=5):
    """
    Verify if watermark has been successfully removed by comparing
    original and cleaned videos.
    """
    try:
        import easyocr
    except ImportError:
        print("Error: EasyOCR not installed")
        return None
    
    print("=" * 70)
    print("WATERMARK REMOVAL VERIFICATION")
    print("=" * 70)
    
    # Initialize OCR reader
    print("\nInitializing EasyOCR reader...")
    reader = easyocr.Reader(['en'])
    
    results = {
        "original_video": str(Path(original_video).name),
        "cleaned_video": str(Path(cleaned_video).name),
        "verification_results": []
    }
    
    # Open both videos
    cap_original = cv2.VideoCapture(original_video)
    cap_cleaned = cv2.VideoCapture(cleaned_video)
    
    if not cap_original.isOpened():
        print(f"Error: Cannot open original video: {original_video}")
        return None
    
    if not cap_cleaned.isOpened():
        print(f"Error: Cannot open cleaned video: {cleaned_video}")
        return None
    
    total_frames_original = int(cap_original.get(cv2.CAP_PROP_FRAME_COUNT))
    total_frames_cleaned = int(cap_cleaned.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap_original.get(cv2.CAP_PROP_FPS)
    height = int(cap_original.get(cv2.CAP_PROP_FRAME_HEIGHT))
    width = int(cap_original.get(cv2.CAP_PROP_FRAME_WIDTH))
    
    # Calculate sample frame indices
    frame_indices = [int(i * total_frames_original / sample_frames) for i in range(sample_frames)]
    
    print(f"\nComparing {sample_frames} frames from both videos...")
    print(f"Original video: {total_frames_original} frames")
    print(f"Cleaned video: {total_frames_cleaned} frames")
    
    watermark_found_original = 0
    watermark_found_cleaned = 0
    
    for idx, frame_idx in enumerate(frame_indices):
        print(f"\n[Frame {idx + 1}/{sample_frames}] Analyzing frame {frame_idx}...")
        
        # Read from original video
        cap_original.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ret_orig, frame_orig = cap_original.read()
        
        # Read from cleaned video
        cap_cleaned.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ret_clean, frame_clean = cap_cleaned.read()
        
        if not ret_orig or not ret_clean:
            print("  Skipping frame (read error)")
            continue
        
        # Extract bottom-right region (watermark area)
        h, w = frame_orig.shape[:2]
        roi_start_y = int(h * 0.65)
        roi_start_x = int(w * 0.65)
        
        roi_original = frame_orig[roi_start_y:, roi_start_x:]
        roi_cleaned = frame_clean[roi_start_y:, roi_start_x:]
        
        # Run OCR on original
        results_original = reader.readtext(roi_original)
        text_original = " ".join([r[1] for r in results_original]) if results_original else ""
        
        # Run OCR on cleaned
        results_cleaned = reader.readtext(roi_cleaned)
        text_cleaned = " ".join([r[1] for r in results_cleaned]) if results_cleaned else ""
        
        frame_result = {
            "frame_number": frame_idx,
            "timestamp_seconds": float(frame_idx / fps),
            "original_watermark_text": text_original if text_original else "(No text detected)",
            "cleaned_watermark_text": text_cleaned if text_cleaned else "(No text detected)",
            "watermark_removed": len(text_cleaned) < len(text_original) * 0.5 if text_original else False
        }
        
        # Check specifically for NotebookLM
        has_notebooklm_original = "notebooklm" in text_original.lower()
        has_notebooklm_cleaned = "notebooklm" in text_cleaned.lower()
        
        frame_result["notebooklm_in_original"] = has_notebooklm_original
        frame_result["notebooklm_in_cleaned"] = has_notebooklm_cleaned
        frame_result["notebooklm_removed"] = has_notebooklm_original and not has_notebooklm_cleaned
        
        if has_notebooklm_original:
            watermark_found_original += 1
        
        if has_notebooklm_cleaned:
            watermark_found_cleaned += 1
        
        results["verification_results"].append(frame_result)
        
        # Print frame results
        print(f"  Original: {text_original if text_original else '(No text)'}")
        print(f"  Cleaned:  {text_cleaned if text_cleaned else '(No text)'}")
        print(f"  Status: {'✓ REMOVED' if frame_result['notebooklm_removed'] else ('✗ STILL PRESENT' if has_notebooklm_cleaned else '✓ REMOVED')}")
    
    cap_original.release()
    cap_cleaned.release()
    
    # Summary
    print("\n" + "=" * 70)
    print("VERIFICATION SUMMARY")
    print("=" * 70)
    
    total_frames_checked = len(results["verification_results"])
    frames_with_removal = sum(1 for r in results["verification_results"] if r.get("notebooklm_removed", False))
    frames_still_present = watermark_found_cleaned
    
    print(f"\nFrames analyzed: {total_frames_checked}")
    print(f"Frames where NotebookLM was in original: {watermark_found_original}")
    print(f"Frames where NotebookLM still present in cleaned: {watermark_found_cleaned}")
    print(f"Frames where watermark successfully removed: {frames_with_removal}")
    
    removal_rate = (frames_with_removal / watermark_found_original * 100) if watermark_found_original > 0 else 0
    
    print(f"\nRemoval Success Rate: {removal_rate:.1f}%")
    
    if watermark_found_cleaned == 0:
        print("\n✓✓✓ WATERMARK SUCCESSFULLY REMOVED FROM ALL FRAMES! ✓✓✓")
        results["overall_result"] = "SUCCESS - Watermark completely removed"
    elif frames_with_removal > 0:
        print(f"\n⚠ Partial Success: {frames_with_removal}/{watermark_found_original} watermarks removed")
        results["overall_result"] = f"PARTIAL - {removal_rate:.1f}% removal rate"
    else:
        print("\n✗ Watermark removal failed - watermark still visible")
        results["overall_result"] = "FAILED - Watermark not removed"
    
    results["summary"] = {
        "frames_analyzed": total_frames_checked,
        "notebooklm_in_original_frames": watermark_found_original,
        "notebooklm_in_cleaned_frames": watermark_found_cleaned,
        "frames_with_successful_removal": frames_with_removal,
        "removal_success_rate_percent": float(removal_rate),
        "overall_status": results["overall_result"]
    }
    
    print("=" * 70)
    
    return results


def main():
    parser = argparse.ArgumentParser(description="Verify watermark removal success")
    parser.add_argument("-o", "--original", required=True, help="Original video with watermark")
    parser.add_argument("-c", "--cleaned", required=True, help="Cleaned video (watermark removed)")
    parser.add_argument("-j", "--json", help="Output JSON file for verification results")
    parser.add_argument("-s", "--samples", type=int, default=5, help="Number of frames to sample")
    
    args = parser.parse_args()
    
    if not Path(args.original).exists():
        print(f"Error: Original video not found: {args.original}")
        sys.exit(1)
    
    if not Path(args.cleaned).exists():
        print(f"Error: Cleaned video not found: {args.cleaned}")
        sys.exit(1)
    
    results = verify_watermark_removal(args.original, args.cleaned, args.samples)
    
    if results and args.json:
        with open(args.json, 'w') as f:
            json.dump(results, f, indent=2)
        print(f"\n✓ Verification report saved to: {args.json}")
    
    return results


if __name__ == "__main__":
    main()
