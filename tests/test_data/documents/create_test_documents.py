#!/usr/bin/env python3
"""
Script to create test documents for integration testing.
This script generates various types of test documents in different formats.
"""

import os
from pathlib import Path
from datetime import datetime

# Excel document creation
try:
    from openpyxl import Workbook
    from openpyxl.chart import BarChart, Reference
    from openpyxl.drawing.image import Image as ExcelImage
    EXCEL_AVAILABLE = True
except ImportError:
    EXCEL_AVAILABLE = False

# Word document creation  
try:
    from docx import Document
    from docx.shared import Inches
    WORD_AVAILABLE = True
except ImportError:
    WORD_AVAILABLE = False

# PDF document creation
try:
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib import colors
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False


def create_excel_documents():
    """Create Excel test documents."""
    if not EXCEL_AVAILABLE:
        print("openpyxl not available, skipping Excel document creation")
        return
    
    base_path = Path(__file__).parent / "excel"
    base_path.mkdir(exist_ok=True)
    
    # Simple Excel document
    wb = Workbook()
    ws = wb.active
    ws.title = "Simple Document"
    
    ws['A1'] = "API Design Specification"
    ws['A1'].font = ws['A1'].font.copy(bold=True, size=16)
    
    ws['A3'] = "Purpose:"
    ws['B3'] = "This document defines the API design specifications for the system."
    
    ws['A5'] = "Functions:"
    ws['A6'] = "• User authentication"
    ws['A7'] = "• Data retrieval"  
    ws['A8'] = "• File upload"
    
    ws['A10'] = "Parameters:"
    ws['A11'] = "Parameter"
    ws['B11'] = "Type"
    ws['C11'] = "Description"
    ws['A12'] = "api_key"
    ws['B12'] = "string"
    ws['C12'] = "API authentication key"
    ws['A13'] = "timeout"
    ws['B13'] = "number"
    ws['C13'] = "Request timeout in seconds"
    
    wb.save(base_path / "simple_api_spec.xlsx")
    
    # Complex Excel document with charts
    wb = Workbook()
    ws = wb.active
    ws.title = "Performance Report"
    
    ws['A1'] = "システム性能レポート"  # Japanese title
    ws['A1'].font = ws['A1'].font.copy(bold=True, size=18)
    
    ws['A3'] = "概要:"
    ws['B3'] = "このレポートはシステムの性能分析結果を示します。"
    
    # Add some data for chart
    ws['A5'] = "Month"
    ws['B5'] = "Response Time (ms)"
    ws['C5'] = "Throughput (req/s)"
    
    data = [
        ("January", 120, 850),
        ("February", 115, 920),
        ("March", 108, 980),
        ("April", 95, 1050),
        ("May", 88, 1120)
    ]
    
    for i, (month, response, throughput) in enumerate(data, 6):
        ws[f'A{i}'] = month
        ws[f'B{i}'] = response
        ws[f'C{i}'] = throughput
    
    # Create a chart
    chart = BarChart()
    chart.title = "Performance Metrics"
    chart.y_axis.title = "Response Time (ms)"
    chart.x_axis.title = "Month"
    
    data_ref = Reference(ws, min_col=2, min_row=5, max_col=2, max_row=10)
    cats_ref = Reference(ws, min_col=1, min_row=6, max_row=10)
    chart.add_data(data_ref, titles_from_data=True)
    chart.set_categories(cats_ref)
    
    ws.add_chart(chart, "E5")
    
    wb.save(base_path / "complex_performance_report.xlsx")
    
    # Edge case: mostly empty document
    wb = Workbook()
    ws = wb.active
    ws['A1'] = "Empty Document"
    wb.save(base_path / "minimal_content.xlsx")
    
    print(f"Created Excel documents in {base_path}")


def create_word_documents():
    """Create Word test documents."""
    if not WORD_AVAILABLE:
        print("python-docx not available, skipping Word document creation")
        return
    
    base_path = Path(__file__).parent / "word"
    base_path.mkdir(exist_ok=True)
    
    # Simple Word document
    doc = Document()
    
    # Title
    title = doc.add_heading('Technical Specification Document', 0)
    
    # Purpose section
    doc.add_heading('Purpose', level=1)
    purpose_para = doc.add_paragraph(
        'This document outlines the technical specifications for the new system architecture. '
        'It includes requirements, design decisions, and implementation guidelines.'
    )
    
    # Requirements section
    doc.add_heading('Requirements', level=1)
    req_list = doc.add_paragraph('The system must meet the following requirements:')
    doc.add_paragraph('High availability (99.9% uptime)', style='List Bullet')
    doc.add_paragraph('Scalable to handle 10,000 concurrent users', style='List Bullet')
    doc.add_paragraph('Secure data transmission and storage', style='List Bullet')
    doc.add_paragraph('Real-time data processing capabilities', style='List Bullet')
    
    # Parameters table
    doc.add_heading('Configuration Parameters', level=1)
    table = doc.add_table(rows=1, cols=3)
    table.style = 'Table Grid'
    hdr_cells = table.rows[0].cells
    hdr_cells[0].text = 'Parameter'
    hdr_cells[1].text = 'Type'
    hdr_cells[2].text = 'Description'
    
    params = [
        ('max_connections', 'integer', 'Maximum number of concurrent connections'),
        ('timeout_seconds', 'integer', 'Connection timeout in seconds'),
        ('enable_logging', 'boolean', 'Enable detailed logging'),
        ('log_level', 'string', 'Logging level (DEBUG, INFO, WARN, ERROR)')
    ]
    
    for param, ptype, desc in params:
        row_cells = table.add_row().cells
        row_cells[0].text = param
        row_cells[1].text = ptype
        row_cells[2].text = desc
    
    doc.save(base_path / "simple_tech_spec.docx")
    
    # Multilingual document
    doc = Document()
    
    doc.add_heading('多言語システム仕様書 / Multilingual System Specification', 0)
    
    doc.add_heading('目的 / Purpose', level=1)
    doc.add_paragraph(
        'このドキュメントは多言語対応システムの仕様を定義します。'
        'This document defines specifications for a multilingual system.'
    )
    
    doc.add_heading('機能概要 / Functional Overview', level=1)
    doc.add_paragraph('主要機能 / Main Functions:')
    doc.add_paragraph('• 多言語テキスト処理 / Multilingual text processing', style='List Bullet')
    doc.add_paragraph('• 自動言語検出 / Automatic language detection', style='List Bullet')
    doc.add_paragraph('• リアルタイム翻訳 / Real-time translation', style='List Bullet')
    
    doc.save(base_path / "multilingual_spec.docx")
    
    # Edge case: minimal content
    doc = Document()
    doc.add_paragraph("Minimal Document")
    doc.save(base_path / "minimal_content.docx")
    
    print(f"Created Word documents in {base_path}")


def create_pdf_documents():
    """Create PDF test documents."""
    if not PDF_AVAILABLE:
        print("reportlab not available, skipping PDF document creation")
        return
    
    base_path = Path(__file__).parent / "pdf"
    base_path.mkdir(exist_ok=True)
    
    # Simple PDF document
    doc = SimpleDocTemplate(str(base_path / "simple_user_manual.pdf"), pagesize=letter)
    styles = getSampleStyleSheet()
    story = []
    
    # Title
    title = Paragraph("User Manual for Document Processing System", styles['Title'])
    story.append(title)
    story.append(Spacer(1, 12))
    
    # Purpose
    purpose_title = Paragraph("Purpose", styles['Heading1'])
    story.append(purpose_title)
    purpose_text = Paragraph(
        "This manual provides instructions for using the document processing system. "
        "The system can extract information from various document formats including "
        "Excel, Word, and PDF files.",
        styles['Normal']
    )
    story.append(purpose_text)
    story.append(Spacer(1, 12))
    
    # Features
    features_title = Paragraph("Key Features", styles['Heading1'])
    story.append(features_title)
    
    features = [
        "Automatic document format detection",
        "Text and image extraction",
        "Structured data output in JSON format",
        "Configurable extraction parameters",
        "Multi-language support"
    ]
    
    for feature in features:
        feature_para = Paragraph(f"• {feature}", styles['Normal'])
        story.append(feature_para)
    
    story.append(Spacer(1, 12))
    
    # Configuration table
    config_title = Paragraph("Configuration Options", styles['Heading1'])
    story.append(config_title)
    
    config_data = [
        ['Option', 'Type', 'Description'],
        ['confidence_threshold', 'float', 'Minimum confidence for extraction (0.0-1.0)'],
        ['fallback_strategy', 'string', 'Strategy when extraction fails (error/partial/skip)'],
        ['document_type', 'string', 'Hint for document type classification'],
        ['target_fields', 'array', 'List of fields to extract from document']
    ]
    
    config_table = Table(config_data)
    config_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 14),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    
    story.append(config_table)
    
    doc.build(story)
    
    # Complex PDF with mixed content
    doc = SimpleDocTemplate(str(base_path / "complex_analysis_report.pdf"), pagesize=letter)
    story = []
    
    title = Paragraph("データ分析レポート / Data Analysis Report", styles['Title'])
    story.append(title)
    story.append(Spacer(1, 12))
    
    summary_title = Paragraph("要約 / Executive Summary", styles['Heading1'])
    story.append(summary_title)
    
    summary_text = Paragraph(
        "本レポートは2024年第1四半期のデータ分析結果を示します。"
        "This report presents data analysis results for Q1 2024. "
        "Key findings include improved performance metrics and user engagement.",
        styles['Normal']
    )
    story.append(summary_text)
    story.append(Spacer(1, 12))
    
    # Data table
    data_title = Paragraph("Performance Metrics", styles['Heading1'])
    story.append(data_title)
    
    metrics_data = [
        ['Metric', 'Q4 2023', 'Q1 2024', 'Change'],
        ['Response Time (ms)', '125', '98', '-21.6%'],
        ['Throughput (req/s)', '850', '1,120', '+31.8%'],
        ['Error Rate (%)', '2.1', '1.3', '-38.1%'],
        ['User Satisfaction', '4.2', '4.6', '+9.5%']
    ]
    
    metrics_table = Table(metrics_data)
    metrics_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.lightblue),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    
    story.append(metrics_table)
    
    doc.build(story)
    
    # Edge case: minimal PDF
    c = canvas.Canvas(str(base_path / "minimal_content.pdf"), pagesize=letter)
    c.drawString(100, 750, "Minimal PDF Document")
    c.drawString(100, 730, "This document contains minimal content for testing edge cases.")
    c.save()
    
    print(f"Created PDF documents in {base_path}")


def main():
    """Create all test documents."""
    print("Creating test documents...")
    
    # Create directory structure
    base_path = Path(__file__).parent
    for doc_type in ['excel', 'word', 'pdf']:
        (base_path / doc_type).mkdir(exist_ok=True)
    
    # Create documents
    create_excel_documents()
    create_word_documents()
    create_pdf_documents()
    
    print("Test document creation completed!")
    print("\nTo install required packages for document creation:")
    print("pip install openpyxl python-docx reportlab")


if __name__ == "__main__":
    main()