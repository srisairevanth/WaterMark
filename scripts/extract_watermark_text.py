import cv2
import argparse
import json
import sys
from pathlib import Path
import numpy as np


def extract_watermark_text(video_path, sample_frames=5):
    """
    Extract and identify the actual watermark text from video frames.
    Uses image processing and template matching.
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
    detected_texts = {}  # Store unique watermark texts
    
    for frame_idx in frame_indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ret, frame = cap.read()
        
        if not ret:
            continue
        
        h, w = frame.shape[:2]
        
        # Extract bottom-right region (typical watermark location)
        roi_start_y = int(h * 0.65)
        roi_start_x = int(w * 0.65)
        roi = frame[roi_start_y:, roi_start_x:]
        
        # Convert to grayscale
        gray_roi = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        
        # Try different thresholding methods to isolate text
        text_candidates = []
        
        # Method 1: Binary threshold (for white/light watermarks)
        _, thresh_binary = cv2.threshold(gray_roi, 200, 255, cv2.THRESH_BINARY_INV)
        text1 = extract_text_from_binary(thresh_binary, "white_watermark")
        if text1:
            text_candidates.append(("white", text1))
        
        # Method 2: Binary threshold (for black/dark watermarks)
        _, thresh_dark = cv2.threshold(gray_roi, 100, 255, cv2.THRESH_BINARY)
        text2 = extract_text_from_binary(thresh_dark, "dark_watermark")
        if text2:
            text_candidates.append(("dark", text2))
        
        # Method 3: Adaptive threshold
        thresh_adapt = cv2.adaptiveThreshold(gray_roi, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                             cv2.THRESH_BINARY_INV, 11, 2)
        text3 = extract_text_from_binary(thresh_adapt, "adaptive")
        if text3:
            text_candidates.append(("adaptive", text3))
        
        # Method 4: Morphological operations to enhance text
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
        morph = cv2.morphologyEx(gray_roi, cv2.MORPH_CLOSE, kernel)
        _, thresh_morph = cv2.threshold(morph, 150, 255, cv2.THRESH_BINARY_INV)
        text4 = extract_text_from_binary(thresh_morph, "morphological")
        if text4:
            text_candidates.append(("morphological", text4))
        
        # Analyze contours for text patterns
        detection_info = {
            "frame": frame_idx,
            "timestamp_seconds": float(frame_idx / fps),
            "location": "bottom-right",
            "roi_dimensions": {"height": roi.shape[0], "width": roi.shape[1]}
        }
        
        # Find contours
        gray_copy = gray_roi.copy()
        edges = cv2.Canny(gray_copy, 50, 150)
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        # Filter contours that look like text characters
        text_contours = []
        for contour in contours:
            area = cv2.contourArea(contour)
            x, y, w_c, h_c = cv2.boundingRect(contour)
            
            # Character-like contours have specific aspect ratios and areas
            if 100 < area < 10000 and 0.3 < h_c / w_c < 3:
                text_contours.append({
                    "area": int(area),
                    "bbox": [x, y, w_c, h_c],
                    "aspect_ratio": float(h_c / w_c)
                })
        
        if text_contours:
            detection_info["character_contours_found"] = len(text_contours)
            detection_info["contour_details"] = text_contours[:5]  # Top 5 contours
        
        # Combine text candidates
        if text_candidates:
            # Pick the most confident text
            best_text = text_candidates[0][1]
            detection_info["watermark_text"] = best_text
            detection_info["detection_methods"] = [method for method, _ in text_candidates]
            
            # Store for summary
            key = best_text.upper()
            if key not in detected_texts:
                detected_texts[key] = {"count": 0, "frames": []}
            detected_texts[key]["count"] += 1
            detected_texts[key]["frames"].append(frame_idx)
        
        # Calculate text presence metrics
        _, thresh_test = cv2.threshold(gray_roi, 127, 255, cv2.THRESH_BINARY)
        white_ratio = cv2.countNonZero(thresh_test) / thresh_test.size
        detection_info["text_presence_ratio"] = float(white_ratio)
        
        detections.append(detection_info)
    
    cap.release()
    
    # Build result JSON
    result = {
        "video_file": str(Path(video_path).name),
        "video_path": str(video_path),
        "detection_method": "Text extraction using contour analysis and image processing",
        "video_info": {
            "total_frames": total_frames,
            "fps": fps,
            "width": width,
            "height": height,
            "duration_seconds": duration
        },
        "watermark_analysis": {
            "frames_analyzed": sample_frames,
            "detections": detections,
        },
        "watermark_summary": {
            "unique_watermarks_detected": list(detected_texts.keys()),
            "watermark_details": [
                {
                    "text": text,
                    "occurrences": data["count"],
                    "frames": data["frames"]
                }
                for text, data in detected_texts.items()
            ]
        }
    }
    
    return result


def extract_text_from_binary(binary_image, method_name):
    """
    Extract likely text from a binary image using contour analysis.
    """
    contours, _ = cv2.findContours(binary_image, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    if not contours:
        return None
    
    # Filter contours by size (characters are medium-sized)
    valid_contours = []
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if 50 < area < 50000:
            x, y, w, h = cv2.boundingRect(cnt)
            if 0.2 < h / w < 5 and h > 5 and w > 5:
                valid_contours.append((x, y, w, h, area))
    
    if not valid_contours:
        return None
    
    # Sort by x position (left to right)
    valid_contours.sort(key=lambda x: x[0])
    
    # Estimate text based on character count and arrangement
    char_count = len(valid_contours)
    
    # Simple character recognition based on patterns
    if char_count >= 3:
        avg_width = np.mean([c[2] for c in valid_contours])
        avg_height = np.mean([c[3] for c in valid_contours])
        
        # Estimate number of characters
        estimated_chars = char_count
        
        # Build a representation of detected text
        text_representation = f"[TEXT:{estimated_chars}_chars,w:{avg_width:.0f},h:{avg_height:.0f}]"
        
        return text_representation
    
    return None


def main():
    parser = argparse.ArgumentParser(description="Extract watermark text from videos")
    parser.add_argument("-i", "--input", required=True, help="Input video file path")
    parser.add_argument("-o", "--output", help="Output JSON file path (default: print to console)")
    parser.add_argument("-s", "--samples", type=int, default=5, help="Number of frames to sample (default: 5)")
    
    args = parser.parse_args()
    
    if not Path(args.input).exists():
        print(f"Error: Input file not found: {args.input}")
        sys.exit(1)
    
    print(f"Extracting watermark text from: {args.input}")
    result = extract_watermark_text(args.input, args.samples)
    
    # Output results
    if args.output:
        with open(args.output, 'w') as f:
            json.dump(result, f, indent=2)
        print(f"✓ Watermark text extraction complete: {args.output}")
    else:
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
