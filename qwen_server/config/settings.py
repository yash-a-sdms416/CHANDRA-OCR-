"""
Settings for Qwen Server
Configuration from environment variables
"""

import os
from typing import Optional
from functools import lru_cache

try:
    from pydantic_settings import BaseSettings
    from pydantic import ConfigDict
    PYDANTIC_V2 = True
except ImportError:
    from pydantic import BaseSettings
    PYDANTIC_V2 = False


class Settings(BaseSettings):
    """Application settings"""
    
    # Server Configuration
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False
    
    # Backend Selection
    # Options: "ollama", "llamacpp", "transformers", "vllm"
    backend_type: str = "ollama"
    
    # Model Configuration
    model_name: str = "qwen2.5:7b-instruct"  # For Ollama: "qwen2.5:7b-instruct"
    model_path: Optional[str] = None  # For llama.cpp or transformers: path to model file
    
    # Ollama Configuration (when backend_type = "ollama")
    ollama_base_url: str = "http://localhost:11434"
    
    # llama.cpp Configuration (when backend_type = "llamacpp")
    llamacpp_server_url: Optional[str] = None  # If llama.cpp server is separate
    
    # Generation Parameters (defaults)
    default_temperature: float = 0.7
    default_max_tokens: int = 2000
    context_limit: int = 32768
    
    # Performance Settings
    max_concurrent_requests: int = 10
    request_timeout: int = 1200  # Increased to 10 minutes for large documents
    
    if PYDANTIC_V2:
        model_config = ConfigDict(
            env_file=".env",
            env_file_encoding="utf-8",
            case_sensitive=False,
            extra="ignore"
        )
    else:
        class Config:
            env_file = ".env"
            env_file_encoding = "utf-8"
            case_sensitive = False
            extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()
