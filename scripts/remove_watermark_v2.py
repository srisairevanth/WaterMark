import cv2
import argparse
import json
import sys
from pathlib import Path
import numpy as np


def remove_watermark_improved(video_path, output_path, detection_data=None):
    """
    Improved watermark removal using:
    1. Frame interpolation
    2. Multiple inpainting methods
    3. Morphological operations
    4. Bilateral filtering for smoothing
    """
    cap = cv2.VideoCapture(video_path)
    
    if not cap.isOpened():
        print(f"Error: Cannot open video: {video_path}")
        return False, 0
    
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    
    # Watermark region (bottom-right)
    watermark_region = {
        "start_y": int(height * 0.65),
        "start_x": int(width * 0.65)
    }
    
    if detection_data:
        try:
            detections = detection_data.get("watermark_detection", {}).get("detections", [])
            if detections:
                first_detection = detections[0]
                roi_dim = first_detection.get("roi_dimensions", {})
                if roi_dim:
                    watermark_region["height"] = roi_dim.get("height", 0)
                    watermark_region["width"] = roi_dim.get("width", 0)
        except:
            pass
    
    frame_count = 0
    prev_frame = None
    prev_prev_frame = None
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Apply advanced watermark removal
        processed_frame = remove_watermark_frame_advanced(
            frame, 
            watermark_region, 
            prev_frame, 
            prev_prev_frame
        )
        
        out.write(processed_frame)
        
        prev_prev_frame = prev_frame
        prev_frame = processed_frame.copy()
        
        frame_count += 1
        
        if frame_count % 500 == 0:
            progress = (frame_count / total_frames) * 100
            print(f"  Progress: {progress:.1f}% ({frame_count}/{total_frames} frames)")
    
    cap.release()
    out.release()
    
    return True, frame_count


def remove_watermark_frame_advanced(frame, watermark_region, prev_frame=None, prev_prev_frame=None):
    """
    Advanced frame-level watermark removal with multiple techniques.
    """
    h, w = frame.shape[:2]
    
    y_start = watermark_region["start_y"]
    x_start = watermark_region["start_x"]
    
    y_end = min(h, y_start + watermark_region.get("height", h))
    x_end = min(w, x_start + watermark_region.get("width", w))
    
    roi = frame[y_start:y_end, x_start:x_end].copy()
    roi_h, roi_w = roi.shape[:2]
    
    # Method 1: Create aggressive mask
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    
    # Multi-level mask creation
    _, mask1 = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY)
    _, mask2 = cv2.threshold(gray, 100, 255, cv2.THRESH_BINARY)
    mask3 = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                   cv2.THRESH_BINARY, 21, 2)
    
    # Combine and dilate heavily
    combined_mask = cv2.bitwise_or(cv2.bitwise_or(mask1, mask2), mask3)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    dilated_mask = cv2.dilate(combined_mask, kernel, iterations=3)
    dilated_mask = cv2.dilate(dilated_mask, kernel, iterations=2)
    
    # Invert for inpainting
    inpaint_mask = 255 - dilated_mask
    
    # Method 2: Multi-algorithm inpainting
    result1 = cv2.inpaint(roi, inpaint_mask, 5, cv2.INPAINT_TELEA)
    result2 = cv2.inpaint(roi, inpaint_mask, 7, cv2.INPAINT_NS)
    result3 = cv2.inpaint(roi, inpaint_mask, 5, cv2.INPAINT_NS)
    
    # Weighted blend
    blended = cv2.addWeighted(result1, 0.4, result2, 0.35, 0)
    blended = cv2.addWeighted(blended, 0.7, result3, 0.3, 0)
    
    # Method 3: Bilateral filtering for smoothing
    smoothed = cv2.bilateralFilter(blended, 9, 75, 75)
    
    # Method 4: Morphological closing to fill small gaps
    kernel_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    morphed = cv2.morphologyEx(smoothed, cv2.MORPH_CLOSE, kernel_close)
    
    # Method 5: Temporal interpolation if previous frames available
    if prev_frame is not None:
        prev_roi = prev_frame[y_start:y_end, x_start:x_end]
        
        # Average with previous frame for smoother result
        morphed = cv2.addWeighted(morphed, 0.7, prev_roi, 0.3, 0)
    
    # Method 6: Final smoothing with Gaussian blur
    final_result = cv2.GaussianBlur(morphed, (5, 5), 0)
    
    # Copy back to frame
    processed_frame = frame.copy()
    processed_frame[y_start:y_end, x_start:x_end] = final_result
    
    return processed_frame


def main():
    parser = argparse.ArgumentParser(description="Advanced watermark removal")
    parser.add_argument("-i", "--input", required=True, help="Input video file")
    parser.add_argument("-o", "--output", required=True, help="Output video file")
    parser.add_argument("-j", "--json", help="Detection JSON for watermark region")
    
    args = parser.parse_args()
    
    if not Path(args.input).exists():
        print(f"Error: Input file not found: {args.input}")
        sys.exit(1)
    
    detection_data = None
    if args.json and Path(args.json).exists():
        try:
            with open(args.json, 'r') as f:
                detection_data = json.load(f)
        except Exception as e:
            print(f"Warning: Could not load JSON: {e}")
    
    print(f"Removing watermarks using advanced methods...")
    success, frames_processed = remove_watermark_improved(args.input, args.output, detection_data)
    
    if success:
        print("✓ Watermark removal complete!")
        print(f"✓ Output: {args.output}")
        print(f"✓ Processed {frames_processed} frames")
    else:
        print("✗ Watermark removal failed")
        sys.exit(1)


if __name__ == "__main__":
    main()
