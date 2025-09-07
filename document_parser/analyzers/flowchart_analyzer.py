"""Flowchart and process diagram analysis implementation."""

import uuid
from typing import List, Dict, Any, Optional, Tuple, Set
from enum import Enum
import math

import cv2
import numpy as np
from PIL import Image

from .interfaces import BaseVisualAnalyzer
from ..models.analysis import FlowchartAnalysis, DetectedElement, ElementRelationship
from ..models.document import BoundingBox


class FlowchartNodeType(Enum):
    """Types of flowchart nodes."""
    PROCESS = "process"          # Rectangle
    DECISION = "decision"        # Diamond
    TERMINAL = "terminal"        # Oval/Circle
    DATA = "data"               # Parallelogram
    CONNECTOR = "connector"      # Small circle
    DOCUMENT = "document"        # Rectangle with wavy bottom
    PREPARATION = "preparation"  # Hexagon
    UNKNOWN = "unknown"


class ConnectionType(Enum):
    """Types of connections between nodes."""
    ARROW = "arrow"
    LINE = "line"
    CURVED = "curved"
    BIDIRECTIONAL = "bidirectional"


class FlowchartAnalyzer(BaseVisualAnalyzer):
    """Analyzer for flowcharts and process diagrams."""
    
    def __init__(self):
        """Initialize the flowchart analyzer."""
        self.confidence_threshold = 0.6
        self.min_node_area = 500  # Minimum area for a shape to be considered a node
        self.max_node_area = 50000  # Maximum area for a shape to be considered a node
        
    def analyze_flowcharts(self, flowcharts: List[dict]) -> List[FlowchartAnalysis]:
        """
        Analyze flowcharts and process diagrams.
        
        Args:
            flowcharts: List of flowchart data dictionaries containing image data
            
        Returns:
            List of flowchart analysis results
        """
        analyses = []
        
        for flowchart_data in flowcharts:
            try:
                analysis = self._analyze_single_flowchart(flowchart_data)
                if analysis:
                    analyses.append(analysis)
            except Exception as e:
                # Log error but continue with other flowcharts
                print(f"Warning: Failed to analyze flowchart {flowchart_data.get('id', 'unknown')}: {e}")
                
                # Create a minimal analysis with error information
                error_analysis = FlowchartAnalysis(
                    nodes=[],
                    connections=[],
                    process_flow=[],
                    confidence=0.0
                )
                analyses.append(error_analysis)
        
        return analyses
    
    def _analyze_single_flowchart(self, flowchart_data: dict) -> Optional[FlowchartAnalysis]:
        """Analyze a single flowchart image."""
        image_data = flowchart_data.get('image_data')
        if image_data is None:
            return None
        
        # Convert image data to OpenCV format
        cv_image = self._prepare_image(image_data)
        if cv_image is None:
            return None
        
        # Detect shapes (nodes) in the flowchart
        nodes = self._detect_flowchart_nodes(cv_image)
        
        # Detect connections between nodes
        connections = self._detect_connections(cv_image, nodes)
        
        # Analyze process flow
        process_flow = self._analyze_process_flow(nodes, connections)
        
        # Calculate confidence score
        confidence = self._calculate_flowchart_confidence(nodes, connections, process_flow)
        
        return FlowchartAnalysis(
            nodes=nodes,
            connections=connections,
            process_flow=process_flow,
            confidence=confidence
        )
    
    def _prepare_image(self, image_data: Any) -> Optional[np.ndarray]:
        """Prepare image data for OpenCV processing."""
        try:
            if isinstance(image_data, np.ndarray):
                return image_data
            elif isinstance(image_data, Image.Image):
                # Convert PIL Image to OpenCV format
                return cv2.cvtColor(np.array(image_data), cv2.COLOR_RGB2BGR)
            elif isinstance(image_data, bytes):
                # Convert bytes to OpenCV image
                nparr = np.frombuffer(image_data, np.uint8)
                return cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            elif isinstance(image_data, str):
                # Assume it's a file path
                return cv2.imread(image_data)
            else:
                print(f"Warning: Unsupported image data type: {type(image_data)}")
                return None
        except Exception as e:
            print(f"Warning: Failed to prepare image: {e}")
            return None
    
    def _detect_flowchart_nodes(self, image: np.ndarray) -> List[Dict[str, Any]]:
        """Detect flowchart nodes (shapes) in the image."""
        nodes = []
        
        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Apply edge detection
        edges = cv2.Canny(gray, 50, 150, apertureSize=3)
        
        # Find contours
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        for i, contour in enumerate(contours):
            # Filter contours by area
            area = cv2.contourArea(contour)
            if area < self.min_node_area or area > self.max_node_area:
                continue
            
            # Get bounding rectangle
            x, y, w, h = cv2.boundingRect(contour)
            
            # Analyze shape characteristics
            node_type = self._classify_shape(contour, area)
            
            # Extract text from the node region if possible
            node_text = self._extract_node_text(gray, x, y, w, h)
            
            node = {
                'id': f"node_{i}",
                'type': node_type.value,
                'position': {
                    'x': float(x),
                    'y': float(y),
                    'width': float(w),
                    'height': float(h)
                },
                'text': node_text,
                'area': float(area),
                'contour_points': len(contour)
            }
            
            nodes.append(node)
        
        return nodes
    
    def _classify_shape(self, contour: np.ndarray, area: float) -> FlowchartNodeType:
        """Classify the shape type based on contour characteristics."""
        # Approximate contour to polygon
        epsilon = 0.02 * cv2.arcLength(contour, True)
        approx = cv2.approxPolyDP(contour, epsilon, True)
        
        # Get bounding rectangle
        x, y, w, h = cv2.boundingRect(contour)
        aspect_ratio = float(w) / h
        
        # Calculate extent (ratio of contour area to bounding rectangle area)
        rect_area = w * h
        extent = float(area) / rect_area
        
        # Calculate solidity (ratio of contour area to convex hull area)
        hull = cv2.convexHull(contour)
        hull_area = cv2.contourArea(hull)
        solidity = float(area) / hull_area if hull_area > 0 else 0
        
        # Classification based on shape characteristics
        num_vertices = len(approx)
        
        if num_vertices == 3:
            # Triangle - not common in flowcharts, classify as unknown
            return FlowchartNodeType.UNKNOWN
        elif num_vertices == 4:
            # Quadrilateral - could be rectangle, parallelogram, or diamond
            if 0.8 <= aspect_ratio <= 1.2 and solidity > 0.85:
                # Square-like shape, could be process or decision
                if self._is_diamond_shaped(contour):
                    return FlowchartNodeType.DECISION
                else:
                    return FlowchartNodeType.PROCESS
            elif aspect_ratio > 1.5 and solidity > 0.8:
                # Wide rectangle - likely process
                return FlowchartNodeType.PROCESS
            elif solidity < 0.8:
                # Less solid - might be parallelogram (data)
                return FlowchartNodeType.DATA
            else:
                return FlowchartNodeType.PROCESS
        elif num_vertices > 6:
            # Many vertices - likely circular/oval (terminal) or complex shape
            if extent > 0.7 and solidity > 0.8:
                return FlowchartNodeType.TERMINAL
            else:
                return FlowchartNodeType.UNKNOWN
        elif num_vertices == 6:
            # Hexagon - preparation
            return FlowchartNodeType.PREPARATION
        else:
            # 5 vertices or other - unknown
            return FlowchartNodeType.UNKNOWN
    
    def _is_diamond_shaped(self, contour: np.ndarray) -> bool:
        """Check if a contour is diamond-shaped (rotated square)."""
        # Get the minimum area rectangle
        rect = cv2.minAreaRect(contour)
        box = cv2.boxPoints(rect)
        box = np.array(box, dtype=np.int32)
        
        # Calculate the angle of rotation
        angle = rect[2]
        
        # A diamond should be rotated approximately 45 degrees
        # Allow some tolerance
        return abs(angle - 45) < 15 or abs(angle + 45) < 15
    
    def _extract_node_text(self, gray_image: np.ndarray, x: int, y: int, w: int, h: int) -> str:
        """Extract text from a node region using simple image processing."""
        # This is a simplified text extraction - in a full implementation,
        # you would use OCR libraries like pytesseract
        
        # Extract the region of interest
        roi = gray_image[y:y+h, x:x+w]
        
        # Apply thresholding to get better text contrast
        _, thresh = cv2.threshold(roi, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        # For now, return empty string - in full implementation, use OCR
        # This would be: pytesseract.image_to_string(thresh)
        return ""
    
    def _detect_connections(self, image: np.ndarray, nodes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Detect connections (arrows, lines) between nodes."""
        connections = []
        
        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Create a mask to exclude node areas
        mask = np.ones(gray.shape, dtype=np.uint8) * 255
        for node in nodes:
            pos = node['position']
            x, y, w, h = int(pos['x']), int(pos['y']), int(pos['width']), int(pos['height'])
            # Expand the mask area slightly to avoid edge artifacts
            margin = 5
            cv2.rectangle(mask, 
                         (max(0, x-margin), max(0, y-margin)), 
                         (min(mask.shape[1], x+w+margin), min(mask.shape[0], y+h+margin)), 
                         0, -1)
        
        # Apply mask to remove node areas
        masked_gray = cv2.bitwise_and(gray, mask)
        
        # Detect lines using HoughLinesP
        edges = cv2.Canny(masked_gray, 50, 150, apertureSize=3)
        lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold=50, minLineLength=30, maxLineGap=10)
        
        if lines is not None:
            # Group nearby lines and find connections between nodes
            for i, line in enumerate(lines):
                x1, y1, x2, y2 = line[0]
                
                # Find which nodes this line connects
                start_node = self._find_nearest_node(nodes, x1, y1)
                end_node = self._find_nearest_node(nodes, x2, y2)
                
                if start_node and end_node and start_node != end_node:
                    # Determine connection type (simplified)
                    connection_type = self._classify_connection(x1, y1, x2, y2)
                    
                    connection = {
                        'id': f"connection_{i}",
                        'source_node': start_node['id'],
                        'target_node': end_node['id'],
                        'type': connection_type.value,
                        'start_point': {'x': float(x1), 'y': float(y1)},
                        'end_point': {'x': float(x2), 'y': float(y2)},
                        'length': float(math.sqrt((x2-x1)**2 + (y2-y1)**2))
                    }
                    
                    connections.append(connection)
        
        # Remove duplicate connections
        connections = self._remove_duplicate_connections(connections)
        
        return connections
    
    def _find_nearest_node(self, nodes: List[Dict[str, Any]], x: int, y: int) -> Optional[Dict[str, Any]]:
        """Find the nearest node to a given point."""
        min_distance = float('inf')
        nearest_node = None
        
        for node in nodes:
            pos = node['position']
            # Calculate distance to node center
            node_center_x = pos['x'] + pos['width'] / 2
            node_center_y = pos['y'] + pos['height'] / 2
            
            distance = math.sqrt((x - node_center_x)**2 + (y - node_center_y)**2)
            
            # Check if point is close enough to be considered connected
            max_connection_distance = max(pos['width'], pos['height']) * 0.8
            
            if distance < max_connection_distance and distance < min_distance:
                min_distance = distance
                nearest_node = node
        
        return nearest_node
    
    def _classify_connection(self, x1: int, y1: int, x2: int, y2: int) -> ConnectionType:
        """Classify the type of connection based on line characteristics."""
        # For now, classify all as arrows - in full implementation,
        # you would analyze the line endpoints for arrowheads
        return ConnectionType.ARROW
    
    def _remove_duplicate_connections(self, connections: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Remove duplicate connections between the same nodes."""
        seen_pairs = set()
        unique_connections = []
        
        for connection in connections:
            source = connection['source_node']
            target = connection['target_node']
            
            # Create a normalized pair (smaller id first)
            pair = tuple(sorted([source, target]))
            
            if pair not in seen_pairs:
                seen_pairs.add(pair)
                unique_connections.append(connection)
        
        return unique_connections
    
    def _analyze_process_flow(self, nodes: List[Dict[str, Any]], 
                            connections: List[Dict[str, Any]]) -> List[str]:
        """Analyze the process flow through the flowchart."""
        if not nodes or not connections:
            return []
        
        # Build adjacency graph
        graph = {}
        for node in nodes:
            graph[node['id']] = []
        
        for connection in connections:
            source = connection['source_node']
            target = connection['target_node']
            if source in graph:
                graph[source].append(target)
        
        # Find start nodes (terminals or nodes with no incoming connections)
        incoming_count = {node['id']: 0 for node in nodes}
        for connection in connections:
            target = connection['target_node']
            if target in incoming_count:
                incoming_count[target] += 1
        
        start_nodes = []
        for node in nodes:
            node_id = node['id']
            if (incoming_count[node_id] == 0 or 
                node['type'] == FlowchartNodeType.TERMINAL.value):
                start_nodes.append(node_id)
        
        # Perform depth-first traversal to find process flows
        process_flows = []
        visited = set()
        
        for start_node in start_nodes:
            if start_node not in visited:
                flow = self._dfs_process_flow(graph, start_node, visited, nodes)
                if flow:
                    process_flows.extend(flow)
        
        return process_flows
    
    def _dfs_process_flow(self, graph: Dict[str, List[str]], 
                         current_node: str, 
                         visited: Set[str],
                         nodes: List[Dict[str, Any]]) -> List[str]:
        """Perform depth-first search to find process flow paths."""
        if current_node in visited:
            return []
        
        visited.add(current_node)
        
        # Find node details
        node_info = next((n for n in nodes if n['id'] == current_node), None)
        if not node_info:
            return []
        
        # Create flow step description
        node_type = node_info['type']
        node_text = node_info.get('text', '')
        
        if node_text:
            step_description = f"{node_type}: {node_text}"
        else:
            step_description = f"{node_type} step"
        
        flows = [step_description]
        
        # Continue to connected nodes
        if current_node in graph:
            for next_node in graph[current_node]:
                sub_flows = self._dfs_process_flow(graph, next_node, visited.copy(), nodes)
                flows.extend(sub_flows)
        
        return flows
    
    def _calculate_flowchart_confidence(self, nodes: List[Dict[str, Any]], 
                                      connections: List[Dict[str, Any]], 
                                      process_flow: List[str]) -> float:
        """Calculate confidence score for flowchart analysis."""
        confidence_factors = []
        
        # Factor 1: Node detection quality (0.4 weight)
        if nodes:
            node_confidence = 0.0
            for node in nodes:
                # Higher confidence for recognized node types
                if node['type'] != FlowchartNodeType.UNKNOWN.value:
                    node_confidence += 0.8
                else:
                    node_confidence += 0.3
                
                # Bonus for nodes with text
                if node.get('text'):
                    node_confidence += 0.2
            
            node_confidence = min(node_confidence / len(nodes), 1.0)
            confidence_factors.append(node_confidence)
        else:
            confidence_factors.append(0.1)
        
        # Factor 2: Connection detection (0.3 weight)
        if connections and nodes:
            # Good ratio of connections to nodes
            connection_ratio = len(connections) / len(nodes)
            if 0.5 <= connection_ratio <= 2.0:  # Reasonable connection density
                confidence_factors.append(0.8)
            elif connection_ratio > 0:
                confidence_factors.append(0.5)
            else:
                confidence_factors.append(0.2)
        else:
            confidence_factors.append(0.1)
        
        # Factor 3: Process flow coherence (0.2 weight)
        if process_flow:
            # More steps indicate better flow analysis
            flow_confidence = min(len(process_flow) / 5.0, 1.0)  # Normalize to max 5 steps
            confidence_factors.append(flow_confidence)
        else:
            confidence_factors.append(0.1)
        
        # Factor 4: Overall structure (0.1 weight)
        structure_confidence = 0.0
        if nodes and connections:
            structure_confidence = 0.8
        elif nodes:
            structure_confidence = 0.4
        
        confidence_factors.append(structure_confidence)
        
        # Calculate weighted average
        weights = [0.4, 0.3, 0.2, 0.1]
        final_confidence = sum(factor * weight for factor, weight in zip(confidence_factors, weights))
        
        return round(final_confidence, 3)
    
    # Implement abstract methods from BaseVisualAnalyzer
    def analyze_images(self, images: List[dict]) -> List:
        """Not implemented in flowchart analyzer."""
        return []
    
    def analyze_charts(self, charts: List[dict]) -> List:
        """Not implemented in flowchart analyzer."""
        return []
    
    def analyze_tables(self, tables: List[dict]) -> List:
        """Not implemented in flowchart analyzer."""
        return []