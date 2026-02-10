"""
Summary Modifier Page
Chat-based interface for modifying summaries
"""
import streamlit as st
import re
import time
import sys
from pathlib import Path
from datetime import datetime

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

# Import agent
from WebApp.Agents.summary_modifier_agent import (
    modify_summary_with_llm,
    determine_if_summary_modified,
    track_chat_message,
    get_modification_count,
    get_user_requests,
    format_request_history
)

# Import shared utilities
from WebApp.Shared.misc_utils import markdown_to_pdf, highlight_citations
from WebApp.Shared.styles import get_custom_sources_style
from WebApp.Config.app_config import SUMMARY_RESPONSE_MIN_LENGTH

st.set_page_config(layout="wide", page_title="Summary Modifier")
st.markdown(get_custom_sources_style(), unsafe_allow_html=True)

st.header("✏️ Modify Summary")

# Only show chat interface if bundle has been analysed
if 'bundle_result' in st.session_state:
    # Initialise summary state (only once)
    if 'current_summary' not in st.session_state:
        st.session_state.current_summary = st.session_state.bundle_result.get("bundle_summary", "")
        st.session_state.original_summary = st.session_state.bundle_result.get("bundle_summary", "")
    
    # Chat messages
    if 'chat_messages' not in st.session_state:
        st.session_state.chat_messages = []
    
    # ============================================
    # CHAT INPUT BOX
    # ============================================
    
    if prompt := st.chat_input("Enter your modification request..."):
        # Add user request
        st.session_state.chat_messages.append(
            track_chat_message(
                role="user",
                content=prompt,
                timestamp=time.time()
            )
        )
        
        # Get LLM response
        with st.spinner("⏳ Processing request..."):
            try:
                answer = modify_summary_with_llm(
                    st.session_state.current_summary,
                    prompt
                )
                
                # Determine if summary was modified
                summary_modified = determine_if_summary_modified(
                    answer,
                    min_length=SUMMARY_RESPONSE_MIN_LENGTH
                )
                
                if summary_modified:
                    st.session_state.current_summary = answer
                
                # Store assistant response
                st.session_state.chat_messages.append(
                    track_chat_message(
                        role="assistant",
                        content=answer,
                        timestamp=time.time(),
                        modified_summary=summary_modified
                    )
                )
                
                st.rerun()
                
            except Exception as e:
                st.error(f"Error processing request: {e}")
                with st.expander("Error Details"):
                    st.exception(e)
    
    # ============================================
    # TABS BELOW CHAT INPUT
    # ============================================
    
    tab1, tab2 = st.tabs(["Current Summary", "Request History"])
    
    # ============================================
    # TAB 1: CURRENT SUMMARY
    # ============================================
    with tab1:
        modifications_made = get_modification_count(st.session_state.chat_messages)
        
        if modifications_made > 0:
            st.info(f"ℹ️ This summary has been modified {modifications_made} time(s)")
        else:
            st.info("ℹ️ This is the original summary (no modifications yet)")
        
        summary_html = highlight_citations(st.session_state.current_summary)
        st.markdown(summary_html, unsafe_allow_html=True)
        
        st.divider()
        
        # Action buttons
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("🔄 Reset Summary & Clear History", key="reset_btn"):
                st.session_state.current_summary = st.session_state.original_summary
                st.session_state.chat_messages = []
                st.rerun()
        
        with col2:
            st.download_button(
                label="📥 Download Summary (Markdown)",
                data=st.session_state.current_summary,
                file_name=f"{st.session_state.bundle_result.get('bundle_name', 'bundle')}_modified_summary.md",
                mime="text/markdown",
                key="download_md"
            )
        
        with col3:
            pdf_output = markdown_to_pdf(
                markdown_content=st.session_state.current_summary,
                title=f"Modified Summary: {st.session_state.bundle_result.get('bundle_name', 'Bundle')}"
            )
            
            st.download_button(
                label="📥 Download Summary (PDF)",
                data=pdf_output,
                file_name=f"{st.session_state.bundle_result.get('bundle_name', 'bundle')}_modified_summary.pdf",
                mime="application/pdf",
                key="download_pdf",
                type="primary"
            )
    
    # ============================================
    # TAB 2: REQUEST HISTORY
    # ============================================
    with tab2:
        user_messages = get_user_requests(st.session_state.chat_messages)
        
        if not user_messages:
            st.info("ℹ️ No requests yet. Enter a modification request")
        else:
            total_requests = len(user_messages)
            modifications = get_modification_count(st.session_state.chat_messages)
            
            col1, col2 = st.columns(2)
            with col1:
                st.metric("Total Requests", total_requests)
            with col2:
                st.metric("Summary Modifications", modifications)
            
            st.divider()
            
            st.write("**Your Modification Requests:**")
            
            for idx, msg in enumerate(user_messages):
                if "timestamp" in msg:
                    timestamp = datetime.fromtimestamp(msg["timestamp"]).strftime("%H:%M:%S")
                else:
                    timestamp = "Unknown"
                
                is_recent = idx >= len(user_messages) - 5
                
                with st.expander(
                    f"👤 User Request {idx + 1} - {timestamp}",
                    expanded=is_recent,
                    key=f"request_{idx}"
                ):
                    st.markdown(msg["content"])
            
            st.divider()
            
            request_history = format_request_history(
                st.session_state.chat_messages,
                st.session_state.bundle_result.get('bundle_name', 'Bundle')
            )
            
            st.download_button(
                label="📥 Download Request History",
                data=request_history,
                file_name=f"request_history_{st.session_state.bundle_result.get('bundle_name', 'bundle')}.md",
                mime="text/markdown",
                key="download_history"
            )

else:
    st.info("ℹ️ Please run summarisation from the 'Analyser and Summariser' page to enable summary modifications")
