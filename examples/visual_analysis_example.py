"""Example demonstrating visual analysis capabilities."""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
from document_parser.analyzers.chart_analyzer import ChartAnalyzer
from document_parser.analyzers.flowchart_analyzer import FlowchartAnalyzer


def demonstrate_chart_analysis():
    """Demonstrate chart analysis functionality."""
    print("=== Chart Analysis Demo ===")
    
    analyzer = ChartAnalyzer()
    
    # Mock chart data (in real usage, this would come from Excel parser)
    mock_chart_data = [
        {
            'id': 'sales_chart',
            'chart_object': type('MockChart', (), {
                '__class__': type('LineChart', (), {'__name__': 'LineChart'}),
                'title': type('Title', (), {
                    'tx': type('Tx', (), {'v': 'Monthly Sales Report'})()
                })(),
                'series': [],
                'x_axis': type('Axis', (), {'__class__': type('CategoryAxis', (), {'__name__': 'CategoryAxis'})})(),
                'y_axis': type('Axis', (), {'__class__': type('ValueAxis', (), {'__name__': 'ValueAxis'})})()
            })()
        }
    ]
    
    try:
        results = analyzer.analyze_charts(mock_chart_data)
        
        print(f"Analyzed {len(results)} charts:")
        for result in results:
            print(f"  - Chart Type: {result.chart_type}")
            print(f"  - Title: {result.title}")
            print(f"  - Data Series: {len(result.data_series)}")
            print(f"  - Confidence: {result.confidence}")
            print()
    
    except Exception as e:
        print(f"Chart analysis error: {e}")


def demonstrate_flowchart_analysis():
    """Demonstrate flowchart analysis functionality."""
    print("=== Flowchart Analysis Demo ===")
    
    analyzer = FlowchartAnalyzer()
    
    # Create a simple test image (black background)
    test_image = np.zeros((300, 400, 3), dtype=np.uint8)
    
    # Mock flowchart data
    flowchart_data = [
        {
            'id': 'process_flow',
            'image_data': test_image
        }
    ]
    
    try:
        results = analyzer.analyze_flowcharts(flowchart_data)
        
        print(f"Analyzed {len(results)} flowcharts:")
        for result in results:
            print(f"  - Nodes detected: {len(result.nodes)}")
            print(f"  - Connections: {len(result.connections)}")
            print(f"  - Process flow steps: {len(result.process_flow)}")
            print(f"  - Confidence: {result.confidence}")
            
            if result.nodes:
                print("  - Node types found:")
                node_types = set(node['type'] for node in result.nodes)
                for node_type in node_types:
                    count = sum(1 for node in result.nodes if node['type'] == node_type)
                    print(f"    * {node_type}: {count}")
            print()
    
    except Exception as e:
        print(f"Flowchart analysis error: {e}")


def main():
    """Run visual analysis examples."""
    print("Visual Analysis Examples")
    print("=" * 50)
    
    demonstrate_chart_analysis()
    demonstrate_flowchart_analysis()
    
    print("Examples completed!")


if __name__ == "__main__":
    main()