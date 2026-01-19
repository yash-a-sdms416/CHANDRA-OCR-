"""
Qwen2.5-7B-Instruct Field Extractor
Extracts specific fields from OCR text using Qwen2.5 LLM
"""

import json
import requests
from typing import Dict, Optional, Any
from config import Settings, get_settings


class QwenExtractor:
    """Interface to Qwen2.5-7B-Instruct for field extraction"""
    
    def __init__(self, settings: Optional[Settings] = None):
        """
        Initialize Qwen extractor
        
        Args:
            settings: Settings instance (if None, uses get_settings())
        """
        self.settings = settings or get_settings()
        self.server_url = self.settings.qwen_server_url
        self._validate_server()
    
    def _validate_server(self):
        """Validate that Qwen server is accessible"""
        try:
            # Try to ping the server
            response = requests.get(f"{self.server_url}/health", timeout=5)
            if response.status_code != 200:
                print(f"Warning: Qwen server health check returned {response.status_code}")
        except requests.exceptions.RequestException as e:
            print(f"Warning: Could not connect to Qwen server at {self.server_url}: {e}")
            print("Make sure Qwen2.5-7B-Instruct server is running locally")
    
    def _chunk_text(self, text: str, max_chunk_size: int = None) -> list:
        """
        Chunk text if it exceeds context limit
        
        Args:
            text: Text to chunk
            max_chunk_size: Maximum chunk size in characters (default: from settings)
            
        Returns:
            List of text chunks
        """
        if max_chunk_size is None:
            # Estimate: ~4 characters per token, leave room for prompt
            max_chunk_size = (self.settings.qwen_context_limit - 2000) * 4
        
        if len(text) <= max_chunk_size:
            return [text]
        
        # Simple chunking by paragraphs first, then by sentences
        chunks = []
        paragraphs = text.split('\n\n')
        
        current_chunk = ""
        for para in paragraphs:
            if len(current_chunk) + len(para) + 2 <= max_chunk_size:
                current_chunk += para + "\n\n"
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                # If single paragraph is too large, split by sentences
                if len(para) > max_chunk_size:
                    sentences = para.split('. ')
                    for sent in sentences:
                        if len(current_chunk) + len(sent) + 2 <= max_chunk_size:
                            current_chunk += sent + ". "
                        else:
                            if current_chunk:
                                chunks.append(current_chunk.strip())
                            current_chunk = sent + ". "
                else:
                    current_chunk = para + "\n\n"
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks
    
    def extract_fields(
        self,
        ocr_text: str,
        prompt: str,
        progress_callback: Optional[callable] = None
    ) -> Dict[str, Any]:
        """
        Extract fields from OCR text using Qwen2.5 LLM
        
        Args:
            ocr_text: Full text extracted by Chandra OCR
            prompt: Prompt specifying which fields to extract
            progress_callback: Optional callback for progress updates
            
        Returns:
            Dictionary with:
            - success: Boolean
            - content: Extracted fields (JSON string or text)
            - error: Error message if failed
        """
        if progress_callback:
            progress_callback("Preparing text for Qwen extraction...")
        
        try:
            # Check if text needs chunking
            chunks = self._chunk_text(ocr_text)
            
            if len(chunks) > 1:
                if progress_callback:
                    progress_callback(f"Text is large, processing {len(chunks)} chunks...")
                # Process chunks and combine results
                return self._extract_from_chunks(chunks, prompt, progress_callback)
            else:
                # Single chunk - process directly
                return self._extract_single(ocr_text, prompt, progress_callback)
                
        except Exception as e:
            error_msg = f"Qwen extraction failed: {str(e)}"
            if progress_callback:
                progress_callback(f"❌ Error: {error_msg}")
            return {
                "success": False,
                "content": "",
                "error": error_msg
            }
    
    def _extract_single(
        self,
        text: str,
        prompt: str,
        progress_callback: Optional[callable]
    ) -> Dict[str, Any]:
        """Extract from single text chunk"""
        if progress_callback:
            progress_callback("Sending request to Qwen2.5-7B-Instruct...")
        
        # Construct full prompt
        full_prompt = f"""{prompt}

EXTRACTED DOCUMENT TEXT:
{text}

Please extract the required fields from the above text and return them in the specified format."""
        
        # Prepare request payload
        payload = {
            "prompt": full_prompt,
            "temperature": self.settings.qwen_temperature,
            "max_tokens": self.settings.qwen_max_tokens,
            "stop": ["</s>", "\n\n\n"]  # Common stop sequences
        }
        
        # Make request to Qwen server
        try:
            response = requests.post(
                f"{self.server_url}/generate",
                json=payload,
                timeout=self.settings.qwen_timeout_seconds
            )
            response.raise_for_status()
            result = response.json()
            
            content = result.get("text", result.get("response", ""))
            
            if progress_callback:
                progress_callback("✅ Qwen extraction completed")
            
            return {
                "success": True,
                "content": content.strip(),
                "error": None
            }
            
        except requests.exceptions.Timeout:
            error_msg = f"Qwen server timeout after {self.settings.qwen_timeout_seconds} seconds"
            return {
                "success": False,
                "content": "",
                "error": error_msg
            }
        except requests.exceptions.RequestException as e:
            error_msg = f"Qwen server request failed: {str(e)}"
            return {
                "success": False,
                "content": "",
                "error": error_msg
            }
    
    def _extract_from_chunks(
        self,
        chunks: list,
        prompt: str,
        progress_callback: Optional[callable]
    ) -> Dict[str, Any]:
        """Extract from multiple chunks and combine results"""
        all_extracted = []
        
        for i, chunk in enumerate(chunks, 1):
            if progress_callback:
                progress_callback(f"Processing chunk {i}/{len(chunks)}...")
            
            result = self._extract_single(chunk, prompt, progress_callback)
            
            if result["success"]:
                all_extracted.append(result["content"])
            else:
                # If chunk fails, continue with others but note the error
                print(f"Warning: Chunk {i} extraction failed: {result.get('error')}")
        
        if not all_extracted:
            return {
                "success": False,
                "content": "",
                "error": "All chunks failed to extract"
            }
        
        # Combine results - try to merge JSON if possible
        if len(all_extracted) == 1:
            combined = all_extracted[0]
        else:
            # For multiple chunks, combine as text (LLM should handle merging)
            combined = "\n\n".join(all_extracted)
        
        return {
            "success": True,
            "content": combined,
            "error": None
        }
