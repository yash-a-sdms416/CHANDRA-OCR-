"""
Ollama backend adapter
Uses Ollama API for inference
"""

import aiohttp
import asyncio
from typing import List, Optional
from config.settings import Settings
from backends.base import BaseBackend


class OllamaBackend(BaseBackend):
    """Ollama API backend"""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.base_url = settings.ollama_base_url
        self.model_name = settings.model_name
        self._session: Optional[aiohttp.ClientSession] = None
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create aiohttp session"""
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=self.settings.request_timeout)
            self._session = aiohttp.ClientSession(timeout=timeout)
        return self._session
    
    async def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        stop: Optional[List[str]] = None
    ) -> str:
        """Generate using Ollama API"""
        session = await self._get_session()
        
        payload = {
            "model": self.model_name,
            "prompt": prompt,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
            "stream": False
        }
        
        if stop:
            payload["options"]["stop"] = stop
        
        try:
            # Use a longer timeout for the actual request
            # The session timeout is set at session creation, but we can also set per-request timeout
            async with session.post(
                f"{self.base_url}/api/generate",
                json=payload,
                timeout=aiohttp.ClientTimeout(total=self.settings.request_timeout)
            ) as response:
                if response.status != 200:
                    error_text = await response.text()
                    error_msg = f"Ollama API error: {response.status} - {error_text}"
                    # Check for common errors
                    if response.status == 404:
                        error_msg += f" (Model '{self.model_name}' may not be available. Run: ollama pull {self.model_name})"
                    elif response.status == 500:
                        error_msg += " (Ollama server error - check Ollama logs)"
                    raise Exception(error_msg)
                
                result = await response.json()
                response_text = result.get("response", "")
                
                if not response_text:
                    raise Exception(f"Ollama returned empty response. Result: {result}")
                
                return response_text
                
        except aiohttp.ClientError as e:
            error_msg = f"Ollama connection error: {str(e)}"
            if "Connection refused" in str(e) or "Cannot connect" in str(e):
                error_msg += f" (Is Ollama running at {self.base_url}?)"
            raise Exception(error_msg)
        except asyncio.TimeoutError:
            raise Exception(f"Ollama request timeout after {self.settings.request_timeout} seconds")
    
    async def health_check(self) -> bool:
        """Check Ollama health"""
        try:
            session = await self._get_session()
            async with session.get(f"{self.base_url}/api/tags", timeout=aiohttp.ClientTimeout(total=5)) as response:
                return response.status == 200
        except Exception:
            return False
    
    async def close(self):
        """Close the session"""
        if self._session and not self._session.closed:
            await self._session.close()
