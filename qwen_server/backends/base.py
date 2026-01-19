"""
Base backend interface for LLM inference
All backend implementations must inherit from this
"""

from abc import ABC, abstractmethod
from typing import List, Optional


class BaseBackend(ABC):
    """Base class for LLM backends"""
    
    @abstractmethod
    async def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        stop: Optional[List[str]] = None
    ) -> str:
        """
        Generate text from prompt
        
        Args:
            prompt: Input prompt
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            stop: Stop sequences
            
        Returns:
            Generated text
        """
        pass
    
    @abstractmethod
    async def health_check(self) -> bool:
        """
        Check if backend is healthy
        
        Returns:
            True if healthy, False otherwise
        """
        pass
