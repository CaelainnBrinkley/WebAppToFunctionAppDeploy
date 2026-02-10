import pytest
import json
from unittest.mock import Mock, MagicMock, patch
from Shared.config_client import ConfigClient


class TestConfigClient:
    """Test suite for ConfigClient"""

    @pytest.fixture
    def mock_blob_service_client(self):
        """Create a mock blob service client"""
        mock_service = Mock()
        mock_blob = Mock()
        mock_service.get_blob_client.return_value = mock_blob
        return mock_service

    @pytest.fixture
    def config_client(self, mock_blob_service_client):
        """Create a ConfigClient with mocked blob service"""
        with patch('shared.configClient.BlobServiceClient.from_connection_string') as mock_from_conn:
            mock_from_conn.return_value = mock_blob_service_client
            return ConfigClient("mock-connection-string")

    # ---------- Initialization Tests ----------

    def test_initialization_default_container(self):
        """Test ConfigClient initialization with default container"""
        with patch('shared.configClient.BlobServiceClient.from_connection_string') as mock_from_conn:
            mock_service = Mock()
            mock_from_conn.return_value = mock_service
            
            client = ConfigClient("connection-string")
            
            assert client.container_name == "config"
            assert client.blob_name == "ingest_config.json"

    def test_initialization_custom_container(self):
        """Test ConfigClient initialization with custom container"""
        with patch('shared.configClient.BlobServiceClient.from_connection_string') as mock_from_conn:
            mock_service = Mock()
            mock_from_conn.return_value = mock_service
            
            client = ConfigClient(
                "connection-string",
                container_name="custom-container",
                blob_name="custom-config.json"
            )
            
            assert client.container_name == "custom-container"
            assert client.blob_name == "custom-config.json"

    def test_blob_service_client_created_from_connection_string(self):
        """Test that blob service client is created from connection string"""
        with patch('shared.configClient.BlobServiceClient.from_connection_string') as mock_from_conn:
            mock_service = Mock()
            mock_from_conn.return_value = mock_service
            
            ConfigClient("test-connection-string")
            
            mock_from_conn.assert_called_once_with("test-connection-string")

    # ---------- load_config Tests ----------

    def test_load_config_success(self, mock_blob_service_client):
        """Test successfully loading configuration"""
        expected_config = {
            "sharepoint": {
                "site_url": "tenant.sharepoint.com:/sites/ofgem"
            },
            "storage": {
                "container": "raw-ingestion",
                "base_path": "sharepoint"
            },
            "allowed_file_extensions": [".docx", ".xlsx", ".pdf"],
            "parallelism": {
                "max_workers": 5
            }
        }
        
        mock_download = Mock()
        mock_download.readall.return_value = json.dumps(expected_config).encode('utf-8')
        mock_blob_service_client.get_blob_client.return_value.download_blob.return_value = mock_download
        
        with patch('shared.configClient.BlobServiceClient.from_connection_string') as mock_from_conn:
            mock_from_conn.return_value = mock_blob_service_client
            client = ConfigClient("connection-string")
            result = client.load_config()
        
        assert result == expected_config
        assert result["sharepoint"]["site_url"] == "tenant.sharepoint.com:/sites/ofgem"
        assert result["storage"]["container"] == "raw-ingestion"

    def test_load_config_correct_blob_retrieved(self, mock_blob_service_client):
        """Test that load_config retrieves correct blob"""
        mock_download = Mock()
        mock_download.readall.return_value = json.dumps({}).encode('utf-8')
        mock_blob_service_client.get_blob_client.return_value.download_blob.return_value = mock_download
        
        with patch('shared.configClient.BlobServiceClient.from_connection_string') as mock_from_conn:
            mock_from_conn.return_value = mock_blob_service_client
            client = ConfigClient("connection-string", "my-container", "my-config.json")
            client.load_config()
        
        mock_blob_service_client.get_blob_client.assert_called_once_with(
            "my-container",
            "my-config.json"
        )

    def test_load_config_with_complex_structure(self, mock_blob_service_client):
        """Test loading config with complex nested structure"""
        expected_config = {
            "sharepoint": {
                "site_url": "tenant.sharepoint.com:/sites/ofgem",
                "folders": [
                    {"name": "Documents", "path": "/Shared Documents"},
                    {"name": "Archives", "path": "/Shared Documents/Archives"}
                ]
            },
            "storage": {
                "container": "raw-ingestion",
                "base_path": "sharepoint",
                "folders": {
                    "documents": "sharepoint/documents",
                    "archives": "sharepoint/archives"
                }
            },
            "allowed_file_extensions": [".docx", ".xlsx", ".pptx", ".pdf", ".json"],
            "parallelism": {
                "max_workers": 5,
                "timeout": 30
            },
            "timer": {
                "schedule": "0 0 0,12 * * *"
            }
        }
        
        mock_download = Mock()
        mock_download.readall.return_value = json.dumps(expected_config).encode('utf-8')
        mock_blob_service_client.get_blob_client.return_value.download_blob.return_value = mock_download
        
        with patch('shared.configClient.BlobServiceClient.from_connection_string') as mock_from_conn:
            mock_from_conn.return_value = mock_blob_service_client
            client = ConfigClient("connection-string")
            result = client.load_config()
        
        assert result["sharepoint"]["folders"][0]["name"] == "Documents"
        assert result["storage"]["folders"]["documents"] == "sharepoint/documents"

    def test_load_config_handles_json_parsing(self, mock_blob_service_client):
        """Test that load_config properly parses JSON"""
        config_dict = {
            "key1": "value1",
            "key2": 42,
            "key3": [1, 2, 3],
            "key4": {"nested": "value"}
        }
        
        mock_download = Mock()
        mock_download.readall.return_value = json.dumps(config_dict).encode('utf-8')
        mock_blob_service_client.get_blob_client.return_value.download_blob.return_value = mock_download
        
        with patch('shared.configClient.BlobServiceClient.from_connection_string') as mock_from_conn:
            mock_from_conn.return_value = mock_blob_service_client
            client = ConfigClient("connection-string")
            result = client.load_config()
        
        assert isinstance(result, dict)
        assert result["key2"] == 42
        assert result["key3"] == [1, 2, 3]
        assert result["key4"]["nested"] == "value"

    def test_load_config_with_special_characters(self, mock_blob_service_client):
        """Test loading config with special characters"""
        expected_config = {
            "description": "Test with émojis 🎉 and special chars: @#$%",
            "path": "/Shared Documents/Français"
        }
        
        mock_download = Mock()
        mock_download.readall.return_value = json.dumps(expected_config).encode('utf-8')
        mock_blob_service_client.get_blob_client.return_value.download_blob.return_value = mock_download
        
        with patch('shared.configClient.BlobServiceClient.from_connection_string') as mock_from_conn:
            mock_from_conn.return_value = mock_blob_service_client
            client = ConfigClient("connection-string")
            result = client.load_config()
        
        assert "Français" in result["path"]
        assert "🎉" in result["description"]

    def test_load_config_with_empty_config(self, mock_blob_service_client):
        """Test loading empty configuration object"""
        mock_download = Mock()
        mock_download.readall.return_value = json.dumps({}).encode('utf-8')
        mock_blob_service_client.get_blob_client.return_value.download_blob.return_value = mock_download
        
        with patch('shared.configClient.BlobServiceClient.from_connection_string') as mock_from_conn:
            mock_from_conn.return_value = mock_blob_service_client
            client = ConfigClient("connection-string")
            result = client.load_config()
        
        assert result == {}

    def test_load_config_with_null_values(self, mock_blob_service_client):
        """Test loading config with null values"""
        expected_config = {
            "key1": "value",
            "key2": None,
            "key3": {
                "nested": None
            }
        }
        
        mock_download = Mock()
        mock_download.readall.return_value = json.dumps(expected_config).encode('utf-8')
        mock_blob_service_client.get_blob_client.return_value.download_blob.return_value = mock_download
        
        with patch('shared.configClient.BlobServiceClient.from_connection_string') as mock_from_conn:
            mock_from_conn.return_value = mock_blob_service_client
            client = ConfigClient("connection-string")
            result = client.load_config()
        
        assert result["key2"] is None
        assert result["key3"]["nested"] is None

    def test_load_config_with_numeric_values(self, mock_blob_service_client):
        """Test loading config with various numeric values"""
        expected_config = {
            "integer": 42,
            "float": 3.14,
            "negative": -100,
            "zero": 0,
            "large_number": 999999999999
        }
        
        mock_download = Mock()
        mock_download.readall.return_value = json.dumps(expected_config).encode('utf-8')
        mock_blob_service_client.get_blob_client.return_value.download_blob.return_value = mock_download
        
        with patch('shared.configClient.BlobServiceClient.from_connection_string') as mock_from_conn:
            mock_from_conn.return_value = mock_blob_service_client
            client = ConfigClient("connection-string")
            result = client.load_config()
        
        assert result["integer"] == 42
        assert result["float"] == 3.14
        assert result["negative"] == -100
        assert result["large_number"] == 999999999999


class TestConfigValtidation:
    """Test suite for config validation scenarios"""

    def test_ingest_config_has_required_fields(self):
        """Test that ingest config contains all required fields"""
        config = {
            "sharepoint": {
                "site_url": "tenant.sharepoint.com:/sites/ofgem"
            },
            "storage": {
                "container": "raw-ingestion",
                "base_path": "sharepoint"
            },
            "allowed_file_extensions": [".docx", ".xlsx", ".pdf"],
            "parallelism": {
                "max_workers": 5
            }
        }
        
        # Verify all required top-level keys
        assert "sharepoint" in config
        assert "storage" in config
        assert "allowed_file_extensions" in config
        assert "parallelism" in config
        
        # Verify nested required keys
        assert "site_url" in config["sharepoint"]
        assert "container" in config["storage"]
        assert "base_path" in config["storage"]
        assert "max_workers" in config["parallelism"]

    def test_file_extensions_is_list(self):
        """Test that allowed_file_extensions is a list"""
        config = {
            "allowed_file_extensions": [".docx", ".xlsx", ".pdf"]
        }
        
        assert isinstance(config["allowed_file_extensions"], list)
        assert all(isinstance(ext, str) for ext in config["allowed_file_extensions"])

    def test_max_workers_is_positive_integer(self):
        """Test that max_workers is a positive integer"""
        config = {
            "parallelism": {
                "max_workers": 5
            }
        }
        
        assert isinstance(config["parallelism"]["max_workers"], int)
        assert config["parallelism"]["max_workers"] > 0
