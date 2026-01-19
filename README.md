# MarkItDown Bunker

Microservice for extracting text from documents to Markdown. Wrapper over [microsoft/markitdown](https://github.com/microsoft/markitdown).

## Architecture
```mermaid
flowchart LR
    subgraph Service["MarkItDown Bunker / API"]
        API["POST /convert"]
    end

    subgraph Input["Request / Input"]
        direction TB
        FILE["📄 file (binary)"]
        OR{OR}
        URL["🔗 url (string)"]
        
        FILE --- OR --- URL
    end

    subgraph Output["Response / JSON"]
        direction TB
        MARKDOWN["📝 markdown (string/md)"]
        IS_SUCCESS["✅ is_success (boolean)"]
        IS_READABLE["👁️ is_readable (boolean)"]
        ERROR["❌ error (string/null)"]

        MARKDOWN ~~~ IS_SUCCESS ~~~ IS_READABLE ~~~ ERROR
    end

    subgraph Clients["Clients"]
        direction TB
        WEB["🌐 Web App"]
        MOB["📱 Mobile App"]
        DESK["🖥️ Desktop App"]
        TG["🤖 Telegram Bot"]
      
        WEB ~~~ MOB ~~~ DESK ~~~ TG
    end

    Clients --> Input
    Input --> API
    API --> Output
    Output --> Clients
```

## Purpose

- Web apps / Mobile apps / Desktop apps / Telegram bots upload document → get MD text
- Cyrillic support (UTF-8)
- Detects garbage text (OCR artifacts, images without text)

## Requirements

- Docker
- Python 3.10+ (3.12 in Dockerfile)

## Supported Formats

PDF, DOCX, XLSX, PPTX, HTML, CSV, TXT, JSON, XML

## Run

```bash
docker build -t markitdown-bunker .
docker run -d --name markitdown-bunker -p 8000:8000 markitdown-bunker
```

## API

### POST /convert

Upload file or provide URL.

**File upload:**
```bash
curl -X POST -F "file=@document.docx" http://localhost:8000/convert
```

**URL:**
```bash
curl -X POST -F "url=https://example.com/document.pdf" http://localhost:8000/convert
```

**Response:**

```json
{
  "markdown": "# Title\n\nText...",
  "is_success": true,
  "is_readable": true,
  "filename": "document.docx"
}
```

| Field | Description |
|-------|-------------|
| `markdown` | Extracted text in MD format |
| `is_success` | `true` — text extracted, `false` — empty or error |
| `is_readable` | `true` — text is readable, `false` — garbage/unreadable |
| `error` | Error message (only when `is_success: false`) |

### GET /health

```bash
curl http://localhost:8000/health
```

## Limitations

- PDF without OCR layer → empty result
- Images → `is_success: true`, `is_readable: false`
- No built-in OCR (requires Azure Document Intelligence)
