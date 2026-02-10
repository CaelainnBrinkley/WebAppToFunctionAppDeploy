"""
Unit tests for document_analyser_agent
"""
import pytest
from unittest.mock import Mock, patch
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from Agents.document_analyser_agent import (
    analyse_document,
    format_analysis_result,
    extract_document_metadata,
    extract_fields_from_result
)


class TestAnalyseDocument:
    """Tests for analyse_document function"""
    
    @patch('Agents.document_analyser_agent.azure_analyse')
    def test_analyse_document_success(self, mock_azure):
        """Test successful document analysis"""
        mock_result = {
            'markdown': 'Test content',
            'document_metadata': {'pages': 5},
            'full_result': {'result': {}}
        }
        mock_azure.return_value = mock_result
        
        # Test would require actual Azure setup
        pass
    
    def test_format_analysis_result(self):
        """Test formatting analysis result"""
        result = {
            'markdown': 'Test\ncontent',
            'document_metadata': {'pages': 5},
            'full_result': {'result': {}}
        }
        file_path = '/test/document.pdf'
        analyser_id = 'prebuilt-layout'
        
        formatted = format_analysis_result(result, file_path, analyser_id)
        
        assert formatted['file_name'] == 'document.pdf'
        assert formatted['file_extension'] == '.pdf'
        assert formatted['markdown_length'] == len('Test\ncontent')


class TestExtractMetadata:
    """Tests for metadata extraction"""
    
    def test_extract_document_metadata(self):
        """Test extracting document metadata"""
        result = {
            'document_metadata': {
                'total_pages': 10,
                'tables': [1, 2, 3],
                'figures': [1, 2],
                'sections': [1, 2, 3, 4]
            }
        }
        
        metadata = extract_document_metadata(result)
        
        assert metadata['total_pages'] == 10
        assert metadata['tables'] == 3
        assert metadata['figures'] == 2
        assert metadata['sections'] == 4
    
    def test_extract_fields_from_result(self):
        """Test extracting fields from result"""
        result = {
            'full_result': {
                'result': {
                    'contents': [
                        {
                            'fields': {
                                'field1': {'valueString': 'value1'},
                                'field2': {'valueString': 'value2'}
                            }
                        }
                    ]
                }
            }
        }
        
        fields = extract_fields_from_result(result)
        
        assert 'field1' in fields
        assert fields['field1']['valueString'] == 'value1'
