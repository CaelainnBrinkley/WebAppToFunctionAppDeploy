"""
WebApp configuration and constants
"""

# Document file types
DOCUMENT_FILE_TYPES = ["pdf", "docx", "pptx", "xlsx"]
IMAGE_FILE_TYPES = ["png", "jpg", "jpeg"]

# Office document extensions
OFFICE_EXTENSIONS = ['docx', 'doc', 'pptx', 'ppt']

# Bundle supported extensions
BUNDLE_SUPPORTED_EXTENSIONS = ['pdf', 'docx', 'doc', 'pptx', 'ppt', 'xlsx', 'xls']

# Azure Content Understanding Analyser options
ANALYSER_OPTIONS = [
    "prebuilt-layout",
    "prebuilt-imageSearch",
    "prebuilt-documentSearch",
    "prebuilt-document",
    "prebuilt-read"
]

# Default paths
DEFAULT_CONVERTER_PATH = "/Users/joshg/Projects/Ofgem/azure_streamlit/src/generate_test_docs/generated_docs/iteration_1"
DEFAULT_BUNDLE_PATH = "/Users/joshg/Projects/Ofgem/azure_streamlit/src/generate_test_docs/generated_docs/iteration_1"

# Timeouts and limits
PDF_CONVERSION_TIMEOUT = 120  # seconds
SUMMARY_RESPONSE_MIN_LENGTH = 500  # characters
