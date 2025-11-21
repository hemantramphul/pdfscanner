# -*- coding: utf-8 -*-
"""
PDFScanner - Command-line entry point
-------------------------------------------
Usage:
    python main.py <input_image> [output_pdf]

Example:
    python main.py ./photos/test.jpg ./output.pdf
"""

import sys
import cv2
import os
from pdf_scanner import PDFScanner


def main():
    # --- CLI argument validation ---
    if len(sys.argv) < 2:
        print(
            "\nUsage: python main.py <input_image> [output_pdf]\n"
            "Example:\n"
            "  python main.py ./photos/test.jpg ./output.pdf\n"
        )
        sys.exit(1)

    input_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else "output.pdf"

    # --- Validate input image path ---
    if not os.path.exists(input_path):
        print(f"Error: Image not found at '{input_path}'")
        sys.exit(1)

    # --- Load image ---
    image = cv2.imread(input_path)
    if image is None:
        print(f"Failed to read image: {input_path}")
        sys.exit(1)

    # --- Normalize output path ---
    output_path = os.path.abspath(output_path)

    # --- Process ---
    print(f"Loaded: {input_path}")
    print("Starting document detection...\n")

    pdf_creator = PDFScanner()
    result = pdf_creator.create_pdf(image)
    pdf_creator.save_to_pdf(output_path, result)

    print(f"\nDone! PDF saved at:\n{output_path}\n")


if __name__ == "__main__":
    main()
