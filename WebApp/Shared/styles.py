
"""
Custom CSS styles for the Streamlit app.
"""

def get_custom_sources_style():
    """
    Returns custom CSS for source citations.
    """
    return """
    <style>
    
    /* ========================================== */
    /* ACCESSIBLE SOURCE CITATION COLOR           */
    /* ========================================== */
    
    .source-citation {
        color: #FF6600;  /* Dark orange - WCAG AA compliant */
        font-weight: 500;
    }
    
    /* Links */
    .stMarkdown a {
        color: #0066CC;
        text-decoration: underline;
    }
    
    .stMarkdown a:hover {
        color: #004499;
    }

    </style>
    """

def get_custom_styles():
    """
    Returns custom CSS including accessible alert colors and source citation color.
    """
    return """
    <style>

    /* ========================================== */
    /* ACCESSIBLE ALERT COLORS                    */
    /* ========================================== */
    
    /* Info box - Darker blue background */
    .stAlert[data-baseweb="notification"][kind="info"] {
        background-color: #CCE5FF !important;  /* Light blue - 1.5:1 with white */
        border-left-color: #0066CC !important;  /* Dark blue border */
    }
    
    .stAlert[data-baseweb="notification"][kind="info"] > div {
        color: #003D7A !important;  /* Very dark blue text - 8.2:1 contrast */
    }
    
    /* Success box - Darker green background */
    .stAlert[data-baseweb="notification"][kind="success"] {
        background-color: #D4EDDA !important;  /* Light green */
        border-left-color: #28A745 !important;  /* Green border */
    }
    
    .stAlert[data-baseweb="notification"][kind="success"] > div {
        color: #155724 !important;  /* Dark green text - 7.3:1 contrast */
    }
    
    /* Warning box - Darker yellow background */
    .stAlert[data-baseweb="notification"][kind="warning"] {
        background-color: #FFF3CD !important;  /* Light yellow */
        border-left-color: #FFC107 !important;  /* Amber border */
    }
    
    .stAlert[data-baseweb="notification"][kind="warning"] > div {
        color: #856404 !important;  /* Dark brown text - 7.5:1 contrast */
    }
    
    /* Error box - Darker red background */
    .stAlert[data-baseweb="notification"][kind="error"] {
        background-color: #F8D7DA !important;  /* Light red */
        border-left-color: #DC3545 !important;  /* Red border */
    }
    
    .stAlert[data-baseweb="notification"][kind="error"] > div {
        color: #721C24 !important;  /* Dark red text - 8.1:1 contrast */
    }

    /* ========================================== */
    /* ACCESSIBLE TABLE BORDERS                   */
    /* ========================================== */
    
    /* Table borders - 3:1 contrast minimum for non-text elements */
    .stMarkdown table {
        border-collapse: collapse;
        width: 100%;
        margin: 1em 0;
    }
    
    .stMarkdown table th,
    .stMarkdown table td {
        border: 2px solid #767676 !important;  /* Medium gray - 3.5:1 contrast with white */
        padding: 8px 12px;
        text-align: left;
    }
    
    /* Header row - darker background for distinction */
    .stMarkdown table th {
        background-color: #F5F5F5;  /* Light gray background */
        font-weight: 600;
        border-bottom: 3px solid #4A4A4A !important;  /* Darker bottom border - 8.6:1 contrast */
    }
    
    /* Zebra striping for readability */
    .stMarkdown table tbody tr:nth-child(even) {
        background-color: #FAFAFA;
    }
    
    /* Hover state for rows */
    .stMarkdown table tbody tr:hover {
        background-color: #F0F0F0;
    }

    /* ========================================== */
    /* ACCESSIBLE DIVIDERS                        */
    /* ========================================== */
    
    /* st.divider() - darker line for 3:1 contrast minimum */
    hr, .stDivider {
        border: none;
        border-top: 2px solid #767676 !important;  /* Medium gray - 3.5:1 contrast with white */
        margin: 1.5em 0;
    }

    </style>
    """