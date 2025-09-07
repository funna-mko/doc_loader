"""Example usage of the OCR processing engine."""

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import logging

from document_parser.analyzers.ocr_engine import OCREngine, OCRConfig

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_sample_image_with_text(text: str, size: tuple = (400, 200)) -> Image.Image:
    """Create a sample image with text for OCR testing."""
    # Create a white background image
    img = Image.new('RGB', size, color='white')
    draw = ImageDraw.Draw(img)
    
    # Try to use a system font, fall back to default
    try:
        font = ImageFont.truetype("arial.ttf", 24)
    except (OSError, IOError):
        try:
            font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 24)
        except (OSError, IOError):
            font = ImageFont.load_default()
    
    # Draw text
    draw.text((20, 50), text, fill='black', font=font)
    
    # Add some noise to make it more realistic
    img_array = np.array(img)
    noise = np.random.randint(0, 20, img_array.shape)
    noisy_img = np.clip(img_array.astype(int) + noise, 0, 255).astype(np.uint8)
    
    return Image.fromarray(noisy_img)


def demonstrate_ocr_engine():
    """Demonstrate OCR engine functionality."""
    logger.info("Starting OCR Engine demonstration")
    
    # Create OCR configuration
    config = OCRConfig(
        use_tesseract=True,
        use_easyocr=True,
        confidence_threshold=0.3,  # Lower threshold for demo
        preprocessing_enabled=True
    )
    
    # Initialize OCR engine
    logger.info("Initializing OCR engine...")
    ocr_engine = OCREngine(config)
    
    # Create sample images
    sample_texts = [
        "Hello World!",
        "Document Parser Library",
        "OCR Processing Engine",
        "テスト文書 (Test Document)",  # Japanese text
        "Mixed English and 日本語 text"
    ]
    
    logger.info("Processing sample images...")
    
    for i, text in enumerate(sample_texts):
        logger.info(f"\n--- Processing Image {i+1}: '{text}' ---")
        
        # Create sample image
        sample_image = create_sample_image_with_text(text)
        
        # Extract text using OCR
        try:
            ocr_results = ocr_engine.extract_text(sample_image)
            
            logger.info(f"Found {len(ocr_results)} text regions:")
            
            for j, result in enumerate(ocr_results):
                logger.info(f"  Region {j+1}:")
                logger.info(f"    Text: '{result.text}'")
                logger.info(f"    Confidence: {result.confidence:.3f}")
                logger.info(f"    Position: ({result.position.x}, {result.position.y}) "
                          f"Size: {result.position.width}x{result.position.height}")
                logger.info(f"    Language: {result.language}")
                
        except Exception as e:
            logger.error(f"Error processing image {i+1}: {e}")
    
    # Demonstrate batch processing
    logger.info("\n--- Batch Processing Demo ---")
    
    batch_images = [create_sample_image_with_text(text) for text in sample_texts[:3]]
    
    try:
        batch_results = ocr_engine.extract_text_batch(batch_images)
        
        logger.info(f"Batch processed {len(batch_images)} images")
        
        for i, image_results in enumerate(batch_results):
            logger.info(f"Image {i+1}: Found {len(image_results)} text regions")
            
    except Exception as e:
        logger.error(f"Error in batch processing: {e}")
    
    logger.info("\nOCR Engine demonstration completed!")


if __name__ == "__main__":
    demonstrate_ocr_engine()