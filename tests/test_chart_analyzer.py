"""Tests for chart analyzer functionality."""

import pytest
from unittest.mock import Mock, MagicMock
from document_parser.analyzers.chart_analyzer import ChartAnalyzer, ChartType
from document_parser.models.analysis import ChartAnalysis


class TestChartAnalyzer:
    """Test cases for ChartAnalyzer class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.analyzer = ChartAnalyzer()
    
    def test_initialization(self):
        """Test chart analyzer initialization."""
        assert self.analyzer.confidence_threshold == 0.7
    
    def test_analyze_charts_empty_list(self):
        """Test analyzing empty chart list."""
        result = self.analyzer.analyze_charts([])
        assert result == []
    
    def test_analyze_charts_with_invalid_data(self):
        """Test analyzing charts with invalid data."""
        invalid_charts = [
            {'id': 'test1'},  # Missing chart_object
            {'chart_object': None},  # None chart_object
        ]
        
        result = self.analyzer.analyze_charts(invalid_charts)
        # Both should be skipped (return None) so result should be empty
        assert len(result) == 0
    
    def test_identify_chart_type_bar_chart(self):
        """Test identifying bar chart type."""
        # Mock bar chart
        mock_chart = Mock()
        mock_chart.__class__.__name__ = 'BarChart'
        mock_chart.barDir = 'bar'
        
        chart_type = self.analyzer._identify_chart_type(mock_chart)
        assert chart_type == ChartType.BAR
    
    def test_identify_chart_type_column_chart(self):
        """Test identifying column chart type."""
        # Mock column chart (bar chart with column direction)
        mock_chart = Mock()
        mock_chart.__class__.__name__ = 'BarChart'
        mock_chart.barDir = 'col'
        
        chart_type = self.analyzer._identify_chart_type(mock_chart)
        assert chart_type == ChartType.COLUMN
    
    def test_identify_chart_type_line_chart(self):
        """Test identifying line chart type."""
        mock_chart = Mock()
        mock_chart.__class__.__name__ = 'LineChart'
        
        chart_type = self.analyzer._identify_chart_type(mock_chart)
        assert chart_type == ChartType.LINE
    
    def test_identify_chart_type_pie_chart(self):
        """Test identifying pie chart type."""
        mock_chart = Mock()
        mock_chart.__class__.__name__ = 'PieChart'
        
        chart_type = self.analyzer._identify_chart_type(mock_chart)
        assert chart_type == ChartType.PIE
    
    def test_identify_chart_type_unknown(self):
        """Test identifying unknown chart type."""
        mock_chart = Mock()
        mock_chart.__class__.__name__ = 'UnknownChart'
        
        chart_type = self.analyzer._identify_chart_type(mock_chart)
        assert chart_type == ChartType.UNKNOWN
    
    def test_extract_chart_title_with_rich_text(self):
        """Test extracting chart title from rich text."""
        # Mock chart with rich text title
        mock_chart = Mock()
        mock_title = Mock()
        mock_tx = Mock()
        mock_rich = Mock()
        mock_paragraph = Mock()
        mock_run = Mock()
        mock_run.t = "Test Chart Title"
        
        # Set up the mock hierarchy properly
        mock_paragraph.r = [mock_run]
        mock_rich.p = [mock_paragraph]
        mock_tx.rich = mock_rich
        mock_tx.v = None  # No direct value
        mock_tx.strRef = None  # No string reference
        mock_title.tx = mock_tx
        mock_chart.title = mock_title
        
        title = self.analyzer._extract_chart_title(mock_chart)
        assert title == "Test Chart Title"
    
    def test_extract_chart_title_with_string_ref(self):
        """Test extracting chart title from string reference."""
        mock_chart = Mock()
        mock_title = Mock()
        mock_tx = Mock()
        mock_tx.v = None  # No direct value
        mock_tx.rich = None  # No rich text
        mock_tx.strRef = "String Reference Title"
        mock_title.tx = mock_tx
        mock_chart.title = mock_title
        
        title = self.analyzer._extract_chart_title(mock_chart)
        assert title == "String Reference Title"
    
    def test_extract_chart_title_no_title(self):
        """Test extracting chart title when no title exists."""
        mock_chart = Mock()
        mock_chart.title = None
        
        title = self.analyzer._extract_chart_title(mock_chart)
        assert title == "Untitled Chart"
    
    def test_extract_data_series_empty(self):
        """Test extracting data series from chart with no series."""
        mock_chart = Mock()
        mock_chart.series = []
        
        series_list = self.analyzer._extract_data_series(mock_chart)
        assert series_list == []
    
    def test_extract_data_series_with_data(self):
        """Test extracting data series with actual data."""
        # Mock chart with one series
        mock_chart = Mock()
        mock_series = Mock()
        mock_series.idx = 0
        
        # Mock series title
        mock_tx = Mock()
        mock_tx.v = "Test Series"
        mock_series.tx = mock_tx
        
        # Mock values
        mock_val = Mock()
        mock_num_ref = Mock()
        mock_num_ref.f = "Sheet1!B2:B5"
        mock_num_cache = Mock()
        
        # Mock data points
        mock_point1 = Mock()
        mock_point1.idx = 0
        mock_point1.v = "10"
        mock_point2 = Mock()
        mock_point2.idx = 1
        mock_point2.v = "20"
        
        mock_num_cache.pt = [mock_point1, mock_point2]
        mock_num_ref.numCache = mock_num_cache
        mock_val.numRef = mock_num_ref
        mock_series.val = mock_val
        
        # Mock categories
        mock_cat = Mock()
        mock_str_ref = Mock()
        mock_str_ref.f = "Sheet1!A2:A5"
        mock_str_cache = Mock()
        
        mock_cat_point1 = Mock()
        mock_cat_point1.v = "Category 1"
        mock_cat_point2 = Mock()
        mock_cat_point2.v = "Category 2"
        
        mock_str_cache.pt = [mock_cat_point1, mock_cat_point2]
        mock_str_ref.strCache = mock_str_cache
        mock_cat.strRef = mock_str_ref
        mock_series.cat = mock_cat
        
        mock_chart.series = [mock_series]
        
        series_list = self.analyzer._extract_data_series(mock_chart)
        
        assert len(series_list) == 1
        series = series_list[0]
        assert series['index'] == 0
        assert series['title'] == "Test Series"
        assert len(series['data_points']) == 2
        assert series['data_points'][0]['value'] == 10.0
        assert series['data_points'][1]['value'] == 20.0
        assert series['categories'] == ["Category 1", "Category 2"]
        assert series['values_range'] == "Sheet1!B2:B5"
        assert series['categories_range'] == "Sheet1!A2:A5"
    
    def test_extract_axes_information(self):
        """Test extracting axes information from chart."""
        # Mock chart with axes
        mock_chart = Mock()
        
        # Mock X-axis
        mock_x_axis = Mock()
        mock_x_axis.__class__.__name__ = 'CategoryAxis'
        mock_x_title = Mock()
        mock_x_tx = Mock()
        mock_x_tx.v = "X Axis Title"
        mock_x_title.tx = mock_x_tx
        mock_x_axis.title = mock_x_title
        
        # Mock Y-axis
        mock_y_axis = Mock()
        mock_y_axis.__class__.__name__ = 'ValueAxis'
        mock_y_title = Mock()
        mock_y_tx = Mock()
        mock_y_tx.v = "Y Axis Title"
        mock_y_title.tx = mock_y_tx
        mock_y_axis.title = mock_y_title
        
        mock_chart.x_axis = mock_x_axis
        mock_chart.y_axis = mock_y_axis
        
        axes_info = self.analyzer._extract_axes_information(mock_chart)
        
        assert axes_info['x_axis']['title'] == "X Axis Title"
        assert axes_info['x_axis']['type'] == "CategoryAxis"
        assert axes_info['y_axis']['title'] == "Y Axis Title"
        assert axes_info['y_axis']['type'] == "ValueAxis"
    
    def test_calculate_confidence_high_quality_chart(self):
        """Test confidence calculation for high-quality chart data."""
        # Mock high-quality chart
        mock_chart = Mock()
        mock_chart.__class__.__name__ = 'BarChart'
        
        # High-quality data series
        data_series = [
            {
                'index': 0,
                'title': 'Sales Data',
                'data_points': [{'index': 0, 'value': 100}, {'index': 1, 'value': 200}],
                'values_range': 'Sheet1!B2:B5'
            }
        ]
        
        # Good axes information
        axes_info = {
            'x_axis': {'title': 'Months', 'type': 'CategoryAxis', 'scale': {}},
            'y_axis': {'title': 'Sales ($)', 'type': 'ValueAxis', 'scale': {}}
        }
        
        confidence = self.analyzer._calculate_confidence(mock_chart, data_series, axes_info)
        
        # Should be high confidence (> 0.7)
        assert confidence > 0.7
    
    def test_calculate_confidence_low_quality_chart(self):
        """Test confidence calculation for low-quality chart data."""
        # Mock low-quality chart
        mock_chart = None
        
        # Poor data series
        data_series = [
            {
                'index': 0,
                'title': 'Series 0',  # Default title
                'data_points': [],    # No data points
                'values_range': ''    # No range
            }
        ]
        
        # Poor axes information
        axes_info = {
            'x_axis': {'title': '', 'type': 'Unknown', 'scale': {}},
            'y_axis': {'title': '', 'type': 'Unknown', 'scale': {}}
        }
        
        confidence = self.analyzer._calculate_confidence(mock_chart, data_series, axes_info)
        
        # Should be low confidence (< 0.5)
        assert confidence < 0.5
    
    def test_analyze_single_chart_complete(self):
        """Test complete analysis of a single chart."""
        # Create a comprehensive mock chart
        mock_chart = Mock()
        mock_chart.__class__.__name__ = 'LineChart'
        
        # Mock title
        mock_title = Mock()
        mock_tx = Mock()
        mock_tx.v = "Monthly Sales Trend"
        mock_title.tx = mock_tx
        mock_chart.title = mock_title
        
        # Mock series
        mock_series = Mock()
        mock_series.idx = 0
        mock_series_tx = Mock()
        mock_series_tx.v = "Sales"
        mock_series.tx = mock_series_tx
        
        # Mock values
        mock_val = Mock()
        mock_num_ref = Mock()
        mock_num_ref.f = "Sheet1!B2:B13"
        mock_val.numRef = mock_num_ref
        mock_series.val = mock_val
        
        mock_chart.series = [mock_series]
        
        # Mock axes
        mock_x_axis = Mock()
        mock_x_axis.__class__.__name__ = 'CategoryAxis'
        mock_y_axis = Mock()
        mock_y_axis.__class__.__name__ = 'ValueAxis'
        mock_chart.x_axis = mock_x_axis
        mock_chart.y_axis = mock_y_axis
        
        chart_data = {'chart_object': mock_chart, 'id': 'test_chart'}
        
        analysis = self.analyzer._analyze_single_chart(chart_data)
        
        assert analysis is not None
        assert analysis.chart_type == ChartType.LINE.value
        assert analysis.title == "Monthly Sales Trend"
        assert len(analysis.data_series) == 1
        assert analysis.confidence > 0.0
    
    def test_extract_rich_text_multiple_paragraphs(self):
        """Test extracting text from rich text with multiple paragraphs."""
        mock_rich = Mock()
        
        # First paragraph
        mock_p1 = Mock()
        mock_r1 = Mock()
        mock_r1.t = "First "
        mock_r2 = Mock()
        mock_r2.t = "paragraph"
        mock_p1.r = [mock_r1, mock_r2]
        
        # Second paragraph
        mock_p2 = Mock()
        mock_r3 = Mock()
        mock_r3.t = " Second"
        mock_p2.r = [mock_r3]
        
        mock_rich.p = [mock_p1, mock_p2]
        
        text = self.analyzer._extract_rich_text(mock_rich)
        assert text == "First paragraph Second"
    
    def test_extract_rich_text_empty(self):
        """Test extracting text from empty rich text."""
        mock_rich = Mock()
        mock_rich.p = []
        
        text = self.analyzer._extract_rich_text(mock_rich)
        assert text == ""
    
    def test_analyze_charts_with_exception(self):
        """Test analyzing charts when an exception occurs during processing."""
        # Create a chart that will cause an exception during processing
        class ExceptionChart:
            def __getattribute__(self, name):
                if name == '__class__':
                    # Allow class access for type identification
                    class MockClass:
                        __name__ = 'UnknownChart'  # This will map to UNKNOWN type
                    return MockClass
                raise ValueError("Test exception")
        
        mock_chart = ExceptionChart()
        chart_data = {'chart_object': mock_chart, 'id': 'error_chart'}
        
        result = self.analyzer.analyze_charts([chart_data])
        
        assert len(result) == 1
        # The chart type should be 'unknown' since the class name is 'UnknownChart'
        assert result[0].chart_type == "unknown"
        # Title should be default since extraction fails
        assert result[0].title == "Untitled Chart"
        # Confidence should be low due to extraction failures
        assert result[0].confidence < 0.5


if __name__ == '__main__':
    pytest.main([__file__])