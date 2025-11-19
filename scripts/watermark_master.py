#!/usr/bin/env python3
"""
╔════════════════════════════════════════════════════════════════════════════╗
║                      WATERMARK MASTER v2.0                                ║
║         Unified Advanced Watermark Management System                       ║
║                                                                            ║
║  Features:                                                                ║
║  • ADD: Embed watermarks in videos                                        ║
║  • DETECT: Extract watermark text using GPU-accelerated OCR              ║
║  • REMOVE: Advanced temporal-based watermark removal                     ║
║  • VERIFY: Compare original vs cleaned videos                           ║
║  • PIPELINE: One-command end-to-end workflow                            ║
║  • GPU: NVIDIA CUDA support for 3-5x speedup                           ║
╚════════════════════════════════════════════════════════════════════════════╝
"""

import sys
import cv2
import argparse
import json
import numpy as np
from pathlib import Path
from tqdm import tqdm
import torch

try:
    import easyocr
    HAS_EASYOCR = True
except ImportError:
    HAS_EASYOCR = False

# ============================================================================
# CONFIGURATION & CONSTANTS
# ============================================================================

SAMPLE_FRAME_POSITIONS = [0, 2016, 4032, 6049, 8065]
ROI_PADDING = 5
BRIGHT_THRESH = 200
MORPH_KERNEL = (5, 5)
TEMPORAL_WINDOW = 7
MIN_SUPPORT_FRAMES = 3
INPAINT_RADIUS = 3

# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def print_banner():
    """Print welcome banner."""
    banner = """
╔════════════════════════════════════════════════════════════════════════════╗
║                      WATERMARK MASTER v2.0                                ║
║         All-in-One Watermark Management System                            ║
╚════════════════════════════════════════════════════════════════════════════╝
    """
    print(banner)

def get_gpu_status():
    """Check and report GPU status."""
    status = {
        "gpu_available": torch.cuda.is_available(),
        "device_count": torch.cuda.device_count() if torch.cuda.is_available() else 0
    }
    if torch.cuda.is_available():
        status["device_name"] = torch.cuda.get_device_name(0)
        status["cuda_version"] = torch.version.cuda
    return status

def report_status():
    """Report system status."""
    gpu = get_gpu_status()
    print("\n" + "=" * 70)
    print("SYSTEM STATUS")
    print("=" * 70)
    print(f"PyTorch: {torch.__version__}")
    print(f"CUDA Available: {'✓ YES' if gpu['gpu_available'] else '✗ NO'}")
    if gpu['gpu_available']:
        print(f"GPU Device: {gpu['device_name']}")
        print(f"CUDA Version: {gpu['cuda_version']}")
    print(f"EasyOCR Available: {'✓ YES' if HAS_EASYOCR else '✗ NO'}")
    print("=" * 70 + "\n")

# ============================================================================
# MODULE 1: ADD WATERMARK
# ============================================================================

class WatermarkAdder:
    """Add watermarks to videos."""
    
    @staticmethod
    def add_watermark(input_video, output_video, watermark_text, 
                      color=(0, 0, 0), position="bottom-right", font_scale=1):
        """
        Add text watermark to video.
        
        Args:
            input_video: Input video path
            output_video: Output video path
            watermark_text: Text to add as watermark
            color: BGR tuple (default: black)
            position: "bottom-right", "top-right", "center" etc.
            font_scale: Font size multiplier
        """
        cap = cv2.VideoCapture(input_video)
        
        if not cap.isOpened():
            raise FileNotFoundError(f"Cannot open video: {input_video}")
        
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        out = cv2.VideoWriter(output_video, fourcc, fps, (width, height))
        
        frame_count = 0
        with tqdm(total=total_frames, desc="Adding watermark") as pbar:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                # Calculate text position
                font = cv2.FONT_HERSHEY_SIMPLEX
                (text_w, text_h), _ = cv2.getTextSize(
                    watermark_text, font, font_scale, 2
                )
                
                if position == "bottom-right":
                    x = width - text_w - 10
                    y = height - 10
                elif position == "top-right":
                    x = width - text_w - 10
                    y = text_h + 10
                elif position == "center":
                    x = (width - text_w) // 2
                    y = (height - text_h) // 2
                else:
                    x = width - text_w - 10
                    y = height - 10
                
                cv2.putText(frame, watermark_text, (x, y), 
                           font, font_scale, color, 2)
                out.write(frame)
                frame_count += 1
                pbar.update(1)
        
        cap.release()
        out.release()
        
        return {
            "status": "success",
            "output": output_video,
            "frames_processed": frame_count,
            "watermark_text": watermark_text,
            "position": position
        }

# ============================================================================
# MODULE 2: DETECT WATERMARK
# ============================================================================

class WatermarkDetector:
    """Detect watermarks using EasyOCR."""
    
    def __init__(self, use_gpu=True):
        """Initialize detector."""
        if not HAS_EASYOCR:
            raise ImportError("EasyOCR not installed. Install with: pip install easyocr")
        
        self.use_gpu = use_gpu and torch.cuda.is_available()
        print(f"Initializing EasyOCR with GPU={self.use_gpu}...")
        self.reader = easyocr.Reader(['en'], gpu=self.use_gpu)
    
    def detect(self, video_path, sample_frames=5, confidence_threshold=0.4):
        """
        Detect watermark text in video.
        
        Args:
            video_path: Path to video
            sample_frames: Number of frames to sample
            confidence_threshold: Minimum OCR confidence
            
        Returns:
            Detection results dictionary
        """
        cap = cv2.VideoCapture(video_path)
        
        if not cap.isOpened():
            raise FileNotFoundError(f"Cannot open video: {video_path}")
        
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        frame_indices = [
            int(i * total_frames / sample_frames) for i in range(sample_frames)
        ]
        
        detections = []
        watermark_texts = []
        
        print(f"Scanning {sample_frames} frames for watermarks...")
        
        for idx, frame_idx in enumerate(frame_indices):
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
            ret, frame = cap.read()
            
            if not ret:
                continue
            
            # Sample bottom-right region (typical watermark location)
            h, w = frame.shape[:2]
            roi_start_y = int(h * 0.55)
            roi_start_x = int(w * 0.55)
            roi = frame[roi_start_y:, roi_start_x:]
            
            # Convert to RGB for EasyOCR
            rgb = cv2.cvtColor(roi, cv2.COLOR_BGR2RGB)
            results = self.reader.readtext(rgb, detail=1)
            
            detection_info = {
                "frame": frame_idx,
                "timestamp_seconds": float(frame_idx / fps) if fps > 0 else 0,
                "texts_found": []
            }
            
            for result in results:
                bbox, text, confidence = result
                if confidence >= confidence_threshold and len(text.strip()) >= 2:
                    detection_info["texts_found"].append({
                        "text": text,
                        "confidence": float(confidence)
                    })
                    watermark_texts.append(text)
            
            detections.append(detection_info)
        
        cap.release()
        
        # Find most common watermark
        most_common = None
        if watermark_texts:
            from collections import Counter
            most_common = Counter(watermark_texts).most_common(1)[0][0]
        
        return {
            "status": "success",
            "video_file": str(Path(video_path).name),
            "video_info": {
                "total_frames": total_frames,
                "width": width,
                "height": height,
                "fps": fps
            },
            "detection_method": "EasyOCR (GPU-accelerated)" if self.use_gpu else "EasyOCR (CPU)",
            "frames_scanned": len(detections),
            "detections": detections,
            "most_common_watermark": most_common,
            "total_texts_found": len(watermark_texts)
        }

# ============================================================================
# MODULE 3: REMOVE WATERMARK (TEMPORAL)
# ============================================================================

class WatermarkRemover:
    """Remove watermarks using temporal analysis."""
    
    @staticmethod
    def extract_frame_positions(video_path):
        """Extract frame positions for analysis."""
        cap = cv2.VideoCapture(video_path)
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        cap.release()
        return [min(max(0, p), total-1) for p in SAMPLE_FRAME_POSITIONS]
    
    @staticmethod
    def read_frame_at(cap, idx):
        """Read frame at specific index."""
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, f = cap.read()
        return f if ok else None
    
    @staticmethod
    def ocr_detect_roi(frames, reader):
        """Detect ROI using OCR."""
        boxes = []
        for idx, frame in frames:
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = reader.readtext(rgb)
            
            for (bbox, text, conf) in results:
                if len(text.strip()) >= 3 and conf > 0.4:
                    xs = [int(pt[0]) for pt in bbox]
                    ys = [int(pt[1]) for pt in bbox]
                    x1, x2 = min(xs), max(xs)
                    y1, y2 = min(ys), max(ys)
                    boxes.append((x1, y1, x2, y2, conf, text))
        
        if not boxes:
            return None
        
        x1 = min(b[0] for b in boxes)
        y1 = min(b[1] for b in boxes)
        x2 = max(b[2] for b in boxes)
        y2 = max(b[3] for b in boxes)
        
        return (x1, y1, x2 - x1, y2 - y1)
    
    @staticmethod
    def refine_mask_from_roi(frame, roi):
        """Refine watermark mask."""
        x, y, w, h = roi
        patch = frame[y:y+h, x:x+w]
        gray = cv2.cvtColor(patch, cv2.COLOR_BGR2GRAY)
        _, th = cv2.threshold(gray, BRIGHT_THRESH, 255, cv2.THRESH_BINARY)
        
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, MORPH_KERNEL)
        th = cv2.morphologyEx(th, cv2.MORPH_CLOSE, kernel, iterations=1)
        th = cv2.morphologyEx(th, cv2.MORPH_OPEN, kernel, iterations=1)
        
        mask = np.zeros(frame.shape[:2], dtype=np.uint8)
        mask[y:y+h, x:x+w] = th
        mask = cv2.dilate(mask, kernel, iterations=1)
        
        return mask
    
    @staticmethod
    def accumulate_mask_over_samples(video_path, roi, reader):
        """Build aggregated mask."""
        cap = cv2.VideoCapture(video_path)
        frame_positions = WatermarkRemover.extract_frame_positions(video_path)
        agg_mask = None
        
        for pos in frame_positions:
            frame = WatermarkRemover.read_frame_at(cap, pos)
            if frame is None:
                continue
            
            mask = WatermarkRemover.refine_mask_from_roi(frame, roi)
            agg_mask = mask if agg_mask is None else cv2.bitwise_or(agg_mask, mask)
        
        cap.release()
        return agg_mask
    
    @staticmethod
    def build_temporal_background(video_path, mask, roi):
        """Build temporal background patch."""
        cap = cv2.VideoCapture(video_path)
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        indices = list(range(0, total, max(1, total // 100)))
        samples = []
        
        for idx in indices:
            frame = WatermarkRemover.read_frame_at(cap, idx)
            if frame is None:
                continue
            
            x, y, w, h = roi
            patch = frame[y:y+h, x:x+w]
            samples.append(patch)
        
        cap.release()
        
        if len(samples) < MIN_SUPPORT_FRAMES:
            return None
        
        stack = np.stack(samples, axis=0)
        median_patch = np.median(stack.astype(np.float32), axis=0).astype(np.uint8)
        
        return median_patch
    
    @staticmethod
    def blend_patch_into_frame(frame, patch, mask, roi):
        """Blend patch into frame."""
        x, y, w, h = roi
        roi_mask = mask[y:y+h, x:x+w]
        frame_patch = frame[y:y+h, x:x+w].copy()
        
        for c in range(3):
            frame_patch[:, :, c] = np.where(
                roi_mask == 255, patch[:, :, c], frame_patch[:, :, c]
            )
        
        alpha = roi_mask.astype(np.float32) / 255.0
        alpha_blurred = cv2.GaussianBlur(alpha, (21, 21), 0)
        alpha_blurred = alpha_blurred[..., np.newaxis]
        
        out_patch = (
            alpha_blurred * patch.astype(np.float32) + 
            (1 - alpha_blurred) * frame[y:y+h, x:x+w].astype(np.float32)
        ).astype(np.uint8)
        
        frame_out = frame.copy()
        frame_out[y:y+h, x:x+w] = out_patch
        return frame_out
    
    @staticmethod
    def inpaint_fallback(frame, mask):
        """Fallback inpainting."""
        return cv2.inpaint(frame, mask, INPAINT_RADIUS, cv2.INPAINT_TELEA)
    
    @staticmethod
    def remove(input_path, output_path, use_gpu=True):
        """
        Remove watermark from video.
        
        Args:
            input_path: Input video path
            output_path: Output cleaned video path
            use_gpu: Use GPU acceleration
            
        Returns:
            Removal results dictionary
        """
        cap = cv2.VideoCapture(input_path)
        if not cap.isOpened():
            raise RuntimeError(f"Cannot open video: {input_path}")
        
        fps = cap.get(cv2.CAP_PROP_FPS)
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        # Initialize OCR reader
        if not HAS_EASYOCR:
            raise ImportError("EasyOCR required for watermark removal")
        
        reader = easyocr.Reader(['en'], gpu=use_gpu and torch.cuda.is_available())
        
        # Sample frames for ROI detection
        print("Detecting watermark region...")
        samples = []
        frame_positions = WatermarkRemover.extract_frame_positions(input_path)
        cap2 = cv2.VideoCapture(input_path)
        
        for p in frame_positions:
            f = WatermarkRemover.read_frame_at(cap2, p)
            if f is not None:
                samples.append((p, f))
        cap2.release()
        
        roi = WatermarkRemover.ocr_detect_roi(samples, reader)
        if roi is None:
            raise RuntimeError("No watermark text detected")
        
        # Pad ROI
        x, y, w_roi, h_roi = roi
        x = max(0, x - ROI_PADDING)
        y = max(0, y - ROI_PADDING)
        w_roi = min(w - x, w_roi + 2*ROI_PADDING)
        h_roi = min(h - y, h_roi + 2*ROI_PADDING)
        roi = (x, y, w_roi, h_roi)
        
        print(f"Watermark ROI: {roi}")
        
        # Build aggregated mask
        print("Building watermark mask...")
        agg_mask = WatermarkRemover.accumulate_mask_over_samples(input_path, roi, reader)
        if agg_mask is None:
            raise RuntimeError("Failed to build mask")
        
        # Build temporal background
        print("Building temporal background...")
        median_patch = WatermarkRemover.build_temporal_background(
            input_path, agg_mask, roi
        )
        if median_patch is None:
            raise RuntimeError("Insufficient frames for background")
        
        # Process all frames
        print(f"Processing {total_frames} frames...")
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(output_path, fourcc, fps, (w, h))
        
        processed = 0
        with tqdm(total=total_frames, desc="Removing watermark") as pbar:
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            
            for i in range(total_frames):
                ok, frame = cap.read()
                if not ok:
                    break
                
                # Apply watermark removal
                x, y, w_roi, h_roi = roi
                roi_mask = agg_mask[y:y+h_roi, x:x+w_roi]
                
                if np.sum(roi_mask) > 0:
                    new_frame = WatermarkRemover.blend_patch_into_frame(
                        frame, median_patch, agg_mask, roi
                    )
                    
                    # Check for residues
                    patch_gray = cv2.cvtColor(new_frame, cv2.COLOR_BGR2GRAY)[y:y+h_roi, x:x+w_roi]
                    residue = patch_gray[agg_mask[y:y+h_roi, x:x+w_roi] == 255]
                    
                    if residue.size > 0 and residue.mean() > BRIGHT_THRESH - 20:
                        new_frame = WatermarkRemover.inpaint_fallback(new_frame, agg_mask)
                    
                    out.write(new_frame)
                else:
                    out.write(frame)
                
                processed += 1
                pbar.update(1)
        
        cap.release()
        out.release()
        
        return {
            "status": "success",
            "output": output_path,
            "frames_processed": processed,
            "watermark_roi": roi,
            "method": "Temporal Median Reconstruction"
        }

# ============================================================================
# MODULE 4: VERIFY REMOVAL
# ============================================================================

class WatermarkVerifier:
    """Verify watermark removal effectiveness."""
    
    def __init__(self):
        """Initialize verifier."""
        if not HAS_EASYOCR:
            raise ImportError("EasyOCR not installed")
        
        self.reader = easyocr.Reader(['en'], gpu=torch.cuda.is_available())
    
    def verify(self, original_video, cleaned_video, sample_frames=5):
        """
        Verify watermark removal.
        
        Args:
            original_video: Original video with watermark
            cleaned_video: Cleaned video
            sample_frames: Number of frames to sample
            
        Returns:
            Verification results
        """
        cap_orig = cv2.VideoCapture(original_video)
        cap_clean = cv2.VideoCapture(cleaned_video)
        
        if not cap_orig.isOpened() or not cap_clean.isOpened():
            raise FileNotFoundError("Cannot open one or both videos")
        
        total_frames_orig = int(cap_orig.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap_orig.get(cv2.CAP_PROP_FPS)
        
        frame_indices = [
            int(i * total_frames_orig / sample_frames) for i in range(sample_frames)
        ]
        
        print(f"Verifying {sample_frames} frames...")
        results = []
        watermark_before = 0
        watermark_after = 0
        
        with tqdm(total=len(frame_indices), desc="Verifying") as pbar:
            for frame_idx in frame_indices:
                # Read original
                cap_orig.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
                ret_orig, frame_orig = cap_orig.read()
                
                # Read cleaned
                cap_clean.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
                ret_clean, frame_clean = cap_clean.read()
                
                if not ret_orig or not ret_clean:
                    pbar.update(1)
                    continue
                
                # Extract ROI
                h, w = frame_orig.shape[:2]
                roi_start_y = int(h * 0.55)
                roi_start_x = int(w * 0.55)
                
                roi_orig = frame_orig[roi_start_y:, roi_start_x:]
                roi_clean = frame_clean[roi_start_y:, roi_start_x:]
                
                # Convert to RGB
                rgb_orig = cv2.cvtColor(roi_orig, cv2.COLOR_BGR2RGB)
                rgb_clean = cv2.cvtColor(roi_clean, cv2.COLOR_BGR2RGB)
                
                # OCR
                results_orig = self.reader.readtext(rgb_orig)
                results_clean = self.reader.readtext(rgb_clean)
                
                text_orig = " ".join([r[1] for r in results_orig]) if results_orig else ""
                text_clean = " ".join([r[1] for r in results_clean]) if results_clean else ""
                
                has_watermark_before = len(text_orig) > 0
                has_watermark_after = len(text_clean) > 0
                
                if has_watermark_before:
                    watermark_before += 1
                if has_watermark_after:
                    watermark_after += 1
                
                results.append({
                    "frame": frame_idx,
                    "original_text": text_orig if text_orig else "(None)",
                    "cleaned_text": text_clean if text_clean else "(None)",
                    "watermark_removed": has_watermark_before and not has_watermark_after
                })
                
                pbar.update(1)
        
        cap_orig.release()
        cap_clean.release()
        
        removal_count = sum(1 for r in results if r["watermark_removed"])
        success_rate = (removal_count / watermark_before * 100) if watermark_before > 0 else 0
        
        return {
            "status": "success",
            "frames_checked": len(results),
            "watermark_in_original": watermark_before,
            "watermark_in_cleaned": watermark_after,
            "successfully_removed": removal_count,
            "success_rate_percent": float(success_rate),
            "details": results
        }

# ============================================================================
# MAIN CLI & PIPELINE
# ============================================================================

def main():
    print_banner()
    
    parser = argparse.ArgumentParser(
        description="WatermarkMaster: Advanced Watermark Management System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
EXAMPLES:
  # Add watermark
  python watermark_master.py add -i video.mp4 -o marked.mp4 -t "MyWatermark"
  
  # Detect watermark
  python watermark_master.py detect -i video.mp4 -j detection.json
  
  # Remove watermark
  python watermark_master.py remove -i marked.mp4 -o cleaned.mp4
  
  # Verify removal
  python watermark_master.py verify -o marked.mp4 -c cleaned.mp4 -j verify.json
  
  # Full pipeline
  python watermark_master.py pipeline -i video.mp4 -o cleaned.mp4 -j results.json
  
  # Check system status
  python watermark_master.py status
        """
    )
    
    parser.add_argument("command", choices=[
        "add", "detect", "remove", "verify", "pipeline", "status"
    ], help="Command to execute")
    
    parser.add_argument("-i", "--input", help="Input video file")
    parser.add_argument("-o", "--output", help="Output video file")
    parser.add_argument("-t", "--text", help="Watermark text")
    parser.add_argument("-j", "--json", help="JSON output file")
    parser.add_argument("-c", "--cleaned", help="Cleaned video for verification")
    parser.add_argument("-s", "--samples", type=int, default=5, help="Number of sample frames")
    parser.add_argument("--no-gpu", action="store_true", help="Disable GPU acceleration")
    
    args = parser.parse_args()
    
    # ========== STATUS ==========
    if args.command == "status":
        report_status()
        return
    
    # ========== ADD WATERMARK ==========
    if args.command == "add":
        if not args.input or not args.output or not args.text:
            print("Error: add requires --input, --output, --text")
            sys.exit(1)
        
        try:
            result = WatermarkAdder.add_watermark(
                args.input, args.output, args.text
            )
            print("\n✓ Success!")
            print(f"  Output: {result['output']}")
            print(f"  Frames: {result['frames_processed']}")
        except Exception as e:
            print(f"✗ Error: {e}")
            sys.exit(1)
    
    # ========== DETECT WATERMARK ==========
    elif args.command == "detect":
        if not args.input:
            print("Error: detect requires --input")
            sys.exit(1)
        
        try:
            detector = WatermarkDetector(use_gpu=not args.no_gpu)
            result = detector.detect(args.input, sample_frames=args.samples)
            
            print("\n✓ Detection Complete!")
            print(f"  Frames scanned: {result['frames_scanned']}")
            print(f"  Texts found: {result['total_texts_found']}")
            if result['most_common_watermark']:
                print(f"  Watermark: {result['most_common_watermark']}")
            
            if args.json:
                with open(args.json, 'w') as f:
                    json.dump(result, f, indent=2)
                print(f"  JSON saved: {args.json}")
        
        except Exception as e:
            print(f"✗ Error: {e}")
            sys.exit(1)
    
    # ========== REMOVE WATERMARK ==========
    elif args.command == "remove":
        if not args.input or not args.output:
            print("Error: remove requires --input, --output")
            sys.exit(1)
        
        try:
            result = WatermarkRemover.remove(
                args.input, args.output, 
                use_gpu=not args.no_gpu
            )
            
            print("\n✓ Removal Complete!")
            print(f"  Output: {result['output']}")
            print(f"  Frames: {result['frames_processed']}")
            print(f"  Method: {result['method']}")
        
        except Exception as e:
            print(f"✗ Error: {e}")
            sys.exit(1)
    
    # ========== VERIFY REMOVAL ==========
    elif args.command == "verify":
        if not args.input or not args.cleaned:
            print("Error: verify requires --input, --cleaned")
            sys.exit(1)
        
        try:
            verifier = WatermarkVerifier()
            result = verifier.verify(
                args.input, args.cleaned, 
                sample_frames=args.samples
            )
            
            print("\n✓ Verification Complete!")
            print(f"  Success Rate: {result['success_rate_percent']:.1f}%")
            print(f"  Before: {result['watermark_in_original']} frames with watermark")
            print(f"  After: {result['watermark_in_cleaned']} frames with watermark")
            
            if args.json:
                with open(args.json, 'w') as f:
                    json.dump(result, f, indent=2)
                print(f"  JSON saved: {args.json}")
        
        except Exception as e:
            print(f"✗ Error: {e}")
            sys.exit(1)
    
    # ========== FULL PIPELINE ==========
    elif args.command == "pipeline":
        if not args.input or not args.output:
            print("Error: pipeline requires --input, --output")
            sys.exit(1)
        
        try:
            print("\n" + "=" * 70)
            print("WATERMARK REMOVAL PIPELINE")
            print("=" * 70)
            
            # Step 1: Detect
            print("\n[STEP 1/3] Detecting watermark...")
            detector = WatermarkDetector(use_gpu=not args.no_gpu)
            detection = detector.detect(args.input, sample_frames=args.samples)
            print(f"✓ Found: {detection['most_common_watermark']}")
            
            # Step 2: Remove
            print("\n[STEP 2/3] Removing watermark...")
            removal = WatermarkRemover.remove(
                args.input, args.output, 
                use_gpu=not args.no_gpu
            )
            print(f"✓ Processed: {removal['frames_processed']} frames")
            
            # Step 3: Verify
            print("\n[STEP 3/3] Verifying removal...")
            verifier = WatermarkVerifier()
            verification = verifier.verify(
                args.input, args.output, 
                sample_frames=args.samples
            )
            print(f"✓ Success rate: {verification['success_rate_percent']:.1f}%")
            
            # Save results
            if args.json:
                results = {
                    "detection": detection,
                    "removal": removal,
                    "verification": verification
                }
                with open(args.json, 'w') as f:
                    json.dump(results, f, indent=2)
                print(f"\n✓ Complete report: {args.json}")
            
            print("\n" + "=" * 70)
            print("PIPELINE COMPLETE!")
            print("=" * 70)
        
        except Exception as e:
            print(f"✗ Error: {e}")
            sys.exit(1)

if __name__ == "__main__":
    main()
