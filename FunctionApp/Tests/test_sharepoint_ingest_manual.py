import pytest
import json
import os
from unittest.mock import Mock, MagicMock, patch
import azure.functions as func
from SharepointIngestManual import main as manual_main


class TestSharePointIngestManual:
    """Test suite for SharePointIngestManual Azure Function"""

    @pytest.fixture
    def mock_http_request(self):
        """Create a mock HTTP request"""
        request = Mock(spec=func.HttpRequest)
        request.get_json.return_value = {}
        return request

    @pytest.fixture
    def mock_environment(self):
        """Setup mock environment variables"""
        env_vars = {
            "GRAPH_ACCESS_TOKEN": "test-graph-token",
            "AZURE_STORAGE_CONNECTION_STRING": "DefaultEndpointsProtocol=https;..."
        }
        return env_vars

    # ---------- Successful Ingestion Tests ----------

    @patch.dict(os.environ, {
        "GRAPH_ACCESS_TOKEN": "test-token",
        "AZURE_STORAGE_CONNECTION_STRING": "test-connection"
    })
    @patch('SharePointIngestManual.run_ingestion')
    @patch('SharePointIngestManual.BlobServiceClient')
    @patch('SharePointIngestManual.GraphClient')
    @patch('builtins.open', create=True)
    def test_manual_ingestion_success(
        self, mock_open, mock_graph_class, mock_blob_class, mock_run_ingestion, mock_http_request
    ):
        """Test successful manual ingestion"""
        # Setup config file mock
        config = {
            "sharepoint": {"site_url": "tenant.sharepoint.com:/sites/ofgem"},
            "storage": {"container": "raw-ingestion", "base_path": "sharepoint"},
            "allowed_file_extensions": [".pdf", ".docx"],
            "parallelism": {"max_workers": 5}
        }
        mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(config)
        
        # Setup client mocks
        mock_graph_instance = Mock()
        mock_blob_instance = Mock()
        mock_graph_class.return_value = mock_graph_instance
        mock_blob_class.from_connection_string.return_value = mock_blob_instance
        
        # Call the function
        response = manual_main(mock_http_request)
        
        # Verify response
        assert response.status_code == 200
        assert "SharePoint ingestion completed" in response.get_body().decode()

    @patch.dict(os.environ, {
        "GRAPH_ACCESS_TOKEN": "test-token",
        "AZURE_STORAGE_CONNECTION_STRING": "test-connection"
    })
    @patch('SharePointIngestManual.run_ingestion')
    @patch('SharePointIngestManual.BlobServiceClient')
    @patch('SharePointIngestManual.GraphClient')
    @patch('builtins.open', create=True)
    def test_manual_ingestion_calls_run_ingestion(
        self, mock_open, mock_graph_class, mock_blob_class, mock_run_ingestion, mock_http_request
    ):
        """Test that manual ingestion calls run_ingestion"""
        config = {
            "sharepoint": {"site_url": "tenant.sharepoint.com:/sites/ofgem"},
            "storage": {"container": "raw-ingestion", "base_path": "sharepoint"},
            "allowed_file_extensions": [".pdf"],
            "parallelism": {"max_workers": 5}
        }
        mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(config)
        
        mock_graph_instance = Mock()
        mock_blob_instance = Mock()
        mock_graph_class.return_value = mock_graph_instance
        mock_blob_class.from_connection_string.return_value = mock_blob_instance
        
        manual_main(mock_http_request)
        
        # Verify run_ingestion was called with correct parameters
        mock_run_ingestion.assert_called_once()

    @patch.dict(os.environ, {
        "GRAPH_ACCESS_TOKEN": "test-token",
        "AZURE_STORAGE_CONNECTION_STRING": "test-connection"
    })
    @patch('SharePointIngestManual.run_ingestion')
    @patch('SharePointIngestManual.BlobServiceClient')
    @patch('SharePointIngestManual.GraphClient')
    @patch('builtins.open', create=True)
    def test_manual_ingestion_loads_config_from_file(
        self, mock_open, mock_graph_class, mock_blob_class, mock_run_ingestion, mock_http_request
    ):
        """Test that config is loaded from file"""
        config = {
            "sharepoint": {"site_url": "siteurl"},
            "storage": {"container": "container"},
            "allowed_file_extensions": [".pdf"],
            "parallelism": {"max_workers": 5}
        }
        mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(config)
        
        mock_graph_instance = Mock()
        mock_blob_instance = Mock()
        mock_graph_class.return_value = mock_graph_instance
        mock_blob_class.from_connection_string.return_value = mock_blob_instance
        
        manual_main(mock_http_request)
        
        # Verify config file was opened
        mock_open.assert_called()

    # ---------- Error Handling Tests ----------

    @patch.dict(os.environ, {
        "GRAPH_ACCESS_TOKEN": "test-token",
        "AZURE_STORAGE_CONNECTION_STRING": "test-connection"
    })
    @patch('SharePointIngestManual.run_ingestion')
    @patch('SharePointIngestManual.BlobServiceClient')
    @patch('SharePointIngestManual.GraphClient')
    @patch('builtins.open', create=True)
    def test_manual_ingestion_handles_run_ingestion_error(
        self, mock_open, mock_graph_class, mock_blob_class, mock_run_ingestion, mock_http_request
    ):
        """Test handling of errors during ingestion"""
        config = {
            "sharepoint": {"site_url": "siteurl"},
            "storage": {"container": "container"},
            "allowed_file_extensions": [".pdf"],
            "parallelism": {"max_workers": 5}
        }
        mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(config)
        
        mock_graph_instance = Mock()
        mock_blob_instance = Mock()
        mock_graph_class.return_value = mock_graph_instance
        mock_blob_class.from_connection_string.return_value = mock_blob_instance
        
        # Make run_ingestion raise an error
        mock_run_ingestion.side_effect = Exception("Ingestion failed")
        
        response = manual_main(mock_http_request)
        
        # Should return error response
        assert response.status_code == 500
        assert "Ingestion failed" in response.get_body().decode()

    @patch.dict(os.environ, {
        "GRAPH_ACCESS_TOKEN": "test-token",
        "AZURE_STORAGE_CONNECTION_STRING": "test-connection"
    })
    @patch('SharePointIngestManual.run_ingestion')
    @patch('SharePointIngestManual.BlobServiceClient')
    @patch('SharePointIngestManual.GraphClient')
    @patch('builtins.open', create=True)
    def test_manual_ingestion_handles_config_load_error(
        self, mock_open, mock_graph_class, mock_blob_class, mock_run_ingestion, mock_http_request
    ):
        """Test handling of config file load errors"""
        mock_open.side_effect = FileNotFoundError("Config not found")
        
        # Should raise the exception
        with pytest.raises(FileNotFoundError):
            manual_main(mock_http_request)

    # ---------- Environment Variable Tests ----------

    @patch.dict(os.environ, {}, clear=True)
    @patch('builtins.open', create=True)
    def test_manual_ingestion_requires_graph_token(self, mock_open, mock_http_request):
        """Test that GRAPH_ACCESS_TOKEN environment variable is required"""
        config = {
            "sharepoint": {"site_url": "siteurl"},
            "storage": {"container": "container"},
            "allowed_file_extensions": [".pdf"],
            "parallelism": {"max_workers": 5}
        }
        mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(config)
        
        # Should raise KeyError for missing env var
        with pytest.raises(KeyError):
            manual_main(mock_http_request)

    @patch.dict(os.environ, {}, clear=True)
    @patch('builtins.open', create=True)
    def test_manual_ingestion_requires_storage_connection(self, mock_open, mock_http_request):
        """Test that AZURE_STORAGE_CONNECTION_STRING environment variable is required"""
        config = {
            "sharepoint": {"site_url": "siteurl"},
            "storage": {"container": "container"},
            "allowed_file_extensions": [".pdf"],
            "parallelism": {"max_workers": 5}
        }
        mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(config)
        
        # Should raise KeyError for missing env var
        with pytest.raises(KeyError):
            manual_main(mock_http_request)

    # ---------- Client Initialization Tests ----------

    @patch.dict(os.environ, {
        "GRAPH_ACCESS_TOKEN": "test-token",
        "AZURE_STORAGE_CONNECTION_STRING": "test-connection"
    })
    @patch('SharePointIngestManual.run_ingestion')
    @patch('SharePointIngestManual.BlobServiceClient')
    @patch('SharePointIngestManual.GraphClient')
    @patch('builtins.open', create=True)
    def test_manual_ingestion_creates_graph_client(
        self, mock_open, mock_graph_class, mock_blob_class, mock_run_ingestion, mock_http_request
    ):
        """Test that GraphClient is created with correct token"""
        config = {
            "sharepoint": {"site_url": "siteurl"},
            "storage": {"container": "container"},
            "allowed_file_extensions": [".pdf"],
            "parallelism": {"max_workers": 5}
        }
        mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(config)
        
        mock_graph_instance = Mock()
        mock_blob_instance = Mock()
        mock_graph_class.return_value = mock_graph_instance
        mock_blob_class.from_connection_string.return_value = mock_blob_instance
        
        manual_main(mock_http_request)
        
        # Verify GraphClient was initialized with token
        mock_graph_class.assert_called_once_with("test-token")

    @patch.dict(os.environ, {
        "GRAPH_ACCESS_TOKEN": "test-token",
        "AZURE_STORAGE_CONNECTION_STRING": "test-connection"
    })
    @patch('SharePointIngestManual.run_ingestion')
    @patch('SharePointIngestManual.BlobServiceClient')
    @patch('SharePointIngestManual.GraphClient')
    @patch('builtins.open', create=True)
    def test_manual_ingestion_creates_blob_client(
        self, mock_open, mock_graph_class, mock_blob_class, mock_run_ingestion, mock_http_request
    ):
        """Test that BlobServiceClient is created with connection string"""
        config = {
            "sharepoint": {"site_url": "siteurl"},
            "storage": {"container": "container"},
            "allowed_file_extensions": [".pdf"],
            "parallelism": {"max_workers": 5}
        }
        mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(config)
        
        mock_graph_instance = Mock()
        mock_blob_instance = Mock()
        mock_graph_class.return_value = mock_graph_instance
        mock_blob_class.from_connection_string.return_value = mock_blob_instance
        
        manual_main(mock_http_request)
        
        # Verify BlobServiceClient was created with connection string
        mock_blob_class.from_connection_string.assert_called_once_with("test-connection")

    # ---------- Response Tests ----------

    @patch.dict(os.environ, {
        "GRAPH_ACCESS_TOKEN": "test-token",
        "AZURE_STORAGE_CONNECTION_STRING": "test-connection"
    })
    @patch('SharePointIngestManual.run_ingestion')
    @patch('SharePointIngestManual.BlobServiceClient')
    @patch('SharePointIngestManual.GraphClient')
    @patch('builtins.open', create=True)
    def test_manual_ingestion_returns_200_on_success(
        self, mock_open, mock_graph_class, mock_blob_class, mock_run_ingestion, mock_http_request
    ):
        """Test that successful ingestion returns HTTP 200"""
        config = {
            "sharepoint": {"site_url": "siteurl"},
            "storage": {"container": "container"},
            "allowed_file_extensions": [".pdf"],
            "parallelism": {"max_workers": 5}
        }
        mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(config)
        
        mock_graph_instance = Mock()
        mock_blob_instance = Mock()
        mock_graph_class.return_value = mock_graph_instance
        mock_blob_class.from_connection_string.return_value = mock_blob_instance
        
        response = manual_main(mock_http_request)
        
        assert response.status_code == 200

    @patch.dict(os.environ, {
        "GRAPH_ACCESS_TOKEN": "test-token",
        "AZURE_STORAGE_CONNECTION_STRING": "test-connection"
    })
    @patch('SharePointIngestManual.run_ingestion')
    @patch('SharePointIngestManual.BlobServiceClient')
    @patch('SharePointIngestManual.GraphClient')
    @patch('builtins.open', create=True)
    def test_manual_ingestion_returns_500_on_error(
        self, mock_open, mock_graph_class, mock_blob_class, mock_run_ingestion, mock_http_request
    ):
        """Test that ingestion error returns HTTP 500"""
        config = {
            "sharepoint": {"site_url": "siteurl"},
            "storage": {"container": "container"},
            "allowed_file_extensions": [".pdf"],
            "parallelism": {"max_workers": 5}
        }
        mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(config)
        
        mock_graph_instance = Mock()
        mock_blob_instance = Mock()
        mock_graph_class.return_value = mock_graph_instance
        mock_blob_class.from_connection_string.return_value = mock_blob_instance
        
        mock_run_ingestion.side_effect = Exception("Test error")
        
        response = manual_main(mock_http_request)
        
        assert response.status_code == 500
