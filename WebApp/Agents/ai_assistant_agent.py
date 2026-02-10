"""
AI Assistant Agent using LangChain and Azure OpenAI
Provides general-purpose AI capabilities with tools
"""
from langchain.agents import create_agent
from langchain_core.tools import tool
import logging
from typing import List, Dict, Any

# Import LLM from chain utilities for consistency
from WebApp.Shared.chain_utils import llm

logger = logging.getLogger(__name__)


# ========== TOOLS ==========

@tool
def calculate(expression: str) -> str:
    """Calculate a mathematical expression.
    
    Args:
        expression: Math expression to evaluate (e.g., '2 + 2 * 3')
    
    Returns:
        Result of the calculation or error message
    """
    try:
        result = eval(expression)
        return str(result)
    except Exception as e:
        return f"Error calculating: {str(e)}"


# ========== AGENT INITIALIZATION ==========

def initialise_agent():
    """
    Initialise Azure OpenAI-based agent with tools.
    
    Uses the centrally configured LLM from chain_utils for consistency across the application.
    
    Returns:
        Agent executor ready to handle queries
    
    Raises:
        Exception: If agent initialisation fails
    """
    try:
        # Define available tools
        tools = [calculate]

        # Create agent executor using the shared LLM instance
        agent_executor = create_agent(llm, tools)
        
        logger.info("AI Assistant Agent initialised successfully")
        return agent_executor
    
    except Exception as e:
        logger.error(f"Error initialising AI Assistant Agent: {e}")
        raise


# ========== AGENT EXECUTION ==========

def run_agent(query: str, system_prompt: str = None) -> str:
    """
    Run agent with a query and optional system prompt.
    
    Args:
        query: User query to process
        system_prompt: Optional system instructions
    
    Returns:
        Agent response as string
    
    Raises:
        Exception: If agent fails to execute
    """
    try:
        agent_executor = initialise_agent()

        # Default system prompt if not provided
        if system_prompt is None:
            system_prompt = (
                "You must not guess or fabricate.\n"
                "If information is missing, respond with 'Not enough information.'"
            )

        # Execute agent
        result = agent_executor.invoke({
            "messages": [
                ("system", system_prompt),
                ("user", query)
            ]
        })

        # Extract response
        response = result["messages"][-1].content
        logger.info(f"Agent executed successfully for query: {query[:50]}...")
        return response
        
    except Exception as e:
        logger.error(f"Error running agent: {e}")
        raise


# ========== CONVENIENCE FUNCTIONS ==========

def ask_agent(question: str) -> str:
    """
    Simple wrapper to ask a question to the agent.
    
    Args:
        question: Question to ask
    
    Returns:
        Agent's answer
    """
    return run_agent(question)


def calculate_with_agent(expression: str) -> str:
    """
    Use agent to evaluate mathematical expressions.
    
    Args:
        expression: Math expression
    
    Returns:
        Calculation result
    """
    query = f"Calculate this: {expression}"
    return run_agent(query)