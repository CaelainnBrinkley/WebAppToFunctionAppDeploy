"""
Miscellaneous utility functions for WebApp
"""
import re
from pathlib import Path
from typing import Dict, Any


def display_tables_from_html(html_content: str) -> Dict[str, Any]:
    """
    Extract and format tables from HTML content.
    
    Args:
        html_content: HTML string containing tables
    
    Returns:
        Dictionary with extracted table data
    """
    import pandas as pd
    from io import StringIO
    
    tables = []
    try:
        dfs = pd.read_html(StringIO(html_content))
        for df in dfs:
            tables.append(df)
    except Exception as e:
        print(f"Error parsing tables: {e}")
    
    return {"tables": tables, "count": len(tables)}


def markdown_to_pdf(markdown_content: str, title: str = "Document") -> bytes:
    """
    Convert Markdown content to PDF.
    
    Args:
        markdown_content: Markdown text to convert
        title: Title for the PDF document
    
    Returns:
        PDF content as bytes
    """
    try:
        from pypdf import PdfWriter
        import io
        
        # Note: This is a simplified version
        # For production, use md2pdf or pandoc
        
        # Creating a basic PDF using reportlab (fallback)
        from reportlab.lib.pagesizes import letter
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet
        
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        styles = getSampleStyleSheet()
        story = []
        
        # Add title
        story.append(Paragraph(title, styles['Heading1']))
        story.append(Spacer(1, 12))
        
        # Add content (basic conversion)
        for line in markdown_content.split('\n'):
            if line.strip():
                story.append(Paragraph(line, styles['Normal']))
                story.append(Spacer(1, 6))
        
        doc.build(story)
        return buffer.getvalue()
        
    except ImportError:
        # Fallback: return markdown as text wrapped in basic HTML to PDF
        return markdown_content.encode('utf-8')


def highlight_citations(html_content: str) -> str:
    """
    Highlight citation markers in HTML content.
    
    Args:
        html_content: HTML content with citations
    
    Returns:
        HTML with wrapped citation spans
    """
    return re.sub(
        r'(<Sources?:[^<>]+>)',
        r'<span class="source-citation">\1</span>',
        html_content
    )
