"""
MarkItDown microservice for extracting text from documents
"""
import re
import tempfile
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

import httpx
from fastapi import FastAPI, File, Form, UploadFile, HTTPException
from fastapi.responses import JSONResponse
from markitdown import MarkItDown

app = FastAPI(title="MarkItDown Bunker", version="1.0.0")
md = MarkItDown()


def check_text_quality(text: str) -> dict:
    """Check extracted text quality. Returns is_success and is_readable flags."""
    if not text or not text.strip():
        return {"is_success": False, "is_readable": False}
    
    cleaned = text.strip()
    
    if len(cleaned) < 10:
        return {"is_success": True, "is_readable": False}
    
    # Count normal chars: cyrillic + latin + digits + punctuation
    normal_chars = len(re.findall(r'[a-zA-Zа-яА-ЯёЁ0-9\s\.,!?\-:;()\[\]{}"\'/\\@#$%&*+=<>№]', cleaned))
    total_chars = len(cleaned)
    
    ratio = normal_chars / total_chars if total_chars > 0 else 0
    is_readable = ratio >= 0.7
    
    return {"is_success": True, "is_readable": is_readable}


def get_filename_from_url(url: str) -> str:
    """Extract filename from URL"""
    parsed = urlparse(url)
    path = parsed.path
    return Path(path).name or "document"


async def download_file(url: str) -> tuple[bytes, str]:
    """Download file from URL. Returns (content, filename)."""
    async with httpx.AsyncClient(follow_redirects=True, timeout=60.0) as client:
        response = await client.get(url)
        response.raise_for_status()
        filename = get_filename_from_url(url)
        return response.content, filename


async def process_document(content: bytes, filename: str) -> dict:
    """Process document and return result."""
    suffix = Path(filename).suffix.lower() or ".bin"
    tmp_path = None
    
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(content)
            tmp_path = tmp.name
        
        result = md.convert(tmp_path)
        text = result.text_content or ""
        quality = check_text_quality(text)
        
        return {
            "markdown": text,
            "is_success": quality["is_success"],
            "is_readable": quality["is_readable"],
            "filename": filename
        }
        
    except Exception as e:
        return {
            "markdown": "",
            "is_success": False,
            "is_readable": False,
            "filename": filename,
            "error": str(e)
        }
    finally:
        if tmp_path:
            Path(tmp_path).unlink(missing_ok=True)


@app.post("/convert")
async def convert_document(
    file: Optional[UploadFile] = File(None),
    url: Optional[str] = Form(None)
):
    """
    Convert document to Markdown.
    
    Provide either 'file' (upload) or 'url' (remote file), not both.
    
    Supported formats: PDF, DOCX, XLSX, PPTX, HTML, CSV, TXT, etc.
    """
    # Validate input
    if file and url:
        raise HTTPException(status_code=400, detail="Provide either file or url, not both")
    
    if not file and not url:
        raise HTTPException(status_code=400, detail="Provide file or url")
    
    # Process file upload
    if file:
        if not file.filename:
            raise HTTPException(status_code=400, detail="Filename is required")
        content = await file.read()
        result = await process_document(content, file.filename)
        return JSONResponse(result)
    
    # Process URL
    try:
        content, filename = await download_file(url)
        result = await process_document(content, filename)
        return JSONResponse(result)
    except httpx.HTTPError as e:
        return JSONResponse({
            "markdown": "",
            "is_success": False,
            "is_readable": False,
            "filename": get_filename_from_url(url),
            "error": f"Failed to download: {str(e)}"
        })


@app.get("/health")
async def health():
    """Health check"""
    return {"status": "ok"}
