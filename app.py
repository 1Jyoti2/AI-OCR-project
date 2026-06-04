import streamlit as st
import cv2
import numpy as np
from PIL import Image
import pytesseract
import pandas as pd
import sqlite3
from datetime import datetime
import io
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import os
import platform

st.set_page_config(
    page_title="Smart OCR Scanner",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
    <style>
    .main {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    }
    .stButton>button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border-radius: 10px;
        padding: 10px 24px;
        border: none;
        font-weight: bold;
    }
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 5px 15px rgba(102, 126, 234, 0.4);
    }
    .upload-box {
        border: 2px dashed #667eea;
        border-radius: 15px;
        padding: 40px;
        background: rgba(255, 255, 255, 0.05);
    }
    .title-text {
        font-size: 2.5rem;
        font-weight: bold;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .card {
        background: white;
        border-radius: 15px;
        padding: 25px;
        box-shadow: 0 10px 40px rgba(0,0,0,0.1);
    }
    </style>
""", unsafe_allow_html=True)

def setup_tesseract():
    system = platform.system()
    if system == "Windows":
        possible_paths = [
            r'C:\Program Files\Tesseract-OCR\tesseract.exe',
            r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
            r'C:\Users\%USERNAME%\AppData\Local\Programs\Tesseract-OCR\tesseract.exe'
        ]
        for path in possible_paths:
            expanded_path = os.path.expandvars(path)
            if os.path.exists(expanded_path):
                pytesseract.pytesseract.tesseract_cmd = expanded_path
                return True, expanded_path
        return False, "Tesseract not found in standard locations"
    return True, "Tesseract should be in PATH"

def preprocess_image(image):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edged = cv2.Canny(blurred, 50, 150)
    return edged, gray

def get_document_contours(edged):
    contours, _ = cv2.findContours(edged.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    contours = sorted(contours, key=cv2.contourArea, reverse=True)[:5]
    screen_cnt = None
    for c in contours:
        peri = cv2.arcLength(c, True)
        approx = cv2.approxPolyDP(c, 0.02 * peri, True)
        if len(approx) == 4:
            screen_cnt = approx
            break
    return screen_cnt

def four_point_transform(image, pts):
    rect = np.zeros((4, 2), dtype="float32")
    s = pts.sum(axis=1)
    rect[0] = pts[np.argmin(s)]
    rect[2] = pts[np.argmax(s)]
    diff = np.diff(pts, axis=1)
    rect[1] = pts[np.argmin(diff)]
    rect[3] = pts[np.argmax(diff)]
    (tl, tr, br, bl) = rect
    widthA = np.sqrt(((br[0] - bl[0]) ** 2) + ((br[1] - bl[1]) ** 2))
    widthB = np.sqrt(((tr[0] - tl[0]) ** 2) + ((tr[1] - tl[1]) ** 2))
    maxWidth = max(int(widthA), int(widthB))
    heightA = np.sqrt(((tr[0] - br[0]) ** 2) + ((tr[1] - br[1]) ** 2))
    heightB = np.sqrt(((tl[0] - bl[0]) ** 2) + ((tl[1] - bl[1]) ** 2))
    maxHeight = max(int(heightA), int(heightB))
    dst = np.array([
        [0, 0],
        [maxWidth - 1, 0],
        [maxWidth - 1, maxHeight - 1],
        [0, maxHeight - 1]], dtype="float32")
    M = cv2.getPerspectiveTransform(rect, dst)
    warped = cv2.warpPerspective(image, M, (maxWidth, maxHeight))
    return warped

def extract_text(image):
    try:
        custom_config = r'--oem 3 --psm 11'
        text = pytesseract.image_to_string(image, config=custom_config)
        data = pytesseract.image_to_data(image, config=custom_config, output_type=pytesseract.Output.DICT)
        confidences = []
        for i in range(len(data['text'])):
            if int(data['conf'][i]) > 0:
                confidences.append(int(data['conf'][i]))
        avg_confidence = np.mean(confidences) if confidences else 0
        return text, avg_confidence
    except Exception as e:
        return f"Error: {str(e)}", 0

def save_to_db(filename, text, confidence):
    conn = sqlite3.connect('documents.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS documents
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  filename TEXT,
                  text TEXT,
                  confidence REAL,
                  timestamp DATETIME)''')
    c.execute('INSERT INTO documents (filename, text, confidence, timestamp) VALUES (?, ?, ?, ?)',
              (filename, text, confidence, datetime.now()))
    conn.commit()
    conn.close()

def create_pdf(text):
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    c.setFont("Helvetica", 10)
    y = 750
    for line in text.split('\n'):
        if y < 50:
            c.showPage()
            y = 750
            c.setFont("Helvetica", 10)
        c.drawString(100, y, line)
        y -= 15
    c.save()
    buffer.seek(0)
    return buffer

def create_csv(text):
    df = pd.DataFrame({'text': [text]})
    buffer = io.BytesIO()
    df.to_csv(buffer, index=False, encoding='utf-8')
    buffer.seek(0)
    return buffer

def main():
    st.sidebar.markdown("# 📄 Smart OCR Scanner")
    st.sidebar.markdown("---")
    menu = ["📤 Upload Document", "📚 Document Archive", "ℹ️ About"]
    choice = st.sidebar.radio("Menu", menu)
    
    tess_status, tess_msg = setup_tesseract()
    
    if not tess_status:
        st.error(f"⚠️ {tess_msg}")
        st.info("Please install Tesseract OCR: https://github.com/UB-Mannheim/tesseract/wiki")
    
    if choice == "📤 Upload Document":
        st.markdown('<p class="title-text">📄 Upload Your Document</p>', unsafe_allow_html=True)
        st.markdown("---")
        
        uploaded_file = st.file_uploader(
            "📁 Choose an image file", 
            type=["png", "jpg", "jpeg", "bmp", "tiff"],
            help="Supported formats: PNG, JPG, JPEG, BMP, TIFF"
        )
        
        if uploaded_file is not None:
            image = Image.open(uploaded_file)
            
            col1, col2 = st.columns(2)
            with col1:
                st.markdown('<div class="card">', unsafe_allow_html=True)
                st.subheader("📷 Original Document")
                st.image(image, use_container_width=True)
                st.markdown('</div>', unsafe_allow_html=True)
            
            image_np = np.array(image.convert('RGB'))
            image_bgr = cv2.cvtColor(image_np, cv2.COLOR_RGB2BGR)
            
            edged, gray = preprocess_image(image_bgr)
            screen_cnt = get_document_contours(edged)
            
            ocr_image = None
            if screen_cnt is not None:
                warped = four_point_transform(image_bgr, screen_cnt.reshape(4, 2))
                warped_gray = cv2.cvtColor(warped, cv2.COLOR_BGR2GRAY)
                warped_processed = cv2.adaptiveThreshold(warped_gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2)
                ocr_image = warped_processed
                with col2:
                    st.markdown('<div class="card">', unsafe_allow_html=True)
                    st.subheader("✨ Processed Document")
                    st.success("✅ Document detected and cropped successfully!")
                    st.image(warped_processed, use_container_width=True)
                    st.markdown('</div>', unsafe_allow_html=True)
            else:
                ocr_image = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
                ocr_image = cv2.adaptiveThreshold(ocr_image, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2)
                with col2:
                    st.markdown('<div class="card">', unsafe_allow_html=True)
                    st.subheader("✨ Processed Document")
                    st.warning("⚠️ Could not detect document boundaries. Using enhanced image.")
                    st.image(ocr_image, use_container_width=True)
                    st.markdown('</div>', unsafe_allow_html=True)
            
            st.markdown("---")
            
            if st.button("🔍 Extract Text", key="extract_btn", type="primary"):
                if not tess_status:
                    st.error("❌ Tesseract OCR is not installed or not found!")
                else:
                    with st.spinner("📖 Extracting text from document... Please wait..."):
                        progress_bar = st.progress(0)
                        for i in range(100):
                            progress_bar.progress(i + 1)
                        text, confidence = extract_text(ocr_image)
                        st.session_state['extracted_text'] = text
                        st.session_state['confidence'] = confidence
                        save_to_db(uploaded_file.name, text, confidence)
                    st.success("✅ Text extracted successfully!")
            
            if 'extracted_text' in st.session_state:
                st.markdown("---")
                st.markdown('<div class="card">', unsafe_allow_html=True)
                st.subheader("📝 Extracted Text")
                
                col_conf, col_empty = st.columns([1, 3])
                with col_conf:
                    st.metric("Confidence Score", f"{st.session_state['confidence']:.1f}%")
                
                edited_text = st.text_area(
                    "Edit your text below:", 
                    st.session_state['extracted_text'], 
                    height=300,
                    key='text_area'
                )
                st.session_state['extracted_text'] = edited_text
                
                st.markdown("---")
                st.subheader("📥 Export Options")
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.download_button(
                        "📄 Download TXT", 
                        st.session_state['extracted_text'], 
                        file_name=f"extracted_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
                    )
                
                with col2:
                    pdf_buffer = create_pdf(st.session_state['extracted_text'])
                    st.download_button(
                        "📑 Download PDF", 
                        pdf_buffer, 
                        file_name=f"extracted_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
                        mime="application/pdf"
                    )
                
                with col3:
                    csv_buffer = create_csv(st.session_state['extracted_text'])
                    st.download_button(
                        "📊 Download CSV", 
                        csv_buffer, 
                        file_name=f"extracted_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                        mime="text/csv"
                    )
                st.markdown('</div>', unsafe_allow_html=True)
    
    elif choice == "📚 Document Archive":
        st.markdown('<p class="title-text">📚 Document Archive</p>', unsafe_allow_html=True)
        st.markdown("---")
        
        conn = sqlite3.connect('documents.db')
        df = pd.read_sql_query("SELECT * FROM documents ORDER BY timestamp DESC", conn)
        conn.close()
        
        if not df.empty:
            search_term = st.text_input("🔍 Search in documents...", placeholder="Type to search...")
            
            if search_term:
                filtered = df[df['text'].str.contains(search_term, case=False, na=False)]
                st.info(f"Found {len(filtered)} documents matching '{search_term}'")
                display_df = filtered
            else:
                display_df = df
            
            st.markdown('<div class="card">', unsafe_allow_html=True)
            display_df['timestamp'] = pd.to_datetime(display_df['timestamp']).dt.strftime('%Y-%m-%d %H:%M:%S')
            st.dataframe(display_df, use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)
        else:
            st.info("📭 No documents in archive yet. Upload your first document!")
    
    elif choice == "ℹ️ About":
        st.markdown('<p class="title-text">ℹ️ About Smart OCR Scanner</p>', unsafe_allow_html=True)
        st.markdown("---")
        
        col1, col2 = st.columns([1, 1])
        with col1:
            st.markdown('<div class="card">', unsafe_allow_html=True)
            st.subheader("🚀 Features")
            st.write("""
            - ✅ Automatic document boundary detection & cropping
            - ✅ Advanced image preprocessing with OpenCV
            - ✅ OCR text extraction with Tesseract
            - ✅ Editable text output
            - ✅ Export to TXT, PDF, and CSV
            - ✅ Confidence score display
            - ✅ Searchable document archive
            """)
            st.markdown('</div>', unsafe_allow_html=True)
        
        with col2:
            st.markdown('<div class="card">', unsafe_allow_html=True)
            st.subheader("🛠️ Tech Stack")
            st.write("""
            - 🐍 Python
            - 🎨 Streamlit
            - 👁️ OpenCV
            - 📖 Tesseract OCR
            - 💾 SQLite
            - 🐼 Pandas
            - 🖼️ Pillow
            """)
            st.markdown('</div>', unsafe_allow_html=True)

if __name__ == "__main__":
    main()
