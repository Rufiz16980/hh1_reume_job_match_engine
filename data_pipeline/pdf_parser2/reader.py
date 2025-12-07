import re
import logging
from pathlib import Path
from PIL import Image
from pytesseract import image_to_string
import pdfplumber
import docx2txt


class ResumeReader:
    """
    Utility class for extracting and cleaning text from resume files.
    Supports PDF (with OCR fallback), DOCX, and image formats.
    """

    def __init__(self):
        # Use the same logger as run_parser
        self.logger = logging.getLogger("resume_parser")

    # ------------------------------------------------------------
    # TEXT CLEANING
    # ------------------------------------------------------------
    def clean_text(self, raw_text: str) -> str:
        """Remove special symbols, redundant whitespace, and artifacts."""
        text = raw_text
        text = re.sub(r"\r", "\n", text)
        text = re.sub(r"\n+", "\n", text)
        text = text.replace("\t", " ")
        text = re.sub(r"\uf0b7", " ", text)
        text = re.sub(r"\(cid:\d{0,3}\)", " ", text)
        text = re.sub(r"[^\x00-\x7F]+", " ", text)  # remove non-ascii
        text = re.sub(r"•", " ", text)
        text = re.sub(r"\s{2,}", " ", text)
        return text.strip()

    # ------------------------------------------------------------
    # IMAGE READER (OCR)
    # ------------------------------------------------------------
    def read_image(self, path_file: str):
        """Extract text from image files using Tesseract OCR."""
        try:
            self.logger.info(f"[IMAGE] Running OCR on {path_file}")
            raw_text = image_to_string(Image.open(path_file))
        except Exception as e:
            self.logger.error(f"[IMAGE] Failed to read image file: {path_file} | {e}")
            return []
        clean_text = self.clean_text(raw_text)
        lines = [line.strip() for line in clean_text.splitlines() if line.strip()]
        self.logger.debug(f"[IMAGE] Extracted {len(lines)} lines via OCR.")
        return lines

    # ------------------------------------------------------------
    # PDF READER (WITH OCR FALLBACK)
    # ------------------------------------------------------------
    def read_pdf(self, path_file: str):
        """Extract text from PDF using pdfplumber; OCR fallback for scanned PDFs."""
        raw_text = ""
        try:
            self.logger.info(f"[PDF] Reading PDF: {path_file}")
            with pdfplumber.open(path_file) as pdf:
                for page_num, page in enumerate(pdf.pages, start=1):
                    text = page.extract_text()
                    if text:
                        raw_text += text + "\n"
                    else:
                        self.logger.debug(f"[PDF] No text found on page {page_num}")
        except Exception as e:
            self.logger.error(f"[PDF] Failed to open or read PDF: {path_file} | {e}")
            return []

        # Fallback: OCR if no text layer
        if not raw_text.strip():
            self.logger.warning(f"[PDF] No text layer detected in {path_file} — using OCR fallback.")
            return self.read_image(path_file)

        clean_text = self.clean_text(raw_text)
        lines = [line.strip() for line in clean_text.splitlines() if line.strip()]
        self.logger.debug(f"[PDF] Extracted {len(lines)} text lines.")
        return lines

    # ------------------------------------------------------------
    # DOCX READER
    # ------------------------------------------------------------
    def read_docx(self, path_file: str):
        """Extract text from Word (.docx) files."""
        try:
            self.logger.info(f"[DOCX] Reading Word document: {path_file}")
            raw_text = docx2txt.process(path_file)
        except Exception as e:
            self.logger.error(f"[DOCX] Failed to read DOCX: {path_file} | {e}")
            return []
        clean_text = self.clean_text(raw_text)
        lines = [line.strip() for line in clean_text.splitlines() if line.strip()]
        self.logger.debug(f"[DOCX] Extracted {len(lines)} lines from DOCX.")
        return lines

    # ------------------------------------------------------------
    # UNIVERSAL ENTRY POINT
    # ------------------------------------------------------------
    def read(self, path_file: str):
        """Automatically detect file type and extract text lines."""
        path_file = str(path_file)
        ext = Path(path_file).suffix.lower()

        self.logger.info(f"[READER] Processing file: {path_file}")

        if ext == ".pdf":
            return self.read_pdf(path_file)
        elif ext in [".jpg", ".jpeg", ".png"]:
            return self.read_image(path_file)
        elif ext == ".docx":
            return self.read_docx(path_file)
        else:
            self.logger.warning(f"[READER] Unsupported file format: {ext}")
            return []
