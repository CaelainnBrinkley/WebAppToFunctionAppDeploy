"""
Bundle Summarisation Agent
Handles document bundle preparation and summarisation using LangChain utilities
"""
import glob
import os
import logging
from typing import Tuple, List, Dict, Any
from pathlib import Path

# Import chain utilities
from WebApp.Shared.chain_utils import summarise_bundle as chain_summarise_bundle

logger = logging.getLogger(__name__)


def prepare_bundle_from_folder(folder_path: str, supported_extensions: List[str]) -> Tuple[List[str], str]:
    """
    Prepare document bundle from folder path.
    
    Args:
        folder_path: Path to folder containing documents
        supported_extensions: List of supported file extensions
    
    Returns:
        Tuple of (list of file paths, bundle name)
    """
    bundle_file_paths = []
    
    for ext in supported_extensions:
        bundle_file_paths.extend(glob.glob(os.path.join(folder_path, f"*.{ext}")))
        bundle_file_paths.extend(glob.glob(os.path.join(folder_path, f"*.{ext.upper()}")))
    
    bundle_file_paths = list(set(bundle_file_paths))  # Remove duplicates
    bundle_name = os.path.basename(folder_path)
    
    logger.info(f"Found {len(bundle_file_paths)} documents in {folder_path}")
    return bundle_file_paths, bundle_name


def prepare_bundle_from_uploads(uploaded_files, bundle_name_input: str = None) -> Tuple[List[str], str]:
    """
    Prepare document bundle from uploaded files.
    
    Args:
        uploaded_files: Streamlit UploadedFile objects
        bundle_name_input: Optional custom bundle name
    
    Returns:
        Tuple of (list of file paths, bundle name)
    """
    from Shared.file_utils import save_uploaded_files
    
    bundle_file_paths, upload_id = save_uploaded_files(uploaded_files)
    bundle_name = bundle_name_input or f"bundle_{upload_id}"
    
    logger.info(f"Saved {len(bundle_file_paths)} uploaded documents")
    return bundle_file_paths, bundle_name


def summarise_bundle(file_paths: List[str], bundle_name: str) -> Dict[str, Any]:
    """
    Summarise a document bundle using LangChain chains.
    
    Delegates to chain_utils which handles:
    - Document analysis with Azure Content Understanding
    - Text chunking (semantic or syntax-based)
    - Individual document summarisation
    - Bundle-level summarisation using map-reduce
    
    Args:
        file_paths: List of document file paths
        bundle_name: Name for the bundle
    
    Returns:
        Dictionary with summarisation results
    """
    try:
        result = chain_summarise_bundle(file_paths, bundle_name=bundle_name)
        logger.info(f"Successfully summarised bundle: {bundle_name}")
        return result
        
    except Exception as e:
        logger.error(f"Error summarising bundle: {e}")
        raise


def format_bundle_results(result: Dict[str, Any]) -> Dict[str, Any]:
    """
    Format bundle results for display.
    
    Args:
        result: Raw result from Azure summarisation
    
    Returns:
        Formatted result dictionary
    """
    return {
        'bundle_name': result.get('bundle_name', 'Unknown'),
        'documents_analysed': result.get('documents_analysed', 0),
        'successful_analyses': result.get('successful_analyses', 0),
        'file_types': result.get('file_types', {}),
        'content_statistics': result.get('content_statistics', {
            'total_tables': 0,
            'total_figures': 0
        }),
        'individual_summaries': result.get('individual_summaries', ''),
        'bundle_summary': result.get('bundle_summary', ''),
        'summary': result.get('summary', ''),
        'analysis_details': result.get('analysis_details', [])
    }


def validate_bundle_files(file_paths: List[str], supported_extensions: List[str]) -> Tuple[List[str], List[str]]:
    """
    Validate and separate supported files from unsupported ones.
    
    Args:
        file_paths: List of file paths to validate
        supported_extensions: List of supported extensions
    
    Returns:
        Tuple of (valid paths, invalid paths)
    """
    valid_paths = []
    invalid_paths = []
    
    for file_path in file_paths:
        ext = Path(file_path).suffix.lower().lstrip('.')
        if ext in supported_extensions:
            valid_paths.append(file_path)
        else:
            invalid_paths.append(file_path)
    
    return valid_paths, invalid_paths
