"""
Chandra OCR Interface
Handles OCR extraction using Chandra model
"""

import os
import json
from pathlib import Path
from typing import Dict, Optional, List, Any
from config import Settings, get_settings


class ChandraOCR:
    """Interface to Chandra OCR system
    
    Chandra extracts all text from documents with layout information.
    This module wraps Chandra to provide a consistent interface.
    """
    
    def __init__(self, settings: Optional[Settings] = None):
        """
        Initialize Chandra OCR interface
        
        Args:
            settings: Settings instance (if None, uses get_settings())
        """
        self.settings = settings or get_settings()
        self._initialize_chandra()
    
    def _initialize_chandra(self):
        """Initialize Chandra based on inference mode"""
        self.inference_mode = self.settings.chandra_inference_mode.lower()
        
        if self.inference_mode == "api":
            # Using Datalab API mode (documentation.datalab.to)
            if not self.settings.chandra_api_key:
                raise ValueError("CHANDRA_API_KEY must be set when using API mode")
            # Remove trailing slash and ensure proper URL format
            self.api_url = self.settings.chandra_api_url.rstrip('/')
            self.api_key = self.settings.chandra_api_key
        elif self.inference_mode == "vllm":
            # Using vLLM server mode
            if not self.settings.chandra_server_url:
                raise ValueError("CHANDRA_SERVER_URL must be set when using vLLM mode")
            self.server_url = self.settings.chandra_server_url
        elif self.inference_mode == "hf":
            # Using HuggingFace local mode
            try:
                from chandra import Chandra
                self.chandra = Chandra(model_name=self.settings.chandra_model_name)
            except ImportError:
                raise ImportError(
                    "Chandra package not installed. Install with: pip install chandra-ocr"
                )
        else:
            raise ValueError(f"Invalid inference mode: {self.inference_mode}. Use 'hf', 'vllm', or 'api'")
    
    def extract_text(
        self,
        document_path: Path,
        output_format: str = "markdown",
        include_images: Optional[bool] = None,
        include_headers_footers: Optional[bool] = None,
        page_range: Optional[tuple] = None,
        progress_callback: Optional[callable] = None
    ) -> Dict[str, Any]:
        """
        Extract text from document using Chandra
        
        Args:
            document_path: Path to document (PDF, image, etc.)
            output_format: Output format ("markdown", "json", "html")
            include_images: Whether to include images (default: from settings)
            include_headers_footers: Whether to include headers/footers (default: from settings)
            page_range: Optional tuple (start_page, end_page) for page range
            progress_callback: Optional callback for progress updates
            
        Returns:
            Dictionary with:
            - text: Extracted text (format depends on output_format)
            - format: Output format used
            - metadata: Additional metadata (pages, layout info, etc.)
            - success: Boolean indicating success
            - error: Error message if failed
        """
        if progress_callback:
            progress_callback(f"Starting Chandra OCR extraction for {document_path.name}...")
        
        try:
            include_images = include_images if include_images is not None else self.settings.chandra_include_images
            include_headers_footers = (
                include_headers_footers 
                if include_headers_footers is not None 
                else self.settings.chandra_include_headers_footers
            )
            
            if self.inference_mode == "api":
                # Datalab API mode
                result = self._extract_with_api(
                    document_path=document_path,
                    output_format=output_format,
                    include_images=include_images,
                    include_headers_footers=include_headers_footers,
                    page_range=page_range,
                    progress_callback=progress_callback
                )
            elif self.inference_mode == "hf":
                # HuggingFace local mode
                result = self._extract_with_hf(
                    document_path=document_path,
                    output_format=output_format,
                    include_images=include_images,
                    include_headers_footers=include_headers_footers,
                    page_range=page_range,
                    progress_callback=progress_callback
                )
            else:
                # vLLM server mode
                result = self._extract_with_vllm(
                    document_path=document_path,
                    output_format=output_format,
                    include_images=include_images,
                    include_headers_footers=include_headers_footers,
                    page_range=page_range,
                    progress_callback=progress_callback
                )
            
            if progress_callback:
                progress_callback(f"✅ Chandra OCR extraction completed")
            
            return result
            
        except Exception as e:
            error_msg = f"Chandra OCR extraction failed: {str(e)}"
            if progress_callback:
                progress_callback(f"❌ Error: {error_msg}")
            return {
                "success": False,
                "error": error_msg,
                "text": "",
                "format": output_format,
                "metadata": {}
            }
    
    def _extract_with_hf(
        self,
        document_path: Path,
        output_format: str,
        include_images: bool,
        include_headers_footers: bool,
        page_range: Optional[tuple],
        progress_callback: Optional[callable]
    ) -> Dict[str, Any]:
        """Extract using HuggingFace local mode"""
        if progress_callback:
            progress_callback("Using Chandra HuggingFace local mode...")
        
        # Prepare options
        options = {
            "output_format": output_format,
            "include_images": include_images,
            "include_headers_footers": include_headers_footers,
        }
        
        if page_range:
            options["page_range"] = page_range
        
        # Run Chandra extraction
        result = self.chandra.extract(
            str(document_path),
            **options
        )
        
        # Parse result based on format
        if output_format == "json":
            if isinstance(result, str):
                text_data = json.loads(result)
            else:
                text_data = result
            extracted_text = json.dumps(text_data, ensure_ascii=False, indent=2)
            metadata = text_data.get("metadata", {})
        elif output_format == "html":
            extracted_text = result if isinstance(result, str) else result.get("html", "")
            metadata = result.get("metadata", {}) if isinstance(result, dict) else {}
        else:  # markdown
            extracted_text = result if isinstance(result, str) else result.get("markdown", "")
            metadata = result.get("metadata", {}) if isinstance(result, dict) else {}
        
        return {
            "success": True,
            "text": extracted_text,
            "format": output_format,
            "metadata": metadata,
            "error": None
        }
    
    def _extract_with_api(
        self,
        document_path: Path,
        output_format: str,
        include_images: bool,
        include_headers_footers: bool,
        page_range: Optional[tuple],
        progress_callback: Optional[callable]
    ) -> Dict[str, Any]:
        """Extract using Datalab API mode (documentation.datalab.to)"""
        import requests
        import time
        from utils.file_handler import detect_file_type
        
        if progress_callback:
            progress_callback(f"Using Chandra Datalab API at {self.api_url}...")
        
        # Datalab API uses multipart/form-data with file upload
        # Endpoint: /api/v1/marker or /api/v1/ocr
        # Authentication: X-API-Key header
        # Returns: request_check_url for polling
        
        headers = {
            "X-API-Key": self.api_key
        }
        
        # Detect file type and set correct MIME type
        file_type, detected_ext = detect_file_type(document_path)
        
        # Determine filename with proper extension for Datalab API validation
        # Datalab API requires files to have recognized extensions (exact match required)
        # See: https://documentation.datalab.to/docs/common/supportedfiletypes
        recognized_extensions = {
            '.pdf': 'application/pdf',
            '.doc': 'application/msword',
            '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            '.xls': 'application/vnd.ms-excel',
            '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            '.ppt': 'application/vnd.ms-powerpoint',
            '.pptx': 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
            '.html': 'text/html',
            '.png': 'image/png',
            '.jpg': 'image/jpeg',  # Note: .jpg uses image/jpeg MIME type
            '.jpeg': 'image/jpeg',
            '.gif': 'image/gif',
            '.tiff': 'image/tiff',  # Use .tiff (not .tif) as per Datalab docs
            '.webp': 'image/webp'
        }
        
        current_ext = document_path.suffix.lower()
        
        # Normalize .tif to .tiff (Datalab expects .tiff)
        if current_ext == '.tif':
            current_ext = '.tiff'
        if detected_ext and detected_ext.lower() == '.tif':
            detected_ext = '.tiff'
        
        # If file has a recognized extension, use it
        if current_ext in recognized_extensions:
            filename = document_path.name
            # Use the MIME type from the recognized extensions map
            content_type = recognized_extensions[current_ext]
        # Otherwise, use detected extension if available
        elif detected_ext and detected_ext.lower() in recognized_extensions:
            filename = document_path.stem + detected_ext
            content_type = recognized_extensions[detected_ext.lower()]
        # Fallback: add extension based on detected file type
        elif file_type == 'pdf':
            filename = document_path.stem + '.pdf'
            content_type = 'application/pdf'
        elif file_type == 'image':
            # Use detected extension or default to .png
            if detected_ext and detected_ext.lower() in recognized_extensions:
                filename = document_path.stem + detected_ext
                content_type = recognized_extensions[detected_ext.lower()]
            else:
                filename = document_path.stem + '.png'
                content_type = 'image/png'
        else:
            # Unknown type - this will likely fail, but try original name
            filename = document_path.name
            content_type = 'application/octet-stream'
        
        # Validate file exists and is readable
        if not document_path.exists():
            return {
                "success": False,
                "error": f"File not found: {document_path}",
                "text": "",
                "format": output_format,
                "metadata": {}
            }
        
        # Validate file is not empty
        file_size = document_path.stat().st_size
        if file_size == 0:
            return {
                "success": False,
                "error": "File is empty",
                "text": "",
                "format": output_format,
                "metadata": {}
            }
        
        # Verify file type matches what we detected
        # Re-detect to ensure we have the right type
        verify_file_type, verify_ext = detect_file_type(document_path)
        if verify_file_type == 'unknown':
            # Try to read first few bytes to see what we actually have
            try:
                with open(document_path, 'rb') as f:
                    first_bytes = f.read(100)
                    if first_bytes.startswith(b'%PDF'):
                        verify_file_type = 'pdf'
                        verify_ext = '.pdf'
                    elif b'<html' in first_bytes.lower() or b'<!doctype' in first_bytes.lower():
                        return {
                            "success": False,
                            "error": "Downloaded file appears to be HTML (possibly a Google Drive error page). Please ensure the file is publicly accessible.",
                            "text": "",
                            "format": output_format,
                            "metadata": {}
                        }
            except Exception as e:
                pass
            
            if verify_file_type == 'unknown':
                return {
                    "success": False,
                    "error": f"Cannot determine file type. File may be corrupted or unsupported format. File size: {file_size} bytes",
                    "text": "",
                    "format": output_format,
                    "metadata": {}
                }
        
        # Update filename and content_type based on verified type
        # Ensure they match Datalab's exact requirements
        if verify_file_type == 'pdf':
            # Ensure PDF files have .pdf extension
            if not filename.lower().endswith('.pdf'):
                filename = document_path.stem + '.pdf'
            content_type = 'application/pdf'
            # Double-check it's actually a PDF
            with open(document_path, 'rb') as f:
                header = f.read(4)
                if not header.startswith(b'%PDF'):
                    return {
                        "success": False,
                        "error": "File does not appear to be a valid PDF (missing PDF header). File may be corrupted.",
                        "text": "",
                        "format": output_format,
                        "metadata": {}
                    }
        elif verify_file_type == 'image':
            # Normalize .tif to .tiff
            if verify_ext and verify_ext.lower() == '.tif':
                verify_ext = '.tiff'
            
            # Use verified extension for images - must match Datalab's supported extensions
            supported_image_exts = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', 
                                   '.gif': 'image/gif', '.tiff': 'image/tiff', '.webp': 'image/webp'}
            
            if verify_ext and verify_ext.lower() in supported_image_exts:
                filename = document_path.stem + verify_ext
                content_type = supported_image_exts[verify_ext.lower()]
            else:
                # Default to PNG if extension not recognized
                filename = document_path.stem + '.png'
                content_type = 'image/png'
        
        # Final validation: Ensure filename extension matches content type
        # This is critical for Datalab API validation
        expected_extensions = {
            'application/pdf': '.pdf',
            'image/png': '.png',
            'image/jpeg': ('.jpg', '.jpeg'),
            'image/gif': '.gif',
            'image/tiff': '.tiff',
            'image/webp': '.webp'
        }
        
        if content_type in expected_extensions:
            expected_exts = expected_extensions[content_type]
            if isinstance(expected_exts, tuple):
                expected_exts = expected_exts
            else:
                expected_exts = (expected_exts,)
            
            # Check if filename has correct extension
            filename_lower = filename.lower()
            if not any(filename_lower.endswith(ext) for ext in expected_exts):
                # Fix the extension
                if content_type == 'image/jpeg':
                    filename = document_path.stem + '.jpg'  # Default to .jpg for JPEG
                else:
                    filename = document_path.stem + expected_exts[0]
        
        # Prepare form data with correct content type
        # Format: (filename, file_handle, content_type) as per Datalab API docs
        # See: https://documentation.datalab.to/api-reference/marker
        file_handle = open(document_path, 'rb')
        file_handle.seek(0)  # Ensure we're at the start of the file
        
        # Use exact format as per Datalab API documentation
        # The filename MUST have the correct extension matching the content type
        files = {
            'file': (filename, file_handle, content_type)
        }
        
        data = {
            'output_format': output_format,
        }
        
        # Optional parameters
        if page_range:
            data['page_range'] = f"{page_range[0]}-{page_range[1]}"
        
        # Use /api/v1/marker for document conversion (supports Chandra)
        # See: https://documentation.datalab.to/api-reference/marker
        endpoint = f"{self.api_url}/api/v1/marker"
        
        try:
            if progress_callback:
                progress_callback(f"Submitting document to Datalab API (filename: {filename}, MIME: {content_type}, size: {file_size} bytes)...")
            
            # Step 1: Submit document
            # Datalab API expects multipart/form-data with exact MIME types
            response = requests.post(
                endpoint,
                files=files,
                data=data,
                headers=headers,
                timeout=60
            )
            
            # Get full error response if request failed
            if not response.ok:
                error_detail = response.text
                try:
                    error_json = response.json()
                    error_detail = error_json.get('detail', error_json.get('error', error_json.get('message', error_detail)))
                    # Include more context in error message
                    error_detail = f"{error_detail} (Uploaded: filename={filename}, content_type={content_type}, size={file_size} bytes)"
                except:
                    error_detail = f"{error_detail[:500]} (Uploaded: filename={filename}, content_type={content_type})"
                
                return {
                    "success": False,
                    "error": f"Datalab API error: {response.status_code} - {error_detail}",
                    "text": "",
                    "format": output_format,
                    "metadata": {}
                }
            
            response.raise_for_status()
            submit_result = response.json()
            
            # Get request_check_url for polling
            request_check_url = submit_result.get('request_check_url')
            if not request_check_url:
                # If API returns result directly (synchronous), use it
                if 'text' in submit_result or 'markdown' in submit_result or 'html' in submit_result:
                    extracted_text = (
                        submit_result.get('markdown') or 
                        submit_result.get('text') or 
                        submit_result.get('html') or 
                        ""
                    )
                    metadata = submit_result.get('metadata', {})
                    
                    return {
                        "success": True,
                        "text": extracted_text,
                        "format": output_format,
                        "metadata": metadata,
                        "error": None
                    }
                else:
                    raise ValueError("No request_check_url or direct result in API response")
            
            # Step 2: Poll for completion
            if progress_callback:
                progress_callback("Waiting for Datalab API processing...")
            
            max_polls = 60  # Maximum 2 minutes (60 * 2 seconds)
            poll_count = 0
            
            while poll_count < max_polls:
                time.sleep(2)  # Poll every 2 seconds
                poll_count += 1
                
                status_response = requests.get(
                    request_check_url,
                    headers=headers,
                    timeout=30
                )
                status_response.raise_for_status()
                status_result = status_response.json()
                
                status = status_result.get('status', '').lower()
                
                if status == 'complete':
                    # Extract result based on output format
                    if output_format == 'markdown':
                        extracted_text = status_result.get('markdown', status_result.get('text', ''))
                    elif output_format == 'html':
                        extracted_text = status_result.get('html', status_result.get('text', ''))
                    elif output_format == 'json':
                        # Return JSON as string
                        import json
                        extracted_text = json.dumps(status_result.get('json', status_result.get('result', {})), ensure_ascii=False, indent=2)
                    else:
                        extracted_text = status_result.get('text', status_result.get('markdown', ''))
                    
                    metadata = status_result.get('metadata', {})
                    
                    if progress_callback:
                        progress_callback("✅ Datalab API processing completed")
                    
                    return {
                        "success": True,
                        "text": extracted_text,
                        "format": output_format,
                        "metadata": metadata,
                        "error": None
                    }
                elif status == 'failed':
                    error_msg = status_result.get('error', 'Processing failed')
                    return {
                        "success": False,
                        "error": f"Datalab API processing failed: {error_msg}",
                        "text": "",
                        "format": output_format,
                        "metadata": {}
                    }
                # Continue polling if status is 'pending' or 'processing'
            
            # Timeout
            return {
                "success": False,
                "error": "Datalab API processing timeout - exceeded maximum polling time",
                "text": "",
                "format": output_format,
                "metadata": {}
            }
            
        except requests.exceptions.HTTPError as e:
            error_msg = f"Datalab API error: {e.response.status_code}"
            if hasattr(e, 'response') and e.response is not None:
                try:
                    error_json = e.response.json()
                    error_detail = error_json.get('detail', error_json.get('error', e.response.text[:500]))
                    error_msg += f" - {error_detail}"
                except:
                    error_msg += f" - {e.response.text[:500]}"
            return {
                "success": False,
                "error": error_msg,
                "text": "",
                "format": output_format,
                "metadata": {}
            }
        except Exception as e:
            error_msg = f"Datalab API request failed: {str(e)}"
            return {
                "success": False,
                "error": error_msg,
                "text": "",
                "format": output_format,
                "metadata": {}
            }
        finally:
            # Close file if opened
            if 'file_handle' in locals() and hasattr(file_handle, 'close'):
                file_handle.close()
    
    def _get_image_mime_type(self, file_path: Path, detected_ext: str) -> str:
        """Get MIME type for image files based on extension
        Uses exact MIME types from Datalab API documentation:
        https://documentation.datalab.to/docs/common/supportedfiletypes
        """
        ext = detected_ext.lower() if detected_ext else file_path.suffix.lower()
        # Map extensions to exact MIME types as per Datalab documentation
        mime_map = {
            '.jpg': 'image/jpeg',   # Note: .jpg uses image/jpeg, not image/jpg
            '.jpeg': 'image/jpeg',
            '.png': 'image/png',
            '.gif': 'image/gif',
            '.tiff': 'image/tiff',
            '.tif': 'image/tiff',
            '.webp': 'image/webp',
            # .bmp is not supported by Datalab, but we'll default to PNG
            '.bmp': 'image/png'
        }
        return mime_map.get(ext, 'image/png')  # Default to PNG if unknown
    
    def _extract_with_vllm(
        self,
        document_path: Path,
        output_format: str,
        include_images: bool,
        include_headers_footers: bool,
        page_range: Optional[tuple],
        progress_callback: Optional[callable]
    ) -> Dict[str, Any]:
        """Extract using vLLM server mode"""
        import requests
        
        if progress_callback:
            progress_callback(f"Using Chandra vLLM server at {self.server_url}...")
        
        # Read document file
        with open(document_path, 'rb') as f:
            files = {'file': (document_path.name, f, 'application/octet-stream')}
            
            data = {
                "output_format": output_format,
                "include_images": include_images,
                "include_headers_footers": include_headers_footers,
            }
            
            if page_range:
                data["page_range"] = f"{page_range[0]}-{page_range[1]}"
            
            # Make request to vLLM server
            response = requests.post(
                f"{self.server_url}/extract",
                files=files,
                data=data,
                timeout=300  # 5 minutes timeout for large documents
            )
            
            response.raise_for_status()
            result = response.json()
        
        extracted_text = result.get("text", "")
        metadata = result.get("metadata", {})
        
        return {
            "success": True,
            "text": extracted_text,
            "format": output_format,
            "metadata": metadata,
            "error": None
        }
    
    def extract_text_simple(self, document_path: Path) -> str:
        """
        Simple extraction that returns just the text string
        
        Args:
            document_path: Path to document
            
        Returns:
            Extracted text as string
        """
        result = self.extract_text(document_path, output_format="markdown")
        if result["success"]:
            return result["text"]
        else:
            raise Exception(result.get("error", "Chandra OCR extraction failed"))
