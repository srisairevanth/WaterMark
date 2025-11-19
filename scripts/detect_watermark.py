import cv2
import argparse
import json
import sys
from pathlib import Path


def detect_watermark(video_path, sample_frames=5):
    """
    Detect watermarks in a video by sampling frames and analyzing text.
    Returns detected watermarks as JSON.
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
    ocr_available = False
    
    try:
        import pytesseract
        from PIL import Image
        ocr_available = True
    except ImportError:
        pass
    
    for frame_idx in frame_indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ret, frame = cap.read()
        
        if not ret:
            continue
        
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        detection_info = {
            "frame": frame_idx,
            "timestamp_seconds": float(frame_idx / fps),
            "location": "bottom-right"
        }
        
        # Edge detection for watermark presence
        edges = cv2.Canny(gray, 100, 200)
        h, w = edges.shape
        corner_region = edges[int(h*0.7):, int(w*0.7):]
        edge_count = cv2.countNonZero(corner_region)
        
        if edge_count > 500:
            detection_info["watermark_detected"] = True
            detection_info["edge_pixels"] = int(edge_count)
            
            # Try OCR if available
            if ocr_available:
                try:
                    import pytesseract
                    from PIL import Image
                    
                    # Apply thresholding to enhance text
                    _, thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY)
                    
                    # Extract bottom-right region for OCR
                    roi = thresh[int(h*0.7):, int(w*0.7):]
                    
                    # Run OCR on ROI
                    text = pytesseract.image_to_string(roi)
                    detected_text = text.strip()
                    
                    if detected_text:
                        detection_info["ocr_text"] = detected_text
                    else:
                        detection_info["ocr_text"] = "(watermark detected but text unclear)"
                
                except Exception as e:
                    detection_info["ocr_status"] = f"OCR attempted but failed: {str(e)}"
            
            detections.append(detection_info)
    
    cap.release()
    
    # Build result JSON
    result = {
        "video_file": str(Path(video_path).name),
        "video_path": str(video_path),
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
    
    return result


def main():
    parser = argparse.ArgumentParser(description="Detect watermarks in videos and output JSON")
    parser.add_argument("-i", "--input", required=True, help="Input video file path")
    parser.add_argument("-o", "--output", help="Output JSON file path (default: print to console)")
    parser.add_argument("-s", "--samples", type=int, default=5, help="Number of frames to sample (default: 5)")
    
    args = parser.parse_args()
    
    if not Path(args.input).exists():
        print(f"Error: Input file not found: {args.input}")
        sys.exit(1)
    
    result = detect_watermark(args.input, args.samples)
    
    # Output results
    if args.output:
        with open(args.output, 'w') as f:
            json.dump(result, f, indent=2)
        print(f"✓ Watermark detection results saved to: {args.output}")
    else:
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
