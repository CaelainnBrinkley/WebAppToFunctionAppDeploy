"""
LangChain chain utilities for document analysis and summarisation
Configures LLM, prompt templates, and provides text chunking and summarisation functions
"""
import os
from typing import List, Dict, Any

from langchain_openai import AzureChatOpenAI, AzureOpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.prompts import ChatPromptTemplate
from langchain_experimental.text_splitter import SemanticChunker

from azure_resources.keyvault import FOUNDRY_ENDPOINT, FOUNDRY_API_KEY
from azure_resources.prompts import (
    INDIVIDUAL_SUM_PROMPT,
    BUNDLE_SUM_PROMPT,
    DOC_TYPE_CONTEXT
)
from azure_resources.content_understanding_invoke import (
    analyse_document,
    TEXT_EMBEDDING_3_LARGE_DEPLOYMENT
)

import logging

logger = logging.getLogger(__name__)

# ============================================
# CONFIGURATION
# ============================================

# Model configuration
MODEL_DEPLOYMENT = "gpt-4.1-480543"
API_VERSION = "2025-01-01-preview"

# Content Understanding configuration
CU_ANALYZER_ID = "prebuilt-layout"

# LLM parameters
TEMPERATURE = 0  # Deterministic output for extractive summarisation
TOP_P = 0.1  # Lower = focus on high-probability tokens only

# Chunking configuration
INDIVIDUAL_SUM_CHUNK_SIZE = 4000  # Captures complete sections/tables
BUNDLE_SUM_CHUNK_SIZE = 6000  # Larger for cross-document context
CHUNK_OVERLAP = 800  # Prevent splitting tables/paragraphs across chunks
CHUNK_SEPARATORS = ["\n\n", "\n", "|", " ", ""]  # Prioritise semantic boundaries
SECTION_SEPARATOR = "\n\n---\n\n"

USE_SEMANTIC_CHUNKING = True  # Set to True for semantic chunking


# ============================================
# LANGCHAIN SETUP
# ============================================

# Initialise Azure OpenAI LLM
llm: AzureChatOpenAI = AzureChatOpenAI(
    azure_endpoint=FOUNDRY_ENDPOINT,
    api_key=FOUNDRY_API_KEY,
    api_version=API_VERSION,
    deployment_name=MODEL_DEPLOYMENT,
    temperature=TEMPERATURE,
    top_p=TOP_P,
)

# Create prompt templates for different tasks
individual_sum_prompt_template: ChatPromptTemplate = ChatPromptTemplate.from_messages([
    ("system", INDIVIDUAL_SUM_PROMPT),
    ("human", "Document: {document_name}\n\nContent:\n{document_text}"),
])

bundle_sum_prompt_template: ChatPromptTemplate = ChatPromptTemplate.from_messages([
    ("system", BUNDLE_SUM_PROMPT),
    ("human", "Bundle: {document_name}\n\nDocuments:\n{document_text}"),
])

# Create separate chains for individual and bundle processing
individual_sum_chain = individual_sum_prompt_template | llm
bundle_sum_chain = bundle_sum_prompt_template | llm

# Split text into chunks
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=BUNDLE_SUM_CHUNK_SIZE,
    chunk_overlap=CHUNK_OVERLAP,
    separators=CHUNK_SEPARATORS,
)


# ============================================
# CHUNKING
# ============================================

def chunk_text(
    text: str,
    level: str = "individual"  # or "bundle"
) -> List[str]:
    """
    Split text into chunks using configured method (semantic or syntax-based).
    
    Args:
        text: Text to chunk
        level: "individual" or "bundle" (affects chunk size)
    
    Returns:
        List of text chunks
    """
    if USE_SEMANTIC_CHUNKING:
        try:
            embeddings = AzureOpenAIEmbeddings(
                azure_endpoint=FOUNDRY_ENDPOINT,
                api_key=FOUNDRY_API_KEY,
                deployment=TEXT_EMBEDDING_3_LARGE_DEPLOYMENT,
                api_version=API_VERSION,
            )

            semantic_splitter = SemanticChunker(
                embeddings=embeddings,
                breakpoint_threshold_type="percentile",
            )

            chunk_docs = semantic_splitter.create_documents([text])
            logger.info(f"Semantic chunking created {len(chunk_docs)} chunks")
            return [doc.page_content for doc in chunk_docs]

        except Exception as e:
            logger.warning(f"Semantic chunking failed: {e}. Using syntax-based.")

    # Use syntax-based chunking
    if level == "individual":
        chunk_size = INDIVIDUAL_SUM_CHUNK_SIZE
    else:
        chunk_size = BUNDLE_SUM_CHUNK_SIZE

    syntax_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=CHUNK_OVERLAP,
        separators=CHUNK_SEPARATORS,
    )

    chunks = syntax_splitter.split_text(text)
    logger.info(f"Syntax-based chunking created {len(chunks)} chunks (size: {chunk_size})")
    return chunks


# ============================================
# DOCUMENT ANALYSIS
# ============================================

def analyse_document_file(file_path: str, analyser_id: str = CU_ANALYZER_ID) -> Dict[str, Any]:
    """
    Analyse a document using Azure Content Understanding.
    
    Args:
        file_path: Path to the document file
        analyser_id: ID of the analyser to use
    
    Returns:
        Dictionary with analysis results
    """
    filename = os.path.basename(file_path)
    file_ext = os.path.splitext(filename)[1].lower()

    logger.info(f"Analysing: {filename}")

    try:
        # Analyse document using Azure Content Understanding
        result = analyse_document(file_path, analyser_id=analyser_id)
        markdown = result.get("markdown", "")
        document_metadata = result.get("document_metadata", {})

        logger.info(f"Successfully analysed {filename}")

        # Build result dictionary
        return {
            "filename": filename,
            "file_type": file_ext,
            "markdown": markdown,
            "success": True,
            "content_length": len(markdown),
            "document_metadata": document_metadata,
        }

    except Exception as e:
        logger.error(f"Error analysing {filename}: {e}")
        return {
            "filename": filename,
            "file_type": file_ext,
            "markdown": "",
            "success": False,
            "content_length": 0,
            "document_metadata": {},
            "error": str(e)
        }


# ============================================
# SUMMARISATION
# ============================================

def summarise_text(
    text: str,
    document_name: str = "Unknown Document",
    document_type: str = None
) -> str:
    """
    Summarise individual document content with chunking for long documents.
    
    Args:
        text: Document text to summarise
        document_name: Name of the document
        document_type: File type for context
    
    Returns:
        Summarised text
    """
    # Add format-specific context to help LLM
    type_context = DOC_TYPE_CONTEXT.get(document_type, "")

    chunks = chunk_text(text, level="individual")

    logger.info(f"Summarising {document_name} with {len(chunks)} chunks")

    # Summarise each chunk
    summaries = []
    for i, chunk in enumerate(chunks, 1):
        chunk_with_context = (
            f"{type_context}\n\n{chunk}"
            if type_context
            else chunk
        )

        response = individual_sum_chain.invoke({
            "document_name": document_name,
            "document_text": chunk_with_context,
        })
        summaries.append(response.content)
        logger.debug(f"Summarised chunk {i}/{len(chunks)}")

    return "\n".join(summaries)


def summarise_bundle_content(
    text: str,
    bundle_name: str,
    num_docs: int
) -> str:
    """
    Summarise bundle content using map-reduce pattern.
    
    Args:
        text: Combined document text
        bundle_name: Name of the bundle
        num_docs: Number of documents in bundle
    
    Returns:
        Bundle summary
    """
    chunks = chunk_text(text, level="bundle")

    logger.info(f"Summarising bundle '{bundle_name}' with {len(chunks)} chunks")

    # Single chunk - process directly
    if len(chunks) == 1:
        response = bundle_sum_chain.invoke({
            "document_name": bundle_name,
            "document_text": chunks[0],
            "num_docs": num_docs
        })
        return response.content

    # Multiple chunks - Map phase
    chunk_summaries = []
    for i, chunk in enumerate(chunks, 1):
        logger.info(f"Processing bundle chunk {i}/{len(chunks)}...")
        response = bundle_sum_chain.invoke({
            "document_name": bundle_name,
            "document_text": chunk,
            "num_docs": num_docs
        })
        chunk_summaries.append(response.content)

    # Reduce phase
    combined = SECTION_SEPARATOR.join(chunk_summaries)
    final_response = bundle_sum_chain.invoke({
        "document_name": f"{bundle_name} (Final Summary)",
        "document_text": combined,
        "num_docs": num_docs,
    })

    logger.info("Bundle summarisation complete")
    return final_response.content


def summarise_bundle(file_paths: List[str], bundle_name: str = "Unknown Bundle") -> Dict[str, Any]:
    """
    Analyse and summarise a bundle of documents.
    
    Args:
        file_paths: List of document file paths
        bundle_name: Name for the bundle
    
    Returns:
        Dictionary with complete analysis and summaries
    """
    analysed_docs = []
    individual_summaries = []
    individual_summaries_for_bundle = []

    total_tables = 0
    total_figures = 0
    successful_analyses = 0
    file_types = {}

    logger.info(f"Starting bundle summarisation: {bundle_name} ({len(file_paths)} documents)")

    # Step 1: Analyse and summarise each document
    for fp in file_paths:
        analysis = analyse_document_file(fp, analyser_id=CU_ANALYZER_ID)
        analysed_docs.append(analysis)

        ft = analysis.get('file_type', 'unknown')
        file_types[ft] = file_types.get(ft, 0) + 1

        if analysis["success"]:
            successful_analyses += 1

            summary = summarise_text(
                analysis["markdown"],
                document_name=analysis['filename'],
                document_type=analysis.get('file_type'),
            )

            # Get metadata
            metadata = analysis.get('document_metadata') or {}
            tables = metadata.get('tables') or []
            figures = metadata.get('figures') or []
            sections = metadata.get('sections') or []

            total_tables += len(tables)
            total_figures += len(figures)

            # Store for bundle
            individual_summaries_for_bundle.append(
                f"## Document: {analysis['filename']}\n{summary.strip()}"
            )

            # Format for display
            separator = SECTION_SEPARATOR if individual_summaries else ""
            individual_summaries.append(
                f"{separator}"
                f"## Document: {analysis['filename']}\n"
                f"**Tables: {len(tables)} | Figures: {len(figures)} | Sections: {len(sections)}**\n\n"
                f"{summary.strip()}"
            )
        else:
            separator = SECTION_SEPARATOR if individual_summaries else ""
            individual_summaries.append(
                f"{separator}## Document: {analysis['filename']}\n"
                f"⚠️ Analysis failed: {analysis.get('error')}"
            )

    # Step 2: Create bundle summary
    if not individual_summaries_for_bundle:
        bundle_summary = "⚠️ No documents were successfully analysed."
    else:
        combined_text = SECTION_SEPARATOR.join(individual_summaries_for_bundle)
        bundle_summary = summarise_bundle_content(combined_text, bundle_name, len(file_paths))

    # Step 3: Format output
    individual_summary = "\n\n".join(individual_summaries)
    chunking_method = "semantic" if USE_SEMANTIC_CHUNKING else "syntax-based"

    final_output = (
        f"# Document Bundle Analysis: {bundle_name}\n"
        f"*Chunking: {chunking_method}*\n\n"
        f"## Individual Document Summaries\n\n"
        f"{individual_summary}\n\n---\n\n"
        f"## Bundle Summary\n\n"
        f"{bundle_summary.strip()}"
    )

    logger.info(f"Bundle summarisation complete: {successful_analyses}/{len(file_paths)} successful")

    return {
        "summary": final_output,
        "individual_summaries": individual_summary,
        "bundle_summary": bundle_summary,
        "bundle_name": bundle_name,
        "documents_analysed": len(file_paths),
        "successful_analyses": successful_analyses,
        "document_names": [os.path.basename(fp) for fp in file_paths],
        "file_types": file_types,
        "content_statistics": {
            "total_tables": total_tables,
            "total_figures": total_figures,
        },
        "analysis_details": analysed_docs,
        "chunking_method": chunking_method,
    }
