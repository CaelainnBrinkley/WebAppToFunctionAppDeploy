"""
Document Analysis & Summarisation Page
Combines: Content Understanding Analysers, PDF Converter, Bundle Summarisation
"""
import streamlit as st
import os
import glob
import time
import re
import sys
from pathlib import Path
from datetime import datetime

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

# Import agents
from WebApp.Agents.document_analyser_agent import (
    analyse_document,
    format_analysis_result,
    extract_document_metadata,
    extract_fields_from_result
)
from WebApp.Agents.bundle_summariser_agent import (
    prepare_bundle_from_folder,
    prepare_bundle_from_uploads,
    summarise_bundle,
    format_bundle_results
)
from WebApp.Agents.ai_assistant_agent import run_agent, ask_agent

# Import shared utilities
from WebApp.Shared.file_utils import save_uploaded_files
from WebApp.Shared.misc_utils import markdown_to_pdf, highlight_citations
from WebApp.Shared.styles import get_custom_sources_style

# Import components
from WebApp.UI.components.metrics_display import (
    display_document_metrics,
    display_bundle_metrics,
    display_file_type_breakdown,
    display_failed_analyses
)
from WebApp.UI.components.file_preview import (
    show_conversion_preview,
    show_file_list,
    show_markdown_tabs,
    show_conversion_results
)

# Import config
from WebApp.Config.app_config import (
    DOCUMENT_FILE_TYPES,
    IMAGE_FILE_TYPES,
    OFFICE_EXTENSIONS,
    BUNDLE_SUPPORTED_EXTENSIONS,
    ANALYSER_OPTIONS
)

# Import from root Shared (pdf_converter utility)
try:
    from Shared.pdf_converter import convert_office_files_to_pdf, is_office_document
except ImportError:
    # Fallback if not available
    def convert_office_files_to_pdf(*args, **kwargs):
        raise NotImplementedError("PDF converter not available")
    def is_office_document(path):
        return False

# Set page config
st.set_page_config(layout="wide", page_title="Document Analysis & Summarisation")
st.markdown(get_custom_sources_style(), unsafe_allow_html=True)

st.title("📄 Document Analysis & Summarisation")

# ========== SECTION 1: CONTENT UNDERSTANDING ANALYSERS ==========
st.divider()
st.header("Try Content Understanding Analysers")

uploaded_files = st.file_uploader(
    "Upload documents:",
    type=DOCUMENT_FILE_TYPES + IMAGE_FILE_TYPES,
    accept_multiple_files=True,
    key="analyser_uploader"
)

if uploaded_files:
    # Save all files
    uploaded_file_paths, upload_id = save_uploaded_files(uploaded_files)
    st.success(f"Saved {len(uploaded_file_paths)} files (Upload ID: {upload_id})")

    # Analyser selection
    analyser_id = st.selectbox(
        "Select Analyser:",
        ANALYSER_OPTIONS,
        help="Choose the analyser based on your document type"
    )
    
    if st.button("Analyse Documents", key="analyse_btn"):
        for i, file_path in enumerate(uploaded_file_paths):
            with st.spinner(f"⏳ Analysing {os.path.basename(file_path)}..."):
                try:
                    result = analyse_document(file_path, analyser_id)
                    formatted_result = format_analysis_result(result, file_path, analyser_id)
                    
                    st.success(f"✅ Successfully Analysed: {os.path.basename(file_path)}")
                    
                    with st.expander(f"Results for {os.path.basename(file_path)}", expanded=True):
                        if formatted_result['document_metadata']:
                            st.write("**Document Information:**")
                            doc_info = extract_document_metadata(result)
                            display_document_metrics(doc_info)
                        
                        st.write("**Markdown Content:**")
                        with st.expander("View Markdown Content"):
                            show_markdown_tabs(formatted_result['markdown'])
                        
                        col_md, col_json = st.columns(2)
                        with col_md:
                            st.download_button(
                                label="Download Markdown",
                                data=formatted_result['markdown'],
                                file_name=f"{Path(file_path).stem}.md",
                                mime="text/markdown",
                                key=f"download_md_{i}"
                            )
                        with col_json:
                            st.download_button(
                                label="Download Full JSON Result",
                                data=formatted_result['json_data'],
                                file_name=formatted_result['output_filename'],
                                mime="application/json",
                                key=f"download_json_{i}"
                            )
                        
                        fields = extract_fields_from_result(formatted_result['full_result'])
                        for field_name, field_data in fields.items():
                            if isinstance(field_data, dict) and 'valueString' in field_data:
                                st.write(f"**{field_name}:**")
                                st.write(field_data['valueString'])
                        
                        st.metric("Markdown Length", f"{formatted_result['markdown_length']} characters")
                        
                except Exception as e:
                    st.error(f"❌ Error analysing {os.path.basename(file_path)}: {e}")

# ========== SECTION 2: OFFICE DOCUMENT CONVERTER ==========
st.write("")
with st.expander("Office Document to PDF Converter Tool", expanded=False):
    converter_folder_path = st.text_input(
        "Absolute folder path containing Office documents to convert:",
        value=""
    )

    if converter_folder_path:
        if not os.path.exists(converter_folder_path):
            st.error("❌ Path does not exist")
        elif not os.path.isdir(converter_folder_path):
            st.error("❌ Path is not a directory")
        elif not os.access(converter_folder_path, os.R_OK):
            st.error("❌ No read permission for this directory")
        else:
            # Find all Office documents in folder
            office_file_paths = []
            
            for ext in OFFICE_EXTENSIONS:
                office_file_paths.extend(glob.glob(os.path.join(converter_folder_path, f"*.{ext}")))
                office_file_paths.extend(glob.glob(os.path.join(converter_folder_path, f"*.{ext.upper()}")))
            
            office_file_paths = list(set(office_file_paths))  # Remove duplicates
            office_file_paths = [fp for fp in office_file_paths if is_office_document(fp)]
            
            if office_file_paths:
                st.info(f"ℹ️ Found {len(office_file_paths)} Office document(s) to convert")
                st.warning("⚠️ Excel files (.xlsx, .xls) are excluded - conversion may cause issues with large tables")
                
                show_conversion_preview(office_file_paths)
                
                if st.button("Convert to PDF", key="convert_btn"):
                    folder_name = os.path.basename(converter_folder_path)
                    timestamp = datetime.now().strftime("%Y-%m-%d")
                    output_subfolder = os.path.join(
                        converter_folder_path,
                        f"{folder_name}_converted_pdfs_{timestamp}"
                    )
                    os.makedirs(output_subfolder, exist_ok=True)
                    
                    with st.spinner(f"⏳ Converting {len(office_file_paths)} document(s)..."):
                        try:
                            start_time = time.time()
                            pdf_paths = convert_office_files_to_pdf(
                                office_file_paths,
                                output_dir=output_subfolder,
                                skip_errors=True
                            )
                            end_time = time.time()
                            elapsed_time = end_time - start_time
                            
                            if elapsed_time < 60:
                                time_str = f"{elapsed_time:.1f} seconds"
                            else:
                                minutes = int(elapsed_time // 60)
                                seconds = int(elapsed_time % 60)
                                time_str = f"{minutes}m {seconds}s"
                            
                            show_conversion_results(len(pdf_paths), len(office_file_paths), time_str, output_subfolder)
                            
                            if len(pdf_paths) < len(office_file_paths):
                                st.divider()
                                st.write("**Failed:**")
                                converted_names = {os.path.splitext(os.path.basename(p))[0] for p in pdf_paths}
                                for fp in office_file_paths:
                                    original_name_no_ext = os.path.splitext(os.path.basename(fp))[0]
                                    if original_name_no_ext not in converted_names:
                                        st.error(f"❌ {os.path.basename(fp)}")
                            
                        except Exception as e:
                            st.error(f"❌ Conversion failed: {str(e)}")
                            with st.expander("Error Details"):
                                st.exception(e)
            else:
                st.warning("⚠️ No Office documents found in this folder")
                st.info("ℹ️ Supported formats: .docx, .doc, .pptx, .ppt")

# ========== SECTION 3: BUNDLE SUMMARISATION ==========
st.divider()
st.header("Bundle Summarisation")

upload_method = st.radio(
    "Select upload method:",
    ["Folder Path", "File Selector"],
    horizontal=True
)

if upload_method == "Folder Path":
    folder_path = st.text_input(
        "Folder path containing documents:",
        value="",
        help="Provide the absolute path to a folder containing your documents"
    )
    
    bundle_name = None
    bundle_file_paths = []
    
    if folder_path:
        if not os.path.exists(folder_path):
            st.error("❌ Path does not exist")
        elif not os.path.isdir(folder_path):
            st.error("❌ Path is not a directory")
        elif not os.access(folder_path, os.R_OK):
            st.error("❌ No read permission for this directory")
        else:
            bundle_file_paths, bundle_name = prepare_bundle_from_folder(
                folder_path,
                BUNDLE_SUPPORTED_EXTENSIONS
            )

else:  # File Selector
    bundle_uploaded_files = st.file_uploader(
        "Select documents to include in bundle:",
        type=BUNDLE_SUPPORTED_EXTENSIONS,
        accept_multiple_files=True,
        key="bundle_file_uploader",
        help="Upload multiple documents to create a bundle"
    )
    
    bundle_name = None
    bundle_file_paths = []
    
    if bundle_uploaded_files:
        bundle_file_paths, upload_id = prepare_bundle_from_uploads(bundle_uploaded_files)
        bundle_name = st.text_input(
            "Bundle name:",
            value=f"bundle_{upload_id}",
            help="Give your document bundle a name"
        )

# Common display section for both input methods
if bundle_file_paths:
    st.info(f"ℹ️ Bundle: **{bundle_name}**")
    st.info(f"ℹ️ Found {len(bundle_file_paths)} documents")

    show_file_list(bundle_file_paths)

    if st.button("Summarise Document Bundle", key="summarise_btn"):
        start_time = time.time()
        with st.spinner("⏳ Analysing documents..."):
            try:
                result = summarise_bundle(bundle_file_paths, bundle_name=bundle_name)
                formatted_result = format_bundle_results(result)
                
                st.session_state.bundle_result = formatted_result

                end_time = time.time()
                elapsed_time = end_time - start_time

                if elapsed_time < 60:
                    time_str = f"{elapsed_time:.1f} seconds"
                else:
                    minutes = int(elapsed_time // 60)
                    seconds = int(elapsed_time % 60)
                    time_str = f"{minutes}m {seconds}s"
                
                if formatted_result['successful_analyses'] < formatted_result['documents_analysed']:
                    failed_count = formatted_result['documents_analysed'] - formatted_result['successful_analyses']
                    st.warning(f"⚠️ {failed_count} document(s) failed to analyse")
                    display_failed_analyses(formatted_result['analysis_details'])
                
                st.success(f"✅ Analysed {formatted_result['documents_analysed']} documents ({formatted_result['successful_analyses']} successful)")
                st.success(f"Bundle summarisation completed in {time_str}")
                
                display_bundle_metrics(formatted_result)
                display_file_type_breakdown(formatted_result['file_types'])
                
                st.divider()
                
                st.subheader("Individual Document Summaries")
                with st.expander("View Individual Summaries", expanded=True):
                    individual_html = highlight_citations(formatted_result['individual_summaries'])
                    st.markdown(individual_html, unsafe_allow_html=True)
                
                st.divider()
                
                st.subheader("Bundle Summary")
                with st.expander("View Bundle Summary", expanded=True):
                    summary_html = highlight_citations(formatted_result['bundle_summary'])
                    st.markdown(summary_html, unsafe_allow_html=True)
                
                st.divider()

                st.subheader("Downloads")
                col_download1, col_download2, col_download3, col_download4 = st.columns(4)
                
                with col_download1:
                    st.download_button(
                        label="📥 Full Summary",
                        data=formatted_result['summary'],
                        file_name=f"{bundle_name}_full_summary.md",
                        mime="text/markdown",
                        key="download_full"
                    )
                
                with col_download2:
                    st.download_button(
                        label="📥 Individual Summaries",
                        data=formatted_result['individual_summaries'],
                        file_name=f"{bundle_name}_individual_summaries.md",
                        mime="text/markdown",
                        key="download_individual"
                    )
                
                with col_download3:
                    st.download_button(
                        label="📥 Bundle Summary (MD)",
                        data=formatted_result['bundle_summary'],
                        file_name=f"{bundle_name}_summary.md",
                        mime="text/markdown",
                        key="download_bundle_md"
                    )

                with col_download4:
                    pdf_output = markdown_to_pdf(
                        markdown_content=formatted_result['bundle_summary'],
                        title=f"Bundle Summary: {bundle_name}"
                    )
                    
                    st.download_button(
                        label="📥 Bundle Summary (PDF)",
                        data=pdf_output,
                        file_name=f"{bundle_name}_summary.pdf",
                        mime="application/pdf",
                        key="download_bundle_pdf",
                        type="primary"
                    )
            
            except Exception as e:
                st.error(f"❌ Error during bundle summarisation: {str(e)}")
                with st.expander("Error Details"):
                    st.exception(e)
else:
    st.warning("⚠️ No supported documents found")

# ========== SECTION 4: AI ASSISTANT ==========
st.divider()
st.header("🤖 AI Assistant")

if 'bundle_result' in st.session_state and st.session_state.bundle_result:
    st.info("💡 Ask questions about your analysed documents and summaries")
    
    # Initialise assistant messages if not exists
    if 'assistant_messages' not in st.session_state:
        st.session_state.assistant_messages = []
    
    # Display chat history
    for message in st.session_state.assistant_messages:
        with st.chat_message(message["role"]):
            st.write(message["content"])
    
    # Chat input
    if user_query := st.chat_input("Ask the AI assistant about your documents..."):
        # Add user message to history
        st.session_state.assistant_messages.append({
            "role": "user",
            "content": user_query
        })
        
        # Display user message
        with st.chat_message("user"):
            st.write(user_query)
        
        # Generate AI response
        with st.chat_message("assistant"):
            with st.spinner("⏳ Thinking..."):
                try:
                    # Create context for the agent
                    bundle_summary = st.session_state.bundle_result.get('bundle_summary', '')
                    context_prompt = f"""You are an AI assistant helping analyse and understand documents.

Here is the bundle summary for context:
{bundle_summary}

User question: {user_query}

Please provide a helpful answer based on the document information available."""
                    
                    response = run_agent(user_query, system_prompt=context_prompt)
                    
                    st.session_state.assistant_messages.append({
                        "role": "assistant",
                        "content": response
                    })
                    
                    st.write(response)
                    
                except Exception as e:
                    error_msg = f"❌ Error: {str(e)}"
                    st.error(error_msg)
                    st.session_state.assistant_messages.append({
                        "role": "assistant",
                        "content": error_msg
                    })
    
    # Clear chat button
    if st.button("🔄 Clear Chat History", key="clear_chat"):
        st.session_state.assistant_messages = []
        st.rerun()

else:
    st.info("📋 Summarise a document bundle first to use the AI assistant")
