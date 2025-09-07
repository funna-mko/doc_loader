"""Integration tests for OCR engine with document parser components."""

import pytest
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from unittest.mock import Mock, patch

from document_parser.analyzers import OCREngine, OCRConfig
from document_parser.models.document import BoundingBox
from document_parser.models.analysis import OCRResult


class TestOCRIntegration:
    """Integration tests for OCR engine."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.config = OCRConfig(
            use_tesseract=False,  # Disable for faster testing
            use_easyocr=True,
            confidence_threshold=0.3
        )
    
    def _create_test_image(self, text: str = "Test Document") -> Image.Image:
        """Create a test image with text."""
        img = Image.new('RGB', (300, 100), color='white')
        draw = ImageDraw.Draw(img)
        
        try:
            font = ImageFont.load_default()
        except:
            font = None
        
        draw.text((10, 30), text, fill='black', font=font)
        return img
    
    @patch('document_parser.analyzers.ocr_engine.easyocr.Reader')
    def test_ocr_engine_import_and_initialization(self, mock_easyocr):
        """Test that OCR engine can be imported and initialized properly."""
        mock_reader = Mock()
        mock_easyocr.return_value = mock_reader
        
        # Should be able to import and create OCR engine
        engine = OCREngine(self.config)
        
        assert engine is not None
        assert engine.config == self.config
        assert engine._easyocr_reader == mock_reader
    
    @patch('document_parser.analyzers.ocr_engine.easyocr.Reader')
    def test_ocr_result_model_compatibility(self, mock_easyocr):
        """Test that OCR results are compatible with document models."""
        # Mock EasyOCR response
        mock_reader = Mock()
        mock_reader.readtext.return_value = [
            ([[10, 20], [100, 20], [100, 40], [10, 40]], 'Test Document', 0.85)
        ]
        mock_easyocr.return_value = mock_reader
        
        engine = OCREngine(self.config)
        test_image = self._create_test_image()
        
        results = engine.extract_text(test_image)
        
        # Verify results structure
        assert len(results) == 1
        result = results[0]
        
        # Check that result is proper OCRResult instance
        assert isinstance(result, OCRResult)
        assert result.text == 'Test Document'
        assert result.confidence == 0.85
        assert isinstance(result.position, BoundingBox)
        assert result.position.x == 10
        assert result.position.y == 20
        assert result.position.width == 90
        assert result.position.height == 20
    
    @patch('document_parser.analyzers.ocr_engine.easyocr.Reader')
    def test_ocr_with_document_metadata(self, mock_easyocr):
        """Test OCR integration with document metadata structures."""
        mock_reader = Mock()
        mock_reader.readtext.return_value = [
            ([[5, 10], [95, 10], [95, 30], [5, 30]], 'Title: Test Doc', 0.90),
            ([[5, 40], [150, 40], [150, 60], [5, 60]], 'Content: Sample text', 0.85)
        ]
        mock_easyocr.return_value = mock_reader
        
        engine = OCREngine(self.config)
        test_image = self._create_test_image()
        
        results = engine.extract_text(test_image)
        
        # Verify multiple text regions
        assert len(results) == 2
        
        # Check title region
        title_result = results[0]
        assert 'Title' in title_result.text
        assert title_result.confidence == 0.90
        
        # Check content region
        content_result = results[1]
        assert 'Content' in content_result.text
        assert content_result.confidence == 0.85
        
        # Verify all results have proper structure
        for result in results:
            assert isinstance(result, OCRResult)
            assert isinstance(result.position, BoundingBox)
            assert result.confidence >= self.config.confidence_threshold
    
    @patch('document_parser.analyzers.ocr_engine.easyocr.Reader')
    def test_ocr_confidence_filtering(self, mock_easyocr):
        """Test that OCR properly filters results based on confidence threshold."""
        mock_reader = Mock()
        mock_reader.readtext.return_value = [
            ([[10, 20], [100, 20], [100, 40], [10, 40]], 'High Confidence', 0.85),
            ([[10, 50], [100, 50], [100, 70], [10, 70]], 'Low Confidence', 0.15)  # Below threshold
        ]
        mock_easyocr.return_value = mock_reader
        
        config = OCRConfig(
            use_tesseract=False,
            use_easyocr=True,
            confidence_threshold=0.5
        )
        
        engine = OCREngine(config)
        test_image = self._create_test_image()
        
        results = engine.extract_text(test_image)
        
        # Should only return high confidence result
        assert len(results) == 1
        assert results[0].text == 'High Confidence'
        assert results[0].confidence == 0.85
    
    @patch('document_parser.analyzers.ocr_engine.easyocr.Reader')
    def test_ocr_language_detection(self, mock_easyocr):
        """Test OCR language detection functionality."""
        mock_reader = Mock()
        mock_reader.readtext.return_value = [
            ([[10, 20], [100, 20], [100, 40], [10, 40]], 'English Text', 0.85),
            ([[10, 50], [100, 50], [100, 70], [10, 70]], 'こんにちは', 0.80)  # Japanese
        ]
        mock_easyocr.return_value = mock_reader
        
        engine = OCREngine(self.config)
        test_image = self._create_test_image()
        
        results = engine.extract_text(test_image)
        
        assert len(results) == 2
        
        # Check English text detection
        english_result = next(r for r in results if 'English' in r.text)
        assert english_result.language == 'en'
        
        # Check Japanese text detection
        japanese_result = next(r for r in results if 'こんにちは' in r.text)
        assert japanese_result.language == 'ja'
    
    def test_ocr_config_validation(self):
        """Test OCR configuration validation."""
        # Test default config
        default_config = OCRConfig()
        assert default_config.use_tesseract is True
        assert default_config.use_easyocr is True
        assert default_config.easyocr_languages == ['en', 'ja']
        
        # Test custom config
        custom_config = OCRConfig(
            use_tesseract=False,
            confidence_threshold=0.8,
            easyocr_languages=['en']
        )
        assert custom_config.use_tesseract is False
        assert custom_config.confidence_threshold == 0.8
        assert custom_config.easyocr_languages == ['en']
    
    @patch('document_parser.analyzers.ocr_engine.easyocr.Reader')
    def test_ocr_error_handling(self, mock_easyocr):
        """Test OCR error handling and graceful degradation."""
        # Mock EasyOCR to raise an exception
        mock_reader = Mock()
        mock_reader.readtext.side_effect = Exception("OCR processing failed")
        mock_easyocr.return_value = mock_reader
        
        engine = OCREngine(self.config)
        test_image = self._create_test_image()
        
        # Should not raise exception, but return empty results
        results = engine.extract_text(test_image)
        assert results == []
    
    @patch('document_parser.analyzers.ocr_engine.easyocr.Reader')
    def test_batch_processing_integration(self, mock_easyocr):
        """Test batch processing functionality."""
        mock_reader = Mock()
        mock_reader.readtext.return_value = [
            ([[10, 20], [100, 20], [100, 40], [10, 40]], 'Batch Text', 0.85)
        ]
        mock_easyocr.return_value = mock_reader
        
        engine = OCREngine(self.config)
        
        # Create multiple test images
        test_images = [
            self._create_test_image("Image 1"),
            self._create_test_image("Image 2"),
            self._create_test_image("Image 3")
        ]
        
        batch_results = engine.extract_text_batch(test_images)
        
        assert len(batch_results) == 3
        
        # Each image should have results
        for image_results in batch_results:
            assert isinstance(image_results, list)
            assert len(image_results) == 1
            assert isinstance(image_results[0], OCRResult)


if __name__ == '__main__':
    pytest.main([__file__])