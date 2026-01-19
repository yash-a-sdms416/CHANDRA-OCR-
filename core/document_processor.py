"""
Core Document Processor Module
Handles document processing with Chandra OCR + Qwen2.5 extraction
Replaces the old Llama 4 Maverick pipeline
"""

import os
from pathlib import Path
from typing import Dict, Optional, Callable
from PIL import Image

from config import Settings, get_settings
from core.preprocessing import PreprocessingPipeline, PreprocessingMode
from core.chandra_ocr import ChandraOCR
from core.qwen_extractor import QwenExtractor


class DocumentProcessor:
    """Processes documents using Chandra OCR + Qwen2.5 extraction"""
    
    def __init__(
        self, 
        document_type: Optional[str] = None,
        settings: Optional[Settings] = None
    ):
        """
        Initialize the document processor
        
        Args:
            document_type: Document type to control optimization behavior
            settings: Settings instance (if None, uses get_settings())
        """
        self.document_type = document_type
        self.settings = settings or get_settings()
        self.preprocessor = PreprocessingPipeline(settings=self.settings)
        self.chandra_ocr = ChandraOCR(settings=self.settings)
        self.qwen_extractor = QwenExtractor(settings=self.settings)
    
    def _get_preprocessing_mode(self) -> PreprocessingMode:
        """
        Get preprocessing mode based on document type and settings
        
        Returns:
            PreprocessingMode enum value (NONE, TOKEN_OPTIMIZATION, or QUALITY_ENHANCEMENT)
        """
        if not self.document_type:
            return PreprocessingMode.TOKEN_OPTIMIZATION  # Default to token optimization
        
        mode_value = self.settings.get_preprocessing_mode(self.document_type)
        return PreprocessingMode(mode_value)
    
    def _preprocess_image(self, image_path: Path) -> Image.Image:
        """
        Preprocess image based on document type and settings
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Preprocessed PIL Image object
        """
        mode = self._get_preprocessing_mode()
        return self.preprocessor.preprocess_from_path(image_path, mode)
    
    def _detect_file_type(self, file_path: Path) -> str:
        """
        Detect if file is PDF or image based on content
        
        Args:
            file_path: Path to the file
            
        Returns:
            'pdf' or 'image'
        """
        try:
            with open(file_path, 'rb') as f:
                header = f.read(12)
            
            # PDF files start with %PDF
            if header.startswith(b'%PDF'):
                return 'pdf'
            
            # Check for image formats
            if (header[:3] == b'\xff\xd8\xff' or  # JPEG
                header[:8] == b'\x89PNG\r\n\x1a\n' or  # PNG
                header[:6] in (b'GIF87a', b'GIF89a') or  # GIF
                (header[:4] == b'RIFF' and header[8:12] == b'WEBP')):  # WebP
                return 'image'
            
            # Fallback: try to open as image
            try:
                img = Image.open(file_path)
                img.verify()
                return 'image'
            except Exception:
                pass
            
            # Fallback: check extension
            ext = file_path.suffix.lower()
            if ext == '.pdf':
                return 'pdf'
            elif ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp', '.tiff']:
                return 'image'
            
            # Default: try as image
            return 'image'
        except Exception:
            # Default: check extension
            ext = file_path.suffix.lower()
            if ext == '.pdf':
                return 'pdf'
            else:
                return 'image'
    
    def process_document(
        self, 
        document_path: Path, 
        prompt: str, 
        progress_callback: Optional[Callable] = None
    ) -> Dict:
        """
        Process a single document (image or PDF) with Chandra OCR + Qwen extraction
        
        Args:
            document_path: Path to the document file (image or PDF)
            prompt: User-provided prompt for field extraction
            progress_callback: Optional callback function for progress updates
            
        Returns:
            Dictionary with processing results
        """
        if progress_callback:
            progress_callback(f"Processing {document_path.name}...")
        
        try:
            # Step 1: Detect file type
            detected_type = self._detect_file_type(document_path)
            is_pdf = detected_type == 'pdf'
            
            if progress_callback:
                progress_callback(f"Detected file type: {detected_type}")
            
            # Step 2: Preprocess if needed (for images, apply preprocessing)
            # Note: Chandra can handle PDFs directly, but we may want to preprocess images
            processed_path = document_path
            if not is_pdf:
                # For images, we can preprocess before OCR
                try:
                    preprocessed_img = self._preprocess_image(document_path)
                    # Save preprocessed image temporarily
                    import tempfile
                    temp_dir = Path(tempfile.gettempdir())
                    processed_path = temp_dir / f"preprocessed_{document_path.name}"
                    preprocessed_img.save(processed_path, format='JPEG', quality=self.settings.jpeg_quality)
                    if progress_callback:
                        progress_callback("Image preprocessing completed")
                except Exception as e:
                    if progress_callback:
                        progress_callback(f"⚠️ Preprocessing failed, using original: {str(e)}")
                    processed_path = document_path
            
            # Step 3: Extract text using Chandra OCR
            if progress_callback:
                progress_callback("Extracting text with Chandra OCR...")
            
            ocr_result = self.chandra_ocr.extract_text(
                document_path=processed_path,
                output_format="markdown",  # Use markdown for cleaner text
                progress_callback=progress_callback
            )
            
            if not ocr_result.get("success", False):
                return {
                    "success": False,
                    "error": ocr_result.get("error", "Chandra OCR extraction failed"),
                    "document_path": str(document_path),
                    "model": "Chandra + Qwen2.5-7B-Instruct",
                    "prompt": prompt
                }
            
            ocr_text = ocr_result.get("text", "")
            
            if not ocr_text or len(ocr_text.strip()) == 0:
                return {
                    "success": False,
                    "error": "Chandra OCR extracted no text from document",
                    "document_path": str(document_path),
                    "model": "Chandra + Qwen2.5-7B-Instruct",
                    "prompt": prompt
                }
            
            if progress_callback:
                progress_callback(f"✅ Extracted {len(ocr_text)} characters from document")
            
            # Step 4: Extract fields using Qwen2.5
            if progress_callback:
                progress_callback("Extracting fields with Qwen2.5-7B-Instruct...")
            
            extraction_result = self.qwen_extractor.extract_fields(
                ocr_text=ocr_text,
                prompt=prompt,
                progress_callback=progress_callback
            )
            
            if not extraction_result.get("success", False):
                return {
                    "success": False,
                    "error": extraction_result.get("error", "Qwen extraction failed"),
                    "document_path": str(document_path),
                    "model": "Chandra + Qwen2.5-7B-Instruct",
                    "prompt": prompt,
                    "ocr_text": ocr_text[:500]  # Include first 500 chars for debugging
                }
            
            extracted_content = extraction_result.get("content", "")
            
            if progress_callback:
                progress_callback(f"✅ Completed {document_path.name}")
            
            # Clean up temporary preprocessed file if created
            if processed_path != document_path and processed_path.exists():
                try:
                    processed_path.unlink()
                except Exception:
                    pass  # Ignore cleanup errors
            
            return {
                "success": True,
                "content": extracted_content,
                "document_path": str(document_path),
                "model": "Chandra + Qwen2.5-7B-Instruct",
                "prompt": prompt,
                "is_pdf": is_pdf,
                "ocr_text_length": len(ocr_text),
                "pages_processed": ocr_result.get("metadata", {}).get("pages", 1)
            }
            
        except Exception as e:
            error_msg = f"Error: {str(e)}"
            if progress_callback:
                progress_callback(f"❌ Error: {error_msg}")
            return {
                "success": False,
                "error": error_msg,
                "document_path": str(document_path),
                "model": "Chandra + Qwen2.5-7B-Instruct",
                "prompt": prompt
            }
    
    def close(self):
        """Close any open connections"""
        # Qwen and Chandra don't need explicit closing, but this method
        # is kept for API compatibility
        pass
