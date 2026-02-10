"""
Document Analysis Agent
Handles document upload and Azure Content Understanding analysis using LangChain utilities
"""
import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional

# Import chain utilities
from WebApp.Shared.chain_utils import analyse_document_file

logger = logging.getLogger(__name__)


def analyse_document(file_path: str, analyser_id: str = "prebuilt-layout") -> Dict[str, Any]:
    """
    Analyse a document using Azure Content Understanding via LangChain.
    
    Args:
        file_path: Path to the document to analyse
        analyser_id: ID of the analyser to use (default: 'prebuilt-layout')
    
    Returns:
        Dictionary with analysis results including markdown and metadata
        
    Raises:
        Exception: If document analysis fails
    """
    try:
        result = analyse_document_file(file_path, analyser_id=analyser_id)
        logger.info(f"Successfully analysed {Path(file_path).name} with {analyser_id}")
        
        # Return in consistent format
        return {
            'markdown': result.get('markdown', ''),
            'document_metadata': result.get('document_metadata', {}),
            'full_result': result,
            'success': result.get('success', False)
        }
        
    except Exception as e:
        logger.error(f"Error analysing document {Path(file_path).name}: {e}")
        raise


def format_analysis_result(analysis_result: Dict[str, Any], file_name: str) -> Dict[str, Any]:
    """
    Format the analysis result for display.
    
    Args:
        analysis_result: The result from analyse_document()
        file_name: Name of the analysed file
    
    Returns:
        Formatted result dictionary
    """
    try:
        formatted = {
            'file_name': file_name,
            'success': analysis_result.get('success', False),
            'markdown': analysis_result.get('markdown', ''),
            'metadata': format_document_metadata(analysis_result.get('document_metadata', {})),
            'field_values': extract_fields_from_result(analysis_result.get('full_result', {}))
        }
        return formatted
        
    except Exception as e:
        logger.error(f"Error formatting analysis result: {e}")
        return {
            'file_name': file_name,
            'success': False,
            'error': str(e)
        }


def extract_document_metadata(analysis_result: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract document metadata from analysis result.
    
    Args:
        analysis_result: The result from analyse_document()
    
    Returns:
        Dictionary of document metadata
    """
    metadata = analysis_result.get('document_metadata', {})
    
    extracted = {
        'page_count': metadata.get('page_count', 0),
        'document_type': metadata.get('document_type', 'Unknown'),
        'language': metadata.get('language', 'Unknown'),
        'processing_time_ms': metadata.get('processing_time_ms', 0),
        'confidence_score': metadata.get('confidence_score', 0),
        'has_tables': metadata.get('has_tables', False),
        'table_count': metadata.get('table_count', 0),
        'has_images': metadata.get('has_images', False),
        'image_count': metadata.get('image_count', 0)
    }
    
    return extracted


def format_document_metadata(metadata: Dict[str, Any]) -> Dict[str, str]:
    """
    Format document metadata for display.
    
    Args:
        metadata: Raw document metadata
    
    Returns:
        Formatted metadata dictionary
    """
    formatted = {}
    
    if 'page_count' in metadata:
        formatted['Pages'] = str(metadata['page_count'])
    
    if 'document_type' in metadata:
        formatted['Document Type'] = metadata['document_type']
    
    if 'language' in metadata:
        formatted['Language'] = metadata['language']
    
    if 'processing_time_ms' in metadata:
        formatted['Processing Time'] = f"{metadata['processing_time_ms']}ms"
    
    if metadata.get('has_tables'):
        formatted['Tables'] = f"{metadata.get('table_count', 1)} table(s)"
    
    if metadata.get('has_images'):
        formatted['Images'] = f"{metadata.get('image_count', 1)} image(s)"
    
    if 'confidence_score' in metadata:
        formatted['Confidence'] = f"{metadata['confidence_score']:.1%}"
    
    return formatted


def extract_fields_from_result(full_result: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract structured fields from the full analysis result.
    
    Args:
        full_result: The full result object from analyse_document_file()
    
    Returns:
        Dictionary of extracted field values
    """
    fields = {}
    
    try:
        # Extract any key-value pairs that might be present
        if 'fields' in full_result:
            fields['extracted_fields'] = full_result['fields']
        
        # Extract table information if present
        if 'tables' in full_result:
            fields['table_count'] = len(full_result['tables'])
            fields['tables_detected'] = True
        
        # Extract key information from paragraphs
        if 'paragraphs' in full_result:
            paragraphs = full_result['paragraphs']
            fields['paragraph_count'] = len(paragraphs)
            
            # Extract main content from paragraphs
            main_content = '\n'.join([p.get('content', '') for p in paragraphs if p.get('content')])
            fields['main_content'] = main_content[:500] + '...' if len(main_content) > 500 else main_content
        
        # Extract document structure
        if 'document_structure' in full_result:
            fields['structure'] = full_result['document_structure']
    
    except Exception as e:
        logger.warning(f"Could not extract all fields from result: {e}")
    
    return fields