"""Text-only imports. Never save uploaded bytes or follow document links."""

from io import BytesIO
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

from defusedxml import ElementTree as xml

LIMIT = 2 * 1024 * 1024
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MIMES = {
    ".txt": "text/plain",
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


class InvalidDocument(ValueError):
    pass


def docx_text(raw):
    if not raw.startswith(b"PK\x03\x04"):
        raise InvalidDocument("This file is not a DOCX document.")
    with ZipFile(BytesIO(raw)) as archive:
        entries = archive.infolist()
        if len(entries) > 300 or sum(i.file_size for i in entries) > 12 * 1024**2:
            raise InvalidDocument("This DOCX is too large when unpacked.")
        seen = set()
        for item in entries:
            path = PurePosixPath(item.filename)
            name = item.filename.lower()
            if (item.flag_bits & 1 or item.compress_type not in (ZIP_STORED, ZIP_DEFLATED)
                    or item.file_size > max(1024, item.compress_size) * 150
                    or path.is_absolute() or ".." in path.parts or "\\" in name or name in seen
                    or name.endswith((".bin", ".exe", ".dll")) or "/embeddings/" in name):
                raise InvalidDocument("Encrypted, embedded or unsafe DOCX content is unsupported.")
            seen.add(name)
        types = xml.fromstring(archive.read("[Content_Types].xml"), forbid_dtd=True)
        mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"
        if not any(node.get("PartName") == "/word/document.xml" and node.get("ContentType") == mime
                   for node in types):
            raise InvalidDocument("Choose a standard, macro-free Word document.")
        if archive.getinfo("word/document.xml").file_size > 3 * 1024**2:
            raise InvalidDocument("This Word document contains too much XML.")
        root = xml.fromstring(archive.read("word/document.xml"), forbid_dtd=True)
        if root.tag != W + "document":
            raise InvalidDocument("Invalid Word document structure.")
        # Read only paragraph runs in the main document, including tables.
        parts = []
        for node in root.iter():
            if node.tag == W + "p":
                parts.append("\n")
            elif node.tag == W + "t":
                parts.append(node.text or "")
            elif node.tag in (W + "br", W + "tab", W + "cr"):
                parts.append(" ")
        return "".join(parts)


def pdf_text(raw):
    if not raw.startswith(b"%PDF-") or b"%%EOF" not in raw[-1024:]:
        raise InvalidDocument("Invalid or incomplete PDF.")
    # PDFium is not thread safe. Each import gets a short-lived worker with
    # a minimal environment and no access to the parent process's API settings.
    env = {k: v for k, v in os.environ.items() if k.upper() in
           ("SYSTEMROOT", "WINDIR", "TEMP", "TMP", "LANG", "PATH")}
    proc = subprocess.run([sys.executable, "-I", str(Path(__file__).with_name("pdf_reader.py"))],
                          env=env, input=raw, capture_output=True, timeout=12, check=False)
    if proc.returncode:
        raise InvalidDocument("Use a readable, unencrypted PDF of up to 20 pages and 8,000 characters.")
    return proc.stdout.decode("utf-8")


def read_upload(upload):
    ext = Path(upload.filename or "").suffix.lower()
    if ext not in MIMES or upload.mimetype not in (MIMES[ext], "application/octet-stream", ""):
        raise InvalidDocument("Choose a TXT, PDF or DOCX with the correct file type.")
    raw = upload.stream.read(LIMIT + 1)
    if not raw or len(raw) > LIMIT:
        raise InvalidDocument("Choose a nonempty file up to 2 MB.")
    try:
        if ext == ".txt":
            if raw.startswith((b"%PDF-", b"PK\x03\x04")):
                raise InvalidDocument("Choose a UTF-8 plain-text file.")
            text = raw.decode("utf-8-sig")
        else:
            text = pdf_text(raw) if ext == ".pdf" else docx_text(raw)
    except InvalidDocument:
        raise
    except subprocess.TimeoutExpired:
        raise InvalidDocument("Reading the PDF timed out. Paste its text instead.") from None
    except Exception:
        raise InvalidDocument("Could not read this file. Check the format or paste the text.") from None
    if any(ord(c) < 32 and c not in "\n\r\t" for c in text):
        raise InvalidDocument("Binary content is not allowed.")
    text = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    if len(text) < 3:
        raise InvalidDocument("No readable text found. Scans need OCR before importing.")
    if len(text) > 8000:
        raise InvalidDocument("The document exceeds 8,000 characters. Paste a shorter excerpt.")
    return text
