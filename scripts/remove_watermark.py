import cv2
import argparse
import json
import sys
from pathlib import Path
import numpy as np


def remove_watermark(video_path, output_path, watermark_region=None):
    """
    Remove watermark from video by inpainting the watermark region.
    Uses OpenCV's inpainting to fill the watermark area with content.
    """
    cap = cv2.VideoCapture(video_path)
    
    if not cap.isOpened():
        print(f"Error: Cannot open video: {video_path}")
        return False
    
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    # Setup video writer
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    
    # Default watermark region (bottom-right corner)
    if watermark_region is None:
        watermark_region = {
            "start_y": int(height * 0.65),
            "start_x": int(width * 0.65),
            "height": height,
            "width": width
        }
    
    frame_count = 0
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Apply watermark removal
        processed_frame = inpaint_watermark(frame, watermark_region)
        
        out.write(processed_frame)
        frame_count += 1
        
        if frame_count % 100 == 0:
            progress = (frame_count / total_frames) * 100
            print(f"Progress: {progress:.1f}% ({frame_count}/{total_frames} frames)")
    
    cap.release()
    out.release()
    
    return True, frame_count


def inpaint_watermark(frame, watermark_region):
    """
    Remove watermark from frame using multiple inpainting techniques.
    """
    h, w = frame.shape[:2]
    
    # Extract watermark region
    y_start = watermark_region["start_y"]
    x_start = watermark_region["start_x"]
    roi = frame[y_start:, x_start:].copy()
    
    # Create mask for watermark (detect text-like pixels)
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    
    # Apply multiple techniques to create mask
    _, thresh = cv2.threshold(gray, 127, 255, cv2.THRESH_BINARY)
    
    # Use morphological operations to refine mask
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
    dilated = cv2.dilate(thresh, kernel, iterations=2)
    
    # Invert for mask (white = watermark, black = background)
    mask = 255 - dilated
    
    # Apply inpainting with Telea method
    inpainted_roi = cv2.inpaint(roi, mask, 3, cv2.INPAINT_TELEA)
    
    # Copy back to original frame
    processed_frame = frame.copy()
    processed_frame[y_start:, x_start:] = inpainted_roi
    
    return processed_frame


def remove_watermark_advanced(video_path, output_path, watermark_json=None):
    """
    Advanced watermark removal using detected watermark information.
    """
    cap = cv2.VideoCapture(video_path)
    
    if not cap.isOpened():
        print(f"Error: Cannot open video: {video_path}")
        return False
    
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    # Setup video writer
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    
    # Parse watermark region from JSON if provided
    watermark_region = {
        "start_y": int(height * 0.65),
        "start_x": int(width * 0.65)
    }
    
    if watermark_json and Path(watermark_json).exists():
        try:
            with open(watermark_json, 'r') as f:
                data = json.load(f)
            
            # Extract watermark info
            detections = data.get("watermark_detection", {}).get("detections", [])
            if detections:
                first_detection = detections[0]
                roi_dim = first_detection.get("roi_dimensions", {})
                
                if roi_dim:
                    roi_height = roi_dim.get("height", 0)
                    roi_width = roi_dim.get("width", 0)
                    
                    if roi_height > 0 and roi_width > 0:
                        watermark_region["height"] = roi_height
                        watermark_region["width"] = roi_width
            
            print(f"Watermark region loaded from JSON: {watermark_region}")
        except Exception as e:
            print(f"Warning: Could not parse JSON: {e}")
    
    frame_count = 0
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Enhanced inpainting
        processed_frame = inpaint_watermark_advanced(frame, watermark_region)
        
        out.write(processed_frame)
        frame_count += 1
        
        if frame_count % 100 == 0:
            progress = (frame_count / total_frames) * 100
            print(f"Progress: {progress:.1f}% ({frame_count}/{total_frames} frames)")
    
    cap.release()
    out.release()
    
    return True, frame_count


def inpaint_watermark_advanced(frame, watermark_region):
    """
    Advanced inpainting using multiple algorithms.
    """
    h, w = frame.shape[:2]
    
    # Extract watermark region
    y_start = watermark_region["start_y"]
    x_start = watermark_region["start_x"]
    
    # Ensure bounds
    y_end = min(h, y_start + watermark_region.get("height", h))
    x_end = min(w, x_start + watermark_region.get("width", w))
    
    roi = frame[y_start:y_end, x_start:x_end].copy()
    
    # Create mask using edge detection
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    
    # Multi-level thresholding
    _, mask1 = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY)
    mask2 = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                   cv2.THRESH_BINARY, 11, 2)
    
    # Combine masks
    combined_mask = cv2.bitwise_or(mask1, mask2)
    
    # Morphological operations
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
    combined_mask = cv2.dilate(combined_mask, kernel, iterations=2)
    combined_mask = cv2.erode(combined_mask, kernel, iterations=1)
    
    # Invert for mask
    mask = 255 - combined_mask
    
    # Apply multiple inpainting methods and blend
    inpainted1 = cv2.inpaint(roi, mask, 3, cv2.INPAINT_TELEA)
    inpainted2 = cv2.inpaint(roi, mask, 3, cv2.INPAINT_NS)
    
    # Blend results
    blended_roi = cv2.addWeighted(inpainted1, 0.5, inpainted2, 0.5, 0)
    
    # Copy back to original frame
    processed_frame = frame.copy()
    processed_frame[y_start:y_end, x_start:x_end] = blended_roi
    
    return processed_frame


def main():
    parser = argparse.ArgumentParser(description="Remove watermarks from videos using inpainting")
    parser.add_argument("-i", "--input", required=True, help="Input video file path")
    parser.add_argument("-o", "--output", required=True, help="Output video file path")
    parser.add_argument("-j", "--json", help="Path to watermark detection JSON for accurate removal")
    parser.add_argument("-m", "--method", choices=["basic", "advanced"], default="advanced",
                        help="Removal method: basic or advanced (default: advanced)")
    
    args = parser.parse_args()
    
    if not Path(args.input).exists():
        print(f"Error: Input file not found: {args.input}")
        sys.exit(1)
    
    print(f"Removing watermark from: {args.input}")
    
    if args.method == "advanced":
        success, frames_processed = remove_watermark_advanced(args.input, args.output, args.json)
    else:
        success, frames_processed = remove_watermark(args.input, args.output)
    
    if success:
        print(f"✓ Watermark removal complete!")
        print(f"✓ Output saved to: {args.output}")
        print(f"✓ Processed {frames_processed} frames")
    else:
        print(f"✗ Watermark removal failed")
        sys.exit(1)


if __name__ == "__main__":
    main()
