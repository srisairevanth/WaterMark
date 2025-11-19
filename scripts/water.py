import cv2
import argparse
import os
import sys


def add_watermark_opencv(input_video, output_video, watermark_text):
    """Add a watermark text to a video file."""
    cap = cv2.VideoCapture(input_video)
    
    if not cap.isOpened():
        raise FileNotFoundError(f"Cannot open input video: {input_video}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(output_video, fourcc, fps, (width, height))

    frame_count = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # Add watermark in bottom-right corner
        margin = 10
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 1
        thickness = 2
        (text_w, text_h), _ = cv2.getTextSize(watermark_text, font, font_scale, thickness)
        x = frame.shape[1] - text_w - margin
        y = frame.shape[0] - margin

        cv2.putText(frame, watermark_text, (x, y), font, font_scale, (0, 0, 0), thickness)
        out.write(frame)
        frame_count += 1

    cap.release()
    out.release()
    
    return frame_count


def main():
    parser = argparse.ArgumentParser(description="Add a text watermark to a video using OpenCV")
    parser.add_argument("-i", "--input", required=True, help="Input video file path")
    parser.add_argument("-o", "--output", default="output.mp4", help="Output video file path")
    parser.add_argument("-t", "--text", default="WATERMARK", help="Watermark text")
    args = parser.parse_args()

    if not os.path.exists(args.input):
        print(f"Error: Input file not found: {args.input}")
        sys.exit(1)

    try:
        frames = add_watermark_opencv(args.input, args.output, args.text)
        print(f"✓ Success! Watermarked {frames} frames to: {args.output}")
    except Exception as e:
        print(f"✗ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
