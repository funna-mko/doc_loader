"""Example demonstrating image analysis functionality."""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import cv2
from PIL import Image
import logging

from document_parser.analyzers.image_analyzer import ImageAnalyzer, ImageAnalysisConfig

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_sample_ui_screenshot():
    """Create a synthetic UI screenshot for demonstration."""
    # Create white background
    image = np.ones((300, 400, 3), dtype=np.uint8) * 255
    
    # Add some UI elements
    # Button 1
    cv2.rectangle(image, (50, 50), (150, 80), (200, 200, 200), -1)
    cv2.rectangle(image, (50, 50), (150, 80), (0, 0, 0), 2)
    cv2.putText(image, "Button 1", (70, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    
    # Button 2
    cv2.rectangle(image, (200, 50), (300, 80), (200, 200, 200), -1)
    cv2.rectangle(image, (200, 50), (300, 80), (0, 0, 0), 2)
    cv2.putText(image, "Button 2", (220, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    
    # Text box
    cv2.rectangle(image, (50, 120), (300, 150), (255, 255, 255), -1)
    cv2.rectangle(image, (50, 120), (300, 150), (0, 0, 0), 2)
    cv2.putText(image, "Text Input Field", (60, 140), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (100, 100, 100), 1)
    
    # Circle (icon or button)
    cv2.circle(image, (100, 200), 25, (100, 150, 200), -1)
    cv2.circle(image, (100, 200), 25, (0, 0, 0), 2)
    
    return image


def create_sample_flowchart():
    """Create a synthetic flowchart for demonstration."""
    # Create white background
    image = np.ones((400, 500, 3), dtype=np.uint8) * 255
    
    # Process boxes
    cv2.rectangle(image, (50, 50), (200, 100), (200, 220, 255), -1)
    cv2.rectangle(image, (50, 50), (200, 100), (0, 0, 0), 2)
    cv2.putText(image, "Start Process", (70, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
    
    cv2.rectangle(image, (300, 150), (450, 200), (200, 220, 255), -1)
    cv2.rectangle(image, (300, 150), (450, 200), (0, 0, 0), 2)
    cv2.putText(image, "Decision", (330, 180), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
    
    cv2.rectangle(image, (50, 250), (200, 300), (200, 220, 255), -1)
    cv2.rectangle(image, (50, 250), (200, 300), (0, 0, 0), 2)
    cv2.putText(image, "End Process", (70, 280), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
    
    # Arrows connecting the boxes
    # Arrow from Start to Decision
    cv2.arrowedLine(image, (200, 75), (300, 175), (0, 0, 0), 2, tipLength=0.3)
    
    # Arrow from Decision to End
    cv2.arrowedLine(image, (300, 175), (200, 275), (0, 0, 0), 2, tipLength=0.3)
    
    # Callout line with annotation
    cv2.line(image, (375, 150), (375, 120), (255, 0, 0), 2)
    cv2.putText(image, "Important!", (320, 115), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 1)
    
    return image


def create_sample_diagram_with_callouts():
    """Create a diagram with callout lines and annotations."""
    # Create white background
    image = np.ones((350, 450, 3), dtype=np.uint8) * 255
    
    # Main object (could be a device or component)
    cv2.rectangle(image, (150, 100), (300, 200), (180, 180, 180), -1)
    cv2.rectangle(image, (150, 100), (300, 200), (0, 0, 0), 2)
    cv2.putText(image, "Main Device", (170, 155), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
    
    # Callout lines pointing to different parts
    # Top callout
    cv2.line(image, (200, 100), (150, 50), (255, 0, 0), 2)
    cv2.putText(image, "Input Port", (80, 45), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 1)
    
    # Right callout
    cv2.line(image, (300, 130), (380, 80), (0, 255, 0), 2)
    cv2.putText(image, "Status LED", (320, 75), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
    
    # Bottom callout
    cv2.line(image, (250, 200), (300, 280), (0, 0, 255), 2)
    cv2.putText(image, "Output Port", (250, 300), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
    
    # Left callout
    cv2.line(image, (150, 170), (80, 220), (255, 0, 255), 2)
    cv2.putText(image, "Power Input", (10, 240), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 255), 1)
    
    return image


def analyze_sample_images():
    """Analyze sample images and display results."""
    # Create analyzer with OCR disabled for faster processing
    config = ImageAnalysisConfig(enable_ocr=False)
    analyzer = ImageAnalyzer(config)
    
    # Test cases
    test_cases = [
        ("UI Screenshot", create_sample_ui_screenshot()),
        ("Flowchart", create_sample_flowchart()),
        ("Diagram with Callouts", create_sample_diagram_with_callouts())
    ]
    
    for name, image in test_cases:
        logger.info(f"\n=== Analyzing {name} ===")
        
        # Analyze the image
        result = analyzer.analyze_image(image)
        
        # Display results
        logger.info(f"Image Type: {result.type.value}")
        logger.info(f"Overall Confidence: {result.confidence:.2f}")
        logger.info(f"Detected Elements: {len(result.elements)}")
        logger.info(f"Relationships: {len(result.relationships)}")
        logger.info(f"Text Regions: {len(result.extracted_text)}")
        
        # Show detected elements
        if result.elements:
            logger.info("Detected Elements:")
            for i, element in enumerate(result.elements):
                logger.info(f"  {i+1}. {element.type} at ({element.position.x}, {element.position.y}) "
                           f"size: {element.position.width}x{element.position.height} "
                           f"confidence: {element.confidence:.2f}")
        
        # Show relationships
        if result.relationships:
            logger.info("Element Relationships:")
            for i, rel in enumerate(result.relationships):
                logger.info(f"  {i+1}. {rel.source_id} -> {rel.target_id} "
                           f"({rel.relationship_type}, confidence: {rel.confidence:.2f})")


def test_with_ocr():
    """Test image analysis with OCR enabled."""
    logger.info("\n=== Testing with OCR Enabled ===")
    
    # Create analyzer with OCR enabled
    config = ImageAnalysisConfig(enable_ocr=True, ocr_confidence_threshold=0.5)
    analyzer = ImageAnalyzer(config)
    
    # Create a simple image with text
    image = np.ones((200, 300, 3), dtype=np.uint8) * 255
    cv2.putText(image, "Sample Text", (50, 100), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
    cv2.rectangle(image, (50, 150), (200, 180), (200, 200, 200), -1)
    cv2.rectangle(image, (50, 150), (200, 180), (0, 0, 0), 2)
    
    # Analyze
    result = analyzer.analyze_image(image)
    
    logger.info(f"Image Type: {result.type.value}")
    logger.info(f"Detected Elements: {len(result.elements)}")
    logger.info(f"Text Regions: {len(result.extracted_text)}")
    
    if result.extracted_text:
        logger.info("Extracted Text:")
        for i, text_result in enumerate(result.extracted_text):
            logger.info(f"  {i+1}. '{text_result.text}' "
                       f"confidence: {text_result.confidence:.2f}")


def main():
    """Main function to run image analysis examples."""
    logger.info("Image Analysis Example")
    logger.info("=" * 50)
    
    try:
        # Analyze sample images
        analyze_sample_images()
        
        # Test with OCR (may take longer)
        test_with_ocr()
        
        logger.info("\n=== Analysis Complete ===")
        
    except Exception as e:
        logger.error(f"Error during analysis: {e}")
        raise


if __name__ == "__main__":
    main()