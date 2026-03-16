"""
pdf_parser.py
-------------
Extracts raw text from uploaded insurance policy documents.
Supports PDF files (via pdfplumber) and plain-text files.
"""

import io
import pdfplumber


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """
    Extract all text from a PDF provided as raw bytes.

    Parameters
    ----------
    file_bytes : bytes – the raw content of the uploaded PDF file

    Returns
    -------
    str – concatenated text from all pages
    """
    full_text = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page_num, page in enumerate(pdf.pages, start=1):
            page_text = page.extract_text()
            if page_text:
                full_text.append(f"--- Page {page_num} ---\n{page_text}")
    return "\n\n".join(full_text)


def extract_text_from_txt(file_bytes: bytes) -> str:
    """
    Decode plain-text file bytes to a string.

    Parameters
    ----------
    file_bytes : bytes

    Returns
    -------
    str
    """
    return file_bytes.decode("utf-8", errors="replace")


def extract_text(file_bytes: bytes, filename: str) -> str:
    """
    Dispatcher that selects the correct parser based on file extension.

    Parameters
    ----------
    file_bytes : bytes
    filename   : str – original filename (used to detect extension)

    Returns
    -------
    str – extracted text
    """
    lower = filename.lower()
    if lower.endswith(".pdf"):
        return extract_text_from_pdf(file_bytes)
    elif lower.endswith(".txt"):
        return extract_text_from_txt(file_bytes)
    else:
        # Try treating as text
        return extract_text_from_txt(file_bytes)


def split_into_clauses(text: str, min_length: int = 40) -> list[str]:
    """
    Split extracted document text into individual clauses / paragraphs.

    Splitting strategy
    ------------------
    1. Split on double newlines (paragraph boundaries).
    2. Discard fragments shorter than `min_length` characters
       (headers, page numbers, etc.).

    Parameters
    ----------
    text       : str – full document text
    min_length : int – minimum character count for a valid clause

    Returns
    -------
    list[str] – list of clause strings
    """
    # Normalize line endings
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Split on double-newlines
    raw_parts = text.split("\n\n")

    clauses = []
    for part in raw_parts:
        cleaned = part.strip()
        if len(cleaned) >= min_length:
            clauses.append(cleaned)

    return clauses