"""Example demonstrating element correlation functionality."""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from document_parser.ai.element_correlator import ElementCorrelator, CorrelationType
from document_parser.models.document import (
    TextContent, VisualElement, BoundingBox, TextFormatting,
    SemanticRole, VisualElementType
)


def create_sample_document():
    """Create sample document with text and visual elements."""
    
    # Create text elements with various reference patterns
    text_elements = [
        TextContent(
            id="title",
            text="システム設計書",
            formatting=TextFormatting(is_bold=True, font_size=18),
            position=BoundingBox(x=50, y=50, width=200, height=25),
            semantic_role=SemanticRole.TITLE
        ),
        TextContent(
            id="intro",
            text="図1に示すシステム構成図は、全体のアーキテクチャを表しています。",
            formatting=TextFormatting(),
            position=BoundingBox(x=50, y=100, width=400, height=20),
            semantic_role=SemanticRole.BODY
        ),
        TextContent(
            id="table_caption",
            text="表1: システムパラメータ一覧",
            formatting=TextFormatting(is_bold=True),
            position=BoundingBox(x=50, y=300, width=250, height=18),
            semantic_role=SemanticRole.CAPTION
        ),
        TextContent(
            id="analysis",
            text="上記のグラフから分かるように、システムの性能は時間とともに向上しています。",
            formatting=TextFormatting(),
            position=BoundingBox(x=50, y=500, width=450, height=20),
            semantic_role=SemanticRole.BODY
        ),
        TextContent(
            id="flowchart_ref",
            text="Figure 2 shows the detailed workflow process.",
            formatting=TextFormatting(),
            position=BoundingBox(x=50, y=700, width=300, height=20),
            semantic_role=SemanticRole.BODY
        ),
        TextContent(
            id="chart_label",
            text="Performance Chart",
            formatting=TextFormatting(is_bold=True),
            position=BoundingBox(x=520, y=450, width=120, height=15),
            semantic_role=SemanticRole.LABEL
        )
    ]
    
    # Create visual elements
    visual_elements = [
        VisualElement(
            id="system_diagram",
            type=VisualElementType.IMAGE,
            position=BoundingBox(x=100, y=130, width=300, height=150),
            content={"type": "system_architecture", "description": "System architecture diagram"},
            relationships=[]
        ),
        VisualElement(
            id="param_table",
            type=VisualElementType.TABLE,
            position=BoundingBox(x=50, y=320, width=400, height=120),
            content={
                "headers": ["Parameter", "Value", "Description"],
                "rows": [
                    ["timeout", "30s", "Connection timeout"],
                    ["max_connections", "100", "Maximum concurrent connections"],
                    ["buffer_size", "1024", "Buffer size in bytes"]
                ]
            },
            relationships=[]
        ),
        VisualElement(
            id="performance_chart",
            type=VisualElementType.CHART,
            position=BoundingBox(x=500, y=470, width=200, height=150),
            content={
                "chart_type": "line",
                "title": "Performance Over Time",
                "x_axis": "Time",
                "y_axis": "Performance Score"
            },
            relationships=[]
        ),
        VisualElement(
            id="workflow_diagram",
            type=VisualElementType.SHAPE,
            position=BoundingBox(x=80, y=730, width=250, height=180),
            content={
                "shape_type": "flowchart",
                "nodes": ["Start", "Process", "Decision", "End"],
                "connections": [("Start", "Process"), ("Process", "Decision"), ("Decision", "End")]
            },
            relationships=[]
        )
    ]
    
    return text_elements, visual_elements


def demonstrate_correlation_analysis():
    """Demonstrate element correlation analysis."""
    print("=== Element Correlation Analysis Demo ===\n")
    
    # Create sample document
    text_elements, visual_elements = create_sample_document()
    
    print(f"Document contains:")
    print(f"- {len(text_elements)} text elements")
    print(f"- {len(visual_elements)} visual elements\n")
    
    # Initialize correlator
    correlator = ElementCorrelator()
    
    # Perform correlation analysis
    print("Performing correlation analysis...\n")
    correlations = correlator.correlate_elements(text_elements, visual_elements)
    
    # Display results
    print(f"Found {len(correlations)} correlations:\n")
    
    for i, correlation in enumerate(correlations, 1):
        # Get element details
        text_elem = next(t for t in text_elements if t.id == correlation.text_element_id)
        visual_elem = next(v for v in visual_elements if v.id == correlation.visual_element_id)
        
        print(f"{i}. {correlation.correlation_type.upper()}")
        print(f"   Text: \"{text_elem.text[:60]}{'...' if len(text_elem.text) > 60 else ''}\"")
        print(f"   Visual: {visual_elem.type.value} ({visual_elem.id})")
        print(f"   Confidence: {correlation.confidence:.2f}")
        print(f"   Description: {correlation.description}")
        print()
    
    # Analyze correlation patterns
    print("=== Correlation Pattern Analysis ===\n")
    analysis = correlator.analyze_correlation_patterns(correlations)
    
    print(f"Total correlations: {analysis['total_correlations']}")
    print(f"Overall average confidence: {analysis['overall_average_confidence']:.2f}")
    print()
    
    print("Correlation types:")
    for corr_type, count in analysis['correlation_types'].items():
        avg_conf = analysis['average_confidence_by_type'][corr_type]
        print(f"  {corr_type}: {count} correlations (avg confidence: {avg_conf:.2f})")
    print()
    
    print("Confidence distribution:")
    print(f"  High confidence (>0.7): {analysis['high_confidence_correlations']}")
    print(f"  Medium confidence (0.4-0.7): {analysis['medium_confidence_correlations']}")
    print(f"  Low confidence (<0.4): {analysis['low_confidence_correlations']}")


def demonstrate_specific_correlation_types():
    """Demonstrate specific types of correlations."""
    print("\n=== Specific Correlation Type Examples ===\n")
    
    text_elements, visual_elements = create_sample_document()
    correlator = ElementCorrelator()
    
    # Test explicit references
    print("1. EXPLICIT REFERENCES:")
    explicit_refs = correlator._find_explicit_references(text_elements, visual_elements)
    for ref in explicit_refs:
        text_elem = next(t for t in text_elements if t.id == ref.text_element_id)
        print(f"   Found: \"{text_elem.text}\" -> {ref.visual_element_id}")
        print(f"   Confidence: {ref.confidence:.2f}")
    print()
    
    # Test caption associations
    print("2. CAPTION ASSOCIATIONS:")
    caption_assocs = correlator._find_caption_associations(text_elements, visual_elements)
    for assoc in caption_assocs:
        text_elem = next(t for t in text_elements if t.id == assoc.text_element_id)
        print(f"   Caption: \"{text_elem.text}\" -> {assoc.visual_element_id}")
        print(f"   Confidence: {assoc.confidence:.2f}")
    print()
    
    # Test spatial proximity
    print("3. SPATIAL PROXIMITY:")
    proximity_corrs = correlator._find_spatial_proximity(text_elements, visual_elements)
    for corr in proximity_corrs[:3]:  # Show top 3
        text_elem = next(t for t in text_elements if t.id == corr.text_element_id)
        visual_elem = next(v for v in visual_elements if v.id == corr.visual_element_id)
        distance = correlator._calculate_element_distance(text_elem, visual_elem)
        print(f"   \"{text_elem.text[:40]}...\" <-> {visual_elem.type.value}")
        print(f"   Distance: {distance:.1f}, Confidence: {corr.confidence:.2f}")
    print()
    
    # Test contextual associations
    print("4. CONTEXTUAL ASSOCIATIONS:")
    contextual_assocs = correlator._find_contextual_associations(text_elements, visual_elements)
    for assoc in contextual_assocs:
        text_elem = next(t for t in text_elements if t.id == assoc.text_element_id)
        visual_elem = next(v for v in visual_elements if v.id == assoc.visual_element_id)
        print(f"   \"{text_elem.text[:40]}...\" <-> {visual_elem.type.value}")
        print(f"   Confidence: {assoc.confidence:.2f}")


def demonstrate_distance_calculation():
    """Demonstrate distance calculation between elements."""
    print("\n=== Distance Calculation Demo ===\n")
    
    text_elements, visual_elements = create_sample_document()
    correlator = ElementCorrelator()
    
    # Calculate distances between first text element and all visual elements
    text_elem = text_elements[1]  # Use intro text
    print(f"Calculating distances from text: \"{text_elem.text[:50]}...\"")
    print(f"Text position: ({text_elem.position.x}, {text_elem.position.y})\n")
    
    for visual_elem in visual_elements:
        distance = correlator._calculate_element_distance(text_elem, visual_elem)
        print(f"{visual_elem.id} ({visual_elem.type.value}):")
        print(f"  Position: ({visual_elem.position.x}, {visual_elem.position.y})")
        print(f"  Distance: {distance:.1f} pixels")
        print()


if __name__ == "__main__":
    demonstrate_correlation_analysis()
    demonstrate_specific_correlation_types()
    demonstrate_distance_calculation()