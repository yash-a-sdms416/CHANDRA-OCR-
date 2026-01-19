"""
Backend factory for creating appropriate backend instances
"""

from config.settings import Settings
from backends.base import BaseBackend
from backends.ollama_backend import OllamaBackend
from backends.llamacpp_backend import LlamaCppBackend


class BackendFactory:
    """Factory for creating backend instances"""
    
    @staticmethod
    def create_backend(settings: Settings) -> BaseBackend:
        """
        Create backend instance based on settings
        
        Args:
            settings: Application settings
            
        Returns:
            Backend instance
        """
        backend_type = settings.backend_type.lower()
        
        if backend_type == "ollama":
            return OllamaBackend(settings)
        elif backend_type == "llamacpp":
            return LlamaCppBackend(settings)
        else:
            raise ValueError(
                f"Unknown backend type: {backend_type}. "
                f"Supported: 'ollama', 'llamacpp'"
            )
