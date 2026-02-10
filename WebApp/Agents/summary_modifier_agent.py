"""
Summary Modifier Agent
Handles LLM-based summary modification through chat interface using LangChain utilities
"""
import logging
from typing import Dict, List, Tuple

# Import LLM from chain utilities
from WebApp.Shared.chain_utils import llm

logger = logging.getLogger(__name__)


def modify_summary_with_llm(current_summary: str, user_prompt: str) -> str:
    """
    Modify summary using LLM based on user request.
    
    Args:
        current_summary: Current summary text
        user_prompt: User's modification request
    
    Returns:
        LLM response (either modified summary or answer)
    """
    try:
        system_prompt = f"""You are modifying a document summary based on user requests.

**Current Summary:**
{current_summary}

**Rules:**
- Preserve ALL citations <Source: ...>
- Use only information from current summary
- If modifying the full summary, output the complete modified version
- If extracting specific info, just answer the question

**Examples of valid requests:**
- "Make it more concise"
- "Focus on financial data only"
- "Expand the compliance section"
- "Rewrite in bullet points"
- "What are the key risks?"

**Determine if the user wants to:**
1. **MODIFY** - Change the entire summary (respond with full modified summary)
2. **EXTRACT** - Pull out specific information (respond with just that info)
3. **QUESTION** - Ask about the summary (respond with an answer)
"""
        
        response = llm.invoke([
            ("system", system_prompt),
            ("human", user_prompt)
        ])
        
        logger.info("Successfully generated LLM response for summary modification")
        return response.content
        
    except Exception as e:
        logger.error(f"Error modifying summary with LLM: {e}")
        raise


def determine_if_summary_modified(response: str, min_length: int = 500) -> bool:
    """
    Determine if LLM response is a full modified summary or just an answer.
    
    Args:
        response: LLM response text
        min_length: Minimum length to consider as full summary
    
    Returns:
        True if response appears to be a full modified summary
    """
    # Conditions to identify full summary vs answering a question
    has_sufficient_length = len(response) > min_length
    has_citations = "<Source:" in response
    
    return has_sufficient_length and has_citations


def track_chat_message(role: str, content: str, timestamp: float, modified_summary: bool = False) -> Dict:
    """
    Create a chat message record.
    
    Args:
        role: 'user' or 'assistant'
        content: Message content
        timestamp: Timestamp of message
        modified_summary: Whether this modified the summary
    
    Returns:
        Message dictionary
    """
    return {
        "role": role,
        "content": content,
        "timestamp": timestamp,
        "modified_summary": modified_summary
    }


def get_modification_count(chat_messages: List[Dict]) -> int:
    """
    Count how many times the summary was actually modified.
    
    Args:
        chat_messages: List of chat messages
    
    Returns:
        Count of modifications
    """
    return sum(
        1 for msg in chat_messages 
        if msg.get("role") == "assistant" and msg.get("modified_summary")
    )


def get_user_requests(chat_messages: List[Dict]) -> List[Dict]:
    """
    Extract only user messages from chat history.
    
    Args:
        chat_messages: List of chat messages
    
    Returns:
        List of user request messages
    """
    return [msg for msg in chat_messages if msg.get("role") == "user"]


def format_request_history(chat_messages: List[Dict], bundle_name: str) -> str:
    """
    Format chat history for export.
    
    Args:
        chat_messages: List of chat messages
        bundle_name: Name of the bundle
    
    Returns:
        Formatted markdown string
    """
    from datetime import datetime
    
    user_messages = get_user_requests(chat_messages)
    
    export = f"# Modification Request History - {bundle_name}\n\n"
    export += f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
    export += f"**Total Requests:** {len(user_messages)}\n\n"
    export += "---\n\n"
    
    for idx, msg in enumerate(user_messages, 1):
        timestamp = datetime.fromtimestamp(msg.get("timestamp", 0)).strftime("%Y-%m-%d %H:%M:%S")
        export += f"## Request {idx} [{timestamp}]\n\n"
        export += f"{msg['content']}\n\n"
        export += "---\n\n"
    
    return export
