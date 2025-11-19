#!/usr/bin/env python3
"""
detect_and_temporal_remove.py

Pipeline:
1. Scan sample frames with EasyOCR to detect watermark text & approximate ROI.
2. Refine watermark mask by bright-text detection + morphological ops.
3. Build a temporal background patch for the ROI by taking the median/mean of neighboring frames (masked).
4. Replace watermark region with background patch + blend seams, fallback to inpainting if needed.
5. Save cleaned video and produce a simple verification log.

Usage:
    python detect_and_temporal_remove.py input.mp4 output_cleaned.mp4
"""

import sys
import cv2
import numpy as np
import easyocr
from tqdm import tqdm
import json

# ---------- Parameters you can tweak ----------
SAMPLE_FRAME_POSITIONS = [0, 2016, 4032, 6049, 8065]  # from your report, edit as needed
ROI_PADDING = 5  # pixels of padding around bbox from OCR
BRIGHT_THRESH = 200  # threshold for white text detection in grayscale
MORPH_KERNEL = (5, 5)
TEMPORAL_WINDOW = 7  # number of frames on each side to use for median background (total ~2*TEMPORAL_WINDOW+1)
MIN_SUPPORT_FRAMES = 3  # minimum frames required to build background patch
INPAINT_RADIUS = 3
# ------------------------------------------------

def extract_frame_positions(video_path):
    cap = cv2.VideoCapture(video_path)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.release()
    # Use provided samples, but clamp to available frames
    return [min(max(0, p), total-1) for p in SAMPLE_FRAME_POSITIONS]

def read_frame_at(cap, idx):
    cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
    ok, f = cap.read()
    if not ok:
        return None
    return f

def ocr_detect_roi(frames):
    """
    Run EasyOCR on given frames and return aggregated bounding box that encloses watermark text.
    frames: list of (frame_idx, frame_bgr)
    returns: (x,y,w,h) ROI in frame coords
    """
    print("Initializing EasyOCR reader with GPU...")
    reader = easyocr.Reader(['en'], gpu=True)
    boxes = []
    for idx, frame in frames:
        # EasyOCR expects RGB image
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = reader.readtext(rgb)
        # collect bounding boxes for any text that looks like watermark: optional heuristics
        for (bbox, text, conf) in results:
            # heuristic: text length > 3 and confidence > 0.5
            if len(text.strip()) >= 3 and conf > 0.4:
                xs = [int(pt[0]) for pt in bbox]
                ys = [int(pt[1]) for pt in bbox]
                x1, x2 = min(xs), max(xs)
                y1, y2 = min(ys), max(ys)
                boxes.append((x1, y1, x2, y2, conf, text))
    if not boxes:
        return None
    # aggregate: union of boxes
    x1 = min(b[0] for b in boxes)
    y1 = min(b[1] for b in boxes)
    x2 = max(b[2] for b in boxes)
    y2 = max(b[3] for b in boxes)
    return (x1, y1, x2 - x1, y2 - y1)

def refine_mask_from_roi(frame, roi):
    """
    Within roi detect bright/white text area and return binary mask for watermark.
    Uses adaptive thresholding + morphology to get a robust mask.
    """
    x, y, w, h = roi
    patch = frame[y:y+h, x:x+w]
    gray = cv2.cvtColor(patch, cv2.COLOR_BGR2GRAY)
    # high value pixels (white text) -> binary mask
    _, th = cv2.threshold(gray, BRIGHT_THRESH, 255, cv2.THRESH_BINARY)
    # morphological cleanup
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, MORPH_KERNEL)
    th = cv2.morphologyEx(th, cv2.MORPH_CLOSE, kernel, iterations=1)
    th = cv2.morphologyEx(th, cv2.MORPH_OPEN, kernel, iterations=1)
    mask = np.zeros(frame.shape[:2], dtype=np.uint8)
    mask[y:y+h, x:x+w] = th
    # optionally dilate to ensure full letters covered
    mask = cv2.dilate(mask, kernel, iterations=1)
    return mask

def accumulate_mask_over_samples(video_path, roi):
    """
    Build an aggregated mask over sample frames to make mask stable (OR of masks).
    """
    cap = cv2.VideoCapture(video_path)
    frame_positions = extract_frame_positions(video_path)
    agg_mask = None
    for pos in frame_positions:
        frame = read_frame_at(cap, pos)
        if frame is None:
            continue
        mask = refine_mask_from_roi(frame, roi)
        if agg_mask is None:
            agg_mask = mask
        else:
            agg_mask = cv2.bitwise_or(agg_mask, mask)
    cap.release()
    return agg_mask

def build_temporal_background(video_path, mask, roi):
    """
    For every pixel inside mask produce a temporal median from nearby frames.
    Returns a small patch sized (h, w, 3) to paste into ROI (same shape as ROI).
    """
    cap = cv2.VideoCapture(video_path)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    # find frames that are usable: frames where mask region is not entirely corrupted (we will just collect)
    # We'll sample frames evenly, or use a sliding window per frame when cleaning (here build generic patch using sampled subset)
    indices = list(range(0, total, max(1, total // 100)))  # up to 100 samples
    samples = []
    for idx in indices:
        frame = read_frame_at(cap, idx)
        if frame is None:
            continue
        # extract ROI
        x, y, w, h = roi
        patch = frame[y:y+h, x:x+w]
        samples.append(patch)
    cap.release()
    if len(samples) < MIN_SUPPORT_FRAMES:
        return None
    # compute median per channel (to avoid watermark persistence if watermark is present in all samples, median may still show it; but many frames with slight color variation may help)
    stack = np.stack(samples, axis=0)  # shape (N, h, w, 3)
    median_patch = np.median(stack.astype(np.float32), axis=0).astype(np.uint8)
    return median_patch

def blend_patch_into_frame(frame, patch, mask, roi):
    """
    Replace region inside mask with patch values and blend edges with Gaussian blur for seam smoothing.
    """
    x, y, w, h = roi
    roi_mask = mask[y:y+h, x:x+w]
    frame_patch = frame[y:y+h, x:x+w].copy()
    # place median patch only where mask==255
    for c in range(3):
        frame_patch[:, :, c] = np.where(roi_mask==255, patch[:, :, c], frame_patch[:, :, c])
    # smooth edges: create a blurred alpha from mask
    alpha = roi_mask.astype(np.float32)/255.0
    alpha_blurred = cv2.GaussianBlur(alpha, (21, 21), 0)
    alpha_blurred = alpha_blurred[..., np.newaxis]
    out_patch = (alpha_blurred * patch.astype(np.float32) + (1-alpha_blurred) * frame[y:y+h, x:x+w].astype(np.float32)).astype(np.uint8)
    frame_out = frame.copy()
    frame_out[y:y+h, x:x+w] = out_patch
    return frame_out

def inpaint_fallback(frame, mask):
    """
    Apply OpenCV Telea inpainting to fallback on small areas that remain.
    """
    inpainted = cv2.inpaint(frame, mask, INPAINT_RADIUS, cv2.INPAINT_TELEA)
    return inpainted

def process_video(input_path, output_path, log_path='verification_log.json'):
    cap = cv2.VideoCapture(input_path)
    if not cap.isOpened():
        raise RuntimeError("Cannot open video: " + input_path)
    fps = cap.get(cv2.CAP_PROP_FPS)
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    # Step A: sample given frames for OCR to find ROI
    samples = []
    frame_positions = extract_frame_positions(input_path)
    cap2 = cv2.VideoCapture(input_path)
    for p in frame_positions:
        f = read_frame_at(cap2, p)
        if f is not None:
            samples.append((p, f))
    cap2.release()

    roi = ocr_detect_roi(samples)
    if roi is None:
        print("No text ROI detected by OCR. Exiting.")
        cap.release()
        return
    # pad ROI
    x, y, w_roi, h_roi = roi
    x = max(0, x-ROI_PADDING)
    y = max(0, y-ROI_PADDING)
    w_roi = min(w - x, w_roi + 2*ROI_PADDING)
    h_roi = min(h - y, h_roi + 2*ROI_PADDING)
    roi = (x, y, w_roi, h_roi)
    print("Detected ROI:", roi)

    # Step B: aggregate mask across sample frames
    agg_mask = accumulate_mask_over_samples(input_path, roi)
    if agg_mask is None:
        print("Failed to build aggregated mask. Exiting.")
        cap.release()
        return

    # Step C: build temporal background patch
    median_patch = build_temporal_background(input_path, agg_mask, roi)
    if median_patch is None:
        print("Not enough frames to build temporal background patch. Exiting.")
        cap.release()
        return

    # Step D: process all frames and replace masked region with median_patch where possible
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, (w, h))
    verification = {'total_frames': total_frames, 'processed_frames': 0, 'frames_with_detected_watermark_post': []}

    for i in tqdm(range(total_frames), desc="Processing frames"):
        ok, frame = cap.read()
        if not ok:
            break
        # if mask present in this frame (we check avg whiteness in ROI)
        x, y, w_roi, h_roi = roi
        roi_mask = agg_mask[y:y+h_roi, x:x+w_roi]
        # Heuristic: check if watermark appears by measuring mean brightness on mask pixels
        patch_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)[y:y+h_roi, x:x+w_roi]
        if np.sum(roi_mask) == 0:
            # no mask to apply -> just write
            out.write(frame)
            verification['processed_frames'] += 1
            continue
        # compute mean intensity in masked area
        mask_region = roi_mask
        masked_vals = patch_gray[mask_region == 255] if roi_mask.sum() > 0 else np.array([])
        apply_replacement = False
        if masked_vals.size > 0:
            mean_val = masked_vals.mean()
            # white text tends to be high intensity
            if mean_val > BRIGHT_THRESH - 20:
                apply_replacement = True
        if apply_replacement:
            # blend median patch into frame
            new_frame = blend_patch_into_frame(frame, median_patch, agg_mask, roi)
            # verify quickly if text remains by checking bright residues (simple)
            new_gray = cv2.cvtColor(new_frame, cv2.COLOR_BGR2GRAY)[y:y+h_roi, x:x+w_roi]
            residue = new_gray[agg_mask[y:y+h_roi, x:x+w_roi]==255]
            if residue.size > 0 and residue.mean() > BRIGHT_THRESH - 20:
                # fallback to inpaint if residue still bright
                new_frame = inpaint_fallback(new_frame, agg_mask)
            out.write(new_frame)
            # quick detection check (counts as still-detected if bright remains)
            post_residue = cv2.cvtColor(new_frame, cv2.COLOR_BGR2GRAY)[y:y+h_roi, x:x+w_roi][agg_mask[y:y+h_roi, x:x+w_roi]==255]
            if post_residue.size > 0 and post_residue.mean() > BRIGHT_THRESH - 20:
                verification['frames_with_detected_watermark_post'].append(i)
        else:
            out.write(frame)
        verification['processed_frames'] += 1

    cap.release()
    out.release()

    # Save verification log
    with open(log_path, 'w') as f:
        json.dump(verification, f, indent=2)
    print("Done. Verification saved to", log_path)
    print("Frames still showing watermark (first 20):", verification['frames_with_detected_watermark_post'][:20])

if __name__ == '__main__':
    if len(sys.argv) < 3:
        print("Usage: python detect_and_temporal_remove.py input.mp4 output_cleaned.mp4")
        sys.exit(1)
    inp = sys.argv[1]
    outp = sys.argv[2]
    process_video(inp, outp, log_path='verification_report_temporal.json')
