
from AzureResources.content_understanding_client import AzureContentUnderstandingClient
from AzureResources.keyvault import FOUNDRY_ENDPOINT, FOUNDRY_API_KEY
import fitz  # PyMuPDF
import json
import re
from pathlib import Path
from bs4 import BeautifulSoup

# store in .env file?
GPT_4_1_DEPLOYMENT="gpt-4.1-480543"
GPT_4_1_MINI_DEPLOYMENT="gpt-4.1-mini-667019"
TEXT_EMBEDDING_3_LARGE_DEPLOYMENT="text-embedding-3-large-047804"
API_VERSION = "2025-11-01"

def parse_source_polygon(source_string: str) -> dict:
    """Parse source string like 'D(1,1.0511,4.1064,7.1663,4.1121,...)' to get page and polygon."""
    if not source_string or not source_string.startswith("D("):
        return None
    
    # Extract numbers from D(page,x1,y1,x2,y2,...)
    numbers = re.findall(r'[\d.]+', source_string)
    if len(numbers) < 5:  # Need at least page + 2 points (x,y pairs)
        return None
    
    page_number = int(float(numbers[0]))
    coords = [float(n) for n in numbers[1:]]
    
    # Group coordinates into (x,y) pairs
    polygon = []
    for i in range(0, len(coords), 2):
        if i + 1 < len(coords):
            polygon.append({"x": coords[i], "y": coords[i + 1]})
    
    return {
        "pageNumber": page_number,
        "polygon": polygon
    }

def extract_figure_image(pdf_path: str, bounding_region: dict, output_path: Path) -> Path:
    """Extract figure image from PDF using parsed bounding region."""
    doc = fitz.open(pdf_path)
    page_num = bounding_region.get("pageNumber", 1) - 1
    page = doc[page_num]
    
    polygon = bounding_region.get("polygon", [])
    if polygon:
        # Convert coordinates (appears to be in inches) to PDF points (multiply by 72)
        xs = [p["x"] * 72 for p in polygon]
        ys = [p["y"] * 72 for p in polygon]
        
        rect = fitz.Rect(min(xs), min(ys), max(xs), max(ys))
        pix = page.get_pixmap(clip=rect, dpi=150)
        pix.save(str(output_path))
    
    doc.close()
    return output_path

def analyze_image_with_imageSearch(client: AzureContentUnderstandingClient, image_path: str) -> dict:
    """Analyze single image using prebuilt-imageSearch."""
    print(f"  Analyzing image with prebuilt-imageSearch...")
    
    response = client.begin_analyze_binary(
        analyzer_id='prebuilt-imageSearch',
        file_location=image_path,
    )
    
    result = client.poll_result(response)
    
    # Debug: Print full result structure
    # Full imageSearch result keys: dict_keys(['path', 'markdown', 'fields', 'kind', 'startPageNumber', 'endPageNumber', 'unit', 'pages', 'analyzerId', 'mimeType'])
    print(f"  Full imageSearch result keys: {result.get('result', {}).get('contents', [{}])[0].keys() if result.get('result', {}).get('contents') else 'No contents'}")
    
    # Extract description from imageSearch result
    contents = result.get("result", {}).get("contents", [])
    if contents:
        content = contents[0]
        
        # Get Summary field from imageSearch (this is where the description is)
        fields = content.get("fields", {})
        print(f"  Available fields: {list(fields.keys())}")
        
        summary_field = fields.get("Summary", {})
        description = summary_field.get("valueString", "")
        
        # Try alternative field names if Summary is empty
        if not description:
            description = summary_field.get("content", "")
        
        if not description:
            desc_field = fields.get("Description", {})
            description = desc_field.get("valueString", "") or desc_field.get("content", "")
        
        # Fallback to markdown if no Summary field
        if not description:
            description = content.get("markdown", "")
        
        # Get any additional metadata
        image_metadata = {
            "kind": content.get("kind"),
            "description": description,
            "full_result": content  # Store full result for debugging
        }
        
        return image_metadata
    
    return {"description": "No description available"}

def analyze_document(analyzer_file: str, analyzer_id: str = 'prebuilt-layout') -> dict:
    """
    Analyze a document using Azure Content Understanding.
    """
    # Create the Content Understanding client
    client = AzureContentUnderstandingClient(
        endpoint=FOUNDRY_ENDPOINT,
        api_version=API_VERSION,
        subscription_key=FOUNDRY_API_KEY
    )

    client.update_defaults({
        "gpt-4.1": GPT_4_1_DEPLOYMENT,
        "gpt-4.1-mini": GPT_4_1_MINI_DEPLOYMENT,
        "text-embedding-3-large": TEXT_EMBEDDING_3_LARGE_DEPLOYMENT
    })

    # Analyze document from local file
    print(f"Analyzing {analyzer_file} with {analyzer_id}...")
    response = client.begin_analyze_binary(
        analyzer_id=analyzer_id,
        file_location=analyzer_file,
    )

    result = client.poll_result(response)

    # Extract markdown from the first content element
    contents = result.get("result", {}).get("contents", [])
    markdown = ""
    document_metadata = {}
    
    if contents:
        content = contents[0]
        markdown = content.get("markdown", "")

        # Convert HTML tables to Markdown
        markdown = html_tables_to_markdown(markdown)
        # Clean markdown formatting
        markdown = clean_markdown_text(markdown)
        
        # Check if this is document content to access document-specific properties
        if content.get("kind") == "document":
            document_content = content

            figures = document_content.get('figures', [])
            paragraphs = document_content.get('paragraphs', [])
            figure_descriptions = []
            
            # Save to Downloads folder on Mac
            downloads_dir = Path.home() / "Downloads" / "figures"
            downloads_dir.mkdir(parents=True, exist_ok=True)
            
            # Get base filename without extension
            base_filename = Path(analyzer_file).stem
            
            for idx, fig in enumerate(figures):
                print(f"Processing figure {idx + 1}/{len(figures)}...")

                """
                # Save full figure object first for debugging
                full_figure_json_path = downloads_dir / f"{base_filename}_figure_{idx}_full.json"
                with open(full_figure_json_path, 'w', encoding='utf-8') as f:
                    json.dump(fig, f, indent=2, ensure_ascii=False)
                print(f"  Saved full figure object to {full_figure_json_path}")
                """
                
                # Get caption
                imageSearch_caption = fig.get("caption", {}).get("content", "")
                
                # Get OCR text
                # Use to detect screenshotted tables potentially
                elements = fig.get("elements", [])
                imageSearch_ocr_text = []
                for elem_ref in elements:
                    if elem_ref.startswith("/paragraphs/"):
                        para_idx = int(elem_ref.split("/")[-1])
                        if para_idx < len(paragraphs):
                            para_text = paragraphs[para_idx].get("content", "")
                            imageSearch_ocr_text.append(para_text)
                
                # Parse source to get bounding region
                source_string = fig.get("source", "")
                bounding_region = parse_source_polygon(source_string)
                
                print(f"  Parsed bounding region from source: {bounding_region}")
                
                # Extract figure image and analyze with imageSearch
                imageSearch_description = ""
                
                if bounding_region:
                    print(f"  Attempting to extract and analyze image...")
                    try:
                        # Extract image to temporary file
                        temp_image_path = downloads_dir / f"{base_filename}_temp_figure_{idx}.png"
                        print(f"  Extracting image to: {temp_image_path}")
                        
                        extract_figure_image(analyzer_file, bounding_region, temp_image_path)
                        
                        print(f"  Image extracted, checking if file exists: {temp_image_path.exists()}")
                        
                        if not temp_image_path.exists():
                            print(f"  ERROR: Image file was not created")
                        else:
                            # Analyze with prebuilt-imageSearch
                            print(f"  Calling analyze_image_with_imageSearch...")
                            imageSearch_result = analyze_image_with_imageSearch(client, str(temp_image_path))
                            
                            imageSearch_description = imageSearch_result.get("description", "")
                            print(f"  imageSearch_description: '{imageSearch_description}'")
                            
                            # Clean up temp image
                            if temp_image_path.exists():
                                temp_image_path.unlink()
                                print(f"  Cleaned up temp image")
                        
                    except Exception as e:
                        print(f"  ERROR analyzing with imageSearch: {e}")
                        import traceback
                        traceback.print_exc()
                        imageSearch_description = "Error analyzing image"
                else:
                    print(f"  No valid bounding region found for figure {idx}")
                
                figure_metadata = {
                    "id": fig.get("id"),
                    "imageSearch_caption": imageSearch_caption,
                    "imageSearch_ocr_text": imageSearch_ocr_text,
                    "imageSearch_description": imageSearch_description,
                    "source": source_string,
                    "parsed_bounding_region": bounding_region
                }
                figure_descriptions.append(figure_metadata)

                """
                # Save individual figure info as JSON to Downloads
                figure_json_path = downloads_dir / f"{base_filename}_figure_{idx}.json"
                with open(figure_json_path, 'w', encoding='utf-8') as f:
                    json.dump(figure_metadata, f, indent=2, ensure_ascii=False)
                print(f"  Saved to {figure_json_path}")
                """
                
                # Replace image + caption in markdown with combined description
                figure_id = fig.get("id", str(idx))
                figure_ref = f"figures/{figure_id}"
                
                # Pattern to match ![any alt text](figures/1.1)
                pattern = rf'!\[([^\]]*)\]\({re.escape(figure_ref)}\)'

                # Remove standalone caption if it exists right before/after the image
                if imageSearch_caption:
                    # Remove caption paragraph that might appear separately
                    caption_pattern = rf'\n{re.escape(imageSearch_caption)}\n'
                    markdown = re.sub(caption_pattern, '\n', markdown)

                caption_section = ""
                if imageSearch_caption:
                    caption_section = f"\n\nCaption of FIGURE {idx + 1}:\n\n{imageSearch_caption}\n"

                """
                # Get OCR text if available - preserve block structure
                ocr_section = ""
                if imageSearch_ocr_text:
                    # Format each paragraph as a separate block with double newlines between them
                    formatted_blocks = '\n\n'.join(imageSearch_ocr_text)
                    ocr_section = f"\n\nOCR Text (verbatim) of FIGURE {idx + 1}:\n\n{formatted_blocks}\n"
                """

                # Replace with caption + OCR text + description
                description_section = ""
                if imageSearch_description:
                    description_section = f"\n\nDescription of FIGURE {idx + 1}:\n\n{imageSearch_description}\n"

                # replacement = f"\n\n{caption_section}{ocr_section}{description_section}\n"
                replacement = f"\n\n{caption_section}{description_section}\n"

                if re.search(pattern, markdown):
                    markdown = re.sub(pattern, replacement, markdown)

            # As per PDF document metadata structure
            document_metadata = {
                "path": document_content.get('path'),
                "kind": document_content.get('kind'),
                "start_page": document_content.get('startPageNumber'),
                "end_page": document_content.get('endPageNumber'),
                "total_pages": document_content.get('endPageNumber') - document_content.get('startPageNumber') + 1 if document_content.get('endPageNumber') and document_content.get('startPageNumber') else 0,
                "unit": document_content.get('unit', "units"),
                "pages": document_content.get('pages'),
                "paragraphs": document_content.get('paragraphs'),
                "sections": document_content.get('sections'),
                "tables": document_content.get('tables'),
                "figures": figures,
                "figure_descriptions": figure_descriptions,
                "analyzer_id": document_content.get('analyzerId'),
                "mime_type": document_content.get('mimeType')
            }
    
    return {
        "markdown": markdown,
        "document_metadata": document_metadata,
        "full_result": result
    }

def html_table_to_markdown(html_table: str) -> str:
    """
    Convert an HTML table to Markdown format.
    
    Args:
        html_table: HTML string containing a <table> element
    
    Returns:
        Markdown formatted table string
    """
    soup = BeautifulSoup(html_table, 'html.parser')
    table = soup.find('table')
    
    if not table:
        return ""
    
    markdown_lines = []
    
    # Extract table caption if it exists
    caption = table.find('caption')
    if caption:
        caption_text = caption.get_text(strip=True)
        markdown_lines.append(f"{caption_text}\n")
    
    # Process table rows
    rows = table.find_all('tr')
    if not rows:
        return ""
    
    # Extract headers (from <th> or first <tr>)
    headers = []
    first_row = rows[0]
    header_cells = first_row.find_all(['th', 'td'])
    
    for cell in header_cells:
        # Clean cell text
        cell_text = cell.get_text(strip=True)
        cell_text = re.sub(r'\s+', ' ', cell_text)  # Normalize whitespace
        headers.append(cell_text)
    
    if not headers:
        return ""
    
    # Create header row
    markdown_lines.append('| ' + ' | '.join(headers) + ' |')
    
    # Create separator row
    markdown_lines.append('| ' + ' | '.join(['---'] * len(headers)) + ' |')
    
    # Process data rows (skip first row if it was headers)
    start_idx = 1 if first_row.find('th') else 0
    
    for row in rows[start_idx:]:
        cells = row.find_all(['td', 'th'])
        
        if not cells:
            continue
        
        # Extract cell data
        row_data = []
        for cell in cells:
            cell_text = cell.get_text(strip=True)
            cell_text = re.sub(r'\s+', ' ', cell_text)  # Normalize whitespace
            cell_text = cell_text.replace('|', '\\|')  # Escape pipe characters
            row_data.append(cell_text)
        
        # Pad row if it has fewer columns than headers
        while len(row_data) < len(headers):
            row_data.append('')
        
        # Truncate if more columns than headers
        row_data = row_data[:len(headers)]
        
        markdown_lines.append('| ' + ' | '.join(row_data) + ' |')
    
    return '\n'.join(markdown_lines)


def html_tables_to_markdown(html_content: str) -> str:
    """
    Convert all HTML tables in content to Markdown format.
    
    Args:
        html_content: HTML string that may contain multiple <table> elements
    
    Returns:
        HTML content with tables replaced by Markdown tables
    """
    soup = BeautifulSoup(html_content, 'html.parser')
    tables = soup.find_all('table')
    
    result = html_content
    
    for table in tables:
        html_table = str(table)
        markdown_table = html_table_to_markdown(html_table)
        
        if markdown_table:
            result = result.replace(html_table, f"\n\n{markdown_table}\n\n")
    
    return result


def clean_markdown_text(text: str) -> str:
    """
    Clean markdown text by removing excessive whitespace and normalizing formatting.
    
    Args:
        text: Markdown text to clean
    
    Returns:
        Cleaned markdown text
    """
    # Remove multiple consecutive blank lines
    text = re.sub(r'\n{3,}', '\n\n', text)
    
    # Remove trailing whitespace from lines
    lines = [line.rstrip() for line in text.split('\n')]
    
    return '\n'.join(lines)
