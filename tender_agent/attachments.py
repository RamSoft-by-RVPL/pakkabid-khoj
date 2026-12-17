"""The buyer's separate terms file, when one has been saved beside the bid: turn it into text.

The file is a typed PDF, a scan, or a Word file, so the text comes from the PDF's own text layer
or from textutil, and every page records which. Khoj neither downloads these files nor runs OCR
(Tesseract is a neural network, and Param 2 Embedding is the only model allowed): a scanned page is unread.
"""
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
STORE = ROOT / "data" / "atc_files"
MIN_CHARS = 200  # a page with less text than this is treated as a scan


def links(pdf_path):
    """URLs of the buyer's uploaded terms files, in the order they appear in the bid PDF."""
    out = []
    for page in pymupdf.open(pdf_path):
        for link in page.get_links():
            uri = link.get("uri") or ""
            if "fileDownloadPath=" in uri and uri not in out:
                out.append(uri)
    return out


def stored(bid_file):
    """Fetched attachment files for a bid PDF name such as GEM-2026-B-8333684.pdf."""
    return sorted(p for p in STORE.glob(Path(bid_file).stem + "-atc*.pdf") if p.is_file())


def _kind(path):
    head = path.read_bytes()[:8]
    if head.startswith(b"%PDF-"):
        return "pdf"
    return "office" if head[:2] == b"PK" or head[:4] == b"\xd0\xcf\x11\xe0" else "other"


def pages(path):
    """[{"page", "text", "method"}] for one attachment; method is text, ocr, textutil or unread.
    Cached beside the file."""
    path = Path(path)
    cache = path.with_suffix(".json")
    # keyed on the file's size, not its date: a git checkout resets every date
    if cache.exists():
        saved = json.loads(cache.read_text())
        if isinstance(saved, dict) and saved.get("size") == path.stat().st_size:
            return saved["pages"]
    out, kind = [], _kind(path)
    if kind == "pdf":
        for n, page in enumerate(pymupdf.open(path), 1):
            text, method = page.get_text(), "text"
            if len(text.strip()) < MIN_CHARS:
                method = "unread"
            out.append({"page": n, "text": text, "method": method})
    elif kind == "office":
        # textutil picks the format from the extension, and GeM names every upload .pdf
        with tempfile.TemporaryDirectory() as tmp:
            ext = ".docx" if path.read_bytes()[:2] == b"PK" else ".doc"
            copy = Path(tmp) / ("a" + ext)
            shutil.copy(path, copy)
            done = subprocess.run(["/usr/bin/textutil", "-convert", "txt", "-stdout", str(copy)],
                                  capture_output=True, text=True)
        text = done.stdout if done.returncode == 0 else ""
        out.append({"page": 1, "text": text, "method": "textutil" if len(text.strip()) >= MIN_CHARS else "unread"})
    else:
        out.append({"page": 1, "text": "", "method": "unread"})
    cache.write_text(json.dumps({"size": path.stat().st_size, "pages": out}, ensure_ascii=False))
    return out


def clauses(bid_file):
    """The stored attachments of a bid as clause-shaped items for the ATC reader, plus how each file was read.

    Returns (items, files): items are {"n", "heading", "text", "page": None, "file", "file_page"};
    files are {"file", "pages", "read", "ocr", "unread"}.
    """
    items, files = [], []
    for path in stored(bid_file):
        pp = pages(path)
        files.append({"file": path.name, "pages": len(pp),
                      "read": sum(p["method"] in ("text", "textutil") for p in pp),
                      "ocr": sum(p["method"] == "ocr" for p in pp),
                      "unread": sum(p["method"] == "unread" for p in pp)})
        for p in pp:
            if p["method"] == "unread":
                continue
            # paragraphs keep a rule from matching across unrelated lines of a long file
            for n, para in enumerate(re.split(r"\n\s*\n|\n(?=\s*(?:\d{1,2}[.)]|\([a-z]\)|[ivx]+[.)])\s)", p["text"]), 1):
                para = re.sub(r"\s+", " ", para).strip()
                if len(para) > 25:
                    items.append({"n": n, "heading": "", "text": para, "page": None,
                                  "file": path.name, "file_page": p["page"], "method": p["method"]})
    return items, files

