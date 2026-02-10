"""
Document converter utility using LibreOffice for Word and PowerPoint to PDF conversion.
Works both locally and in Azure Functions environments.
"""
import subprocess
import os
import tempfile
import shutil
from pathlib import Path
from typing import Optional, Union, List, Dict, Tuple
import logging
import uuid

logger = logging.getLogger(__name__)


def find_libreoffice() -> str:
    """
    Find LibreOffice executable path across different environments.
    
    Returns:
        str: Path to LibreOffice executable
        
    Raises:
        FileNotFoundError: If LibreOffice is not found on the system
    """
    # Azure Functions container
    azure_container_paths = [
        "/usr/bin/libreoffice",
        "/usr/bin/soffice",
    ]
    
    # Azure custom installations
    azure_custom_paths = [
        "/opt/libreoffice/program/soffice",
        "/usr/local/bin/libreoffice",
        "/home/site/wwwroot/libreoffice/program/soffice",
        "/home/site/libreoffice/program/soffice",
    ]
    
    # Local development (macOS)
    mac_paths = [
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
        "~/Applications/LibreOffice.app/Contents/MacOS/soffice"
    ]
    
    # Local development (Linux)
    linux_paths = [
        "/snap/bin/libreoffice",
        "/usr/local/bin/soffice",
        "/opt/libreoffice7.6/program/soffice",
    ]
    
    # Local development (Windows)
    windows_paths = [
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe"
    ]
    
    # Try all paths (in order)
    all_paths = (azure_container_paths + azure_custom_paths + 
                 mac_paths + linux_paths + windows_paths)
    
    for path in all_paths:
        expanded_path = os.path.expanduser(path)
        if os.path.exists(expanded_path):
            logger.info(f"Found LibreOffice at: {expanded_path}")
            return expanded_path
    
    # Last resort: use 'which' command
    try:
        result = subprocess.run(
            ["which", "libreoffice"],
            capture_output=True,
            text=True,
            check=True
        )
        if result.stdout.strip():
            logger.info(f"Found LibreOffice via 'which': {result.stdout.strip()}")
            return result.stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass
    
    # Not found anywhere
    raise FileNotFoundError(
        "LibreOffice not found. Please install LibreOffice or provide the path using libreoffice_path parameter.\n"
        "Install: https://www.libreoffice.org/download/download/"
    )


def is_office_document(file_path: str) -> bool:
    """
    Check if file is an Office document that can be converted to PDF.
    
    Args:
        file_path: Path to file
    
    Returns:
        bool: True if file is a convertible Office document
    """
    office_extensions = {
        '.docx', '.doc',           # Word
        '.xlsx', '.xls',           # Excel
        '.pptx', '.ppt',           # PowerPoint
        '.odt', '.ods', '.odp',    # OpenDocument
        '.rtf',                     # Rich Text
    }
    return os.path.splitext(file_path)[1].lower() in office_extensions


def convert_to_pdf(
    input_path: Union[str, Path],
    output_dir: Optional[Union[str, Path]] = None,
    timeout: int = 120,
    libreoffice_path: Optional[str] = None
) -> Path:
    """
    Convert Word (.doc, .docx), PowerPoint (.ppt, .pptx), Excel, or other office documents to PDF using LibreOffice.
    
    Args:
        input_path: Path to the input document
        output_dir: Directory where the PDF will be saved. If None, uses the same directory as input.
        timeout: Maximum time in seconds to wait for conversion (default: 120)
        libreoffice_path: Custom path to LibreOffice executable. If None, auto-detects.
    
    Returns:
        Path: Path to the generated PDF file
        
    Raises:
        FileNotFoundError: If input file doesn't exist or LibreOffice is not installed
        subprocess.TimeoutExpired: If conversion takes longer than timeout
        subprocess.CalledProcessError: If LibreOffice conversion fails
        ValueError: If file type is not supported
        
    Example:
        >>> pdf_path = convert_to_pdf("document.docx", output_dir="/tmp/pdfs")
        >>> print(pdf_path)
        /tmp/pdfs/document.pdf
    """
    input_path = Path(input_path)
    
    # Validate input file exists
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")
    
    # Validate file extension
    supported_extensions = {'.doc', '.docx', '.ppt', '.pptx', '.xlsx', '.xls', '.odt', '.ods', '.odp', '.rtf'}
    if input_path.suffix.lower() not in supported_extensions:
        raise ValueError(
            f"Unsupported file type: {input_path.suffix}. "
            f"Supported types: {', '.join(sorted(supported_extensions))}"
        )
    
    # Set output directory
    if output_dir is None:
        output_dir = input_path.parent
    else:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
    
    # Determine LibreOffice command
    if libreoffice_path:
        libreoffice_cmd = libreoffice_path
    else:
        libreoffice_cmd = find_libreoffice()
    
    # Build LibreOffice conversion command with optimized settings for headless operation
    cmd = [
        libreoffice_cmd,
        '--headless',               # Run without GUI
        '--convert-to', 'pdf',
        '--outdir', str(output_dir),
        '--norestore',              # Don't restore previous session
        '--nologo',                 # Skip splash screen
        '--nofirststartwizard',     # Skip first start wizard
        str(input_path)
    ]
    
    logger.info(f"Converting {input_path.name} to PDF using LibreOffice...")
    
    try:
        # Set environment variables for headless operation
        env = os.environ.copy()
        env['HOME'] = tempfile.gettempdir()  # Avoid permission issues
        
        # Run conversion
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=True,
            env=env
        )
        
        # LibreOffice creates PDF with same name as input file
        output_pdf = output_dir / f"{input_path.stem}.pdf"
        
        if not output_pdf.exists():
            raise RuntimeError(
                f"PDF conversion completed but output file not found: {output_pdf}\n"
                f"LibreOffice output: {result.stdout}\n"
                f"LibreOffice errors: {result.stderr}"
            )
        
        logger.info(f"Successfully converted to PDF: {output_pdf}")
        return output_pdf
        
    except subprocess.TimeoutExpired:
        logger.error(f"Conversion timed out after {timeout} seconds")
        raise
    except subprocess.CalledProcessError as e:
        logger.error(f"LibreOffice conversion failed: {e.stderr}")
        raise RuntimeError(f"PDF conversion failed: {e.stderr}") from e


def convert_to_pdf_from_bytes(
    file_bytes: bytes,
    filename: str,
    output_dir: Optional[Union[str, Path]] = None,
    timeout: int = 120,
    libreoffice_path: Optional[str] = None
) -> Tuple[Path, bytes]:
    """
    Convert Word or PowerPoint document from bytes to PDF.
    Useful for Azure Functions where files are often in memory.
    
    Args:
        file_bytes: Document content as bytes
        filename: Original filename (used to determine file type and output name)
        output_dir: Directory where the PDF will be saved. If None, uses temp directory.
        timeout: Maximum time in seconds to wait for conversion (default: 120)
        libreoffice_path: Custom path to LibreOffice executable
    
    Returns:
        tuple: (Path to PDF file, PDF content as bytes)
        
    Example:
        >>> with open("document.docx", "rb") as f:
        ...     file_bytes = f.read()
        >>> pdf_path, pdf_bytes = convert_to_pdf_from_bytes(file_bytes, "document.docx")
    """
    # Create temporary input file
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_input = Path(temp_dir) / filename
        temp_input.write_bytes(file_bytes)
        
        # Use provided output_dir or temp directory
        if output_dir is None:
            pdf_output_dir = Path(temp_dir)
        else:
            pdf_output_dir = Path(output_dir)
        
        # Convert to PDF
        pdf_path = convert_to_pdf(
            temp_input,
            output_dir=pdf_output_dir,
            timeout=timeout,
            libreoffice_path=libreoffice_path
        )
        
        # Read PDF bytes
        pdf_bytes = pdf_path.read_bytes()
        
        return pdf_path, pdf_bytes


def batch_convert_to_pdf(
    input_paths: List[Union[str, Path]],
    output_dir: Union[str, Path],
    timeout: int = 120,
    libreoffice_path: Optional[str] = None,
    continue_on_error: bool = True
) -> Dict[str, Union[Path, Exception]]:
    """
    Convert multiple documents to PDF in batch.
    
    Args:
        input_paths: List of input document paths
        output_dir: Directory where PDFs will be saved
        timeout: Maximum time in seconds per conversion (default: 120)
        libreoffice_path: Custom path to LibreOffice executable
        continue_on_error: If True, continues processing remaining files on error
    
    Returns:
        dict: Mapping of input filename to either output Path (success) or Exception (failure)
        
    Example:
        >>> files = ["doc1.docx", "doc2.pptx", "doc3.doc"]
        >>> results = batch_convert_to_pdf(files, "/tmp/pdfs")
        >>> for filename, result in results.items():
        ...     if isinstance(result, Path):
        ...         print(f"✓ {filename} -> {result}")
        ...     else:
        ...         print(f"✗ {filename}: {result}")
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    results = {}
    
    for input_path in input_paths:
        input_path = Path(input_path)
        try:
            pdf_path = convert_to_pdf(
                input_path,
                output_dir=output_dir,
                timeout=timeout,
                libreoffice_path=libreoffice_path
            )
            results[input_path.name] = pdf_path
        except Exception as e:
            logger.error(f"Failed to convert {input_path.name}: {e}")
            results[input_path.name] = e
            if not continue_on_error:
                raise
    
    return results


def convert_office_files_to_pdf(
    file_paths: List[str],
    output_dir: Optional[str] = None,
    skip_errors: bool = True,
    libreoffice_path: Optional[str] = None
) -> List[str]:
    """
    Convert multiple Office documents to PDF using LibreOffice.
    Handles both office documents and PDFs (copies PDFs as-is).
    
    Args:
        file_paths: List of paths to Office documents
        output_dir: Directory to save PDFs (defaults to temp directory)
        skip_errors: If True, skip files that fail; if False, raise error
        libreoffice_path: Custom path to LibreOffice executable
    
    Returns:
        List of paths to generated PDF files
    """
    # Create output directory if needed
    if output_dir is None:
        output_dir = os.path.join(
            tempfile.gettempdir(),
            "pdf_conversions",
            str(uuid.uuid4())[:8]
        )
    
    os.makedirs(output_dir, exist_ok=True)
    
    pdf_paths = []
    conversion_stats = {'converted': 0, 'copied': 0, 'failed': 0, 'skipped': 0}
    
    for file_path in file_paths:
        file_ext = os.path.splitext(file_path)[1].lower()
        file_name = os.path.basename(file_path)
        
        try:
            if is_office_document(file_path):
                # Convert Office document
                pdf_path = convert_to_pdf(file_path, output_dir=output_dir, libreoffice_path=libreoffice_path)
                pdf_paths.append(str(pdf_path))
                conversion_stats['converted'] += 1
                logger.info(f"Converted: {file_name} -> {pdf_path.name}")
                
            elif file_ext == '.pdf':
                # Already a PDF, just copy it
                pdf_copy = os.path.join(output_dir, file_name)
                shutil.copy2(file_path, pdf_copy)
                pdf_paths.append(pdf_copy)
                conversion_stats['copied'] += 1
                logger.info(f"Copied PDF: {file_name}")
                
            else:
                # Unsupported file type
                warning_msg = f"Unsupported file type: {file_name} ({file_ext})"
                conversion_stats['skipped'] += 1
                if skip_errors:
                    logger.warning(warning_msg)
                else:
                    raise ValueError(warning_msg)
                    
        except Exception as e:
            conversion_stats['failed'] += 1
            error_msg = f"Failed to process {file_name}: {e}"
            if skip_errors:
                logger.error(error_msg)
            else:
                raise RuntimeError(error_msg)
    
    # Log summary
    logger.info(
        f"Conversion Summary: "
        f"Converted={conversion_stats['converted']}, "
        f"Copied={conversion_stats['copied']}, "
        f"Failed={conversion_stats['failed']}, "
        f"Skipped={conversion_stats['skipped']}, "
        f"Total PDFs={len(pdf_paths)}"
    )
    
    return pdf_paths
