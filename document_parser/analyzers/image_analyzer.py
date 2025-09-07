"""Image analysis functionality using OpenCV for detecting visual elements."""

import logging
from typing import List, Dict, Any, Optional, Tuple, Union
import numpy as np
import cv2
from PIL import Image
from dataclasses import dataclass
from enum import Enum

from ..models.analysis import (
    ImageAnalysis, ImageAnalysisType, DetectedElement, ElementRelationship, OCRResult
)
from ..models.document import BoundingBox
from .ocr_engine import OCREngine, OCRConfig


logger = logging.getLogger(__name__)


class ElementType(Enum):
    """Types of visual elements that can be detected."""
    BUTTON = "button"
    TEXT_BOX = "text_box"
    ARROW = "arrow"
    CALLOUT_LINE = "callout_line"
    RECTANGLE = "rectangle"
    CIRCLE = "circle"
    POLYGON = "polygon"
    UI_CONTROL = "ui_control"


@dataclass
class ImageAnalysisConfig:
    """Configuration for image analysis."""
    # Contour detection parameters
    min_contour_area: int = 100
    max_contour_area: int = 50000
    
    # Shape detection parameters
    epsilon_factor: float = 0.02
    min_aspect_ratio: float = 0.1
    max_aspect_ratio: float = 10.0
    
    # Arrow detection parameters
    arrow_min_length: int = 20
    arrow_angle_threshold: float = 30.0
    
    # UI element detection parameters
    button_min_width: int = 30
    button_min_height: int = 15
    textbox_min_width: int = 50
    textbox_min_height: int = 20
    
    # Line detection parameters
    line_threshold: int = 50
    min_line_length: int = 30
    max_line_gap: int = 10
    
    # OCR integration
    enable_ocr: bool = True
    ocr_confidence_threshold: float = 0.6


class ShapeDetector:
    """Detector for basic geometric shapes."""
    
    def __init__(self, config: ImageAnalysisConfig):
        self.config = config
    
    def detect_rectangles(self, contours: List[np.ndarray]) -> List[DetectedElement]:
        """
        Detect rectangular shapes from contours.
        
        Args:
            contours: List of contours from OpenCV
            
        Returns:
            List of detected rectangle elements
        """
        rectangles = []
        
        for i, contour in enumerate(contours):
            # Approximate contour to polygon
            epsilon = self.config.epsilon_factor * cv2.arcLength(contour, True)
            approx = cv2.approxPolyDP(contour, epsilon, True)
            
            # Check if it's a rectangle (4 vertices)
            if len(approx) == 4:
                # Get bounding rectangle
                x, y, w, h = cv2.boundingRect(contour)
                
                # Check size constraints
                if (w >= self.config.button_min_width and 
                    h >= self.config.button_min_height and
                    cv2.contourArea(contour) >= self.config.min_contour_area):
                    
                    # Calculate aspect ratio
                    aspect_ratio = w / h if h > 0 else 0
                    
                    if (self.config.min_aspect_ratio <= aspect_ratio <= 
                        self.config.max_aspect_ratio):
                        
                        bbox = BoundingBox(x=x, y=y, width=w, height=h)
                        
                        # Determine if it's likely a button or text box
                        element_type = self._classify_rectangle(w, h, contour)
                        
                        rectangles.append(DetectedElement(
                            id=f"rect_{i}",
                            type=element_type.value,
                            position=bbox,
                            confidence=self._calculate_shape_confidence(contour, approx),
                            properties={
                                "vertices": len(approx),
                                "aspect_ratio": aspect_ratio,
                                "area": cv2.contourArea(contour),
                                "perimeter": cv2.arcLength(contour, True)
                            }
                        ))
        
        return rectangles
    
    def detect_circles(self, image: np.ndarray) -> List[DetectedElement]:
        """
        Detect circular shapes using HoughCircles.
        
        Args:
            image: Grayscale image
            
        Returns:
            List of detected circle elements
        """
        circles = []
        
        # Apply HoughCircles
        detected_circles = cv2.HoughCircles(
            image,
            cv2.HOUGH_GRADIENT,
            dp=1,
            minDist=30,
            param1=50,
            param2=30,
            minRadius=10,
            maxRadius=100
        )
        
        if detected_circles is not None:
            detected_circles = np.round(detected_circles[0, :]).astype("int")
            
            for i, (x, y, r) in enumerate(detected_circles):
                # Create bounding box for circle
                bbox = BoundingBox(
                    x=x - r, 
                    y=y - r, 
                    width=2 * r, 
                    height=2 * r
                )
                
                circles.append(DetectedElement(
                    id=f"circle_{i}",
                    type=ElementType.CIRCLE.value,
                    position=bbox,
                    confidence=0.8,  # HoughCircles generally reliable
                    properties={
                        "center_x": x,
                        "center_y": y,
                        "radius": r,
                        "area": np.pi * r * r
                    }
                ))
        
        return circles
    
    def _classify_rectangle(self, width: int, height: int, contour: np.ndarray) -> ElementType:
        """
        Classify rectangle as button, text box, or generic rectangle.
        
        Args:
            width: Rectangle width
            height: Rectangle height
            contour: Original contour
            
        Returns:
            Classified element type
        """
        aspect_ratio = width / height if height > 0 else 0
        
        # Button characteristics: moderate aspect ratio, not too large
        if (1.5 <= aspect_ratio <= 4.0 and 
            self.config.button_min_width <= width <= 200 and
            self.config.button_min_height <= height <= 50):
            return ElementType.BUTTON
        
        # Text box characteristics: wider aspect ratio, larger area
        elif (aspect_ratio >= 2.0 and 
              width >= self.config.textbox_min_width and
              height >= self.config.textbox_min_height):
            return ElementType.TEXT_BOX
        
        else:
            return ElementType.RECTANGLE
    
    def _calculate_shape_confidence(self, contour: np.ndarray, approx: np.ndarray) -> float:
        """
        Calculate confidence score for shape detection.
        
        Args:
            contour: Original contour
            approx: Approximated polygon
            
        Returns:
            Confidence score between 0 and 1
        """
        # Base confidence on how well the approximation fits
        area_ratio = cv2.contourArea(approx) / cv2.contourArea(contour)
        
        # Penalize if approximation is too different from original
        confidence = min(area_ratio, 2.0 - area_ratio)
        
        # Boost confidence for regular shapes
        if len(approx) == 4:  # Rectangle
            confidence *= 1.1
        
        return min(confidence, 1.0)


class ArrowDetector:
    """Detector for arrows and directional indicators."""
    
    def __init__(self, config: ImageAnalysisConfig):
        self.config = config
    
    def detect_arrows(self, image: np.ndarray, lines: List[Tuple]) -> List[DetectedElement]:
        """
        Detect arrows by analyzing line endpoints and angles.
        
        Args:
            image: Input image
            lines: Detected lines from HoughLinesP
            
        Returns:
            List of detected arrow elements
        """
        arrows = []
        
        if lines is None or len(lines) == 0:
            return arrows
        
        for i, line in enumerate(lines):
            x1, y1, x2, y2 = line[0]
            
            # Calculate line length and angle
            length = np.sqrt((x2 - x1)**2 + (y2 - y1)**2)
            
            if length < self.config.arrow_min_length:
                continue
            
            # Look for arrowhead patterns near line endpoints
            arrowhead_confidence = self._detect_arrowhead(image, x1, y1, x2, y2)
            
            if arrowhead_confidence > 0.5:
                # Create bounding box for arrow
                min_x, max_x = min(x1, x2), max(x1, x2)
                min_y, max_y = min(y1, y2), max(y1, y2)
                
                bbox = BoundingBox(
                    x=min_x - 5,
                    y=min_y - 5,
                    width=max_x - min_x + 10,
                    height=max_y - min_y + 10
                )
                
                angle = np.arctan2(y2 - y1, x2 - x1) * 180 / np.pi
                
                arrows.append(DetectedElement(
                    id=f"arrow_{i}",
                    type=ElementType.ARROW.value,
                    position=bbox,
                    confidence=arrowhead_confidence,
                    properties={
                        "start_point": (x1, y1),
                        "end_point": (x2, y2),
                        "length": length,
                        "angle": angle,
                        "direction": self._get_direction(angle)
                    }
                ))
        
        return arrows
    
    def _detect_arrowhead(self, image: np.ndarray, x1: int, y1: int, 
                         x2: int, y2: int) -> float:
        """
        Detect arrowhead pattern at line endpoint.
        
        Args:
            image: Input image
            x1, y1: Line start point
            x2, y2: Line end point
            
        Returns:
            Confidence score for arrowhead detection
        """
        # Define search region around endpoint
        search_radius = 15
        
        # Check both endpoints
        for px, py in [(x1, y1), (x2, y2)]:
            # Extract region around point
            y_start = max(0, py - search_radius)
            y_end = min(image.shape[0], py + search_radius)
            x_start = max(0, px - search_radius)
            x_end = min(image.shape[1], px + search_radius)
            
            region = image[y_start:y_end, x_start:x_end]
            
            if region.size == 0:
                continue
            
            # Look for triangular patterns using template matching
            confidence = self._match_arrowhead_template(region)
            
            if confidence > 0.5:
                return confidence
        
        return 0.0
    
    def _match_arrowhead_template(self, region: np.ndarray) -> float:
        """
        Match arrowhead template in image region.
        
        Args:
            region: Image region to search
            
        Returns:
            Template matching confidence
        """
        if region.shape[0] < 10 or region.shape[1] < 10:
            return 0.0
        
        # Create simple arrowhead templates
        templates = self._create_arrowhead_templates()
        
        max_confidence = 0.0
        
        for template in templates:
            if (template.shape[0] <= region.shape[0] and 
                template.shape[1] <= region.shape[1]):
                
                # Perform template matching
                result = cv2.matchTemplate(region, template, cv2.TM_CCOEFF_NORMED)
                _, max_val, _, _ = cv2.minMaxLoc(result)
                
                max_confidence = max(max_confidence, max_val)
        
        return max_confidence
    
    def _create_arrowhead_templates(self) -> List[np.ndarray]:
        """
        Create arrowhead templates for matching.
        
        Returns:
            List of arrowhead templates
        """
        templates = []
        
        # Right-pointing arrowhead
        template1 = np.zeros((10, 10), dtype=np.uint8)
        pts = np.array([[2, 5], [8, 2], [8, 8]], np.int32)
        cv2.fillPoly(template1, [pts], 255)
        templates.append(template1)
        
        # Left-pointing arrowhead
        template2 = np.zeros((10, 10), dtype=np.uint8)
        pts = np.array([[8, 5], [2, 2], [2, 8]], np.int32)
        cv2.fillPoly(template2, [pts], 255)
        templates.append(template2)
        
        # Up-pointing arrowhead
        template3 = np.zeros((10, 10), dtype=np.uint8)
        pts = np.array([[5, 2], [2, 8], [8, 8]], np.int32)
        cv2.fillPoly(template3, [pts], 255)
        templates.append(template3)
        
        # Down-pointing arrowhead
        template4 = np.zeros((10, 10), dtype=np.uint8)
        pts = np.array([[5, 8], [2, 2], [8, 2]], np.int32)
        cv2.fillPoly(template4, [pts], 255)
        templates.append(template4)
        
        return templates
    
    def _get_direction(self, angle: float) -> str:
        """
        Get cardinal direction from angle.
        
        Args:
            angle: Angle in degrees
            
        Returns:
            Direction string
        """
        # Normalize angle to 0-360
        angle = angle % 360
        
        if angle <= 45 or angle > 315:
            return "right"
        elif 45 < angle <= 135:
            return "down"
        elif 135 < angle <= 225:
            return "left"
        else:
            return "up"


class LineDetector:
    """Detector for lines and callout connections."""
    
    def __init__(self, config: ImageAnalysisConfig):
        self.config = config
    
    def detect_lines(self, image: np.ndarray) -> Tuple[List[DetectedElement], List[Tuple]]:
        """
        Detect lines and callout connections.
        
        Args:
            image: Input image
            
        Returns:
            Tuple of (detected line elements, raw line data for arrow detection)
        """
        # Apply edge detection
        edges = cv2.Canny(image, 50, 150, apertureSize=3)
        
        # Detect lines using HoughLinesP
        lines = cv2.HoughLinesP(
            edges,
            rho=1,
            theta=np.pi/180,
            threshold=self.config.line_threshold,
            minLineLength=self.config.min_line_length,
            maxLineGap=self.config.max_line_gap
        )
        
        line_elements = []
        
        if lines is not None:
            for i, line in enumerate(lines):
                x1, y1, x2, y2 = line[0]
                
                # Calculate line properties
                length = np.sqrt((x2 - x1)**2 + (y2 - y1)**2)
                angle = np.arctan2(y2 - y1, x2 - x1) * 180 / np.pi
                
                # Create bounding box
                min_x, max_x = min(x1, x2), max(x1, x2)
                min_y, max_y = min(y1, y2), max(y1, y2)
                
                bbox = BoundingBox(
                    x=min_x,
                    y=min_y,
                    width=max_x - min_x + 1,
                    height=max_y - min_y + 1
                )
                
                # Classify line type
                line_type = self._classify_line(length, angle)
                
                line_elements.append(DetectedElement(
                    id=f"line_{i}",
                    type=line_type.value,
                    position=bbox,
                    confidence=0.7,  # Lines are generally reliable when detected
                    properties={
                        "start_point": (x1, y1),
                        "end_point": (x2, y2),
                        "length": length,
                        "angle": angle,
                        "is_horizontal": abs(angle) < 15 or abs(angle) > 165,
                        "is_vertical": 75 < abs(angle) < 105
                    }
                ))
        
        return line_elements, lines if lines is not None else []
    
    def _classify_line(self, length: float, angle: float) -> ElementType:
        """
        Classify line as callout or generic line.
        
        Args:
            length: Line length
            angle: Line angle in degrees
            
        Returns:
            Classified line type
        """
        # Callout lines are typically shorter and at various angles
        if length < 100 and not (abs(angle) < 15 or abs(angle) > 165 or 75 < abs(angle) < 105):
            return ElementType.CALLOUT_LINE
        else:
            return ElementType.CALLOUT_LINE  # For now, treat all as potential callouts


class ImageAnalyzer:
    """Main image analyzer that coordinates all detection components."""
    
    def __init__(self, config: Optional[ImageAnalysisConfig] = None):
        """
        Initialize image analyzer.
        
        Args:
            config: Analysis configuration
        """
        self.config = config or ImageAnalysisConfig()
        self.shape_detector = ShapeDetector(self.config)
        self.arrow_detector = ArrowDetector(self.config)
        self.line_detector = LineDetector(self.config)
        
        # Initialize OCR engine if enabled
        self.ocr_engine = None
        if self.config.enable_ocr:
            ocr_config = OCRConfig(confidence_threshold=self.config.ocr_confidence_threshold)
            self.ocr_engine = OCREngine(ocr_config)
    
    def analyze_image(self, image: Union[np.ndarray, Image.Image]) -> ImageAnalysis:
        """
        Perform comprehensive image analysis.
        
        Args:
            image: Input image
            
        Returns:
            Complete image analysis results
        """
        logger.info("Starting comprehensive image analysis")
        
        # Convert to numpy array if needed
        if isinstance(image, Image.Image):
            image_array = np.array(image)
        else:
            image_array = image.copy()
        
        # Convert to grayscale for processing
        if len(image_array.shape) == 3:
            gray = cv2.cvtColor(image_array, cv2.COLOR_BGR2GRAY)
        else:
            gray = image_array.copy()
        
        # Detect contours for shape analysis
        contours = self._find_contours(gray)
        
        # Detect various elements
        rectangles = self.shape_detector.detect_rectangles(contours)
        circles = self.shape_detector.detect_circles(gray)
        line_elements, raw_lines = self.line_detector.detect_lines(gray)
        arrows = self.arrow_detector.detect_arrows(gray, raw_lines)
        
        # Combine all detected elements
        all_elements = rectangles + circles + line_elements + arrows
        
        # Analyze relationships between elements
        relationships = self._analyze_relationships(all_elements)
        
        # Extract text using OCR if enabled
        ocr_results = []
        if self.ocr_engine:
            ocr_results = self.ocr_engine.extract_text(image)
        
        # Determine image type based on detected elements
        image_type = self._classify_image_type(all_elements)
        
        # Calculate overall confidence
        overall_confidence = self._calculate_overall_confidence(all_elements, ocr_results)
        
        logger.info(f"Image analysis completed. Found {len(all_elements)} elements, "
                   f"{len(relationships)} relationships, {len(ocr_results)} text regions")
        
        return ImageAnalysis(
            type=image_type,
            elements=all_elements,
            relationships=relationships,
            extracted_text=ocr_results,
            confidence=overall_confidence
        )
    
    def _find_contours(self, image: np.ndarray) -> List[np.ndarray]:
        """
        Find contours in image for shape detection.
        
        Args:
            image: Grayscale image
            
        Returns:
            List of contours
        """
        # Apply threshold to create binary image
        _, binary = cv2.threshold(image, 127, 255, cv2.THRESH_BINARY)
        
        # Find contours
        contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        # Filter contours by area
        filtered_contours = []
        for contour in contours:
            area = cv2.contourArea(contour)
            if self.config.min_contour_area <= area <= self.config.max_contour_area:
                filtered_contours.append(contour)
        
        return filtered_contours
    
    def _analyze_relationships(self, elements: List[DetectedElement]) -> List[ElementRelationship]:
        """
        Analyze spatial relationships between detected elements.
        
        Args:
            elements: List of detected elements
            
        Returns:
            List of element relationships
        """
        relationships = []
        
        # Look for callout relationships (lines connecting to other elements)
        callout_lines = [e for e in elements if e.type == ElementType.CALLOUT_LINE.value]
        other_elements = [e for e in elements if e.type != ElementType.CALLOUT_LINE.value]
        
        for line in callout_lines:
            line_props = line.properties
            start_point = line_props.get("start_point")
            end_point = line_props.get("end_point")
            
            if start_point and end_point:
                # Find elements that the line connects to
                connected_elements = self._find_connected_elements(
                    start_point, end_point, other_elements
                )
                
                for connected_element in connected_elements:
                    relationships.append(ElementRelationship(
                        source_id=line.id,
                        target_id=connected_element.id,
                        relationship_type="callout_connection",
                        confidence=0.8
                    ))
        
        # Look for arrow relationships
        arrows = [e for e in elements if e.type == ElementType.ARROW.value]
        
        for arrow in arrows:
            arrow_props = arrow.properties
            end_point = arrow_props.get("end_point")
            
            if end_point:
                # Find element that arrow points to
                target_element = self._find_element_at_point(end_point, other_elements)
                
                if target_element:
                    relationships.append(ElementRelationship(
                        source_id=arrow.id,
                        target_id=target_element.id,
                        relationship_type="points_to",
                        confidence=0.9
                    ))
        
        return relationships
    
    def _find_connected_elements(self, start_point: Tuple[int, int], 
                                end_point: Tuple[int, int],
                                elements: List[DetectedElement]) -> List[DetectedElement]:
        """
        Find elements that a line connects to.
        
        Args:
            start_point: Line start point
            end_point: Line end point
            elements: List of elements to check
            
        Returns:
            List of connected elements
        """
        connected = []
        tolerance = 10  # Pixel tolerance for connection detection
        
        for element in elements:
            bbox = element.position
            
            # Check if either endpoint is near or inside the element
            for point in [start_point, end_point]:
                px, py = point
                
                # Check if point is inside or near the bounding box
                if (bbox.x - tolerance <= px <= bbox.x + bbox.width + tolerance and
                    bbox.y - tolerance <= py <= bbox.y + bbox.height + tolerance):
                    connected.append(element)
                    break
        
        return connected
    
    def _find_element_at_point(self, point: Tuple[int, int], 
                              elements: List[DetectedElement]) -> Optional[DetectedElement]:
        """
        Find element at specific point.
        
        Args:
            point: Point coordinates
            elements: List of elements to check
            
        Returns:
            Element at point or None
        """
        px, py = point
        tolerance = 15
        
        for element in elements:
            bbox = element.position
            
            if (bbox.x - tolerance <= px <= bbox.x + bbox.width + tolerance and
                bbox.y - tolerance <= py <= bbox.y + bbox.height + tolerance):
                return element
        
        return None
    
    def _classify_image_type(self, elements: List[DetectedElement]) -> ImageAnalysisType:
        """
        Classify image type based on detected elements.
        
        Args:
            elements: List of detected elements
            
        Returns:
            Classified image type
        """
        element_types = [e.type for e in elements]
        
        # Count different types of elements
        ui_elements = sum(1 for t in element_types if t in [
            ElementType.BUTTON.value, ElementType.TEXT_BOX.value, ElementType.UI_CONTROL.value
        ])
        
        arrows = sum(1 for t in element_types if t == ElementType.ARROW.value)
        callouts = sum(1 for t in element_types if t == ElementType.CALLOUT_LINE.value)
        
        # Classification logic
        if ui_elements > 2:
            return ImageAnalysisType.SCREENSHOT
        elif arrows > 1 or (arrows > 0 and len(elements) > 3):
            return ImageAnalysisType.FLOWCHART
        elif callouts > 1:
            return ImageAnalysisType.DIAGRAM
        else:
            return ImageAnalysisType.DIAGRAM  # Default classification
    
    def _calculate_overall_confidence(self, elements: List[DetectedElement], 
                                    ocr_results: List[OCRResult]) -> float:
        """
        Calculate overall confidence for the analysis.
        
        Args:
            elements: Detected elements
            ocr_results: OCR results
            
        Returns:
            Overall confidence score
        """
        if not elements and not ocr_results:
            return 0.0
        
        # Average confidence of detected elements
        element_confidence = 0.0
        if elements:
            element_confidence = sum(e.confidence for e in elements) / len(elements)
        
        # Average confidence of OCR results
        ocr_confidence = 0.0
        if ocr_results:
            ocr_confidence = sum(r.confidence for r in ocr_results) / len(ocr_results)
        
        # Weighted average (elements are more reliable than OCR)
        if elements and ocr_results:
            overall_confidence = 0.7 * element_confidence + 0.3 * ocr_confidence
        elif elements:
            overall_confidence = element_confidence
        else:
            overall_confidence = ocr_confidence
        
        return min(overall_confidence, 1.0)
    
    def analyze_images_batch(self, images: List[Union[np.ndarray, Image.Image]]) -> List[ImageAnalysis]:
        """
        Analyze multiple images in batch.
        
        Args:
            images: List of input images
            
        Returns:
            List of analysis results for each image
        """
        results = []
        
        for i, image in enumerate(images):
            logger.debug(f"Analyzing image {i+1}/{len(images)}")
            analysis = self.analyze_image(image)
            results.append(analysis)
        
        return results