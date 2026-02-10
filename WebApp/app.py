import streamlit as st
from Shared.styles import get_custom_styles

st.set_page_config(layout="wide", page_title="Document Analysis Suite")
st.markdown(get_custom_styles(), unsafe_allow_html=True)

st.title("📄 Document Analysis Suite")

# Streamlit multi-page will automatically detect pages/ folder
# No need to manually configure - just ensure pages/ files follow pattern:
# pages/analyzer_and_summarizer.py
# pages/summary_modifier.py
# pages/draft_generation.py