"""
Reusable metric display components for Streamlit
"""
import streamlit as st


def display_document_metrics(doc_info: dict) -> None:
    """
    Display document information metrics in columns.
    
    Args:
        doc_info: Document metadata dictionary
    """
    cols = st.columns(4)
    with cols[0]:
        st.metric("Total Pages", doc_info.get('total_pages', 'N/A'))
    with cols[1]:
        tables = doc_info.get('tables') or []
        st.metric("Tables", len(tables))
    with cols[2]:
        figures = doc_info.get('figures') or []
        st.metric("Figures", len(figures))
    with cols[3]:
        sections = doc_info.get('sections') or []
        st.metric("Sections", len(sections))


def display_bundle_metrics(result: dict) -> None:
    """
    Display bundle summarisation statistics.
    
    Args:
        result: Bundle summarisation result dictionary
    """
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Bundle", result.get('bundle_name', 'N/A'))
    with col2:
        st.metric("Documents", result.get('documents_analysed', 0))
    with col3:
        tables = result.get('content_statistics', {}).get('total_tables', 0)
        st.metric("Tables Found", tables)
    with col4:
        figures = result.get('content_statistics', {}).get('total_figures', 0)
        st.metric("Figures Found", figures)


def display_file_type_breakdown(file_types: dict) -> None:
    """
    Display breakdown of file types in bundle.
    
    Args:
        file_types: Dictionary of file types and counts
    """
    with st.expander("Document Types"):
        for file_type, count in file_types.items():
            st.write(f"- **{file_type}**: {count} document(s)")


def display_failed_analyses(analysis_details: list) -> None:
    """
    Display failed document analyses.
    
    Args:
        analysis_details: List of analysis result details
    """
    failed = [a for a in analysis_details if not a.get('success', True)]
    
    if failed:
        with st.expander("Failed Documents"):
            for analysis in failed:
                error_msg = analysis.get('error', 'Unknown error')
                st.error(f"❌ {analysis.get('filename', 'Unknown')}: {error_msg}")
