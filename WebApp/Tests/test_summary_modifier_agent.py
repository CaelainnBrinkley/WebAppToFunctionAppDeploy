"""
Unit tests for summary_modifier_agent
"""
import pytest
import time
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from Agents.summary_modifier_agent import (
    determine_if_summary_modified,
    track_chat_message,
    get_modification_count,
    get_user_requests,
    format_request_history
)


class TestDetermineIfModified:
    """Tests for determine_if_summary_modified function"""
    
    def test_identifies_full_summary(self):
        """Test identifying full summary response"""
        response = "Full summary content " * 50 + "<Source: doc1>"
        
        is_modified = determine_if_summary_modified(response, min_length=100)
        
        assert is_modified is True
    
    def test_identifies_short_answer(self):
        """Test identifying short answer (not full summary)"""
        response = "Short answer without enough content"
        
        is_modified = determine_if_summary_modified(response, min_length=500)
        
        assert is_modified is False


class TestChatMessageTracking:
    """Tests for chat message tracking"""
    
    def test_track_chat_message(self):
        """Test creating chat message record"""
        timestamp = time.time()
        message = track_chat_message('user', 'Test prompt', timestamp)
        
        assert message['role'] == 'user'
        assert message['content'] == 'Test prompt'
        assert message['timestamp'] == timestamp
    
    def test_get_modification_count(self):
        """Test counting modifications"""
        messages = [
            {'role': 'assistant', 'modified_summary': True},
            {'role': 'assistant', 'modified_summary': True},
            {'role': 'assistant', 'modified_summary': False},
            {'role': 'user', 'modified_summary': False}
        ]
        
        count = get_modification_count(messages)
        
        assert count == 2
    
    def test_get_user_requests(self):
        """Test extracting user messages"""
        messages = [
            {'role': 'user', 'content': 'Request 1'},
            {'role': 'assistant', 'content': 'Response 1'},
            {'role': 'user', 'content': 'Request 2'}
        ]
        
        user_msgs = get_user_requests(messages)
        
        assert len(user_msgs) == 2
        assert all(msg['role'] == 'user' for msg in user_msgs)
