#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PDFScanner
----------------
Core module for scanning a photo of a document, detecting its boundaries,
flattening it, and exporting it as a PDF file.

Dependencies:
    - OpenCV (cv2)
    - NumPy
    - Pillow (PIL)
"""

import cv2
import numpy as np
from PIL import Image
import tkinter


class ScreenUtils:
    """Helper to get current screen size for dynamic image scaling."""
    def __init__(self):
        root = tkinter.Tk()
        root.withdraw()
        self.width = root.winfo_screenwidth()
        self.height = root.winfo_screenheight()


def rescale_frame(frame, percent=75):
    """Rescale a frame by percentage."""
    width = int(frame.shape[1] * percent / 100)
    height = int(frame.shape[0] * percent / 100)
    return cv2.resize(frame, (width, height), interpolation=cv2.INTER_AREA)


def order_corners(points):
    """Order 4 points into Bottom-Right, Top-Right, Top-Left, Bottom-Left."""
    pts = np.array(points, dtype=np.float32).reshape(-1, 2)
    if len(pts) != 4:
        return pts.astype(np.int32)

    s = pts.sum(axis=1)
    d = pts[:, 0] - pts[:, 1]

    tl = pts[np.argmin(s)]
    br = pts[np.argmax(s)]
    tr = pts[np.argmax(d)]
    bl = pts[np.argmin(d)]

    return np.array([br, tr, tl, bl], dtype=np.int32)


class PDFScanner:
    """Main class handling document detection and PDF creation."""

    A4_RATIO = 210.0 / 297.0

    def __init__(self, ratio=None):
        self.screen = ScreenUtils()
        self.ratio = ratio or self._ask_ratio()
        self.pts = np.zeros((4, 2), dtype=np.int32)
        self.labels = ["Bottom right", "Top Right", "Top left", "Bottom left"]

    def _ask_ratio(self):
        """Ask the user if using A4 or custom dimensions."""
        answer = input("Are you using A4 ? [y/n]\n").strip().lower()
        if answer == "n":
            w = float(input("Width ?\n"))
            h = float(input("Height ?\n"))
            return w / h
        return self.A4_RATIO

    # ---------------------------
    # Image Preprocessing
    # ---------------------------
    def _fit_to_screen(self, image):
        h, w, _ = image.shape
        scale = min(0.85 * self.screen.width / w, 0.85 * self.screen.height / h)
        new_w, new_h = int(w * scale), int(h * scale)
        resized = cv2.resize(image, (new_w, new_h))
        return resized, scale

    def _compute_mask(self, image):
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        binary = cv2.inRange(gray, 160, 255)
        binary = cv2.erode(binary, None, iterations=1)
        binary = cv2.dilate(binary, None, iterations=1)
        return binary

    # ---------------------------
    # Corner Detection
    # ---------------------------
    def _detect_corners(self, image):
        binary = self._compute_mask(image)
        result = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        contours = result[-2]

        # Filter by size
        contours = [c for c in contours if cv2.arcLength(c, True) > 100 and cv2.contourArea(c) > 10000]
        if not contours:
            print("No suitable contour detected. Switch to manual mode with 'n'.")
            return None

        contours.sort(key=cv2.contourArea, reverse=True)
        for c in contours:
            peri = cv2.arcLength(c, True)
            approx = cv2.approxPolyDP(c, 0.02 * peri, True)
            if len(approx) == 4:
                return order_corners(approx)

        return None

    # ---------------------------
    # Manual Corner Selection
    # ---------------------------
    def _manual_corner_selection(self):
        """Manual mode: click 4 corners on the document."""
        self.setPts = 0
        self.pts = np.zeros((4, 2), dtype=np.int32)
        window = 'Proposition'

        print("Click on the 4 corners of the document in this order:")
        for lbl in self.labels:
            print(f"   → {lbl}")
        print("(Press ESC to cancel)\n")

        # Start with a clean copy
        self.display_img = np.copy(self.original_scaled)

        # Create the window and mouse callback
        cv2.namedWindow(window, cv2.WINDOW_NORMAL)
        cv2.setMouseCallback(window, self._on_mouse_click)

        while True:
            cv2.imshow(window, self.display_img)
            key = cv2.waitKey(20) & 0xFF
            if key == 27 or self.setPts >= 4:  # ESC or done
                break

        cv2.destroyWindow(window)

    def _on_mouse_click(self, event, x, y, flags, param):
        """Handle mouse clicks during manual corner selection."""
        if event == cv2.EVENT_LBUTTONDOWN and self.setPts < 4:
            self.pts[self.setPts] = [x, y]
            label = self.labels[self.setPts]
            print(f"{label} selected at ({x}, {y})")

            # Draw marker on display image
            cv2.drawMarker(self.display_img, (x, y), (0, 0, 255),
                        cv2.MARKER_CROSS, 12, 3)
            cv2.putText(self.display_img, label, (x + 10, y - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

            self.setPts += 1

    # ---------------------------
    # Transformation & PDF Export
    # ---------------------------
    def _transform_document(self, image):
        """Warp the perspective to produce a flat document view."""
        self._to_original_scale()
        D1 = int(np.max(self.pts[:, 0]) - np.min(self.pts[:, 0]))
        D2 = int(np.max(self.pts[:, 1]) - np.min(self.pts[:, 1]))
        height = int(max(D1, D2))
        width = int(height * self.ratio)

        dst_pts = np.array([[0, 0], [height - 1, 0],
                            [height - 1, width - 1], [0, width - 1]], dtype=np.float32)
        src_pts = self.pts.astype(np.float32)

        matrix, _ = cv2.findHomography(src_pts, dst_pts, cv2.RANSAC)
        dst = cv2.warpPerspective(image, matrix, (height, width), flags=cv2.INTER_CUBIC)
        dst = cv2.transpose(dst)
        dst = cv2.rotate(dst, cv2.ROTATE_180)
        return dst

    def _to_original_scale(self):
        self.pts = (self.pts / self.imgScale).astype(np.int32)

    def save_to_pdf(self, path, image):
        im = Image.fromarray(image[:, :, ::-1])  # BGR -> RGB
        im.save(path)
        print(f"PDF saved at: {path}")

    # ---------------------------
    # Main Flow
    # ---------------------------
    def create_pdf(self, image):
        """Full pipeline: detect → confirm → transform → return result image."""
        self.original = image
        self.original_scaled, self.imgScale = self._fit_to_screen(image)
        self.original_loop = np.copy(self.original_scaled)

        blurred = cv2.GaussianBlur(image, (3, 3), 1)
        work_image = rescale_frame(blurred, self.imgScale * 100)

        validated = False
        answer = "auto"

        while not validated:
            if answer == "auto":
                corners = self._detect_corners(work_image)
                if corners is not None:
                    self.pts = corners
                    print("Corners detected automatically.")
                    self._draw_points(self.original_scaled)
                else:
                    print("Could not detect automatically. Switch to manual mode with 'n'.")
                    answer = "n"
                    continue

                answer = input("Validate corners [y], rotate [c/cc], or manual [n]? ").strip().lower()

            elif answer == "n":
                self.setPts = 0
                self._manual_corner_selection()
                answer = input("Validate these corners? [y/n] ").strip().lower()

            elif answer == "c":
                self.pts = np.roll(self.pts, 1, axis=0)
                self._draw_points()
                answer = input("Validate corners [y], rotate [c/cc], or manual [n]? ").strip().lower()

            elif answer == "cc":
                self.pts = np.roll(self.pts, -1, axis=0)
                self._draw_points()
                answer = input("Validate corners [y], rotate [c/cc], or manual [n]? ").strip().lower()


            if answer == "y":
                cv2.destroyAllWindows()
                result = self._transform_document(self.original)
                preview = rescale_frame(result, self.imgScale * 100)
                cv2.imshow('Result', preview)
                confirm = input("Are you happy with the result? [y/n] ").strip().lower()
                cv2.destroyAllWindows()
                if confirm == "y":
                    validated = True
                else:
                    answer = "auto"

        return result

    def _draw_points(self, base_image=None):
        """Draw detected corners and labels on a clean copy of the image."""
        if base_image is None:
            base_image = self.original_scaled  # fallback

        display = np.copy(base_image)

        if self.pts is None or len(self.pts) < 4:
            cv2.imshow('Proposition', display)
            return

        # Draw contour and corner markers
        cv2.drawContours(display, [self.pts.astype(np.int32)], -1, (0, 255, 0), 2)

        for i, (x, y) in enumerate(self.pts):
            label = self.labels[i]
            cv2.drawMarker(display, (int(x), int(y)), (0, 0, 255),
                        cv2.MARKER_CROSS, 8, 2)
            cv2.putText(display, label, (int(x) + 10, int(y) - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

        cv2.imshow('Proposition', display)


