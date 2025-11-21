# PDF Scanner

A lightweight Python tool that lets you **scan a physical document from a photo** (like a mobile scan) and **convert it into a flattened, cropped PDF** automatically.  
It uses **OpenCV** for edge detection, **NumPy** for matrix operations, and **Pillow** for PDF export.

---

## Features

- ✅ Automatic document detection and cropping
- ✅ Perspective correction (flat “scanned” look)
- ✅ Manual corner selection fallback if auto-detect fails
- ✅ Works with **A4** and custom ratios
- ✅ Offline only — no cloud, no data leaves your machine
- ✅ Windows / macOS / Linux

---

## Requirements

- Python 3.8 or newer
- Dependencies listed in `requirements.txt`

---

## Setup Instructions

### 1. Clone the repository

```bash
git clone https://github.com/hemantramphul/pdfscanner.git
cd pdfscanner
```

Or simply copy all files into a folder named `pdfscanner`.

---

### 2. Create and activate a virtual environment

#### Windows
```bash
python -m venv .venv
.\.venv\Scripts\activate
```

#### macOS / Linux
```bash
python3 -m venv .venv
source .venv/bin/activate
```

---

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

Otherwise, manually install them:

```bash
pip install opencv-python pillow numpy
```

---

### 4. Usage

To process an image and save it as a PDF:

```bash
python main.py ./photos/20210424_184347.jpg ./output.pdf
```

or simply:

```bash
python main.py my_photo.jpg result.pdf
```

---

## How it works

1. The program loads the input image using OpenCV.
2. It tries to automatically detect the document boundaries.
3. If detection fails, you can press `n` to manually click the 4 corners:

   - Bottom right
   - Top right
   - Top left
   - Bottom left

4. The tool applies a **perspective warp** to flatten the document.
5. The result is displayed for confirmation before exporting to PDF.

---

## License

Made by [Hemant Ramphul](https://www.linkedin.com/in/hemantramphul/)

MIT License — feel free to modify and reuse.
