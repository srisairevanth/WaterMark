import cv2
import argparse
import json
import sys
from pathlib import Path
import numpy as np


def detect_watermark_advanced(video_path, sample_frames=5):
    """
    Advanced watermark detection using template matching and contour analysis.
    No external OCR required.
    """
    cap = cv2.VideoCapture(video_path)
    
    if not cap.isOpened():
        return {"error": f"Cannot open video: {video_path}"}
    
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    duration = total_frames / fps if fps > 0 else 0
    
    # Sample frames evenly throughout video
    frame_indices = [int(i * total_frames / sample_frames) for i in range(sample_frames)]
    
    detections = []
    
    for frame_idx in frame_indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ret, frame = cap.read()
        
        if not ret:
            continue
        
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape
        
        # Extract bottom-right region (typical watermark location)
        roi_start_y = int(h * 0.7)
        roi_start_x = int(w * 0.7)
        roi = gray[roi_start_y:, roi_start_x:]
        
        # Apply multiple preprocessing techniques
        detection_results = {
            "frame": frame_idx,
            "timestamp_seconds": float(frame_idx / fps),
            "location": "bottom-right",
            "roi_height": roi.shape[0],
            "roi_width": roi.shape[1]
        }
        
        # Method 1: Edge detection
        edges = cv2.Canny(roi, 50, 150)
        edge_count = cv2.countNonZero(edges)
        detection_results["edge_pixels"] = int(edge_count)
        
        # Method 2: Morphological analysis
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
        dilated = cv2.dilate(edges, kernel, iterations=2)
        eroded = cv2.erode(dilated, kernel, iterations=1)
        
        # Find contours
        contours, _ = cv2.findContours(eroded, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        if contours:
            # Analyze contours for watermark characteristics
            contour_areas = [cv2.contourArea(c) for c in contours]
            largest_contour_area = max(contour_areas) if contour_areas else 0
            detection_results["largest_contour_area"] = int(largest_contour_area)
            detection_results["contour_count"] = len(contours)
        
        # Method 3: Thresholding analysis
        _, thresh = cv2.threshold(roi, 127, 255, cv2.THRESH_BINARY)
        white_pixels = cv2.countNonZero(thresh)
        detection_results["white_pixels"] = int(white_pixels)
        
        # Method 4: Laplacian variance (detects text sharpness)
        laplacian = cv2.Laplacian(roi, cv2.CV_64F)
        variance = laplacian.var()
        detection_results["laplacian_variance"] = float(variance)
        
        # Determine watermark presence
        watermark_score = 0
        if edge_count > 500:
            watermark_score += 40
        if len(contours) > 5:
            watermark_score += 30
        if white_pixels > 1000:
            watermark_score += 20
        if variance > 100:
            watermark_score += 10
        
        detection_results["watermark_score"] = watermark_score
        
        if watermark_score >= 50:
            detection_results["watermark_detected"] = True
            detection_results["confidence"] = "HIGH" if watermark_score >= 70 else "MEDIUM"
        else:
            detection_results["watermark_detected"] = False
        
        detections.append(detection_results)
    
    cap.release()
    
    # Build result JSON
    result = {
        "video_file": str(Path(video_path).name),
        "video_path": str(video_path),
        "detection_method": "Advanced template matching and contour analysis",
        "video_info": {
            "total_frames": total_frames,
            "fps": fps,
            "width": width,
            "height": height,
            "duration_seconds": duration
        },
        "watermark_detection": {
            "frames_sampled": sample_frames,
            "detections": detections,
            "summary": f"Scanned {sample_frames} frames across {duration:.2f} seconds"
        }
    }
    
    # Calculate summary statistics
    detected_count = sum(1 for d in detections if d.get("watermark_detected", False))
    avg_score = np.mean([d.get("watermark_score", 0) for d in detections]) if detections else 0
    
    result["summary_stats"] = {
        "frames_with_watermark": detected_count,
        "watermark_detection_rate": f"{(detected_count / len(detections) * 100):.1f}%",
        "average_watermark_score": float(avg_score)
    }
    
    return result


def main():
    parser = argparse.ArgumentParser(description="Advanced watermark detection using computer vision")
    parser.add_argument("-i", "--input", required=True, help="Input video file path")
    parser.add_argument("-o", "--output", help="Output JSON file path (default: print to console)")
    parser.add_argument("-s", "--samples", type=int, default=5, help="Number of frames to sample (default: 5)")
    
    args = parser.parse_args()
    
    if not Path(args.input).exists():
        print(f"Error: Input file not found: {args.input}")
        sys.exit(1)
    
    result = detect_watermark_advanced(args.input, args.samples)
    
    # Output results
    if args.output:
        with open(args.output, 'w') as f:
            json.dump(result, f, indent=2)
        print(f"✓ Advanced watermark detection results saved to: {args.output}")
    else:
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
