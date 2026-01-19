"""
llama.cpp backend adapter
Uses llama.cpp server API for inference
"""

import aiohttp
from typing import List, Optional
from config.settings import Settings
from backends.base import BaseBackend


class LlamaCppBackend(BaseBackend):
    """llama.cpp server backend"""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        # If llamacpp_server_url is set, use it; otherwise expect server on localhost:8000
        self.server_url = settings.llamacpp_server_url or f"http://localhost:{settings.port}"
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
        """Generate using llama.cpp server API"""
        session = await self._get_session()
        
        payload = {
            "prompt": prompt,
            "temperature": temperature,
            "n_predict": max_tokens,
        }
        
        if stop:
            payload["stop"] = stop
        
        try:
            # llama.cpp server uses /completion endpoint
            async with session.post(
                f"{self.server_url}/completion",
                json=payload
            ) as response:
                if response.status != 200:
                    error_text = await response.text()
                    raise Exception(f"llama.cpp API error: {response.status} - {error_text}")
                
                result = await response.json()
                # Extract text from response
                return result.get("content", "")
                
        except aiohttp.ClientError as e:
            raise Exception(f"llama.cpp connection error: {str(e)}")
    
    async def health_check(self) -> bool:
        """Check llama.cpp server health"""
        try:
            session = await self._get_session()
            # Try /health or check if server responds
            async with session.get(f"{self.server_url}/health", timeout=aiohttp.ClientTimeout(total=5)) as response:
                return response.status == 200
        except Exception:
            # If /health doesn't exist, try /tokenize as fallback
            try:
                session = await self._get_session()
                async with session.post(
                    f"{self.server_url}/tokenize",
                    json={"content": "test"},
                    timeout=aiohttp.ClientTimeout(total=5)
                ) as response:
                    return response.status == 200
            except Exception:
                return False
    
    async def close(self):
        """Close the session"""
        if self._session and not self._session.closed:
            await self._session.close()
