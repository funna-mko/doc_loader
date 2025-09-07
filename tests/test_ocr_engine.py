"""Tests for OCR processing engine."""

import pytest
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from unittest.mock import Mock, patch, MagicMock

from document_parser.analyzers.ocr_engine import (
    OCREngine, OCRConfig, ImagePreprocessor
)
from document_parser.models.analysis import OCRResult
from document_parser.models.document import BoundingBox


class TestImagePreprocessor:
    """Test cases for image preprocessing functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.preprocessor = ImagePreprocessor()
        
        # Create a simple test image
        self.test_image = np.ones((100, 100, 3), dtype=np.uint8) * 255
        # Add some noise
        noise = np.random.randint(0, 50, (100, 100, 3))
        self.test_image = np.clip(self.test_image - noise, 0, 255).astype(np.uint8)
    
    def test_denoise_image(self):
        """Test image denoising functionality."""
        denoised = self.preprocessor.denoise_image(self.test_image)
        
        assert denoised is not None
        assert denoised.shape[:2] == self.test_image.shape[:2]
        assert len(denoised.shape) == 2  # Should be grayscale
    
    def test_enhance_contrast(self):
        """Test contrast enhancement."""
        enhanced = self.preprocessor.enhance_contrast(self.test_image)
        
        assert enhanced is not None
        assert enhanced.shape[:2] == self.test_image.shape[:2]
        assert len(enhanced.shape) == 2  # Should be grayscale
    
    def test_binarize_image(self):
        """Test image binarization."""
        binary = self.preprocessor.binarize_image(self.test_image)
        
        assert binary is not None
        assert binary.shape[:2] == self.test_image.shape[:2]
        assert len(binary.shape) == 2  # Should be grayscale
        # Should be binary (only 0 and 255 values)
        unique_values = np.unique(binary)
        assert len(unique_values) <= 2
    
    def test_correct_skew(self):
        """Test skew correction."""
        corrected = self.preprocessor.correct_skew(self.test_image)
        
        assert corrected is not None
        assert corrected.shape == self.test_image.shape
    
    def test_preprocess_image_numpy(self):
        """Test full preprocessing pipeline with numpy array."""
        processed = self.preprocessor.preprocess_image(self.test_image)
        
        assert processed is not None
        assert processed.shape[:2] == self.test_image.shape[:2]
        assert len(processed.shape) == 2  # Should be grayscale
    
    def test_preprocess_image_pil(self):
        """Test full preprocessing pipeline with PIL Image."""
        pil_image = Image.fromarray(self.test_image)
        processed = self.preprocessor.preprocess_image(pil_image)
        
        assert processed is not None
        assert isinstance(processed, np.ndarray)
        assert len(processed.shape) == 2  # Should be grayscale


class TestOCRConfig:
    """Test cases for OCR configuration."""
    
    def test_default_config(self):
        """Test default configuration values."""
        config = OCRConfig()
        
        assert config.use_tesseract is True
        assert config.use_easyocr is True
        assert config.tesseract_config == '--oem 3 --psm 6'
        assert config.easyocr_languages == ['en', 'ja']
        assert config.confidence_threshold == 0.5
        assert config.preprocessing_enabled is True
    
    def test_custom_config(self):
        """Test custom configuration values."""
        config = OCRConfig(
            use_tesseract=False,
            use_easyocr=True,
            confidence_threshold=0.8,
            easyocr_languages=['en']
        )
        
        assert config.use_tesseract is False
        assert config.use_easyocr is True
        assert config.confidence_threshold == 0.8
        assert config.easyocr_languages == ['en']


class TestOCREngine:
    """Test cases for OCR engine functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.config = OCRConfig(
            use_tesseract=True,
            use_easyocr=True,
            confidence_threshold=0.5
        )
        
        # Create a simple test image with text
        self.test_image = self._create_test_image_with_text("Hello World")
    
    def _create_test_image_with_text(self, text: str) -> np.ndarray:
        """Create a test image with text for OCR testing."""
        # Create a white image
        img = Image.new('RGB', (200, 100), color='white')
        draw = ImageDraw.Draw(img)
        
        # Try to use a font, fall back to default if not available
        try:
            font = ImageFont.truetype("arial.ttf", 20)
        except (OSError, IOError):
            font = ImageFont.load_default()
        
        # Draw text
        draw.text((10, 30), text, fill='black', font=font)
        
        return np.array(img)
    
    @patch('document_parser.analyzers.ocr_engine.easyocr.Reader')
    def test_ocr_engine_initialization(self, mock_easyocr):
        """Test OCR engine initialization."""
        mock_reader = Mock()
        mock_easyocr.return_value = mock_reader
        
        engine = OCREngine(self.config)
        
        assert engine.config == self.config
        assert engine.preprocessor is not None
        mock_easyocr.assert_called_once_with(['en', 'ja'])
    
    @patch('document_parser.analyzers.ocr_engine.easyocr.Reader')
    def test_ocr_engine_initialization_easyocr_disabled(self, mock_easyocr):
        """Test OCR engine initialization with EasyOCR disabled."""
        config = OCRConfig(use_easyocr=False)
        engine = OCREngine(config)
        
        assert engine._easyocr_reader is None
        mock_easyocr.assert_not_called()
    
    @patch('document_parser.analyzers.ocr_engine.easyocr.Reader')
    @patch('document_parser.analyzers.ocr_engine.pytesseract.image_to_data')
    def test_tesseract_ocr(self, mock_tesseract, mock_easyocr):
        """Test Tesseract OCR functionality."""
        # Mock Tesseract response
        mock_tesseract.return_value = {
            'level': [1, 2],
            'page_num': [1, 1],
            'block_num': [1, 1],
            'par_num': [1, 1],
            'line_num': [1, 1],
            'word_num': [1, 2],
            'left': [10, 50],
            'top': [20, 20],
            'width': [30, 40],
            'height': [15, 15],
            'conf': [85, 90],
            'text': ['Hello', 'World']
        }
        
        mock_reader = Mock()
        mock_easyocr.return_value = mock_reader
        
        engine = OCREngine(self.config)
        results = engine._tesseract_ocr(self.test_image)
        
        assert len(results) == 2
        assert results[0]['text'] == 'Hello'
        assert results[0]['confidence'] == 0.85
        assert results[0]['engine'] == 'tesseract'
        assert isinstance(results[0]['bbox'], BoundingBox)
    
    @patch('document_parser.analyzers.ocr_engine.easyocr.Reader')
    def test_easyocr_ocr(self, mock_easyocr):
        """Test EasyOCR functionality."""
        # Mock EasyOCR response
        mock_reader = Mock()
        mock_reader.readtext.return_value = [
            ([[10, 20], [40, 20], [40, 35], [10, 35]], 'Hello', 0.85),
            ([[50, 20], [90, 20], [90, 35], [50, 35]], 'World', 0.90)
        ]
        mock_easyocr.return_value = mock_reader
        
        engine = OCREngine(self.config)
        results = engine._easyocr_ocr(self.test_image)
        
        assert len(results) == 2
        assert results[0]['text'] == 'Hello'
        assert results[0]['confidence'] == 0.85
        assert results[0]['engine'] == 'easyocr'
        assert isinstance(results[0]['bbox'], BoundingBox)
    
    @patch('document_parser.analyzers.ocr_engine.easyocr.Reader')
    def test_merge_ocr_results(self, mock_easyocr):
        """Test merging results from multiple OCR engines."""
        mock_reader = Mock()
        mock_easyocr.return_value = mock_reader
        
        engine = OCREngine(self.config)
        
        tesseract_results = [
            {
                'text': 'Hello',
                'bbox': BoundingBox(x=10, y=20, width=30, height=15),
                'confidence': 0.85,
                'engine': 'tesseract'
            }
        ]
        
        easyocr_results = [
            {
                'text': 'Hello',
                'bbox': BoundingBox(x=12, y=22, width=28, height=13),
                'confidence': 0.90,
                'engine': 'easyocr'
            },
            {
                'text': 'World',
                'bbox': BoundingBox(x=50, y=20, width=40, height=15),
                'confidence': 0.88,
                'engine': 'easyocr'
            }
        ]
        
        merged = engine._merge_ocr_results(tesseract_results, easyocr_results)
        
        # Should keep the higher confidence "Hello" and the unique "World"
        assert len(merged) == 2
        hello_result = next(r for r in merged if r['text'] == 'Hello')
        assert hello_result['confidence'] == 0.90  # EasyOCR had higher confidence
    
    def test_calculate_text_similarity(self):
        """Test text similarity calculation."""
        engine = OCREngine(self.config)
        
        # Identical text
        assert engine._calculate_text_similarity("Hello", "Hello") == 1.0
        
        # Similar text (missing one character)
        similarity = engine._calculate_text_similarity("Hello", "Helo")
        # The Jaccard similarity for "Hello" vs "Helo" is actually 1.0 because 
        # they have the same unique characters {h,e,l,o}
        assert similarity == 1.0
        
        # Different text with some overlap
        similarity = engine._calculate_text_similarity("Hello", "Help")
        assert 0.5 <= similarity < 1.0
        
        # Completely different text
        similarity = engine._calculate_text_similarity("Hello", "World")
        assert similarity < 0.5
        
        # Empty text
        assert engine._calculate_text_similarity("", "Hello") == 0.0
    
    def test_calculate_bbox_overlap(self):
        """Test bounding box overlap calculation."""
        engine = OCREngine(self.config)
        
        bbox1 = BoundingBox(x=10, y=10, width=20, height=20)
        bbox2 = BoundingBox(x=15, y=15, width=20, height=20)
        bbox3 = BoundingBox(x=50, y=50, width=20, height=20)
        
        # Overlapping boxes
        overlap = engine._calculate_bbox_overlap(bbox1, bbox2)
        assert 0 < overlap < 1
        
        # Non-overlapping boxes
        overlap = engine._calculate_bbox_overlap(bbox1, bbox3)
        assert overlap == 0.0
        
        # Identical boxes
        overlap = engine._calculate_bbox_overlap(bbox1, bbox1)
        assert overlap == 1.0
    
    def test_clean_text(self):
        """Test text cleaning functionality."""
        engine = OCREngine(self.config)
        
        # Test whitespace normalization
        assert engine._clean_text("  Hello   World  ") == "Hello World"
        
        # Test artifact removal
        assert engine._clean_text("He||o W0rld") == "HeIIo WOrld"
        
        # Test empty result
        assert engine._clean_text("   ") == ""
    
    def test_detect_language(self):
        """Test language detection."""
        engine = OCREngine(self.config)
        
        # English text
        assert engine._detect_language("Hello World") == "en"
        
        # Japanese text (hiragana)
        assert engine._detect_language("こんにちは") == "ja"
        
        # Japanese text (katakana)
        assert engine._detect_language("コンニチハ") == "ja"
        
        # Mixed text with Japanese characters
        assert engine._detect_language("Hello こんにちは") == "ja"
    
    @patch('document_parser.analyzers.ocr_engine.easyocr.Reader')
    @patch('document_parser.analyzers.ocr_engine.pytesseract.image_to_data')
    def test_extract_text_integration(self, mock_tesseract, mock_easyocr):
        """Test full text extraction pipeline."""
        # Mock responses
        mock_tesseract.return_value = {
            'level': [1],
            'page_num': [1],
            'block_num': [1],
            'par_num': [1],
            'line_num': [1],
            'word_num': [1],
            'left': [10],
            'top': [20],
            'width': [30],
            'height': [15],
            'conf': [85],
            'text': ['Hello']
        }
        
        mock_reader = Mock()
        mock_reader.readtext.return_value = [
            ([[10, 20], [40, 20], [40, 35], [10, 35]], 'Hello', 0.90)
        ]
        mock_easyocr.return_value = mock_reader
        
        engine = OCREngine(self.config)
        results = engine.extract_text(self.test_image)
        
        assert len(results) >= 1
        assert all(isinstance(result, OCRResult) for result in results)
        assert all(result.confidence >= self.config.confidence_threshold for result in results)
    
    @patch('document_parser.analyzers.ocr_engine.easyocr.Reader')
    def test_extract_text_batch(self, mock_easyocr):
        """Test batch text extraction."""
        mock_reader = Mock()
        mock_reader.readtext.return_value = []
        mock_easyocr.return_value = mock_reader
        
        engine = OCREngine(self.config)
        images = [self.test_image, self.test_image]
        
        results = engine.extract_text_batch(images)
        
        assert len(results) == 2
        assert all(isinstance(image_results, list) for image_results in results)
    
    @patch('document_parser.analyzers.ocr_engine.easyocr.Reader')
    def test_low_confidence_filtering(self, mock_easyocr):
        """Test that low confidence results are filtered out."""
        mock_reader = Mock()
        mock_reader.readtext.return_value = [
            ([[10, 20], [40, 20], [40, 35], [10, 35]], 'LowConf', 0.3),  # Below threshold
            ([[50, 20], [90, 20], [90, 35], [50, 35]], 'HighConf', 0.8)  # Above threshold
        ]
        mock_easyocr.return_value = mock_reader
        
        config = OCRConfig(use_tesseract=False, confidence_threshold=0.5)
        engine = OCREngine(config)
        
        results = engine.extract_text(self.test_image)
        
        # Should only return the high confidence result
        assert len(results) == 1
        assert results[0].text == 'HighConf'
        assert results[0].confidence == 0.8


if __name__ == '__main__':
    pytest.main([__file__])