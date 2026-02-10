"""
Draft Generation Page
Generate formatted reports and templates from summaries
"""
import streamlit as st
import sys
from pathlib import Path

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from WebApp.Shared.styles import get_custom_sources_style
from WebApp.Shared.misc_utils import markdown_to_pdf

st.set_page_config(layout="wide", page_title="Draft Generation")
st.markdown(get_custom_sources_style(), unsafe_allow_html=True)

st.title("📝 Draft Generation")

st.info("🚀 Future Features: Generate formatted reports and templates from summaries")

# Check if bundle result exists
if 'bundle_result' in st.session_state:
    st.success("✅ Bundle summary available for draft generation")
    
    # Draft generation options
    st.subheader("Generate Drafts From Summary")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("📋 Generate Executive Summary", key="exec_summary_btn"):
            st.info("Executive summary generation coming soon...")
    
    with col2:
        if st.button("📑 Generate Full Report", key="full_report_btn"):
            st.info("Full report generation coming soon...")
    
    with col3:
        if st.button("📊 Generate Templates", key="template_btn"):
            st.info("Template generation coming soon...")
    
    st.divider()
    
    st.subheader("Draft Options")
    
    # Format selection
    format_option = st.radio(
        "Select output format:",
        ["Markdown", "PDF", "Word (.docx)", "PowerPoint (.pptx)"],
        horizontal=True
    )
    
    # Export options
    st.subheader("Export Options")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("Export Current Summary", key="export_summary_btn"):
            current_summary = st.session_state.get('current_summary', st.session_state.bundle_result.get('bundle_summary', ''))
            
            if format_option == "Markdown":
                st.download_button(
                    label=f"📥 Download as Markdown",
                    data=current_summary,
                    file_name=f"{st.session_state.bundle_result.get('bundle_name', 'bundle')}_draft.md",
                    mime="text/markdown",
                    key="export_md"
                )
            elif format_option == "PDF":
                pdf_output = markdown_to_pdf(current_summary, title="Draft Summary")
                st.download_button(
                    label=f"📥 Download as PDF",
                    data=pdf_output,
                    file_name=f"{st.session_state.bundle_result.get('bundle_name', 'bundle')}_draft.pdf",
                    mime="application/pdf",
                    key="export_pdf"
                )
            else:
                st.warning(f"Export to {format_option} coming soon...")
    
    with col2:
        if st.button("Create New Draft Version", key="new_draft_btn"):
            st.info("Draft versioning coming soon...")

else:
    st.warning("⚠️ Please run summarisation from the 'Analyser and Summariser' page first")
    
    st.markdown("""
    ## Future Features Coming Soon:
    
    - 📋 **Executive Summary Generator** - Create concise executive summaries
    - 📑 **Full Report Generator** - Generate professional reports with formatting
    - 📊 **Template System** - Create custom templates for different document types
    - 📝 **Draft Versioning** - Track and manage multiple draft versions
    - 🎨 **Styling Options** - Customise fonts, colours, and layouts
    - 📤 **Export Formats** - Word, PowerPoint, PDF, and more
    """)
