"""Chart and graph analysis implementation."""

import uuid
from typing import List, Dict, Any, Optional, Tuple
from enum import Enum

import openpyxl
from openpyxl.chart import (
    BarChart, LineChart, PieChart, AreaChart, ScatterChart, 
    BubbleChart, StockChart, SurfaceChart, DoughnutChart, RadarChart
)

from .interfaces import BaseVisualAnalyzer
from ..models.analysis import ChartAnalysis, ConfidenceScore
from ..models.document import VisualElement, VisualElementType


class ChartType(Enum):
    """Supported chart types for analysis."""
    BAR = "bar"
    COLUMN = "column"
    LINE = "line"
    PIE = "pie"
    AREA = "area"
    SCATTER = "scatter"
    BUBBLE = "bubble"
    STOCK = "stock"
    SURFACE = "surface"
    DOUGHNUT = "doughnut"
    RADAR = "radar"
    UNKNOWN = "unknown"


class ChartAnalyzer(BaseVisualAnalyzer):
    """Analyzer for charts and graphs in documents."""
    
    def __init__(self):
        """Initialize the chart analyzer."""
        self.confidence_threshold = 0.7
        
    def analyze_charts(self, charts: List[dict]) -> List[ChartAnalysis]:
        """
        Analyze charts and graphs to extract data and structure.
        
        Args:
            charts: List of chart data dictionaries containing chart objects and metadata
            
        Returns:
            List of chart analysis results
        """
        analyses = []
        
        for chart_data in charts:
            try:
                analysis = self._analyze_single_chart(chart_data)
                if analysis:
                    analyses.append(analysis)
            except Exception as e:
                # Log error but continue with other charts
                print(f"Warning: Failed to analyze chart {chart_data.get('id', 'unknown')}: {e}")
                
                # Create a minimal analysis with error information
                error_analysis = ChartAnalysis(
                    chart_type="error",
                    data_series=[],
                    axes_info={},
                    title=f"Error analyzing chart: {str(e)}",
                    confidence=0.0
                )
                analyses.append(error_analysis)
        
        return analyses
    
    def _analyze_single_chart(self, chart_data: dict) -> Optional[ChartAnalysis]:
        """Analyze a single chart and extract its information."""
        chart_obj = chart_data.get('chart_object')
        if not chart_obj:
            return None
        
        try:
            # Identify chart type
            chart_type = self._identify_chart_type(chart_obj)
            
            # Extract chart title
            title = self._extract_chart_title(chart_obj)
            
            # Extract data series
            data_series = self._extract_data_series(chart_obj)
            
            # Extract axes information
            axes_info = self._extract_axes_information(chart_obj)
            
            # Calculate confidence score
            confidence = self._calculate_confidence(chart_obj, data_series, axes_info)
            
            return ChartAnalysis(
                chart_type=chart_type.value,
                data_series=data_series,
                axes_info=axes_info,
                title=title,
                confidence=confidence
            )
        except Exception as e:
            # Return error analysis for any exception during processing
            return ChartAnalysis(
                chart_type="error",
                data_series=[],
                axes_info={},
                title=f"Error analyzing chart: {str(e)}",
                confidence=0.0
            )
    
    def _identify_chart_type(self, chart_obj: Any) -> ChartType:
        """Identify the type of chart based on the chart object."""
        chart_class_name = chart_obj.__class__.__name__.lower()
        
        # Map openpyxl chart classes to our chart types
        type_mapping = {
            'barchart': ChartType.BAR,
            'linechart': ChartType.LINE,
            'piechart': ChartType.PIE,
            'areachart': ChartType.AREA,
            'scatterchart': ChartType.SCATTER,
            'bubblechart': ChartType.BUBBLE,
            'stockchart': ChartType.STOCK,
            'surfacechart': ChartType.SURFACE,
            'doughnutchart': ChartType.DOUGHNUT,
            'radarchart': ChartType.RADAR
        }
        
        # Check for specific chart type indicators
        try:
            if chart_class_name == 'barchart':
                # Distinguish between bar and column charts
                if hasattr(chart_obj, 'barDir') and str(chart_obj.barDir) == 'bar':
                    return ChartType.BAR
                else:
                    return ChartType.COLUMN
        except Exception:
            pass
        
        return type_mapping.get(chart_class_name, ChartType.UNKNOWN)
    
    def _extract_chart_title(self, chart_obj: Any) -> str:
        """Extract the title from a chart object."""
        title = "Untitled Chart"
        
        try:
            if hasattr(chart_obj, 'title') and chart_obj.title:
                title_obj = chart_obj.title
                
                # Try different ways to extract title text
                if hasattr(title_obj, 'tx') and title_obj.tx:
                    # First try direct value
                    if hasattr(title_obj.tx, 'v') and title_obj.tx.v:
                        title = str(title_obj.tx.v)
                    # Then try rich text
                    elif hasattr(title_obj.tx, 'rich') and title_obj.tx.rich:
                        extracted_text = self._extract_rich_text(title_obj.tx.rich)
                        if extracted_text:
                            title = extracted_text
                    # Finally try string reference
                    elif hasattr(title_obj.tx, 'strRef') and title_obj.tx.strRef:
                        title = str(title_obj.tx.strRef)
                elif hasattr(title_obj, 'text') and title_obj.text:
                    title = str(title_obj.text)
        except Exception:
            # Use default title if extraction fails
            pass
        
        return title
    
    def _extract_rich_text(self, rich_text_obj: Any) -> str:
        """Extract text from a rich text object."""
        text_parts = []
        
        try:
            if hasattr(rich_text_obj, 'p') and rich_text_obj.p:
                for paragraph in rich_text_obj.p:
                    if hasattr(paragraph, 'r') and paragraph.r:
                        for run in paragraph.r:
                            if hasattr(run, 't') and run.t:
                                text_parts.append(run.t)
        except Exception:
            pass
        
        return ''.join(text_parts) if text_parts else ""
    
    def _extract_data_series(self, chart_obj: Any) -> List[Dict[str, Any]]:
        """Extract data series information from the chart."""
        series_list = []
        
        try:
            if hasattr(chart_obj, 'series') and chart_obj.series:
                for idx, series in enumerate(chart_obj.series):
                    series_info = self._analyze_series(series, idx)
                    if series_info:
                        series_list.append(series_info)
        except Exception as e:
            print(f"Warning: Failed to extract data series: {e}")
        
        return series_list
    
    def _analyze_series(self, series: Any, index: int) -> Dict[str, Any]:
        """Analyze a single data series."""
        series_info = {
            'index': index,
            'title': self._extract_series_title(series),
            'data_points': [],
            'categories': [],
            'values_range': '',
            'categories_range': '',
            'data_type': 'numeric'
        }
        
        try:
            # Extract values information
            if hasattr(series, 'val') and series.val:
                val_info = self._extract_values_info(series.val)
                series_info.update(val_info)
            
            # Extract categories information
            if hasattr(series, 'cat') and series.cat:
                cat_info = self._extract_categories_info(series.cat)
                series_info['categories'] = cat_info.get('categories', [])
                series_info['categories_range'] = cat_info.get('range', '')
            
            # Extract additional series properties
            if hasattr(series, 'marker') and series.marker:
                series_info['marker_style'] = self._extract_marker_info(series.marker)
            
            if hasattr(series, 'spPr') and series.spPr:
                series_info['style_properties'] = self._extract_style_properties(series.spPr)
                
        except Exception as e:
            print(f"Warning: Failed to analyze series {index}: {e}")
        
        return series_info
    
    def _extract_series_title(self, series: Any) -> str:
        """Extract the title of a data series."""
        title = f"Series {getattr(series, 'idx', 'Unknown')}"
        
        try:
            if hasattr(series, 'tx') and series.tx:
                # First try direct value
                if hasattr(series.tx, 'v') and series.tx.v:
                    title = str(series.tx.v)
                # Then try string reference
                elif hasattr(series.tx, 'strRef') and series.tx.strRef:
                    str_ref = series.tx.strRef
                    if hasattr(str_ref, 'f') and str_ref.f:
                        title = str(str_ref.f)
                    elif hasattr(str_ref, 'strCache') and str_ref.strCache:
                        cache = str_ref.strCache
                        if hasattr(cache, 'pt') and cache.pt and len(cache.pt) > 0:
                            first_point = cache.pt[0]
                            if hasattr(first_point, 'v'):
                                title = str(first_point.v)
        except Exception:
            pass
        
        return title
    
    def _extract_values_info(self, val_obj: Any) -> Dict[str, Any]:
        """Extract values information from a series values object."""
        values_info = {
            'data_points': [],
            'values_range': '',
            'data_type': 'numeric'
        }
        
        try:
            if hasattr(val_obj, 'numRef') and val_obj.numRef:
                num_ref = val_obj.numRef
                
                # Extract range formula
                if hasattr(num_ref, 'f') and num_ref.f:
                    values_info['values_range'] = str(num_ref.f)
                
                # Extract cached values
                if hasattr(num_ref, 'numCache') and num_ref.numCache:
                    cache = num_ref.numCache
                    if hasattr(cache, 'pt') and cache.pt:
                        data_points = []
                        for point in cache.pt:
                            if hasattr(point, 'v') and point.v is not None:
                                try:
                                    # Try to convert to float
                                    value = float(point.v)
                                    data_points.append({
                                        'index': getattr(point, 'idx', len(data_points)),
                                        'value': value
                                    })
                                except (ValueError, TypeError):
                                    # Handle non-numeric values
                                    data_points.append({
                                        'index': getattr(point, 'idx', len(data_points)),
                                        'value': str(point.v)
                                    })
                                    values_info['data_type'] = 'mixed'
                        
                        values_info['data_points'] = data_points
        except Exception as e:
            print(f"Warning: Failed to extract values info: {e}")
        
        return values_info
    
    def _extract_categories_info(self, cat_obj: Any) -> Dict[str, Any]:
        """Extract categories information from a series categories object."""
        categories_info = {
            'categories': [],
            'range': ''
        }
        
        try:
            if hasattr(cat_obj, 'strRef') and cat_obj.strRef:
                str_ref = cat_obj.strRef
                
                # Extract range formula
                if hasattr(str_ref, 'f') and str_ref.f:
                    categories_info['range'] = str(str_ref.f)
                
                # Extract cached categories
                if hasattr(str_ref, 'strCache') and str_ref.strCache:
                    cache = str_ref.strCache
                    if hasattr(cache, 'pt') and cache.pt:
                        categories = []
                        for point in cache.pt:
                            if hasattr(point, 'v') and point.v is not None:
                                categories.append(str(point.v))
                        
                        categories_info['categories'] = categories
            elif hasattr(cat_obj, 'numRef') and cat_obj.numRef:
                # Handle numeric categories
                num_ref = cat_obj.numRef
                if hasattr(num_ref, 'f') and num_ref.f:
                    categories_info['range'] = str(num_ref.f)
                
                if hasattr(num_ref, 'numCache') and num_ref.numCache:
                    cache = num_ref.numCache
                    if hasattr(cache, 'pt') and cache.pt:
                        categories = []
                        for point in cache.pt:
                            if hasattr(point, 'v') and point.v is not None:
                                categories.append(str(point.v))
                        
                        categories_info['categories'] = categories
        except Exception as e:
            print(f"Warning: Failed to extract categories info: {e}")
        
        return categories_info
    
    def _extract_marker_info(self, marker_obj: Any) -> Dict[str, Any]:
        """Extract marker style information."""
        marker_info = {}
        
        try:
            if hasattr(marker_obj, 'symbol') and marker_obj.symbol:
                marker_info['symbol'] = str(marker_obj.symbol)
            
            if hasattr(marker_obj, 'size') and marker_obj.size:
                marker_info['size'] = marker_obj.size
            
            if hasattr(marker_obj, 'spPr') and marker_obj.spPr:
                marker_info['style_properties'] = self._extract_style_properties(marker_obj.spPr)
        except Exception:
            pass
        
        return marker_info
    
    def _extract_style_properties(self, style_obj: Any) -> Dict[str, Any]:
        """Extract style properties from a shape properties object."""
        style_info = {}
        
        try:
            # Extract fill information
            if hasattr(style_obj, 'solidFill') and style_obj.solidFill:
                style_info['fill_type'] = 'solid'
                if hasattr(style_obj.solidFill, 'srgbClr') and style_obj.solidFill.srgbClr:
                    style_info['fill_color'] = str(style_obj.solidFill.srgbClr.val)
            
            # Extract line information
            if hasattr(style_obj, 'ln') and style_obj.ln:
                line_info = {}
                if hasattr(style_obj.ln, 'w') and style_obj.ln.w:
                    line_info['width'] = style_obj.ln.w
                
                if hasattr(style_obj.ln, 'solidFill') and style_obj.ln.solidFill:
                    if hasattr(style_obj.ln.solidFill, 'srgbClr') and style_obj.ln.solidFill.srgbClr:
                        line_info['color'] = str(style_obj.ln.solidFill.srgbClr.val)
                
                if line_info:
                    style_info['line'] = line_info
        except Exception:
            pass
        
        return style_info
    
    def _extract_axes_information(self, chart_obj: Any) -> Dict[str, Any]:
        """Extract axes information from the chart."""
        axes_info = {
            'x_axis': {'title': '', 'type': '', 'scale': {}},
            'y_axis': {'title': '', 'type': '', 'scale': {}}
        }
        
        try:
            # Extract X-axis information
            if hasattr(chart_obj, 'x_axis') and chart_obj.x_axis:
                x_axis = chart_obj.x_axis
                axes_info['x_axis'] = self._analyze_axis(x_axis, 'x')
            
            # Extract Y-axis information
            if hasattr(chart_obj, 'y_axis') and chart_obj.y_axis:
                y_axis = chart_obj.y_axis
                axes_info['y_axis'] = self._analyze_axis(y_axis, 'y')
            
            # For some chart types, check for additional axes
            if hasattr(chart_obj, 'z_axis') and chart_obj.z_axis:
                axes_info['z_axis'] = self._analyze_axis(chart_obj.z_axis, 'z')
                
        except Exception as e:
            print(f"Warning: Failed to extract axes information: {e}")
        
        return axes_info
    
    def _analyze_axis(self, axis_obj: Any, axis_type: str) -> Dict[str, Any]:
        """Analyze a single axis object."""
        axis_info = {
            'title': '',
            'type': axis_obj.__class__.__name__ if axis_obj else 'Unknown',
            'scale': {}
        }
        
        try:
            # Extract axis title
            if hasattr(axis_obj, 'title') and axis_obj.title:
                title_obj = axis_obj.title
                if hasattr(title_obj, 'tx') and title_obj.tx:
                    # First try direct value
                    if hasattr(title_obj.tx, 'v') and title_obj.tx.v:
                        axis_info['title'] = str(title_obj.tx.v)
                    # Then try rich text
                    elif hasattr(title_obj.tx, 'rich') and title_obj.tx.rich:
                        extracted_text = self._extract_rich_text(title_obj.tx.rich)
                        if extracted_text:
                            axis_info['title'] = extracted_text
            
            # Extract scaling information
            scale_info = {}
            if hasattr(axis_obj, 'scaling') and axis_obj.scaling:
                scaling = axis_obj.scaling
                if hasattr(scaling, 'min') and scaling.min is not None:
                    scale_info['min'] = scaling.min
                if hasattr(scaling, 'max') and scaling.max is not None:
                    scale_info['max'] = scaling.max
                if hasattr(scaling, 'orientation') and scaling.orientation:
                    scale_info['orientation'] = str(scaling.orientation)
            
            axis_info['scale'] = scale_info
            
            # Extract number format if available
            if hasattr(axis_obj, 'numFmt') and axis_obj.numFmt:
                axis_info['number_format'] = str(axis_obj.numFmt.formatCode) if hasattr(axis_obj.numFmt, 'formatCode') else ''
            
            # Extract tick marks information
            if hasattr(axis_obj, 'majorTickMark') and axis_obj.majorTickMark:
                axis_info['major_tick_mark'] = str(axis_obj.majorTickMark)
            
            if hasattr(axis_obj, 'minorTickMark') and axis_obj.minorTickMark:
                axis_info['minor_tick_mark'] = str(axis_obj.minorTickMark)
                
        except Exception as e:
            print(f"Warning: Failed to analyze {axis_type} axis: {e}")
        
        return axis_info
    
    def _calculate_confidence(self, chart_obj: Any, data_series: List[Dict[str, Any]], 
                            axes_info: Dict[str, Any]) -> float:
        """Calculate confidence score for the chart analysis."""
        confidence_factors = []
        
        # Factor 1: Chart type identification (0.2 weight)
        if chart_obj and hasattr(chart_obj, '__class__'):
            confidence_factors.append(0.9)  # High confidence if we can identify the chart type
        else:
            confidence_factors.append(0.3)
        
        # Factor 2: Data series extraction (0.4 weight)
        if data_series:
            series_confidence = 0.0
            for series in data_series:
                series_score = 0.0
                if series.get('title') and series['title'] != f"Series {series.get('index', 'Unknown')}":
                    series_score += 0.3
                if series.get('data_points'):
                    series_score += 0.4
                if series.get('values_range'):
                    series_score += 0.3
                
                series_confidence += min(series_score, 1.0)
            
            # Average confidence across all series
            confidence_factors.append(series_confidence / len(data_series))
        else:
            confidence_factors.append(0.1)
        
        # Factor 3: Axes information (0.2 weight)
        axes_confidence = 0.0
        for axis_name, axis_data in axes_info.items():
            if axis_data.get('title'):
                axes_confidence += 0.5
            if axis_data.get('type') and axis_data['type'] != 'Unknown':
                axes_confidence += 0.3
            if axis_data.get('scale'):
                axes_confidence += 0.2
        
        # Normalize axes confidence (max 2 axes typically)
        axes_confidence = min(axes_confidence / 2.0, 1.0)
        confidence_factors.append(axes_confidence)
        
        # Factor 4: Overall completeness (0.2 weight)
        completeness = 0.0
        if chart_obj:
            completeness += 0.3
        if data_series:
            completeness += 0.4
        if any(axis.get('title') for axis in axes_info.values()):
            completeness += 0.3
        
        confidence_factors.append(completeness)
        
        # Calculate weighted average
        weights = [0.2, 0.4, 0.2, 0.2]
        final_confidence = sum(factor * weight for factor, weight in zip(confidence_factors, weights))
        
        return round(final_confidence, 3)
    
    # Implement abstract methods from BaseVisualAnalyzer
    def analyze_images(self, images: List[dict]) -> List:
        """Not implemented in chart analyzer."""
        return []
    
    def analyze_flowcharts(self, flowcharts: List[dict]) -> List:
        """Not implemented in chart analyzer."""
        return []
    
    def analyze_tables(self, tables: List[dict]) -> List:
        """Not implemented in chart analyzer."""
        return []