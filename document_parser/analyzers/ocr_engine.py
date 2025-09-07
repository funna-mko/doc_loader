"""OCR processing engine with image preprocessing and confidence evaluation."""

import logging
from typing import List, Dict, Any, Optional, Tuple, Union
import numpy as np
import cv2
from PIL import Image, ImageEnhance, ImageFilter
import pytesseract
import easyocr
from dataclasses import dataclass

from ..models.analysis import OCRResult
from ..models.document import BoundingBox


logger = logging.getLogger(__name__)


@dataclass
class OCRConfig:
    """Configuration for OCR processing."""
    use_tesseract: bool = True
    use_easyocr: bool = True
    tesseract_config: str = '--oem 3 --psm 6'
    easyocr_languages: List[str] = None
    confidence_threshold: float = 0.5
    preprocessing_enabled: bool = True
    
    def __post_init__(self):
        if self.easyocr_languages is None:
            self.easyocr_languages = ['en', 'ja']


class ImagePreprocessor:
    """Image preprocessing utilities for OCR enhancement."""
    
    @staticmethod
    def denoise_image(image: np.ndarray) -> np.ndarray:
        """
        Remove noise from image using morphological operations.
        
        Args:
            image: Input image as numpy array
            
        Returns:
            Denoised image
        """
        # Convert to grayscale if needed
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()
        
        # Apply morphological opening to remove noise
        kernel = np.ones((2, 2), np.uint8)
        denoised = cv2.morphologyEx(gray, cv2.MORPH_OPEN, kernel)
        
        # Apply Gaussian blur to smooth the image
        denoised = cv2.GaussianBlur(denoised, (3, 3), 0)
        
        return denoised
    
    @staticmethod
    def enhance_contrast(image: np.ndarray) -> np.ndarray:
        """
        Enhance image contrast using CLAHE (Contrast Limited Adaptive Histogram Equalization).
        
        Args:
            image: Input image as numpy array
            
        Returns:
            Contrast-enhanced image
        """
        # Convert to grayscale if needed
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()
        
        # Apply CLAHE
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(gray)
        
        return enhanced
    
    @staticmethod
    def binarize_image(image: np.ndarray) -> np.ndarray:
        """
        Convert image to binary using adaptive thresholding.
        
        Args:
            image: Input image as numpy array
            
        Returns:
            Binary image
        """
        # Convert to grayscale if needed
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()
        
        # Apply adaptive thresholding
        binary = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
        )
        
        return binary
    
    @staticmethod
    def correct_skew(image: np.ndarray) -> np.ndarray:
        """
        Correct image skew using Hough line detection.
        
        Args:
            image: Input image as numpy array
            
        Returns:
            Skew-corrected image
        """
        # Convert to grayscale if needed
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()
        
        # Edge detection
        edges = cv2.Canny(gray, 50, 150, apertureSize=3)
        
        # Hough line detection
        lines = cv2.HoughLines(edges, 1, np.pi/180, threshold=100)
        
        if lines is not None:
            # Calculate average angle
            angles = []
            for line in lines[:10]:  # Use first 10 lines
                if len(line) >= 2:
                    rho, theta = line[0], line[1]
                    angle = theta * 180 / np.pi - 90
                    angles.append(angle)
            
            if angles:
                avg_angle = np.mean(angles)
                
                # Rotate image if skew is significant
                if abs(avg_angle) > 0.5:
                    h, w = gray.shape
                    center = (w // 2, h // 2)
                    rotation_matrix = cv2.getRotationMatrix2D(center, avg_angle, 1.0)
                    corrected = cv2.warpAffine(image, rotation_matrix, (w, h), 
                                             flags=cv2.INTER_CUBIC, 
                                             borderMode=cv2.BORDER_REPLICATE)
                    return corrected
        
        return image
    
    def preprocess_image(self, image: Union[np.ndarray, Image.Image]) -> np.ndarray:
        """
        Apply comprehensive preprocessing pipeline to enhance OCR accuracy.
        
        Args:
            image: Input image (PIL Image or numpy array)
            
        Returns:
            Preprocessed image as numpy array
        """
        # Convert PIL Image to numpy array if needed
        if isinstance(image, Image.Image):
            image_array = np.array(image)
        else:
            image_array = image.copy()
        
        # Apply preprocessing steps
        processed = self.denoise_image(image_array)
        processed = self.enhance_contrast(processed)
        processed = self.correct_skew(processed)
        processed = self.binarize_image(processed)
        
        return processed


class OCREngine:
    """OCR processing engine with multiple OCR backends and confidence evaluation."""
    
    def __init__(self, config: Optional[OCRConfig] = None):
        """
        Initialize OCR engine.
        
        Args:
            config: OCR configuration settings
        """
        self.config = config or OCRConfig()
        self.preprocessor = ImagePreprocessor()
        self._easyocr_reader = None
        
        # Initialize EasyOCR reader if enabled
        if self.config.use_easyocr:
            try:
                self._easyocr_reader = easyocr.Reader(self.config.easyocr_languages)
                logger.info(f"EasyOCR initialized with languages: {self.config.easyocr_languages}")
            except Exception as e:
                logger.warning(f"Failed to initialize EasyOCR: {e}")
                self.config.use_easyocr = False
    
    def _tesseract_ocr(self, image: np.ndarray) -> List[Dict[str, Any]]:
        """
        Perform OCR using Tesseract.
        
        Args:
            image: Preprocessed image
            
        Returns:
            List of OCR results with bounding boxes and confidence scores
        """
        try:
            # Get detailed OCR data
            data = pytesseract.image_to_data(
                image, 
                config=self.config.tesseract_config,
                output_type=pytesseract.Output.DICT
            )
            
            results = []
            n_boxes = len(data['level'])
            
            for i in range(n_boxes):
                # Filter out low confidence and empty text
                confidence = int(data['conf'][i])
                text = data['text'][i].strip()
                
                if confidence > 0 and text:
                    # Create bounding box
                    x, y, w, h = data['left'][i], data['top'][i], data['width'][i], data['height'][i]
                    bbox = BoundingBox(x=x, y=y, width=w, height=h)
                    
                    results.append({
                        'text': text,
                        'bbox': bbox,
                        'confidence': confidence / 100.0,  # Convert to 0-1 scale
                        'engine': 'tesseract'
                    })
            
            return results
            
        except Exception as e:
            logger.error(f"Tesseract OCR failed: {e}")
            return []
    
    def _easyocr_ocr(self, image: np.ndarray) -> List[Dict[str, Any]]:
        """
        Perform OCR using EasyOCR.
        
        Args:
            image: Preprocessed image
            
        Returns:
            List of OCR results with bounding boxes and confidence scores
        """
        if not self._easyocr_reader:
            return []
        
        try:
            # Perform OCR
            results_raw = self._easyocr_reader.readtext(image)
            
            results = []
            for bbox_coords, text, confidence in results_raw:
                if confidence > 0 and text.strip():
                    # Convert EasyOCR bbox format to our format
                    # EasyOCR returns [[x1,y1], [x2,y1], [x2,y2], [x1,y2]]
                    x1, y1 = bbox_coords[0]
                    x2, y2 = bbox_coords[2]
                    
                    bbox = BoundingBox(
                        x=int(x1), 
                        y=int(y1), 
                        width=int(x2 - x1), 
                        height=int(y2 - y1)
                    )
                    
                    results.append({
                        'text': text.strip(),
                        'bbox': bbox,
                        'confidence': confidence,
                        'engine': 'easyocr'
                    })
            
            return results
            
        except Exception as e:
            logger.error(f"EasyOCR failed: {e}")
            return []
    
    def _merge_ocr_results(self, tesseract_results: List[Dict[str, Any]], 
                          easyocr_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Merge and deduplicate results from multiple OCR engines.
        
        Args:
            tesseract_results: Results from Tesseract
            easyocr_results: Results from EasyOCR
            
        Returns:
            Merged and deduplicated results
        """
        all_results = tesseract_results + easyocr_results
        
        if not all_results:
            return []
        
        # Sort by confidence (highest first)
        all_results.sort(key=lambda x: x['confidence'], reverse=True)
        
        # Simple deduplication based on text similarity and bbox overlap
        merged_results = []
        
        for result in all_results:
            is_duplicate = False
            
            for existing in merged_results:
                # Check text similarity
                text_similarity = self._calculate_text_similarity(
                    result['text'], existing['text']
                )
                
                # Check bbox overlap
                bbox_overlap = self._calculate_bbox_overlap(
                    result['bbox'], existing['bbox']
                )
                
                # Consider duplicate if high text similarity and bbox overlap
                if text_similarity > 0.8 and bbox_overlap > 0.5:
                    is_duplicate = True
                    # Keep the one with higher confidence
                    if result['confidence'] > existing['confidence']:
                        merged_results.remove(existing)
                        merged_results.append(result)
                    break
            
            if not is_duplicate:
                merged_results.append(result)
        
        return merged_results
    
    def _calculate_text_similarity(self, text1: str, text2: str) -> float:
        """
        Calculate text similarity using simple character-based comparison.
        
        Args:
            text1: First text string
            text2: Second text string
            
        Returns:
            Similarity score between 0 and 1
        """
        if not text1 or not text2:
            return 0.0
        
        # Simple Jaccard similarity on character level
        set1 = set(text1.lower())
        set2 = set(text2.lower())
        
        intersection = len(set1.intersection(set2))
        union = len(set1.union(set2))
        
        return intersection / union if union > 0 else 0.0
    
    def _calculate_bbox_overlap(self, bbox1: BoundingBox, bbox2: BoundingBox) -> float:
        """
        Calculate bounding box overlap ratio.
        
        Args:
            bbox1: First bounding box
            bbox2: Second bounding box
            
        Returns:
            Overlap ratio between 0 and 1
        """
        # Calculate intersection
        x1 = max(bbox1.x, bbox2.x)
        y1 = max(bbox1.y, bbox2.y)
        x2 = min(bbox1.x + bbox1.width, bbox2.x + bbox2.width)
        y2 = min(bbox1.y + bbox1.height, bbox2.y + bbox2.height)
        
        if x2 <= x1 or y2 <= y1:
            return 0.0
        
        intersection_area = (x2 - x1) * (y2 - y1)
        
        # Calculate union
        area1 = bbox1.width * bbox1.height
        area2 = bbox2.width * bbox2.height
        union_area = area1 + area2 - intersection_area
        
        return intersection_area / union_area if union_area > 0 else 0.0
    
    def _post_process_results(self, results: List[Dict[str, Any]]) -> List[OCRResult]:
        """
        Post-process OCR results to improve accuracy and filter low-confidence results.
        
        Args:
            results: Raw OCR results
            
        Returns:
            Post-processed OCR results
        """
        processed_results = []
        
        for result in results:
            text = result['text']
            confidence = result['confidence']
            
            # Skip low-confidence results
            if confidence < self.config.confidence_threshold:
                continue
            
            # Basic text cleaning
            text = self._clean_text(text)
            
            # Skip if text becomes empty after cleaning
            if not text:
                continue
            
            # Detect language (simple heuristic)
            language = self._detect_language(text)
            
            ocr_result = OCRResult(
                text=text,
                position=result['bbox'],
                confidence=confidence,
                language=language
            )
            
            processed_results.append(ocr_result)
        
        return processed_results
    
    def _clean_text(self, text: str) -> str:
        """
        Clean and normalize extracted text.
        
        Args:
            text: Raw extracted text
            
        Returns:
            Cleaned text
        """
        # Remove excessive whitespace
        text = ' '.join(text.split())
        
        # Remove common OCR artifacts
        text = text.replace('|', 'I')  # Common misrecognition
        text = text.replace('0', 'O')  # In some contexts
        
        # Remove non-printable characters
        text = ''.join(char for char in text if char.isprintable())
        
        return text.strip()
    
    def _detect_language(self, text: str) -> Optional[str]:
        """
        Simple language detection based on character patterns.
        
        Args:
            text: Text to analyze
            
        Returns:
            Detected language code or None
        """
        # Simple heuristic: check for Japanese characters
        japanese_chars = sum(1 for char in text if '\u3040' <= char <= '\u309F' or 
                           '\u30A0' <= char <= '\u30FF' or 
                           '\u4E00' <= char <= '\u9FAF')
        
        if japanese_chars > len(text) * 0.1:  # More than 10% Japanese characters
            return 'ja'
        else:
            return 'en'
    
    def extract_text(self, image: Union[np.ndarray, Image.Image]) -> List[OCRResult]:
        """
        Extract text from image using OCR with preprocessing and confidence evaluation.
        
        Args:
            image: Input image (PIL Image or numpy array)
            
        Returns:
            List of OCR results with confidence scores
        """
        logger.info("Starting OCR text extraction")
        
        # Preprocess image if enabled
        if self.config.preprocessing_enabled:
            processed_image = self.preprocessor.preprocess_image(image)
        else:
            if isinstance(image, Image.Image):
                processed_image = np.array(image)
            else:
                processed_image = image
        
        # Collect results from enabled OCR engines
        tesseract_results = []
        easyocr_results = []
        
        if self.config.use_tesseract:
            logger.debug("Running Tesseract OCR")
            tesseract_results = self._tesseract_ocr(processed_image)
        
        if self.config.use_easyocr:
            logger.debug("Running EasyOCR")
            easyocr_results = self._easyocr_ocr(processed_image)
        
        # Merge results from multiple engines
        merged_results = self._merge_ocr_results(tesseract_results, easyocr_results)
        
        # Post-process and filter results
        final_results = self._post_process_results(merged_results)
        
        logger.info(f"OCR extraction completed. Found {len(final_results)} text regions")
        
        return final_results
    
    def extract_text_batch(self, images: List[Union[np.ndarray, Image.Image]]) -> List[List[OCRResult]]:
        """
        Extract text from multiple images in batch.
        
        Args:
            images: List of input images
            
        Returns:
            List of OCR results for each image
        """
        results = []
        
        for i, image in enumerate(images):
            logger.debug(f"Processing image {i+1}/{len(images)}")
            image_results = self.extract_text(image)
            results.append(image_results)
        
        return results