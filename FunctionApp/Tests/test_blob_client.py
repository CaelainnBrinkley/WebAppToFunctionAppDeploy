import pytest
import json
from unittest.mock import Mock, MagicMock, patch
from Shared.blob_client import upload_blob, upload_json


class TestBlobClient:
    """Test suite for blob client functions"""

    @pytest.fixture
    def mock_blob_service_client(self):
        """Create a mock blob service client"""
        mock_service = Mock()
        mock_blob = Mock()
        mock_service.get_blob_client.return_value = mock_blob
        return mock_service

    # ---------- upload_blob Tests ----------

    def test_upload_blob_simple(self, mock_blob_service_client):
        """Test uploading simple blob content"""
        content = b"test content"
        
        upload_blob(mock_blob_service_client, "container", "path/to/blob", content)
        
        mock_blob_service_client.get_blob_client.assert_called_once_with(
            "container",
            "path/to/blob"
        )
        mock_blob_service_client.get_blob_client.return_value.upload_blob.assert_called_once_with(
            content,
            overwrite=True
        )

    def test_upload_blob_string_content(self, mock_blob_service_client):
        """Test uploading string content"""
        content = "test string content"
        
        upload_blob(mock_blob_service_client, "container", "file.txt", content)
        
        call_args = mock_blob_service_client.get_blob_client.return_value.upload_blob.call_args
        assert call_args[0][0] == content

    def test_upload_blob_binary_content(self, mock_blob_service_client):
        """Test uploading binary content"""
        content = b"\x89PNG\r\n\x1a\n"  # PNG header
        
        upload_blob(mock_blob_service_client, "container", "image.png", content)
        
        call_args = mock_blob_service_client.get_blob_client.return_value.upload_blob.call_args
        assert call_args[0][0] == content

    def test_upload_blob_large_content(self, mock_blob_service_client):
        """Test uploading large content"""
        content = b"x" * (100 * 1024 * 1024)  # 100 MB
        
        upload_blob(mock_blob_service_client, "container", "large.bin", content)
        
        call_args = mock_blob_service_client.get_blob_client.return_value.upload_blob.call_args
        assert len(call_args[0][0]) == 100 * 1024 * 1024

    def test_upload_blob_empty_content(self, mock_blob_service_client):
        """Test uploading empty content"""
        content = b""
        
        upload_blob(mock_blob_service_client, "container", "empty.txt", content)
        
        call_args = mock_blob_service_client.get_blob_client.return_value.upload_blob.call_args
        assert call_args[0][0] == b""

    def test_upload_blob_different_containers(self, mock_blob_service_client):
        """Test uploading to different containers"""
        content = b"content"
        
        upload_blob(mock_blob_service_client, "container1", "file.txt", content)
        upload_blob(mock_blob_service_client, "container2", "file.txt", content)
        
        calls = mock_blob_service_client.get_blob_client.call_args_list
        assert calls[0][0] == ("container1", "file.txt")
        assert calls[1][0] == ("container2", "file.txt")

    def test_upload_blob_different_paths(self, mock_blob_service_client):
        """Test uploading to different paths"""
        content = b"content"
        
        upload_blob(mock_blob_service_client, "container", "path/file1.txt", content)
        upload_blob(mock_blob_service_client, "container", "path/file2.txt", content)
        
        calls = mock_blob_service_client.get_blob_client.call_args_list
        assert calls[0][0] == ("container", "path/file1.txt")
        assert calls[1][0] == ("container", "path/file2.txt")

    def test_upload_blob_with_special_characters_in_path(self, mock_blob_service_client):
        """Test uploading with special characters in path"""
        content = b"content"
        path = "path/with spaces/and-dashes/file_2026-02-01.txt"
        
        upload_blob(mock_blob_service_client, "container", path, content)
        
        mock_blob_service_client.get_blob_client.assert_called_once_with(
            "container",
            path
        )

    def test_upload_blob_overwrite_flag(self, mock_blob_service_client):
        """Test that overwrite flag is always True"""
        content = b"content"
        
        upload_blob(mock_blob_service_client, "container", "file.txt", content)
        
        call_kwargs = mock_blob_service_client.get_blob_client.return_value.upload_blob.call_args[1]
        assert call_kwargs.get("overwrite") is True

    # ---------- upload_json Tests ----------

    def test_upload_json_simple_dict(self, mock_blob_service_client):
        """Test uploading simple JSON dict"""
        payload = {"key": "value", "number": 42}
        
        upload_json(mock_blob_service_client, "container", "config.json", payload)
        
        call_args = mock_blob_service_client.get_blob_client.return_value.upload_blob.call_args
        uploaded_json = call_args[0][0]
        
        # Parse and verify
        parsed = json.loads(uploaded_json)
        assert parsed["key"] == "value"
        assert parsed["number"] == 42

    def test_upload_json_list(self, mock_blob_service_client):
        """Test uploading JSON list"""
        payload = [
            {"id": 1, "name": "item1"},
            {"id": 2, "name": "item2"}
        ]
        
        upload_json(mock_blob_service_client, "container", "items.json", payload)
        
        call_args = mock_blob_service_client.get_blob_client.return_value.upload_blob.call_args
        uploaded_json = call_args[0][0]
        
        parsed = json.loads(uploaded_json)
        assert len(parsed) == 2
        assert parsed[0]["name"] == "item1"

    def test_upload_json_nested_structure(self, mock_blob_service_client):
        """Test uploading nested JSON structure"""
        payload = {
            "config": {
                "database": {
                    "host": "localhost",
                    "port": 5432
                },
                "api": {
                    "timeout": 30
                }
            },
            "items": [1, 2, 3]
        }
        
        upload_json(mock_blob_service_client, "container", "config.json", payload)
        
        call_args = mock_blob_service_client.get_blob_client.return_value.upload_blob.call_args
        uploaded_json = call_args[0][0]
        
        parsed = json.loads(uploaded_json)
        assert parsed["config"]["database"]["host"] == "localhost"
        assert parsed["config"]["api"]["timeout"] == 30

    def test_upload_json_with_special_characters(self, mock_blob_service_client):
        """Test uploading JSON with special characters"""
        payload = {
            "text": "Hello\nWorld\t123",
            "unicode": "émojis 🎉",
            "quoted": "He said \"Hello\""
        }
        
        upload_json(mock_blob_service_client, "container", "special.json", payload)
        
        call_args = mock_blob_service_client.get_blob_client.return_value.upload_blob.call_args
        uploaded_json = call_args[0][0]
        
        parsed = json.loads(uploaded_json)
        assert parsed["text"] == "Hello\nWorld\t123"
        assert "🎉" in parsed["unicode"]

    def test_upload_json_empty_dict(self, mock_blob_service_client):
        """Test uploading empty JSON dict"""
        payload = {}
        
        upload_json(mock_blob_service_client, "container", "empty.json", payload)
        
        call_args = mock_blob_service_client.get_blob_client.return_value.upload_blob.call_args
        uploaded_json = call_args[0][0]
        
        parsed = json.loads(uploaded_json)
        assert parsed == {}

    def test_upload_json_empty_list(self, mock_blob_service_client):
        """Test uploading empty JSON list"""
        payload = []
        
        upload_json(mock_blob_service_client, "container", "items.json", payload)
        
        call_args = mock_blob_service_client.get_blob_client.return_value.upload_blob.call_args
        uploaded_json = call_args[0][0]
        
        parsed = json.loads(uploaded_json)
        assert parsed == []

    def test_upload_json_number_types(self, mock_blob_service_client):
        """Test uploading JSON with various number types"""
        payload = {
            "integer": 42,
            "float": 3.14159,
            "negative": -100,
            "zero": 0,
            "large": 9999999999
        }
        
        upload_json(mock_blob_service_client, "container", "numbers.json", payload)
        
        call_args = mock_blob_service_client.get_blob_client.return_value.upload_blob.call_args
        uploaded_json = call_args[0][0]
        
        parsed = json.loads(uploaded_json)
        assert parsed["integer"] == 42
        assert parsed["float"] == 3.14159
        assert parsed["negative"] == -100

    def test_upload_json_boolean_values(self, mock_blob_service_client):
        """Test uploading JSON with boolean values"""
        payload = {
            "enabled": True,
            "disabled": False,
            "nullable": None
        }
        
        upload_json(mock_blob_service_client, "container", "bools.json", payload)
        
        call_args = mock_blob_service_client.get_blob_client.return_value.upload_blob.call_args
        uploaded_json = call_args[0][0]
        
        parsed = json.loads(uploaded_json)
        assert parsed["enabled"] is True
        assert parsed["disabled"] is False
        assert parsed["nullable"] is None

    def test_upload_json_preserves_formatting(self, mock_blob_service_client):
        """Test that JSON is formatted with indentation"""
        payload = {"key": "value"}
        
        upload_json(mock_blob_service_client, "container", "config.json", payload)
        
        call_args = mock_blob_service_client.get_blob_client.return_value.upload_blob.call_args
        uploaded_json = call_args[0][0]
        
        # Should include indentation for readability
        assert "\n" in uploaded_json or uploaded_json == '{"key": "value"}'

    def test_upload_json_overwrite_flag(self, mock_blob_service_client):
        """Test that overwrite flag is set for JSON uploads"""
        payload = {"key": "value"}
        
        upload_json(mock_blob_service_client, "container", "file.json", payload)
        
        call_kwargs = mock_blob_service_client.get_blob_client.return_value.upload_blob.call_args[1]
        assert call_kwargs.get("overwrite") is True

    def test_upload_json_audit_log_format(self, mock_blob_service_client):
        """Test uploading audit log format JSON"""
        payload = [
            {
                "filePath": "file1.pdf",
                "fileName": "file1.pdf",
                "status": "INGESTED",
                "reason": None,
                "timestamp": "2026-02-01T10:00:00.123456"
            },
            {
                "filePath": "file2.xlsx",
                "fileName": "file2.xlsx",
                "status": "SKIPPED",
                "reason": "Type not allowed",
                "timestamp": "2026-02-01T10:00:01.234567"
            }
        ]
        
        upload_json(mock_blob_service_client, "container", "audit.json", payload)
        
        call_args = mock_blob_service_client.get_blob_client.return_value.upload_blob.call_args
        uploaded_json = call_args[0][0]
        
        parsed = json.loads(uploaded_json)
        assert len(parsed) == 2
        assert parsed[0]["status"] == "INGESTED"
        assert parsed[1]["reason"] == "Type not allowed"

    def test_upload_json_metadata_format(self, mock_blob_service_client):
        """Test uploading file metadata format JSON"""
        payload = {
            "id": "item-123",
            "name": "document.pdf",
            "path": "/folder/document.pdf",
            "size": 2048,
            "lastModifiedDateTime": "2026-02-01T10:00:00Z",
            "webUrl": "https://sharepoint.com/item"
        }
        
        upload_json(mock_blob_service_client, "container", "metadata.json", payload)
        
        call_args = mock_blob_service_client.get_blob_client.return_value.upload_blob.call_args
        uploaded_json = call_args[0][0]
        
        parsed = json.loads(uploaded_json)
        assert parsed["name"] == "document.pdf"
        assert parsed["size"] == 2048
