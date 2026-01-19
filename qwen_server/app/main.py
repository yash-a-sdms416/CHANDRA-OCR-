"""
Qwen2.5-7B-Instruct FastAPI Server
Standalone server for LLM inference - can be deployed independently
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
import uvicorn
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import get_settings
from backends.factory import BackendFactory

# Initialize backend
settings = get_settings()
backend = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown"""
    global backend
    # Startup
    try:
        backend = BackendFactory.create_backend(settings)
        print(f"✓ Backend initialized: {settings.backend_type}")
        print(f"✓ Model: {settings.model_name}")
        print(f"✓ Server ready on port {settings.port}")
    except Exception as e:
        print(f"✗ Backend initialization failed: {e}")
        raise
    
    yield
    
    # Shutdown
    if backend and hasattr(backend, 'close'):
        await backend.close()


app = FastAPI(
    title="Qwen2.5-7B-Instruct API Server",
    description="FastAPI server for Qwen2.5 LLM inference",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        if backend is None:
            return {"status": "initializing", "backend": "not_ready"}
        
        # Quick health check
        is_healthy = await backend.health_check()
        
        return {
            "status": "healthy" if is_healthy else "unhealthy",
            "backend": settings.backend_type,
            "model": settings.model_name,
            "version": "1.0.0"
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }


class GenerateRequest(BaseModel):
    """Request model for text generation"""
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "prompt": "Extract Name and Flat No from:\n\nName: John Doe\nFlat No: 101",
                "temperature": 0.7,
                "max_tokens": 2000,
                "stop": ["</s>", "\n\n\n"]
            }
        }
    )
    
    prompt: str = Field(..., description="Input prompt for generation")
    temperature: float = Field(0.7, ge=0.0, le=2.0, description="Sampling temperature")
    max_tokens: int = Field(2000, ge=1, le=32768, description="Maximum tokens to generate")
    stop: Optional[List[str]] = Field(None, description="Stop sequences")


class GenerateResponse(BaseModel):
    """Response model for text generation"""
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "text": "{\"Name\": \"John Doe\", \"Flat No\": \"101\"}"
            }
        }
    )
    
    text: str = Field(..., description="Generated text")


@app.post("/generate", response_model=GenerateResponse)
async def generate(request: GenerateRequest):
    """
    Generate text using Qwen2.5-7B-Instruct
    
    This endpoint accepts a prompt and generates a response using the LLM backend.
    """
    if backend is None:
        raise HTTPException(status_code=503, detail="Backend not initialized")
    
    try:
        # Log request details for debugging
        import logging
        logger = logging.getLogger(__name__)
        logger.info(f"Generate request: prompt_length={len(request.prompt)}, temperature={request.temperature}, max_tokens={request.max_tokens}")
        
        result = await backend.generate(
            prompt=request.prompt,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
            stop=request.stop or []
        )
        
        return GenerateResponse(text=result)
        
    except HTTPException:
        # Re-raise HTTP exceptions as-is
        raise
    except Exception as e:
        # Log full error details
        import traceback
        import logging
        logger = logging.getLogger(__name__)
        error_details = traceback.format_exc()
        logger.error(f"Generation failed: {str(e)}\n{error_details}")
        
        # Return more detailed error message
        error_msg = str(e)
        if "Ollama" in error_msg or "connection" in error_msg.lower():
            error_msg = f"{error_msg}. Please ensure Ollama is running and the model '{settings.model_name}' is available."
        
        raise HTTPException(status_code=500, detail=f"Generation failed: {error_msg}")


@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "name": "Qwen2.5-7B-Instruct API Server",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "generate": "/generate",
            "docs": "/docs"
        },
        "backend": settings.backend_type,
        "model": settings.model_name
    }


def main():
    """Run the server"""
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level="info"
    )


if __name__ == "__main__":
    main()
