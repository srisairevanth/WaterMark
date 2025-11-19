import cv2
import argparse
import json
import sys
from pathlib import Path
import numpy as np


def extract_watermark_with_ocr(video_path, sample_frames=5):
    """
    Extract watermark text using OCR and contour analysis.
    Attempts multiple methods to identify the actual text.
    """
    cap = cv2.VideoCapture(video_path)
    
    if not cap.isOpened():
        return {"error": f"Cannot open video: {video_path}"}
    
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    duration = total_frames / fps if fps > 0 else 0
    
    frame_indices = [int(i * total_frames / sample_frames) for i in range(sample_frames)]
    
    detections = []
    watermark_texts = []
    
    # Try to import pytesseract
    try:
        import pytesseract
        ocr_available = True
    except ImportError:
        ocr_available = False
    
    for frame_idx in frame_indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ret, frame = cap.read()
        
        if not ret:
            continue
        
        h, w = frame.shape[:2]
        roi_start_y = int(h * 0.65)
        roi_start_x = int(w * 0.65)
        roi = frame[roi_start_y:, roi_start_x:]
        
        gray_roi = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        
        detection_info = {
            "frame": frame_idx,
            "timestamp_seconds": float(frame_idx / fps),
            "location": "bottom-right"
        }
        
        # Method 1: Try OCR if available
        ocr_text = None
        if ocr_available:
            try:
                # Apply preprocessing
                _, thresh = cv2.threshold(gray_roi, 150, 255, cv2.THRESH_BINARY_INV)
                
                # Run pytesseract
                ocr_text = pytesseract.image_to_string(thresh)
                ocr_text = ocr_text.strip()
                
                if ocr_text:
                    detection_info["ocr_text"] = ocr_text
                    watermark_texts.append(ocr_text)
            except Exception as e:
                detection_info["ocr_error"] = str(e)
        
        # Method 2: Contour-based character detection
        edges = cv2.Canny(gray_roi, 50, 150)
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        # Filter text-like contours
        text_contours = []
        for contour in contours:
            area = cv2.contourArea(contour)
            x, y, wc, hc = cv2.boundingRect(contour)
            
            if 50 < area < 10000 and 0.3 < hc / wc < 3 and hc > 8 and wc > 8:
                text_contours.append({
                    "area": int(area),
                    "bbox": [int(x), int(y), int(wc), int(hc)],
                    "aspect_ratio": float(hc / wc)
                })
        
        # Sort contours left to right
        text_contours.sort(key=lambda c: c["bbox"][0])
        
        if text_contours:
            detection_info["detected_characters"] = len(text_contours)
            detection_info["character_bounding_boxes"] = text_contours[:10]  # Top 10
            
            # Estimate text length
            if len(text_contours) >= 1:
                avg_char_width = np.mean([c["bbox"][2] for c in text_contours])
                estimated_text_length = len(text_contours)
                detection_info["estimated_text_length"] = estimated_text_length
                detection_info["average_character_width"] = float(avg_char_width)
        
        # Method 3: Connected component analysis
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
        morph = cv2.morphologyEx(gray_roi, cv2.MORPH_CLOSE, kernel)
        _, thresh_morph = cv2.threshold(morph, 127, 255, cv2.THRESH_BINARY)
        
        num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(thresh_morph)
        
        if num_labels > 1:
            detection_info["connected_components"] = num_labels - 1
        
        detections.append(detection_info)
    
    cap.release()
    
    # Determine the most likely watermark text
    most_common_text = None
    if watermark_texts:
        # Find most common or longest text
        from collections import Counter
        text_counts = Counter(watermark_texts)
        most_common_text = text_counts.most_common(1)[0][0]
    
    result = {
        "video_file": str(Path(video_path).name),
        "video_path": str(video_path),
        "detection_method": "OCR + Contour Analysis + Connected Components",
        "ocr_engine": "pytesseract" if ocr_available else "Not available (fallback to contour analysis)",
        "video_info": {
            "total_frames": total_frames,
            "fps": fps,
            "width": width,
            "height": height,
            "duration_seconds": duration
        },
        "watermark_detection": {
            "frames_analyzed": sample_frames,
            "detections": detections,
        },
        "watermark_result": {
            "watermark_text": most_common_text if most_common_text else "Unable to extract (try with better video quality)",
            "detection_confidence": "HIGH" if most_common_text else "LOW",
            "ocr_available": ocr_available,
            "detected_in_frames": len([d for d in detections if "ocr_text" in d]),
            "unique_texts_found": list(set(watermark_texts)) if watermark_texts else []
        }
    }
    
    return result


def main():
    parser = argparse.ArgumentParser(description="Extract watermark text using OCR and contour analysis")
    parser.add_argument("-i", "--input", required=True, help="Input video file path")
    parser.add_argument("-o", "--output", help="Output JSON file path (default: print to console)")
    parser.add_argument("-s", "--samples", type=int, default=5, help="Number of frames to sample (default: 5)")
    
    args = parser.parse_args()
    
    if not Path(args.input).exists():
        print(f"Error: Input file not found: {args.input}")
        sys.exit(1)
    
    print(f"Extracting watermark text from: {args.input}")
    result = extract_watermark_with_ocr(args.input, args.samples)
    
    if args.output:
        with open(args.output, 'w') as f:
            json.dump(result, f, indent=2)
        print(f"✓ Watermark extraction complete: {args.output}")
    else:
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
