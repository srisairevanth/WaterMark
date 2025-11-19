import cv2
import argparse
import json
import sys
from pathlib import Path
import numpy as np


def extract_watermark_easyocr(video_path, sample_frames=5):
    """
    Extract watermark text using EasyOCR - pure Python OCR without external dependencies.
    """
    try:
        import easyocr
    except ImportError:
        return {"error": "EasyOCR not installed. Install with: pip install easyocr"}
    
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
    
    # Initialize EasyOCR reader
    print("Initializing EasyOCR reader...")
    reader = easyocr.Reader(['en'])
    
    for idx, frame_idx in enumerate(frame_indices):
        print(f"Processing frame {idx + 1}/{sample_frames}...")
        
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ret, frame = cap.read()
        
        if not ret:
            continue
        
        h, w = frame.shape[:2]
        roi_start_y = int(h * 0.65)
        roi_start_x = int(w * 0.65)
        roi = frame[roi_start_y:, roi_start_x:]
        
        detection_info = {
            "frame": frame_idx,
            "timestamp_seconds": float(frame_idx / fps),
            "location": "bottom-right"
        }
        
        # Run EasyOCR
        results = reader.readtext(roi)
        
        if results:
            # Extract all text found
            detected_texts_list = []
            confidences = []
            
            for result in results:
                text = result[1]
                confidence = result[2]
                
                detected_texts_list.append(text)
                confidences.append(confidence)
            
            combined_text = " ".join(detected_texts_list)
            avg_confidence = np.mean(confidences) if confidences else 0
            
            detection_info["ocr_text"] = combined_text
            detection_info["confidence"] = float(avg_confidence)
            detection_info["text_components"] = detected_texts_list
            detection_info["individual_confidences"] = [float(c) for c in confidences]
            
            watermark_texts.append(combined_text)
        else:
            detection_info["ocr_text"] = "(No text detected)"
        
        detections.append(detection_info)
    
    cap.release()
    
    # Find most common watermark text
    most_common_text = None
    if watermark_texts:
        from collections import Counter
        text_counter = Counter(watermark_texts)
        most_common_text = text_counter.most_common(1)[0][0]
    
    result = {
        "video_file": str(Path(video_path).name),
        "video_path": str(video_path),
        "detection_method": "EasyOCR (Pure Python OCR)",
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
            "detected_watermark_text": most_common_text if most_common_text else "No watermark text found",
            "detection_confidence": "HIGH" if most_common_text else "LOW",
            "detected_in_frames": len([d for d in detections if "(No text" not in d.get("ocr_text", "")]),
            "all_detected_variations": list(set(watermark_texts)) if watermark_texts else []
        }
    }
    
    return result


def main():
    parser = argparse.ArgumentParser(description="Extract watermark text using EasyOCR")
    parser.add_argument("-i", "--input", required=True, help="Input video file path")
    parser.add_argument("-o", "--output", help="Output JSON file path (default: print to console)")
    parser.add_argument("-s", "--samples", type=int, default=5, help="Number of frames to sample (default: 5)")
    
    args = parser.parse_args()
    
    if not Path(args.input).exists():
        print(f"Error: Input file not found: {args.input}")
        sys.exit(1)
    
    print(f"Extracting watermark text from: {args.input}")
    result = extract_watermark_easyocr(args.input, args.samples)
    
    if args.output:
        with open(args.output, 'w') as f:
            json.dump(result, f, indent=2)
        print(f"✓ Watermark extraction complete: {args.output}")
    else:
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
