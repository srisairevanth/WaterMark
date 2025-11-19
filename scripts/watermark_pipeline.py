import cv2
import argparse
import json
import sys
from pathlib import Path


def detect_and_remove_watermark_pipeline(input_video, output_detection_json, output_video):
    """
    Complete pipeline:
    1. Detect watermark using EasyOCR
    2. Save detection results to JSON
    3. Remove watermark from video
    """
    print("=" * 60)
    print("WATERMARK DETECTION & REMOVAL PIPELINE")
    print("=" * 60)
    
    # Step 1: Detect watermark
    print("\n[STEP 1] Detecting watermarks...")
    detection_result = detect_watermark_with_ocr(input_video)
    
    # Save detection JSON
    with open(output_detection_json, 'w') as f:
        json.dump(detection_result, f, indent=2)
    print(f"✓ Detection results saved to: {output_detection_json}")
    
    # Step 2: Remove watermark
    print("\n[STEP 2] Removing watermarks from video...")
    success, frames_processed = remove_watermark_advanced(
        input_video, 
        output_video, 
        detection_result
    )
    
    if success:
        print(f"✓ Watermark removal complete!")
        print(f"✓ Output video: {output_video}")
        print(f"✓ Processed {frames_processed} frames")
        print("=" * 60)
        return True
    else:
        print("✗ Watermark removal failed")
        return False


def detect_watermark_with_ocr(video_path, sample_frames=5):
    """Detect watermark using EasyOCR."""
    try:
        import easyocr
    except ImportError:
        print("Error: EasyOCR not installed")
        return None
    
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
    
    print("Initializing EasyOCR reader...")
    reader = easyocr.Reader(['en'])
    
    for idx, frame_idx in enumerate(frame_indices):
        print(f"  Processing frame {idx + 1}/{sample_frames}...")
        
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
            "location": "bottom-right",
            "roi_dimensions": {
                "height": roi.shape[0],
                "width": roi.shape[1]
            }
        }
        
        # Run OCR
        results = reader.readtext(roi)
        
        if results:
            detected_texts_list = []
            confidences = []
            
            for result in results:
                text = result[1]
                confidence = result[2]
                detected_texts_list.append(text)
                confidences.append(confidence)
            
            combined_text = " ".join(detected_texts_list)
            avg_confidence = sum(confidences) / len(confidences) if confidences else 0
            
            detection_info["ocr_text"] = combined_text
            detection_info["confidence"] = float(avg_confidence)
            detection_info["text_components"] = detected_texts_list
            
            watermark_texts.append(combined_text)
        else:
            detection_info["ocr_text"] = "(No text detected)"
        
        detections.append(detection_info)
    
    cap.release()
    
    # Determine main watermark text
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
    
    print(f"✓ Watermark detected: {result['watermark_result']['detected_watermark_text']}")
    
    return result


def remove_watermark_advanced(video_path, output_path, detection_data):
    """Remove watermark using inpainting."""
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
    
    # Extract watermark region from detection data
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
                    roi_height = roi_dim.get("height", 0)
                    roi_width = roi_dim.get("width", 0)
                    
                    if roi_height > 0 and roi_width > 0:
                        watermark_region["height"] = roi_height
                        watermark_region["width"] = roi_width
        except Exception as e:
            print(f"Warning: Could not parse detection data: {e}")
    
    frame_count = 0
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Apply inpainting
        processed_frame = inpaint_watermark_advanced(frame, watermark_region)
        out.write(processed_frame)
        frame_count += 1
        
        if frame_count % 500 == 0:
            progress = (frame_count / total_frames) * 100
            print(f"  Progress: {progress:.1f}% ({frame_count}/{total_frames} frames)")
    
    cap.release()
    out.release()
    
    return True, frame_count


def inpaint_watermark_advanced(frame, watermark_region):
    """Advanced inpainting to remove watermark."""
    h, w = frame.shape[:2]
    
    y_start = watermark_region["start_y"]
    x_start = watermark_region["start_x"]
    
    y_end = min(h, y_start + watermark_region.get("height", h))
    x_end = min(w, x_start + watermark_region.get("width", w))
    
    roi = frame[y_start:y_end, x_start:x_end].copy()
    
    # Create mask using edge detection
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    
    _, mask1 = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY)
    mask2 = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                   cv2.THRESH_BINARY, 11, 2)
    
    combined_mask = cv2.bitwise_or(mask1, mask2)
    
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
    combined_mask = cv2.dilate(combined_mask, kernel, iterations=2)
    combined_mask = cv2.erode(combined_mask, kernel, iterations=1)
    
    mask = 255 - combined_mask
    
    # Inpaint
    inpainted1 = cv2.inpaint(roi, mask, 3, cv2.INPAINT_TELEA)
    inpainted2 = cv2.inpaint(roi, mask, 3, cv2.INPAINT_NS)
    
    blended_roi = cv2.addWeighted(inpainted1, 0.5, inpainted2, 0.5, 0)
    
    processed_frame = frame.copy()
    processed_frame[y_start:y_end, x_start:x_end] = blended_roi
    
    return processed_frame


def main():
    parser = argparse.ArgumentParser(
        description="Detect watermarks and remove them from video in one pipeline"
    )
    parser.add_argument("-i", "--input", required=True, help="Input video file")
    parser.add_argument("-o", "--output", required=True, help="Output video file (without watermark)")
    parser.add_argument("-j", "--json", required=True, help="Output JSON file (detection results)")
    parser.add_argument("-s", "--samples", type=int, default=5, help="Frames to sample for detection")
    
    args = parser.parse_args()
    
    if not Path(args.input).exists():
        print(f"Error: Input file not found: {args.input}")
        sys.exit(1)
    
    success = detect_and_remove_watermark_pipeline(
        args.input,
        args.json,
        args.output
    )
    
    if success:
        print("\n✓ Pipeline completed successfully!")
    else:
        print("\n✗ Pipeline failed!")
        sys.exit(1)


if __name__ == "__main__":
    main()
