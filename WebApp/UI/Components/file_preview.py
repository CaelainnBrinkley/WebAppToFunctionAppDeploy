"""
Reusable file preview components for Streamlit
"""
import os
import streamlit as st


def show_conversion_preview(file_paths: list) -> None:
    """
    Show before/after naming preview for PDF conversion.
    
    Args:
        file_paths: List of file paths to convert
    """
    with st.expander("Conversion Preview: Before → After", expanded=True):
        for fp in file_paths:
            original_name = os.path.basename(fp)
            pdf_name = os.path.splitext(original_name)[0] + ".pdf"
            
            col1, col2, col3 = st.columns([2, 1, 2])
            with col1:
                st.text(f"{original_name}")
            with col2:
                st.text("→")
            with col3:
                st.text(f"{pdf_name}")


def show_file_list(file_paths: list) -> None:
    """
    Display list of files to be processed.
    
    Args:
        file_paths: List of file paths
    """
    with st.expander("Files to be processed"):
        for fp in file_paths:
            st.write(f"- {os.path.basename(fp)}")


def show_markdown_tabs(markdown_content: str) -> None:
    """
    Display markdown content in rendered and raw tabs.
    
    Args:
        markdown_content: Markdown text to display
    """
    tab1, tab2 = st.tabs(["Rendered", "Raw"])
    with tab1:
        st.markdown(markdown_content)
    with tab2:
        st.code(markdown_content, language="markdown")


def show_conversion_results(successful_count: int, total_count: int, elapsed_time: str, output_path: str = None) -> None:
    """
    Display conversion results summary.
    
    Args:
        successful_count: Number of successfully converted files
        total_count: Total number of files attempted
        elapsed_time: Time taken for conversion
        output_path: Optional output directory path
    """
    if successful_count == total_count:
        st.success(f"✅ Successfully converted all {successful_count} document(s) in {elapsed_time}")
    else:
        failed_count = total_count - successful_count
        st.warning(f"⚠️ Converted {successful_count}/{total_count} documents ({failed_count} failed)")
    
    if output_path:
        st.write(f"**Output Location:** `{output_path}`")
