# Document Verification System (Chandra + Qwen2.5)

A document verification system that uses **Chandra OCR** (via Datalab API) for text extraction and **Qwen2.5-7B-Instruct** (local GGUF) for field extraction. This replaces the previous single-model approach with a two-stage pipeline for better accuracy and flexibility.

## 🏗️ Architecture

```
Document → Preprocessing → Chandra OCR (Datalab API) → Full Text → Qwen2.5-7B-Instruct → Extracted Fields → Accuracy Calculation
```

### Key Components

1. **Chandra OCR** (`core/chandra_ocr.py`): Extracts ALL text from documents
   - Uses Datalab API (`https://www.datalab.to`) - **Recommended**
   - Supports HuggingFace local mode (alternative)
   - Supports vLLM server mode (alternative)
   - Outputs markdown, JSON, or HTML with layout metadata

2. **Qwen Extractor** (`core/qwen_extractor.py`): Extracts SPECIFIC fields from OCR text
   - Runs locally on separate port (default: `http://localhost:8000`)
   - Handles automatic text chunking for large documents
   - Uses prompts to extract only required fields

3. **Document Processor** (`core/document_processor.py`): Orchestrates the pipeline
   - Preprocesses documents (token optimization, quality enhancement)
   - Calls Chandra OCR for text extraction
   - Calls Qwen extractor for field extraction
   - Returns structured extracted fields

4. **Accuracy Calculator** (`core/accuracy_calculator.py`): Calculates verification accuracy
   - Fuzzy string matching (RapidFuzz)
   - Semantic similarity (Sentence Transformers)
   - Hybrid scoring approach

## 🚀 Quick Start

### Prerequisites

- **Python 3.11+**
- **Redis** (for Celery task queue)
- **Datalab API Key** (get from [datalab.to](https://www.datalab.to))
- **Qwen2.5-7B-Instruct Server** (running locally on port 8000)

### Installation

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Create .env file
cp current_env.txt .env
# Edit .env and set:
#   - CHANDRA_API_KEY=your_datalab_api_key
#   - QWEN_SERVER_URL=http://localhost:8000
#   - BEARER_TOKEN=your_token

# 3. Start Redis (if not running)
docker run -d -p 6379:6379 --name redis redis:7-alpine

# 4. Start services (easiest way)
./start_local.sh

# Or start separately:
# Terminal 1: ./run_api.sh
# Terminal 2: ./run_celery_worker.sh
```

### Access Points

- **API Server**: `http://localhost:5002`
- **API Docs**: `http://localhost:5002/docs`
- **Web UI**: `http://localhost:5002/ui`
- **Health Check**: `http://localhost:5002/api/v1/health`

## 📋 Configuration

### Environment Variables (`.env`)

```bash
# Chandra OCR - Datalab API (REQUIRED)
CHANDRA_INFERENCE_MODE=api
CHANDRA_API_URL=https://www.datalab.to
CHANDRA_API_KEY=your_datalab_api_key_here

# Qwen2.5 Server (REQUIRED)
QWEN_SERVER_URL=http://localhost:8000
QWEN_TEMPERATURE=0.7
QWEN_MAX_TOKENS=2000
QWEN_TIMEOUT_SECONDS=120

# Celery Configuration
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/1

# API Configuration
API_HOST=0.0.0.0
API_PORT=5002
BEARER_TOKEN=your_bearer_token_here
SWAGGER_PASSWORD=reset123

# Preprocessing (per document type)
PREPROCESSING_INDEX_2=0  # 0=none, 1=token_opt, 2=quality
PREPROCESSING_NOC=1
PREPROCESSING_NO_DUES=1
```

## 🔌 API Usage

### Verify Documents

```bash
POST /api/v1/verify
Content-Type: application/json
Authorization: Bearer <token>

{
  "service_name": "PT5",
  "appNo": "SJG635YS",
  "documents": [
    {
      "download_url": "https://example.com/doc.pdf",
      "document_type": "Index 2",
      "actual_data": {
        "Document_number/ दस्त क्रमांक": "13862/2021",
        "Seller/देनारा": ["..."],
        "Buyer/घेणारा": ["..."],
        "property_address_with_gat_numbers/ पत्ता": "..."
      }
    }
  ]
}
```

**Response:**
```json
{
  "task_id": "abc123-def456-...",
  "status": "queued",
  "message": "Document verification queued"
}
```

### Get Task Result

```bash
GET /api/v1/task/{task_id}
```

## 📁 Project Structure

```
Chandra Doc Verification/
├── api/
│   ├── main.py              # FastAPI application entry point
│   ├── middleware.py        # API token authentication
│   ├── models/
│   │   └── schemas.py       # Pydantic request/response models
│   └── routes/
│       ├── verification.py  # Verification endpoints
│       └── tasks.py         # Celery task definitions
├── config/
│   ├── settings.py          # Configuration management
│   └── document_types.py   # Document type registry
├── core/
│   ├── chandra_ocr.py       # Chandra OCR interface (Datalab API)
│   ├── qwen_extractor.py   # Qwen2.5 field extractor
│   ├── document_processor.py  # Main processing pipeline
│   ├── accuracy_calculator.py  # Accuracy calculation
│   ├── preprocessing.py    # Image preprocessing pipeline
│   ├── service_registry.py # Service registry
│   └── celery.py           # Celery configuration
├── prompts/                 # Prompt templates per document type
│   ├── Index 2.md
│   ├── NOC.md
│   └── No Dues.md
├── ui_html/                # Web UI for testing
├── start_local.sh          # Start both API and Celery worker
├── run_api.sh              # Start API server only
├── run_celery_worker.sh    # Start Celery worker only
├── docker-compose.yml      # Docker Compose configuration
├── redis.conf              # Redis configuration
└── requirements.txt        # Python dependencies
```

## 🔧 Adding New Document Types

1. **Add document type** in `config/document_types.py`:
   ```python
   DOCUMENT_TYPES = {
       "Your Document Type": {
           "fields": ["field1", "field2", ...],
           "prompt_file": "Your Document Type.md"
       }
   }
   ```

2. **Create prompt file** in `prompts/Your Document Type.md`:
   ```markdown
   Extract the following fields from the document:
   - field1: Description
   - field2: Description
   ...
   ```

3. **Configure preprocessing** in `.env` (optional):
   ```bash
   PREPROCESSING_YOUR_DOCUMENT_TYPE=1  # 0, 1, or 2
   ```

The system automatically picks up new document types!

## 🔄 Processing Flow

1. **Document Submission**: API receives verification request
2. **Task Queuing**: Request queued to Celery for async processing
3. **Document Download**: File downloaded from URL
4. **Preprocessing** (optional): Image optimization based on document type
5. **Chandra OCR**: Text extraction via Datalab API
6. **Qwen Extraction**: Field extraction from OCR text using prompt
7. **Accuracy Calculation**: Compare extracted vs actual data
8. **Result Delivery**: Via webhook (or manual retrieval)

## 🛠️ Development

### Running Locally

```bash
# Option 1: Use start script (recommended)
./start_local.sh

# Option 2: Manual start
./run_api.sh              # Terminal 1
./run_celery_worker.sh    # Terminal 2
```

### Testing

```bash
# Health check
curl http://localhost:5002/api/v1/health

# Test via UI
open http://localhost:5002/ui
```

### Logs

```bash
# API logs (if using start_local.sh)
tail -f /tmp/api.log

# Celery logs (if using start_local.sh)
tail -f /tmp/celery.log
```

## 📝 Notes

- **Chandra extracts ALL text** - No prompt support, extracts everything
- **Qwen extracts SPECIFIC fields** - Uses prompts to extract only required fields
- **Large documents** are automatically chunked for Qwen processing
- **Same API structure** as original system for backward compatibility
- **Modular design** allows easy expansion for new document types and services

## 🔗 References

- [Chandra OCR Documentation](https://github.com/datalab-to/chandra)
- [Datalab API Documentation](https://documentation.datalab.to/)
- [Qwen2.5 Model](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct)
