"""Element correlation functionality for associating text and visual elements."""

import re
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

from ..models.document import TextContent, VisualElement, SemanticRole, VisualElementType
from ..models.analysis import ElementCorrelation


logger = logging.getLogger(__name__)


class CorrelationType(Enum):
    """Types of element correlations."""
    CAPTION_REFERENCE = "caption_reference"
    SPATIAL_PROXIMITY = "spatial_proximity"
    EXPLICIT_REFERENCE = "explicit_reference"
    CONTEXTUAL_ASSOCIATION = "contextual_association"
    LABEL_ASSOCIATION = "label_association"


@dataclass
class ReferencePattern:
    """Pattern for detecting references in text."""
    pattern: str
    element_types: List[VisualElementType]
    confidence_base: float
    description: str


class ElementCorrelator:
    """Correlates text elements with visual elements based on various strategies."""
    
    def __init__(self):
        """Initialize the element correlator."""
        self.reference_patterns = self._initialize_reference_patterns()
    
    def correlate_elements(
        self,
        text_content: List[TextContent],
        visual_elements: List[VisualElement]
    ) -> List[ElementCorrelation]:
        """
        Analyze relationships between text and visual elements.
        
        Implements task 4.3 requirements:
        - テキストと視覚的要素の関係性分析
        - 図表とキャプション・説明文の対応付け  
        - 参照関係の特定（「図1参照」など）
        
        Args:
            text_content: List of text elements
            visual_elements: List of visual elements
            
        Returns:
            List of element correlations
        """
        logger.info(f"Starting element correlation analysis: {len(text_content)} text elements, {len(visual_elements)} visual elements")
        
        correlations = []
        
        # Strategy 1: Explicit reference detection (図1参照, Table 2, etc.)
        explicit_correlations = self._find_explicit_references(text_content, visual_elements)
        correlations.extend(explicit_correlations)
        logger.info(f"Found {len(explicit_correlations)} explicit reference correlations")
        
        # Strategy 2: Caption and label associations
        caption_correlations = self._find_caption_associations(text_content, visual_elements)
        correlations.extend(caption_correlations)
        logger.info(f"Found {len(caption_correlations)} caption associations")
        
        # Strategy 3: Spatial proximity analysis
        proximity_correlations = self._find_spatial_proximity(text_content, visual_elements)
        correlations.extend(proximity_correlations)
        logger.info(f"Found {len(proximity_correlations)} spatial proximity correlations")
        
        # Strategy 4: Contextual associations (topic-based)
        contextual_correlations = self._find_contextual_associations(text_content, visual_elements)
        correlations.extend(contextual_correlations)
        logger.info(f"Found {len(contextual_correlations)} contextual associations")
        
        # Remove duplicates and rank by confidence
        unique_correlations = self._deduplicate_correlations(correlations)
        ranked_correlations = sorted(unique_correlations, key=lambda x: x.confidence, reverse=True)
        
        logger.info(f"Element correlation analysis completed: {len(ranked_correlations)} total correlations")
        return ranked_correlations
    
    def _initialize_reference_patterns(self) -> List[ReferencePattern]:
        """Initialize patterns for detecting explicit references."""
        return [
            # Japanese patterns
            ReferencePattern(
                pattern=r'図\s*(\d+)',
                element_types=[VisualElementType.IMAGE, VisualElementType.CHART],
                confidence_base=0.9,
                description="Japanese figure reference (図N)"
            ),
            ReferencePattern(
                pattern=r'表\s*(\d+)',
                element_types=[VisualElementType.TABLE],
                confidence_base=0.9,
                description="Japanese table reference (表N)"
            ),
            ReferencePattern(
                pattern=r'グラフ\s*(\d+)',
                element_types=[VisualElementType.CHART],
                confidence_base=0.85,
                description="Japanese graph reference (グラフN)"
            ),
            ReferencePattern(
                pattern=r'チャート\s*(\d+)',
                element_types=[VisualElementType.CHART],
                confidence_base=0.85,
                description="Japanese chart reference (チャートN)"
            ),
            
            # English patterns
            ReferencePattern(
                pattern=r'fig(?:ure)?\s*(\d+)',
                element_types=[VisualElementType.IMAGE, VisualElementType.CHART],
                confidence_base=0.9,
                description="English figure reference (Figure N)"
            ),
            ReferencePattern(
                pattern=r'table\s*(\d+)',
                element_types=[VisualElementType.TABLE],
                confidence_base=0.9,
                description="English table reference (Table N)"
            ),
            ReferencePattern(
                pattern=r'chart\s*(\d+)',
                element_types=[VisualElementType.CHART],
                confidence_base=0.85,
                description="English chart reference (Chart N)"
            ),
            ReferencePattern(
                pattern=r'image\s*(\d+)',
                element_types=[VisualElementType.IMAGE],
                confidence_base=0.8,
                description="English image reference (Image N)"
            ),
            
            # Generic patterns
            ReferencePattern(
                pattern=r'(?:上記|下記|以下|上図|下図)',
                element_types=[VisualElementType.IMAGE, VisualElementType.CHART, VisualElementType.TABLE],
                confidence_base=0.7,
                description="Japanese positional reference"
            ),
            ReferencePattern(
                pattern=r'(?:above|below|following|preceding)',
                element_types=[VisualElementType.IMAGE, VisualElementType.CHART, VisualElementType.TABLE],
                confidence_base=0.7,
                description="English positional reference"
            )
        ]
    
    def _find_explicit_references(
        self,
        text_content: List[TextContent],
        visual_elements: List[VisualElement]
    ) -> List[ElementCorrelation]:
        """Find explicit references like '図1参照', 'Table 2', etc."""
        correlations = []
        
        for text_element in text_content:
            text = text_element.text.lower()
            
            for pattern_info in self.reference_patterns:
                matches = re.finditer(pattern_info.pattern, text, re.IGNORECASE)
                
                for match in matches:
                    # Find matching visual elements
                    referenced_elements = self._find_matching_visual_elements(
                        match, pattern_info, visual_elements, text_element
                    )
                    
                    for visual_element in referenced_elements:
                        correlation = ElementCorrelation(
                            text_element_id=text_element.id,
                            visual_element_id=visual_element.id,
                            correlation_type=CorrelationType.EXPLICIT_REFERENCE.value,
                            confidence=pattern_info.confidence_base,
                            description=f"Explicit reference: {match.group(0)} ({pattern_info.description})"
                        )
                        correlations.append(correlation)
        
        return correlations
    
    def _find_caption_associations(
        self,
        text_content: List[TextContent],
        visual_elements: List[VisualElement]
    ) -> List[ElementCorrelation]:
        """Find caption and label associations with visual elements."""
        correlations = []
        
        # Find caption and label elements
        captions = [elem for elem in text_content if elem.semantic_role == SemanticRole.CAPTION]
        labels = [elem for elem in text_content if elem.semantic_role == SemanticRole.LABEL]
        
        caption_elements = captions + labels
        
        for caption in caption_elements:
            # Find the closest visual element(s)
            nearby_visuals = self._find_nearby_visual_elements(
                caption, visual_elements, max_distance=150.0
            )
            
            for visual_element in nearby_visuals[:2]:  # Consider top 2 closest
                distance = self._calculate_element_distance(caption, visual_element)
                
                # Calculate confidence based on distance and semantic role
                base_confidence = 0.8 if caption.semantic_role == SemanticRole.CAPTION else 0.7
                distance_penalty = min(0.3, distance / 150.0)
                confidence = base_confidence - distance_penalty
                
                if confidence > 0.4:
                    correlation = ElementCorrelation(
                        text_element_id=caption.id,
                        visual_element_id=visual_element.id,
                        correlation_type=CorrelationType.CAPTION_REFERENCE.value,
                        confidence=confidence,
                        description=f"Caption/label association (distance: {distance:.1f})"
                    )
                    correlations.append(correlation)
        
        return correlations
    
    def _find_spatial_proximity(
        self,
        text_content: List[TextContent],
        visual_elements: List[VisualElement]
    ) -> List[ElementCorrelation]:
        """Find correlations based on spatial proximity."""
        correlations = []
        
        for text_element in text_content:
            # Skip titles and headings for proximity analysis
            if text_element.semantic_role in [SemanticRole.TITLE, SemanticRole.HEADING]:
                continue
            
            nearby_visuals = self._find_nearby_visual_elements(
                text_element, visual_elements, max_distance=200.0
            )
            
            for visual_element in nearby_visuals:
                distance = self._calculate_element_distance(text_element, visual_element)
                
                # Calculate confidence based on distance and text relevance
                base_confidence = 0.6
                distance_factor = max(0.1, 1.0 - (distance / 200.0))
                relevance_factor = self._calculate_text_relevance(text_element, visual_element)
                
                confidence = base_confidence * distance_factor * relevance_factor
                
                if confidence > 0.25:
                    correlation = ElementCorrelation(
                        text_element_id=text_element.id,
                        visual_element_id=visual_element.id,
                        correlation_type=CorrelationType.SPATIAL_PROXIMITY.value,
                        confidence=confidence,
                        description=f"Spatial proximity (distance: {distance:.1f}, relevance: {relevance_factor:.2f})"
                    )
                    correlations.append(correlation)
        
        return correlations
    
    def _find_contextual_associations(
        self,
        text_content: List[TextContent],
        visual_elements: List[VisualElement]
    ) -> List[ElementCorrelation]:
        """Find contextual associations based on topic similarity."""
        correlations = []
        
        # Keywords that suggest visual element relationships
        visual_keywords = {
            VisualElementType.CHART: [
                "グラフ", "チャート", "データ", "統計", "結果", "分析", "推移", "比較",
                "graph", "chart", "data", "statistics", "results", "analysis", "trend", "comparison"
            ],
            VisualElementType.TABLE: [
                "表", "一覧", "リスト", "項目", "設定", "パラメータ", "仕様",
                "table", "list", "items", "settings", "parameters", "specifications"
            ],
            VisualElementType.IMAGE: [
                "画面", "画像", "図", "イメージ", "スクリーンショット", "例", "サンプル",
                "screen", "image", "figure", "screenshot", "example", "sample"
            ],
            VisualElementType.SHAPE: [
                "フロー", "プロセス", "手順", "流れ", "ステップ", "処理",
                "flow", "process", "procedure", "steps", "workflow"
            ]
        }
        
        for text_element in text_content:
            text_lower = text_element.text.lower()
            
            for visual_element in visual_elements:
                element_type = visual_element.type
                keywords = visual_keywords.get(element_type, [])
                
                # Count keyword matches
                keyword_matches = sum(1 for keyword in keywords if keyword in text_lower)
                
                if keyword_matches > 0:
                    # Calculate confidence based on keyword density and proximity
                    keyword_density = keyword_matches / len(keywords)
                    distance = self._calculate_element_distance(text_element, visual_element)
                    proximity_factor = max(0.3, 1.0 - (distance / 300.0))
                    
                    confidence = min(0.8, keyword_density * 0.6 + proximity_factor * 0.4)
                    
                    if confidence > 0.4:
                        correlation = ElementCorrelation(
                            text_element_id=text_element.id,
                            visual_element_id=visual_element.id,
                            correlation_type=CorrelationType.CONTEXTUAL_ASSOCIATION.value,
                            confidence=confidence,
                            description=f"Contextual association ({keyword_matches} keyword matches)"
                        )
                        correlations.append(correlation)
        
        return correlations
    
    def _find_matching_visual_elements(
        self,
        match: re.Match,
        pattern_info: ReferencePattern,
        visual_elements: List[VisualElement],
        text_element: TextContent
    ) -> List[VisualElement]:
        """Find visual elements that match a reference pattern."""
        matching_elements = []
        
        # Filter by element type
        type_filtered = [
            elem for elem in visual_elements 
            if elem.type in pattern_info.element_types
        ]
        
        if not type_filtered:
            return matching_elements
        
        # If pattern includes a number, try to match by sequence
        if match.groups():
            try:
                ref_number = int(match.group(1))
                # For now, use position-based matching (could be enhanced with actual numbering)
                if 0 < ref_number <= len(type_filtered):
                    matching_elements.append(type_filtered[ref_number - 1])
            except (ValueError, IndexError):
                pass
        
        # If no specific number match, find closest elements of the right type
        if not matching_elements:
            nearby_elements = self._find_nearby_visual_elements(
                text_element, type_filtered, max_distance=300.0
            )
            matching_elements.extend(nearby_elements[:2])  # Take top 2 closest
        
        return matching_elements
    
    def _find_nearby_visual_elements(
        self,
        text_element: TextContent,
        visual_elements: List[VisualElement],
        max_distance: float = 200.0
    ) -> List[VisualElement]:
        """Find visual elements near a text element."""
        nearby = []
        
        for visual_element in visual_elements:
            distance = self._calculate_element_distance(text_element, visual_element)
            if distance <= max_distance:
                nearby.append(visual_element)
        
        # Sort by distance
        nearby.sort(key=lambda ve: self._calculate_element_distance(text_element, ve))
        
        return nearby
    
    def _calculate_element_distance(
        self,
        text_element: TextContent,
        visual_element: VisualElement
    ) -> float:
        """Calculate distance between text and visual elements."""
        # Calculate center points
        text_center_x = text_element.position.x + text_element.position.width / 2
        text_center_y = text_element.position.y + text_element.position.height / 2
        
        visual_center_x = visual_element.position.x + visual_element.position.width / 2
        visual_center_y = visual_element.position.y + visual_element.position.height / 2
        
        # Euclidean distance
        distance = ((text_center_x - visual_center_x) ** 2 + 
                   (text_center_y - visual_center_y) ** 2) ** 0.5
        
        return distance
    
    def _calculate_text_relevance(
        self,
        text_element: TextContent,
        visual_element: VisualElement
    ) -> float:
        """Calculate how relevant a text element is to a visual element."""
        text = text_element.text.lower()
        element_type = visual_element.type
        
        # Relevance keywords for different element types
        relevance_keywords = {
            VisualElementType.CHART: ["データ", "結果", "グラフ", "チャート", "data", "result", "graph", "chart"],
            VisualElementType.TABLE: ["表", "一覧", "設定", "table", "list", "settings"],
            VisualElementType.IMAGE: ["画面", "図", "画像", "screen", "figure", "image"],
            VisualElementType.SHAPE: ["フロー", "プロセス", "flow", "process"],
            VisualElementType.TEXTBOX: ["説明", "注記", "explanation", "note"]
        }
        
        keywords = relevance_keywords.get(element_type, [])
        if not keywords:
            return 0.5  # Default relevance
        
        # Count keyword matches
        matches = sum(1 for keyword in keywords if keyword in text)
        relevance = min(1.0, 0.3 + (matches / len(keywords)) * 0.7)
        
        return relevance
    
    def _deduplicate_correlations(
        self,
        correlations: List[ElementCorrelation]
    ) -> List[ElementCorrelation]:
        """Remove duplicate correlations, keeping the highest confidence ones."""
        seen_pairs = {}
        
        for correlation in correlations:
            pair_key = (correlation.text_element_id, correlation.visual_element_id)
            
            if pair_key not in seen_pairs or correlation.confidence > seen_pairs[pair_key].confidence:
                seen_pairs[pair_key] = correlation
        
        return list(seen_pairs.values())
    
    def analyze_correlation_patterns(
        self,
        correlations: List[ElementCorrelation]
    ) -> Dict[str, Any]:
        """Analyze patterns in the correlations for insights."""
        if not correlations:
            return {"total_correlations": 0}
        
        # Count by correlation type
        type_counts = {}
        confidence_by_type = {}
        
        for correlation in correlations:
            corr_type = correlation.correlation_type
            type_counts[corr_type] = type_counts.get(corr_type, 0) + 1
            
            if corr_type not in confidence_by_type:
                confidence_by_type[corr_type] = []
            confidence_by_type[corr_type].append(correlation.confidence)
        
        # Calculate average confidence by type
        avg_confidence_by_type = {
            corr_type: sum(confidences) / len(confidences)
            for corr_type, confidences in confidence_by_type.items()
        }
        
        analysis = {
            "total_correlations": len(correlations),
            "correlation_types": type_counts,
            "average_confidence_by_type": avg_confidence_by_type,
            "overall_average_confidence": sum(c.confidence for c in correlations) / len(correlations),
            "high_confidence_correlations": len([c for c in correlations if c.confidence > 0.7]),
            "medium_confidence_correlations": len([c for c in correlations if 0.4 <= c.confidence <= 0.7]),
            "low_confidence_correlations": len([c for c in correlations if c.confidence < 0.4])
        }
        
        return analysis