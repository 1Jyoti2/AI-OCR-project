# 📄 Smart OCR Scanner - Intelligent Document Scanner

A beautiful and powerful OCR-based document scanner that automatically detects, crops, and extracts text from uploaded images.

## ✨ Features

- 🎨 **Beautiful UI** - Modern design with gradients and cards
- 📷 **Automatic Document Detection** - Smart boundary detection and perspective correction
- 🔍 **Advanced Image Processing** - Grayscale conversion, noise removal, thresholding with OpenCV
- 📖 **Tesseract OCR Integration** - High accuracy text extraction with confidence scores
- ✏️ **Editable Text** - Modify extracted text before exporting
- 📥 **Multiple Export Formats** - Download as TXT, PDF, or CSV
- 📚 **Searchable Archive** - Store and search through all your documents
- ⚠️ **Smart Error Handling** - Automatic Tesseract detection and installation guidance

## 🛠️ Tech Stack

- **Python** - Backend logic
- **Streamlit** - Beautiful web interface
- **OpenCV** - Image processing and document detection
- **Tesseract OCR** - Text extraction engine
- **SQLite** - Document storage
- **Pandas** - Data handling
- **Pillow** - Image manipulation

## 🚀 Getting Started

### Prerequisites

1. **Python 3.8+** installed
2. **Tesseract OCR** installed (see instructions below)

### Installation

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Install Tesseract OCR**:

   **Windows**:
   - Download from: https://github.com/UB-Mannheim/tesseract/wiki
   - Run the installer (choose the latest version)
   - The app will automatically detect Tesseract in standard locations

   **macOS**:
   ```bash
   brew install tesseract
   ```

   **Linux (Ubuntu/Debian)**:
   ```bash
   sudo apt-get install tesseract-ocr
   ```

3. **Run the app**:
   ```bash
   streamlit run app.py
   ```

The app will open in your browser at `http://localhost:8501`

## 📖 How to Use

1. **Upload a Document** - Drag and drop or click to upload an image file (PNG, JPG, JPEG, BMP, TIFF)
2. **View Processing** - The app will automatically detect and crop the document
3. **Extract Text** - Click the "🔍 Extract Text" button
4. **Edit & Export** - Modify the extracted text and download in your preferred format

## 📁 Project Structure

```
OCR/
├── app.py              # Main application
├── requirements.txt    # Dependencies
├── README.md          # This file
└── documents.db       # SQLite database (auto-created)
```

## 🎯 Key Improvements in Version 2.0

- ✨ Complete UI redesign with beautiful gradients
- 🤖 Automatic Tesseract path detection on Windows
- 📊 Better confidence score calculation
- 🔄 Progress bar and enhanced user feedback
- 🗃️ Improved document archive with search
- 🎨 Card-based layout for better readability

## 📝 License

This project is open source and available for educational purposes.
