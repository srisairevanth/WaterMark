import cv2
import argparse
import json
import sys
from pathlib import Path


def remove_watermark_fast(video_path, output_path, detection_data=None):
    """
    Fast watermark removal using targeted inpainting only on text areas.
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
    
    watermark_region = {
        "start_y": int(height * 0.70),
        "start_x": int(width * 0.70)
    }
    
    frame_count = 0
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Fast watermark removal
        processed_frame = remove_watermark_fast_frame(frame, watermark_region)
        out.write(processed_frame)
        frame_count += 1
        
        if frame_count % 500 == 0:
            progress = (frame_count / total_frames) * 100
            print(f"  Progress: {progress:.1f}% ({frame_count}/{total_frames} frames)")
    
    cap.release()
    out.release()
    
    return True, frame_count


def remove_watermark_fast_frame(frame, watermark_region):
    """
    Fast watermark removal: target only the text region.
    """
    h, w = frame.shape[:2]
    
    y_start = watermark_region["start_y"]
    x_start = watermark_region["start_x"]
    
    y_end = h
    x_end = w
    
    roi = frame[y_start:y_end, x_start:x_end].copy()
    roi_h, roi_w = roi.shape[:2]
    
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    
    # Aggressive thresholding to find white/light text
    _, mask = cv2.threshold(gray, 180, 255, cv2.THRESH_BINARY)
    
    # Dilate to expand mask coverage
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    mask = cv2.dilate(mask, kernel, iterations=2)
    
    # Invert for inpainting
    inpaint_mask = 255 - mask
    
    # Fast inpainting
    result = cv2.inpaint(roi, inpaint_mask, 3, cv2.INPAINT_TELEA)
    
    # Smooth the result
    result = cv2.bilateralFilter(result, 5, 50, 50)
    
    # Copy back
    processed_frame = frame.copy()
    processed_frame[y_start:y_end, x_start:x_end] = result
    
    return processed_frame


def main():
    parser = argparse.ArgumentParser(description="Fast watermark removal")
    parser.add_argument("-i", "--input", required=True, help="Input video file")
    parser.add_argument("-o", "--output", required=True, help="Output video file")
    
    args = parser.parse_args()
    
    if not Path(args.input).exists():
        print(f"Error: Input file not found: {args.input}")
        sys.exit(1)
    
    print("Removing watermarks using fast method...")
    success, frames_processed = remove_watermark_fast(args.input, args.output)
    
    if success:
        print("✓ Watermark removal complete!")
        print(f"✓ Output: {args.output}")
        print(f"✓ Processed {frames_processed} frames")
    else:
        print("✗ Watermark removal failed")
        sys.exit(1)


if __name__ == "__main__":
    main()
