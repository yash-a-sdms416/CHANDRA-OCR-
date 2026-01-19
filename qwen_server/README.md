# Qwen2.5-7B-Instruct FastAPI Server

Standalone FastAPI server for Qwen2.5 LLM inference. This server can be deployed independently and used by multiple applications.

## Features

- ✅ **FastAPI-based** - Modern, fast, production-ready API server
- ✅ **Multiple Backends** - Supports Ollama and llama.cpp
- ✅ **Simple API** - Standard `/generate` and `/health` endpoints
- ✅ **Deployment Ready** - Can be deployed on company server for shared use
- ✅ **Docker Support** - Easy containerization

## Quick Start

### Option 1: Using Ollama (Easiest)

1. **Install Ollama** (if not installed):
   ```bash
   curl -fsSL https://ollama.ai/install.sh | sh
   ```

2. **Pull Qwen model**:
   ```bash
   ollama pull qwen2.5:7b-instruct
   ```

3. **Start Ollama** (in separate terminal):
   ```bash
   ollama serve
   ```

4. **Setup Qwen Server**:
   ```bash
   cd qwen_server
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   cp .env.example .env
   # Edit .env if needed (defaults work for Ollama)
   ```

5. **Start Server**:
   ```bash
   python -m app.main
   # Or use uvicorn directly:
   uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

### Option 2: Using llama.cpp

1. **Setup llama.cpp server** separately (runs on different port)

2. **Configure**:
   ```bash
   cd qwen_server
   cp .env.example .env
   # Edit .env:
   # BACKEND_TYPE=llamacpp
   # LLAMACPP_SERVER_URL=http://localhost:8080  # Your llama.cpp server URL
   ```

3. **Start**:
   ```bash
   python -m app.main
   ```

## API Endpoints

### `POST /generate`

Generate text using the LLM.

**Request:**
```json
{
  "prompt": "Extract Name and Flat No from:\n\nName: John Doe\nFlat No: 101",
  "temperature": 0.7,
  "max_tokens": 2000,
  "stop": ["</s>", "\n\n\n"]
}
```

**Response:**
```json
{
  "text": "{\"Name\": \"John Doe\", \"Flat No\": \"101\"}"
}
```

### `GET /health`

Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "backend": "ollama",
  "model": "qwen2.5:7b-instruct",
  "version": "1.0.0"
}
```

### `GET /`

Root endpoint with API information.

## Configuration

Copy `.env.example` to `.env` and configure:

```bash
# Server
HOST=0.0.0.0
PORT=8000

# Backend (ollama or llamacpp)
BACKEND_TYPE=ollama

# Model
MODEL_NAME=qwen2.5:7b-instruct

# Ollama URL (when using Ollama)
OLLAMA_BASE_URL=http://localhost:11434
```

## Deployment

### Development

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Production

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Docker (Coming Soon)

```bash
docker build -t qwen-server .
docker run -p 8000:8000 qwen-server
```

### Systemd Service

Create `/etc/systemd/system/qwen-server.service`:

```ini
[Unit]
Description=Qwen2.5 FastAPI Server
After=network.target

[Service]
Type=simple
User=your-user
WorkingDirectory=/path/to/qwen_server
Environment="PATH=/path/to/qwen_server/venv/bin"
ExecStart=/path/to/qwen_server/venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
```

Then:
```bash
sudo systemctl enable qwen-server
sudo systemctl start qwen-server
```

## Usage from Other Applications

Once deployed, other applications can use it:

```python
import requests

response = requests.post(
    "http://your-server:8000/generate",
    json={
        "prompt": "Your prompt here",
        "temperature": 0.7,
        "max_tokens": 2000
    }
)

result = response.json()
text = result["text"]
```

## Testing

```bash
# Health check
curl http://localhost:8000/health

# Generate
curl -X POST http://localhost:8000/generate \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Hello, how are you?",
    "temperature": 0.7,
    "max_tokens": 50
  }'
```

## Project Structure

```
qwen_server/
├── app/
│   └── main.py          # FastAPI application
├── backends/
│   ├── __init__.py
│   ├── base.py          # Base backend interface
│   ├── ollama_backend.py
│   ├── llamacpp_backend.py
│   └── factory.py       # Backend factory
├── config/
│   ├── __init__.py
│   └── settings.py      # Configuration
├── .env.example
├── requirements.txt
└── README.md
```

## Troubleshooting

### "Backend not initialized"

- Check that backend is properly configured in `.env`
- For Ollama: Ensure `ollama serve` is running
- Check logs for initialization errors

### Connection errors

- Verify Ollama is running: `curl http://localhost:11434/api/tags`
- Check `OLLAMA_BASE_URL` in `.env` matches your Ollama server
- For llama.cpp: Verify `LLAMACPP_SERVER_URL` is correct

### Model not found

- For Ollama: Run `ollama pull qwen2.5:7b-instruct`
- Verify `MODEL_NAME` in `.env` matches available models

## License

Same as parent project.
