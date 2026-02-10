import pytest
import json
from unittest.mock import Mock, MagicMock, patch
import requests
from Shared.graph_client import GraphClient


class TestGraphClient:
    """Test suite for GraphClient"""

    @pytest.fixture
    def graph_client(self):
        """Create a GraphClient with a mock token"""
        return GraphClient("test-token")

    @pytest.fixture
    def mock_response(self):
        """Create a mock response object"""
        return Mock()

    # ---------- Initialization Tests ----------

    def test_initialization_sets_token(self):
        """Test that GraphClient initializes with correct token in headers"""
        token = "test-token-123"
        client = GraphClient(token)
        assert client.headers["Authorization"] == f"Bearer {token}"

    def test_headers_format(self, graph_client):
        """Test that headers are in correct format"""
        assert "Authorization" in graph_client.headers
        assert graph_client.headers["Authorization"].startswith("Bearer ")

    # ---------- get_site Tests ----------

    @patch('shared.graphClient.requests.get')
    def test_get_site_success(self, mock_get, graph_client):
        """Test successful site retrieval"""
        expected_response = {
            "id": "site-123",
            "name": "ofgem",
            "drive": {"id": "drive-456"}
        }
        
        mock_response = Mock()
        mock_response.json.return_value = expected_response
        mock_get.return_value = mock_response
        
        result = graph_client.get_site("tenant.sharepoint.com:/sites/ofgem")
        
        assert result == expected_response
        mock_get.assert_called_once_with(
            "https://graph.microsoft.com/v1.0/sites/tenant.sharepoint.com:/sites/ofgem",
            headers=graph_client.headers
        )

    @patch('shared.graphClient.requests.get')
    def test_get_site_includes_drive_id(self, mock_get, graph_client):
        """Test that get_site returns drive information"""
        expected_response = {
            "id": "site-123",
            "drive": {"id": "drive-789"}
        }
        
        mock_response = Mock()
        mock_response.json.return_value = expected_response
        mock_get.return_value = mock_response
        
        result = graph_client.get_site("tenant.sharepoint.com:/sites/ofgem")
        
        assert result["drive"]["id"] == "drive-789"

    @patch('shared.graphClient.requests.get')
    def test_get_site_raises_on_error(self, mock_get, graph_client):
        """Test that get_site raises exception on HTTP error"""
        mock_response = Mock()
        mock_response.raise_for_status.side_effect = requests.HTTPError()
        mock_get.return_value = mock_response
        
        with pytest.raises(requests.HTTPError):
            graph_client.get_site("tenant.sharepoint.com:/sites/ofgem")

    # ---------- list_children Tests ----------

    @patch('shared.graphClient.requests.get')
    def test_list_children_root(self, mock_get, graph_client):
        """Test listing children from root folder"""
        expected_items = [
            {"id": "item-1", "name": "Folder1"},
            {"id": "item-2", "name": "Document.pdf"}
        ]
        
        mock_response = Mock()
        mock_response.json.return_value = {"value": expected_items}
        mock_get.return_value = mock_response
        
        result = graph_client.list_children("drive-456")
        
        assert result == expected_items
        mock_get.assert_called_once_with(
            "https://graph.microsoft.com/v1.0/drives/drive-456/root/children",
            headers=graph_client.headers
        )

    @patch('shared.graphClient.requests.get')
    def test_list_children_specific_item(self, mock_get, graph_client):
        """Test listing children from specific item"""
        expected_items = [
            {"id": "item-3", "name": "Document.docx"}
        ]
        
        mock_response = Mock()
        mock_response.json.return_value = {"value": expected_items}
        mock_get.return_value = mock_response
        
        result = graph_client.list_children("drive-456", "folder-123")
        
        assert result == expected_items
        mock_get.assert_called_once_with(
            "https://graph.microsoft.com/v1.0/drives/drive-456/items/folder-123/children",
            headers=graph_client.headers
        )

    @patch('shared.graphClient.requests.get')
    def test_list_children_empty_folder(self, mock_get, graph_client):
        """Test listing children from empty folder"""
        mock_response = Mock()
        mock_response.json.return_value = {"value": []}
        mock_get.return_value = mock_response
        
        result = graph_client.list_children("drive-456", "empty-folder")
        
        assert result == []

    @patch('shared.graphClient.requests.get')
    def test_list_children_raises_on_error(self, mock_get, graph_client):
        """Test that list_children raises exception on HTTP error"""
        mock_response = Mock()
        mock_response.raise_for_status.side_effect = requests.HTTPError()
        mock_get.return_value = mock_response
        
        with pytest.raises(requests.HTTPError):
            graph_client.list_children("drive-456")

    # ---------- download_file Tests ----------

    @patch('shared.graphClient.requests.get')
    def test_download_file_success(self, mock_get, graph_client):
        """Test successful file download"""
        file_content = b"PDF file content here"
        
        mock_response = Mock()
        mock_response.content = file_content
        mock_get.return_value = mock_response
        
        result = graph_client.download_file("drive-456", "file-123")
        
        assert result.content == file_content
        mock_get.assert_called_once_with(
            "https://graph.microsoft.com/v1.0/drives/drive-456/items/file-123/content",
            headers=graph_client.headers
        )

    @patch('shared.graphClient.requests.get')
    def test_download_file_returns_response_object(self, mock_get, graph_client):
        """Test that download_file returns response object"""
        mock_response = Mock()
        mock_response.content = b"content"
        mock_get.return_value = mock_response
        
        result = graph_client.download_file("drive-456", "file-123")
        
        assert result == mock_response

    @patch('shared.graphClient.requests.get')
    def test_download_file_raises_on_error(self, mock_get, graph_client):
        """Test that download_file raises exception on HTTP error"""
        mock_response = Mock()
        mock_response.raise_for_status.side_effect = requests.HTTPError()
        mock_get.return_value = mock_response
        
        with pytest.raises(requests.HTTPError):
            graph_client.download_file("drive-456", "file-123")

    @patch('shared.graphClient.requests.get')
    def test_download_file_large_file(self, mock_get, graph_client):
        """Test downloading large file"""
        large_content = b"x" * (10 * 1024 * 1024)  # 10 MB
        
        mock_response = Mock()
        mock_response.content = large_content
        mock_get.return_value = mock_response
        
        result = graph_client.download_file("drive-456", "large-file")
        
        assert len(result.content) == 10 * 1024 * 1024

    # ---------- extract_metadata Tests ----------

    def test_extract_metadata_basic(self, graph_client):
        """Test extracting metadata from item"""
        item = {
            "id": "item-123",
            "name": "document.pdf",
            "size": 2048,
            "lastModifiedDateTime": "2026-02-01T10:00:00Z",
            "webUrl": "https://sharepoint.com/sites/ofgem/documents/document.pdf"
        }
        
        result = graph_client.extract_metadata(item, "/documents/document.pdf")
        
        assert result["id"] == "item-123"
        assert result["name"] == "document.pdf"
        assert result["size"] == 2048
        assert result["lastModifiedDateTime"] == "2026-02-01T10:00:00Z"
        assert result["webUrl"] == "https://sharepoint.com/sites/ofgem/documents/document.pdf"
        assert result["path"] == "/documents/document.pdf"

    def test_extract_metadata_preserves_all_fields(self, graph_client):
        """Test that extract_metadata preserves all required fields"""
        item = {
            "id": "item-456",
            "name": "spreadsheet.xlsx",
            "size": 512,
            "lastModifiedDateTime": "2026-02-02T15:30:45Z",
            "webUrl": "https://sharepoint.com/file"
        }
        
        result = graph_client.extract_metadata(item, "/folder/spreadsheet.xlsx")
        
        assert "id" in result
        assert "name" in result
        assert "path" in result
        assert "size" in result
        assert "lastModifiedDateTime" in result
        assert "webUrl" in result

    def test_extract_metadata_with_special_characters(self, graph_client):
        """Test extracting metadata from file with special characters"""
        item = {
            "id": "item-789",
            "name": "report_2026-02-01.pdf",
            "size": 1024,
            "lastModifiedDateTime": "2026-02-01T10:00:00Z",
            "webUrl": "https://sharepoint.com/file"
        }
        
        result = graph_client.extract_metadata(item, "/reports/report_2026-02-01.pdf")
        
        assert result["name"] == "report_2026-02-01.pdf"
        assert result["path"] == "/reports/report_2026-02-01.pdf"

    def test_extract_metadata_with_empty_path(self, graph_client):
        """Test extracting metadata with empty path"""
        item = {
            "id": "item-root",
            "name": "RootFile.pdf",
            "size": 1024,
            "lastModifiedDateTime": "2026-02-01T10:00:00Z",
            "webUrl": "https://sharepoint.com/file"
        }
        
        result = graph_client.extract_metadata(item, "")
        
        assert result["path"] == ""
        assert result["name"] == "RootFile.pdf"

    def test_extract_metadata_zero_size(self, graph_client):
        """Test extracting metadata for zero-size file"""
        item = {
            "id": "item-empty",
            "name": "empty.txt",
            "size": 0,
            "lastModifiedDateTime": "2026-02-01T10:00:00Z",
            "webUrl": "https://sharepoint.com/file"
        }
        
        result = graph_client.extract_metadata(item, "/empty.txt")
        
        assert result["size"] == 0

    def test_extract_metadata_large_file(self, graph_client):
        """Test extracting metadata for large file"""
        item = {
            "id": "item-large",
            "name": "large_file.iso",
            "size": 4700000000,  # ~4.7 GB
            "lastModifiedDateTime": "2026-02-01T10:00:00Z",
            "webUrl": "https://sharepoint.com/file"
        }
        
        result = graph_client.extract_metadata(item, "/large_file.iso")
        
        assert result["size"] == 4700000000

    def test_extract_metadata_url_encoded_path(self, graph_client):
        """Test extracting metadata with URL-encoded path"""
        item = {
            "id": "item-encoded",
            "name": "file with spaces.pdf",
            "size": 1024,
            "lastModifiedDateTime": "2026-02-01T10:00:00Z",
            "webUrl": "https://sharepoint.com/file"
        }
        
        result = graph_client.extract_metadata(item, "/folder/file%20with%20spaces.pdf")
        
        assert result["name"] == "file with spaces.pdf"
        assert "file with spaces.pdf" in result["path"]

    # ---------- Headers and Authentication Tests ----------

    def test_headers_included_in_all_requests(self, graph_client):
        """Test that headers are included in all API requests"""
        assert "Authorization" in graph_client.headers
        assert graph_client.headers["Authorization"].startswith("Bearer ")

    def test_different_tokens_create_different_headers(self):
        """Test that different tokens create different header values"""
        client1 = GraphClient("token-1")
        client2 = GraphClient("token-2")
        
        assert client1.headers["Authorization"] != client2.headers["Authorization"]
        assert client1.headers["Authorization"] == "Bearer token-1"
        assert client2.headers["Authorization"] == "Bearer token-2"
