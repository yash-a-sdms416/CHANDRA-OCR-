# Complete Local Setup Guide - Document Verification System

A comprehensive guide to run the Document Verification System locally on your machine. This guide assumes no prior knowledge of the project.

## 📋 Table of Contents

1. [What is This Project?](#what-is-this-project)
2. [Prerequisites](#prerequisites)
3. [Step-by-Step Installation](#step-by-step-installation)
4. [Configuration](#configuration)
5. [Starting Services](#starting-services)
6. [Testing the System](#testing-the-system)
7. [Troubleshooting](#troubleshooting)

---

## What is This Project?

The **Document Verification System** is an AI-powered application that:

1. **Extracts text** from documents (PDFs, images) using Chandra OCR (via Datalab API)
2. **Extracts specific fields** from the extracted text using Qwen2.5-7B-Instruct (local LLM)
3. **Calculates accuracy** by comparing extracted fields with actual expected values
4. **Provides a web UI** for easy document submission and result viewing

### Architecture Overview

```
Document → Preprocessing → Chandra OCR (Datalab API) → Full Text → Qwen2.5-7B-Instruct → Extracted Fields → Accuracy Calculation
```

### System Components

- **Main API Server** (FastAPI) - Runs on port 5002
- **Qwen2.5 Server** (FastAPI) - Runs on port 8000
- **Redis** - Task queue (Celery broker) - Runs on port 6379
- **Celery Worker** - Background task processor

---

## Prerequisites

Before starting, ensure you have:

### Required Software

- **Python 3.11 or higher**

  ```bash
  python3 --version  # Should show Python 3.11+
  ```
- **Docker** (for Redis)

  ```bash
  docker --version  # Should show Docker version
  ```

  **Alternative**: Install Redis directly (see [Redis Installation](#redis-alternative-installation))
- **Ollama** (for running Qwen2.5 model)

  - Download from: https://ollama.ai
  - Install according to your OS instructions

### Required Accounts/Keys

- **Datalab API Key**
  - Get from: https://www.datalab.to
  - Sign up for an account and generate an API key
  - Keep this key safe - you'll need it in the configuration step

---

## Step-by-Step Installation

### Step 1: Clone or Download the Project

If you have the project as a folder, navigate to it:

```bash
cd "/home/stark/Chandra Doc Verification"
# Or your project path
```

If cloning from a repository:

```bash
git clone <repository-url>
cd "Chandra Doc Verification"
```

### Step 2: Install Ollama and Download Qwen Model

1. **Install Ollama** (if not already installed):

   - Visit https://ollama.ai
   - Download and install for your operating system
   - Follow installation instructions
2. **Start Ollama service**:

   ```bash
   ollama serve
   ```

   Keep this terminal window open. Ollama will run in the background.
3. **Download Qwen2.5 model** (in a new terminal):

   ```bash
   ollama pull qwen2.5:7b-instruct
   ```

   This will download ~4.7GB model file. Wait for completion.
4. **Verify Ollama is working**:

   ```bash
   curl http://localhost:11434/api/tags
   ```

   Should return JSON with model information.

### Step 3: Set Up Qwen Server

The project includes a separate Qwen server. Set it up:

```bash
# Navigate to qwen_server directory
cd qwen_server

# Create virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Check if .env file exists, if not create one
# The server will use default settings if .env doesn't exist

# Start the Qwen server
./start.sh
# Or manually: python -m app.main
```

The Qwen server should start on **port 8000**.

**Verify Qwen server is running**:

```bash
curl http://localhost:8000/health
```

Should return: `{"status": "healthy", "backend": "ollama", ...}`

**Keep this terminal open** - the Qwen server must keep running.

### Step 4: Set Up Main Application

1. **Navigate back to main project directory**:

   ```bash
   cd ..  # Back to main project folder
   ```
2. **Create virtual environment** (recommended):

   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. **Install Python dependencies**:

   ```bash
   pip install -r requirements.txt
   ```

   This will install all required packages. It may take a few minutes.
4. **Verify installation**:

   ```bash
   python -c "import fastapi; import celery; print('Dependencies installed successfully')"
   ```

### Step 5: Start Redis

Redis is required for the task queue system.

**Using Docker (Recommended)**:

```bash
# Start Redis container
docker run -d -p 6379:6379 --name redis redis:7-alpine

# Verify Redis is running
docker ps | grep redis
# Or test connection:
docker exec -it redis redis-cli ping
# Should return: PONG
```


**Alternative: Install Redis directly** (see [Redis Alternative Installation](#redis-alternative-installation))

START Redis:

**cd** **"/home/stark/Chandra Doc Verification"**

**docker** **run** **-d** **-p** **6379:6379** **--name** **redis** **-v** **"$(**pwd**)/redis.conf:/etc/redis/redis.conf:ro"** **redis:7-alpine** **redis-server** **/etc/redis/redis.conf**

STOP Redis:

**docker** **stop** **redis**

RESTART Redis:

**docker** **restart** **redis**

DELETE Redis Container:

**docker** **stop** **redis**

**docker** **rm** **redis**

CHECK Status:

**docker** **ps** **|** **grep** **redis**

**# Or**

**redis-cli** **ping**

---

## Configuration

### Step 1: Create `.env` File

Create a `.env` file in the main project directory:

```bash
cd "/home/stark/Chandra Doc Verification"  # Your project path
nano .env  # Or use your preferred text editor
```

### Step 2: Add Configuration

Copy and paste the following configuration into your `.env` file:

```bash
# ============================================
# Chandra OCR - Datalab API (REQUIRED)
# ============================================
CHANDRA_INFERENCE_MODE=api
CHANDRA_API_URL=https://www.datalab.to
CHANDRA_API_KEY=your_datalab_api_key_here

# ============================================
# Qwen2.5 Server (REQUIRED)
# ============================================
QWEN_SERVER_URL=http://localhost:8000
QWEN_TEMPERATURE=0.7
QWEN_MAX_TOKENS=2000
QWEN_TIMEOUT_SECONDS=600
QWEN_CONTEXT_LIMIT=32768

# ============================================
# Celery Configuration (REQUIRED)
# ============================================
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/1

# ============================================
# API Configuration
# ============================================
API_HOST=0.0.0.0
API_PORT=5002
BEARER_TOKEN=your_bearer_token_here
SWAGGER_PASSWORD=reset123

# ============================================
# Preprocessing Settings (per document type)
# ============================================
# 0 = No preprocessing
# 1 = Token optimization (resize/compress)
# 2 = Quality enhancement
PREPROCESSING_INDEX_2=0
PREPROCESSING_NOC=1
PREPROCESSING_NO_DUES=1

# ============================================
# Webhook Configuration (Optional)
# ============================================
# Enable webhooks to receive results via HTTP POST
WEBHOOK_ENABLE=false
WEBHOOK_URL=
WEBHOOK_TOKEN=
```

### Step 3: Update Required Values

**⚠️ IMPORTANT**: Replace these placeholders with your actual values:

1. **`CHANDRA_API_KEY`**:

   - Get from https://www.datalab.to
   - Replace `your_datalab_api_key_here` with your actual API key
2. **`BEARER_TOKEN`**:

   - Choose any secure random string (e.g., `my_secure_token_123`)
   - Replace `your_bearer_token_here` with your token
   - You'll need this to access the API
3. **`SWAGGER_PASSWORD`** (optional):

   - Password for API documentation access
   - Default: `reset123` (change for production)

**Save the `.env` file** (Ctrl+X, then Y, then Enter for nano editor).

### Step 4: Configure Qwen Server Timeout (Optional but Recommended)

Edit `qwen_server/.env` file:

```bash
cd qwen_server
nano .env  # Or create if it doesn't exist
```

Add/update:

```bash
REQUEST_TIMEOUT=600
```

This increases the timeout to 10 minutes for processing large documents.

---

## Starting Services

You need to start multiple services. Use **separate terminal windows** for each:

### Terminal 1: Ollama (if not already running)

```bash
ollama serve
```

Keep this running. You should see: `INFO[0000] Starting server...`

### Terminal 2: Qwen Server

```bash
cd "/home/stark/Chandra Doc Verification/qwen_server"
source venv/bin/activate  # If using virtual environment
./start.sh
# Or: python -m app.main
```

You should see:

```
✓ Backend initialized: ollama
✓ Model: qwen2.5:7b-instruct
✓ Server ready on port 8000
```

### Terminal 3: Main API Server & Celery Worker

**Option A: Use the convenience script** (Recommended):

```bash
cd "/home/stark/Chandra Doc Verification"
source venv/bin/activate  # If using virtual environment
chmod +x start_local.sh  # Make executable if needed
./start_local.sh
```

This script will:

- Check if `.env` exists
- Check/start Redis automatically
- Start API server on port 5002
- Start Celery worker

**Option B: Start services manually**:

**Terminal 3a: API Server**

```bash
cd "/home/stark/Chandra Doc Verification"
source venv/bin/activate
./run_api.sh
# Or: python -m uvicorn api.main:app --host 0.0.0.0 --port 5002
```

**Terminal 3b: Celery Worker** (in another terminal)

```bash
cd "/home/stark/Chandra Doc Verification"
source venv/bin/activate
./run_celery_worker.sh
# Or: celery -A core.celery worker --loglevel=info
```

---

## Testing the System

### Step 1: Verify All Services Are Running

**Check Qwen Server**:

```bash
curl http://localhost:8000/health
```

Expected: `{"status": "healthy", ...}`

**Check Main API**:

```bash
curl http://localhost:5002/api/v1/health
```

Expected: `{"status": "healthy", ...}`

**Check Redis**:

```bash
docker exec -it redis redis-cli ping
# Or: redis-cli ping
```

Expected: `PONG`

### Step 2: Access the Web UI

Open your web browser and navigate to:

```
http://localhost:5002/ui
```

You should see the Document Verification System interface.

### Step 3: Test Document Verification

1. **Configure in Web UI**:

   - **API Base URL**: `http://localhost:5002` (should be auto-filled)
   - **Bearer Token**: Enter the token you set in `.env` (e.g., `my_secure_token_123`)
   - **Application Number**: Enter any unique ID (e.g., `TEST001`)
2. **Add a Document**:

   - Click **"+ Add Document"**
   - Select **Document Type** (e.g., "Index 2")
   - Enter **Download URL** (a publicly accessible PDF URL or Google Drive link)
   - Fill in **Actual Data** fields (expected values for verification)
3. **Submit for Verification**:

   - Click **"🚀 Submit for Verification"**
   - Wait for processing (may take 1-5 minutes depending on document size)
   - Results will appear showing accuracy scores

### Step 4: Test via API (Optional)

**Get task status**:

```bash
curl -X GET "http://localhost:5002/api/v1/task/{task_id}" \
  -H "Authorization: Bearer your_bearer_token_here"
```

**Access API Documentation**:

```
http://localhost:5002/docs
```

(Use the password you set in `SWAGGER_PASSWORD`)

---

## Troubleshooting

### Issue: "Qwen server timeout after 120 seconds"

**Solution**:

1. Increase timeout in main `.env`:

   ```bash
   QWEN_TIMEOUT_SECONDS=600
   ```
2. Increase timeout in `qwen_server/.env`:

   ```bash
   REQUEST_TIMEOUT=600
   ```
3. Restart both servers after changes.

### Issue: "Datalab API error: 400 - Invalid file type"

**Solution**:

- The file type validation has been fixed in the latest code
- Ensure you're using a supported file format:
  - PDFs (`.pdf`)
  - Images (`.png`, `.jpg`, `.jpeg`, `.gif`, `.tiff`, `.webp`)
- For Google Drive links, ensure the file is publicly accessible

### Issue: "Connection refused" or "Cannot connect to Qwen server"

**Solution**:

1. Verify Qwen server is running:

   ```bash
   curl http://localhost:8000/health
   ```
2. Check if port 8000 is already in use:

   ```bash
   lsof -i :8000  # Linux/Mac
   # Or: netstat -ano | findstr :8000  # Windows
   ```
3. Verify `QWEN_SERVER_URL=http://localhost:8000` in `.env`

### Issue: "Redis connection error"

**Solution**:

1. Check if Redis container is running:

   ```bash
   docker ps | grep redis
   ```
2. Start Redis if not running:

   ```bash
   docker run -d -p 6379:6379 --name redis redis:7-alpine
   ```
3. Verify `CELERY_BROKER_URL=redis://localhost:6379/0` in `.env`

### Issue: "Module not found" errors

**Solution**:

1. Ensure virtual environment is activated:

   ```bash
   source venv/bin/activate  # Linux/Mac
   # Or: venv\Scripts\activate  # Windows
   ```
2. Reinstall dependencies:

   ```bash
   pip install -r requirements.txt
   ```

### Issue: "Permission denied" when running scripts

**Solution**:

```bash
chmod +x start_local.sh run_api.sh run_celery_worker.sh
```

### Issue: Port already in use

**Solution**:

**Port 5002 (API)**:

```bash
lsof -i :5002
# Kill the process or change API_PORT in .env
```

**Port 8000 (Qwen)**:

```bash
lsof -i :8000
# Kill the process or change port in qwen_server/.env
```

**Port 6379 (Redis)**:

```bash
docker ps | grep redis
# Stop existing container or use different Redis instance
```

### Issue: Ollama model not found

**Solution**:

```bash
# List available models
ollama list

# Pull the model if missing
ollama pull qwen2.5:7b-instruct

# Verify model is available
ollama show qwen2.5:7b-instruct
```

---

## Redis Alternative Installation

If you don't want to use Docker, install Redis directly:

### Linux (Ubuntu/Debian)

```bash
sudo apt-get update
sudo apt-get install redis-server
sudo systemctl start redis
sudo systemctl enable redis
```

### macOS

```bash
brew install redis
brew services start redis
```

### Windows

- Download Redis from: https://github.com/microsoftarchive/redis/releases
- Or use WSL (Windows Subsystem for Linux) and follow Linux instructions

### Verify Redis Installation

```bash
redis-cli ping
# Should return: PONG
```

---

## Access Points Summary

Once everything is running, you can access:

- **Web UI**: http://localhost:5002/ui
- **API Documentation**: http://localhost:5002/docs
- **Health Check**: http://localhost:5002/api/v1/health
- **Qwen Server Health**: http://localhost:8000/health

---

## Next Steps

1. **Try processing a document** via the web UI
2. **Explore the API** via Swagger docs at `/docs`
3. **Customize prompts** in the `prompts/` directory
4. **Adjust preprocessing settings** in `.env` for different document types

---

## Getting Help

If you encounter issues not covered in this guide:

1. Check the error logs in the terminal windows
2. Verify all services are running (`/health` endpoints)
3. Check the `.env` configuration matches this guide
4. Ensure all ports (5002, 8000, 6379) are available

---

## Gracefully Stopping Services

When you want to close the project, follow these steps to stop all services gracefully:

### Step 1: Stop the Main API Server and Celery Worker

If you started them using `./start_local.sh`:

- Press **`Ctrl+C`** in the terminal where the script is running
- Wait for the processes to shut down (usually 2-5 seconds)

If you started them separately:

**Terminal running API server**:

- Press **`Ctrl+C`**
- Wait for "Shutting down" message

**Terminal running Celery worker**:

- Press **`Ctrl+C`**
- Wait for "Shutting down" message

### Step 2: Stop the Qwen Server

In the terminal running the Qwen server:

- Press **`Ctrl+C`**
- Wait for the server to shut down gracefully

### Step 3: Stop Redis (if using Docker)

**Stop and remove Redis container**:

```bash
docker stop redis
docker rm redis
```

**Or keep it running** (if you use Redis for other projects):

```bash
# Just leave it running - it won't consume much resources
# To stop it later:
docker stop redis
```

### Step 4: Stop Ollama (Optional)

Ollama can stay running if you use it for other projects. To stop it:

**In the terminal running Ollama**:

- Press **`Ctrl+C`**

**Or stop the Ollama service** (system service):

```bash
# Linux (systemd)
sudo systemctl stop ollama

# macOS (homebrew)
brew services stop ollama
```

### Step 5: Deactivate Virtual Environments (Optional)

If you're done working on the project:

**Main application virtual environment**:

```bash
deactivate
```

**Qwen server virtual environment**:

```bash
cd qwen_server
deactivate
```

### Quick Stop Script (Optional)

You can create a simple stop script for convenience:

**Create `stop_all.sh`**:

```bash
#!/bin/bash
echo "Stopping Document Verification System..."

# Find and stop processes by port
echo "Stopping API server (port 5002)..."
lsof -ti:5002 | xargs kill -15 2>/dev/null || echo "API server not running"

echo "Stopping Qwen server (port 8000)..."
lsof -ti:8000 | xargs kill -15 2>/dev/null || echo "Qwen server not running"

# Stop Celery workers
echo "Stopping Celery workers..."
pkill -f "celery.*worker" 2>/dev/null || echo "Celery workers not running"

# Optional: Stop Redis
read -p "Stop Redis container? (y/n): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    docker stop redis 2>/dev/null && echo "Redis stopped" || echo "Redis not running"
fi

echo "✅ All services stopped!"
```

**Make it executable and run**:

```bash
chmod +x stop_all.sh
./stop_all.sh
```

### Verification: Check if Services Are Stopped

Verify all services are stopped:

```bash
# Check API server (should fail)
curl http://localhost:5002/api/v1/health
# Expected: Connection refused

# Check Qwen server (should fail)
curl http://localhost:8000/health
# Expected: Connection refused

# Check Redis (if stopped)
docker ps | grep redis
# Expected: No output

# Check if ports are free
lsof -i :5002  # Should show nothing
lsof -i :8000  # Should show nothing
```

### Important Notes

1. **Always use `Ctrl+C`** instead of closing terminals abruptly

   - This allows services to shut down gracefully
   - Prevents data loss and file corruption
2. **Wait for processes to stop**

   - Don't force kill (`kill -9`) unless necessary
   - Give services 5-10 seconds to shut down
3. **Redis can stay running**

   - It uses minimal resources
   - Useful if you use Redis for other projects
   - Just leave it running if you prefer
4. **Ollama can stay running**

   - Useful if you use it for other projects
   - Stays idle when not in use
5. **Saving work before stopping**

   - Any in-progress tasks will complete if possible
   - Results already processed will be saved
   - Tasks in queue will be lost (restart Celery to resume)

### If Services Don't Stop Gracefully

If services don't respond to `Ctrl+C`:

1. **Find process IDs**:

   ```bash
   # API server
   lsof -ti:5002

   # Qwen server
   lsof -ti:8000

   # Celery worker
   ps aux | grep celery
   ```
2. **Stop processes** (force if needed):

   ```bash
   # Graceful stop (SIGTERM)
   kill <PID>

   # Force stop (last resort)
   kill -9 <PID>
   ```
3. **Clean up any orphaned processes**:

   ```bash
   pkill -f "uvicorn.*api.main"
   pkill -f "celery.*worker"
   pkill -f "python.*app.main"  # Qwen server
   ```

---

## Production Deployment Notes

For production deployment:

1. Change `BEARER_TOKEN` to a strong random value
2. Set `SWAGGER_PASSWORD` to a secure password
3. Enable webhooks if needed (`WEBHOOK_ENABLE=true`)
4. Use a production-grade Redis setup
5. Set up proper logging and monitoring
6. Consider using reverse proxy (nginx) for HTTPS

---

**Congratulations!** 🎉 You should now have the Document Verification System running locally.
