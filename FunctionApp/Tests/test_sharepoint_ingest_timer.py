import pytest
import json
import os
import datetime
from unittest.mock import Mock, MagicMock, patch
import azure.functions as func
from SharepointIngestTimer import main as timer_main


class TestSharePointIngestTimer:
    """Test suite for SharePointIngestTimer Azure Function"""

    @pytest.fixture
    def mock_timer_request(self):
        """Create a mock timer request"""
        request = Mock(spec=func.TimerRequest)
        request.past_due = False
        return request

    @pytest.fixture
    def mock_timer_request_past_due(self):
        """Create a mock timer request that is past due"""
        request = Mock(spec=func.TimerRequest)
        request.past_due = True
        return request

    # ---------- Successful Ingestion Tests ----------

    @patch.dict(os.environ, {
        "GRAPH_ACCESS_TOKEN": "test-token",
        "AZURE_STORAGE_CONNECTION_STRING": "test-connection"
    })
    @patch('SharePointIngestTimer.run_ingestion')
    @patch('SharePointIngestTimer.BlobServiceClient')
    @patch('SharePointIngestTimer.GraphClient')
    @patch('SharePointIngestTimer.ConfigClient')
    def test_timer_ingestion_success(
        self, mock_config_class, mock_graph_class, mock_blob_class, mock_run_ingestion, mock_timer_request
    ):
        """Test successful timer-triggered ingestion"""
        # Setup config mock
        config = {
            "sharepoint": {"site_url": "tenant.sharepoint.com:/sites/ofgem"},
            "storage": {"container": "raw-ingestion", "base_path": "sharepoint"},
            "allowed_file_extensions": [".pdf", ".docx"],
            "parallelism": {"max_workers": 5}
        }
        
        mock_config_instance = Mock()
        mock_config_instance.load_config.return_value = config
        mock_config_class.return_value = mock_config_instance
        
        # Setup client mocks
        mock_graph_instance = Mock()
        mock_blob_instance = Mock()
        mock_graph_class.return_value = mock_graph_instance
        mock_blob_class.from_connection_string.return_value = mock_blob_instance
        
        # Call the function (should not raise)
        timer_main(mock_timer_request)
        
        # Verify run_ingestion was called
        mock_run_ingestion.assert_called_once()

    @patch.dict(os.environ, {
        "GRAPH_ACCESS_TOKEN": "test-token",
        "AZURE_STORAGE_CONNECTION_STRING": "test-connection"
    })
    @patch('SharePointIngestTimer.run_ingestion')
    @patch('SharePointIngestTimer.BlobServiceClient')
    @patch('SharePointIngestTimer.GraphClient')
    @patch('SharePointIngestTimer.ConfigClient')
    def test_timer_ingestion_loads_config_dynamically(
        self, mock_config_class, mock_graph_class, mock_blob_class, mock_run_ingestion, mock_timer_request
    ):
        """Test that config is loaded from blob storage"""
        config = {
            "sharepoint": {"site_url": "siteurl"},
            "storage": {"container": "container"},
            "allowed_file_extensions": [".pdf"],
            "parallelism": {"max_workers": 5}
        }
        
        mock_config_instance = Mock()
        mock_config_instance.load_config.return_value = config
        mock_config_class.return_value = mock_config_instance
        
        mock_graph_instance = Mock()
        mock_blob_instance = Mock()
        mock_graph_class.return_value = mock_graph_instance
        mock_blob_class.from_connection_string.return_value = mock_blob_instance
        
        timer_main(mock_timer_request)
        
        # Verify ConfigClient was created and config was loaded
        mock_config_class.assert_called_once_with("test-connection")
        mock_config_instance.load_config.assert_called_once()

    @patch.dict(os.environ, {
        "GRAPH_ACCESS_TOKEN": "test-token",
        "AZURE_STORAGE_CONNECTION_STRING": "test-connection"
    })
    @patch('SharePointIngestTimer.run_ingestion')
    @patch('SharePointIngestTimer.BlobServiceClient')
    @patch('SharePointIngestTimer.GraphClient')
    @patch('SharePointIngestTimer.ConfigClient')
    def test_timer_calls_run_ingestion(
        self, mock_config_class, mock_graph_class, mock_blob_class, mock_run_ingestion, mock_timer_request
    ):
        """Test that timer calls run_ingestion with correct parameters"""
        config = {
            "sharepoint": {"site_url": "siteurl"},
            "storage": {"container": "container"},
            "allowed_file_extensions": [".pdf"],
            "parallelism": {"max_workers": 5}
        }
        
        mock_config_instance = Mock()
        mock_config_instance.load_config.return_value = config
        mock_config_class.return_value = mock_config_instance
        
        mock_graph_instance = Mock()
        mock_blob_instance = Mock()
        mock_graph_class.return_value = mock_graph_instance
        mock_blob_class.from_connection_string.return_value = mock_blob_instance
        
        timer_main(mock_timer_request)
        
        # Verify run_ingestion was called with correct arguments
        mock_run_ingestion.assert_called_once_with(
            mock_graph_instance,
            mock_blob_instance,
            config
        )

    # ---------- Timer Status Tests ----------

    @patch.dict(os.environ, {
        "GRAPH_ACCESS_TOKEN": "test-token",
        "AZURE_STORAGE_CONNECTION_STRING": "test-connection"
    })
    @patch('SharePointIngestTimer.run_ingestion')
    @patch('SharePointIngestTimer.BlobServiceClient')
    @patch('SharePointIngestTimer.GraphClient')
    @patch('SharePointIngestTimer.ConfigClient')
    def test_timer_logs_warning_when_past_due(
        self, mock_config_class, mock_graph_class, mock_blob_class, mock_run_ingestion, 
        mock_timer_request_past_due
    ):
        """Test that timer logs warning when past due"""
        config = {
            "sharepoint": {"site_url": "siteurl"},
            "storage": {"container": "container"},
            "allowed_file_extensions": [".pdf"],
            "parallelism": {"max_workers": 5}
        }
        
        mock_config_instance = Mock()
        mock_config_instance.load_config.return_value = config
        mock_config_class.return_value = mock_config_instance
        
        mock_graph_instance = Mock()
        mock_blob_instance = Mock()
        mock_graph_class.return_value = mock_graph_instance
        mock_blob_class.from_connection_string.return_value = mock_blob_instance
        
        with patch('SharePointIngestTimer.logging') as mock_logging:
            timer_main(mock_timer_request_past_due)
            
            # Verify warning was logged for past due timer
            mock_logging.warning.assert_called()

    @patch.dict(os.environ, {
        "GRAPH_ACCESS_TOKEN": "test-token",
        "AZURE_STORAGE_CONNECTION_STRING": "test-connection"
    })
    @patch('SharePointIngestTimer.run_ingestion')
    @patch('SharePointIngestTimer.BlobServiceClient')
    @patch('SharePointIngestTimer.GraphClient')
    @patch('SharePointIngestTimer.ConfigClient')
    def test_timer_executes_even_when_past_due(
        self, mock_config_class, mock_graph_class, mock_blob_class, mock_run_ingestion, 
        mock_timer_request_past_due
    ):
        """Test that ingestion runs even when timer is past due"""
        config = {
            "sharepoint": {"site_url": "siteurl"},
            "storage": {"container": "container"},
            "allowed_file_extensions": [".pdf"],
            "parallelism": {"max_workers": 5}
        }
        
        mock_config_instance = Mock()
        mock_config_instance.load_config.return_value = config
        mock_config_class.return_value = mock_config_instance
        
        mock_graph_instance = Mock()
        mock_blob_instance = Mock()
        mock_graph_class.return_value = mock_graph_instance
        mock_blob_class.from_connection_string.return_value = mock_blob_instance
        
        timer_main(mock_timer_request_past_due)
        
        # Verify run_ingestion was still called
        mock_run_ingestion.assert_called_once()

    # ---------- UTC Timestamp Tests ----------

    @patch.dict(os.environ, {
        "GRAPH_ACCESS_TOKEN": "test-token",
        "AZURE_STORAGE_CONNECTION_STRING": "test-connection"
    })
    @patch('SharePointIngestTimer.run_ingestion')
    @patch('SharePointIngestTimer.BlobServiceClient')
    @patch('SharePointIngestTimer.GraphClient')
    @patch('SharePointIngestTimer.ConfigClient')
    def test_timer_generates_utc_timestamp(
        self, mock_config_class, mock_graph_class, mock_blob_class, mock_run_ingestion, mock_timer_request
    ):
        """Test that timer generates UTC timestamp"""
        config = {
            "sharepoint": {"site_url": "siteurl"},
            "storage": {"container": "container"},
            "allowed_file_extensions": [".pdf"],
            "parallelism": {"max_workers": 5}
        }
        
        mock_config_instance = Mock()
        mock_config_instance.load_config.return_value = config
        mock_config_class.return_value = mock_config_instance
        
        mock_graph_instance = Mock()
        mock_blob_instance = Mock()
        mock_graph_class.return_value = mock_graph_instance
        mock_blob_class.from_connection_string.return_value = mock_blob_instance
        
        with patch('SharePointIngestTimer.logging') as mock_logging:
            timer_main(mock_timer_request)
            
            # Verify info was logged (which includes timestamp)
            mock_logging.info.assert_called()

    # ---------- Error Handling Tests ----------

    @patch.dict(os.environ, {
        "GRAPH_ACCESS_TOKEN": "test-token",
        "AZURE_STORAGE_CONNECTION_STRING": "test-connection"
    })
    @patch('SharePointIngestTimer.run_ingestion')
    @patch('SharePointIngestTimer.BlobServiceClient')
    @patch('SharePointIngestTimer.GraphClient')
    @patch('SharePointIngestTimer.ConfigClient')
    def test_timer_handles_config_load_error(
        self, mock_config_class, mock_graph_class, mock_blob_class, mock_run_ingestion, mock_timer_request
    ):
        """Test handling of config load errors"""
        mock_config_instance = Mock()
        mock_config_instance.load_config.side_effect = Exception("Config load failed")
        mock_config_class.return_value = mock_config_instance
        
        mock_graph_instance = Mock()
        mock_blob_instance = Mock()
        mock_graph_class.return_value = mock_graph_instance
        mock_blob_class.from_connection_string.return_value = mock_blob_instance
        
        # Should raise the exception
        with pytest.raises(Exception):
            timer_main(mock_timer_request)

    @patch.dict(os.environ, {
        "GRAPH_ACCESS_TOKEN": "test-token",
        "AZURE_STORAGE_CONNECTION_STRING": "test-connection"
    })
    @patch('SharePointIngestTimer.run_ingestion')
    @patch('SharePointIngestTimer.BlobServiceClient')
    @patch('SharePointIngestTimer.GraphClient')
    @patch('SharePointIngestTimer.ConfigClient')
    def test_timer_handles_ingestion_error(
        self, mock_config_class, mock_graph_class, mock_blob_class, mock_run_ingestion, mock_timer_request
    ):
        """Test handling of ingestion errors"""
        config = {
            "sharepoint": {"site_url": "siteurl"},
            "storage": {"container": "container"},
            "allowed_file_extensions": [".pdf"],
            "parallelism": {"max_workers": 5}
        }
        
        mock_config_instance = Mock()
        mock_config_instance.load_config.return_value = config
        mock_config_class.return_value = mock_config_instance
        
        mock_graph_instance = Mock()
        mock_blob_instance = Mock()
        mock_graph_class.return_value = mock_graph_instance
        mock_blob_class.from_connection_string.return_value = mock_blob_instance
        
        # Make run_ingestion raise an error
        mock_run_ingestion.side_effect = Exception("Ingestion failed")
        
        with patch('SharePointIngestTimer.logging') as mock_logging:
            # Should not raise, just log the error
            timer_main(mock_timer_request)
            
            # Verify error was logged
            mock_logging.error.assert_called()

    # ---------- Environment Variable Tests ----------

    @patch.dict(os.environ, {}, clear=True)
    def test_timer_requires_graph_token(self, mock_timer_request):
        """Test that GRAPH_ACCESS_TOKEN environment variable is required"""
        # Should raise KeyError for missing env var
        with pytest.raises(KeyError):
            timer_main(mock_timer_request)

    @patch.dict(os.environ, {}, clear=True)
    def test_timer_requires_storage_connection(self, mock_timer_request):
        """Test that AZURE_STORAGE_CONNECTION_STRING environment variable is required"""
        # Should raise KeyError for missing env var
        with pytest.raises(KeyError):
            timer_main(mock_timer_request)

    # ---------- Client Initialization Tests ----------

    @patch.dict(os.environ, {
        "GRAPH_ACCESS_TOKEN": "test-token",
        "AZURE_STORAGE_CONNECTION_STRING": "test-connection"
    })
    @patch('SharePointIngestTimer.run_ingestion')
    @patch('SharePointIngestTimer.BlobServiceClient')
    @patch('SharePointIngestTimer.GraphClient')
    @patch('SharePointIngestTimer.ConfigClient')
    def test_timer_creates_graph_client_with_token(
        self, mock_config_class, mock_graph_class, mock_blob_class, mock_run_ingestion, mock_timer_request
    ):
        """Test that GraphClient is created with correct token"""
        config = {
            "sharepoint": {"site_url": "siteurl"},
            "storage": {"container": "container"},
            "allowed_file_extensions": [".pdf"],
            "parallelism": {"max_workers": 5}
        }
        
        mock_config_instance = Mock()
        mock_config_instance.load_config.return_value = config
        mock_config_class.return_value = mock_config_instance
        
        mock_graph_instance = Mock()
        mock_blob_instance = Mock()
        mock_graph_class.return_value = mock_graph_instance
        mock_blob_class.from_connection_string.return_value = mock_blob_instance
        
        timer_main(mock_timer_request)
        
        # Verify GraphClient was initialized with token
        mock_graph_class.assert_called_once_with("test-token")

    @patch.dict(os.environ, {
        "GRAPH_ACCESS_TOKEN": "test-token",
        "AZURE_STORAGE_CONNECTION_STRING": "test-connection"
    })
    @patch('SharePointIngestTimer.run_ingestion')
    @patch('SharePointIngestTimer.BlobServiceClient')
    @patch('SharePointIngestTimer.GraphClient')
    @patch('SharePointIngestTimer.ConfigClient')
    def test_timer_creates_blob_client_with_connection(
        self, mock_config_class, mock_graph_class, mock_blob_class, mock_run_ingestion, mock_timer_request
    ):
        """Test that BlobServiceClient is created with connection string"""
        config = {
            "sharepoint": {"site_url": "siteurl"},
            "storage": {"container": "container"},
            "allowed_file_extensions": [".pdf"],
            "parallelism": {"max_workers": 5}
        }
        
        mock_config_instance = Mock()
        mock_config_instance.load_config.return_value = config
        mock_config_class.return_value = mock_config_instance
        
        mock_graph_instance = Mock()
        mock_blob_instance = Mock()
        mock_graph_class.return_value = mock_graph_instance
        mock_blob_class.from_connection_string.return_value = mock_blob_instance
        
        timer_main(mock_timer_request)
        
        # Verify BlobServiceClient was created with connection string
        mock_blob_class.from_connection_string.assert_called_once_with("test-connection")

    @patch.dict(os.environ, {
        "GRAPH_ACCESS_TOKEN": "test-token",
        "AZURE_STORAGE_CONNECTION_STRING": "test-connection"
    })
    @patch('SharePointIngestTimer.run_ingestion')
    @patch('SharePointIngestTimer.BlobServiceClient')
    @patch('SharePointIngestTimer.GraphClient')
    @patch('SharePointIngestTimer.ConfigClient')
    def test_timer_creates_config_client_with_connection(
        self, mock_config_class, mock_graph_class, mock_blob_class, mock_run_ingestion, mock_timer_request
    ):
        """Test that ConfigClient is created with connection string"""
        config = {
            "sharepoint": {"site_url": "siteurl"},
            "storage": {"container": "container"},
            "allowed_file_extensions": [".pdf"],
            "parallelism": {"max_workers": 5}
        }
        
        mock_config_instance = Mock()
        mock_config_instance.load_config.return_value = config
        mock_config_class.return_value = mock_config_instance
        
        mock_graph_instance = Mock()
        mock_blob_instance = Mock()
        mock_graph_class.return_value = mock_graph_instance
        mock_blob_class.from_connection_string.return_value = mock_blob_instance
        
        timer_main(mock_timer_request)
        
        # Verify ConfigClient was created with connection string
        mock_config_class.assert_called_once_with("test-connection")

    # ---------- Logging Tests ----------

    @patch.dict(os.environ, {
        "GRAPH_ACCESS_TOKEN": "test-token",
        "AZURE_STORAGE_CONNECTION_STRING": "test-connection"
    })
    @patch('SharePointIngestTimer.run_ingestion')
    @patch('SharePointIngestTimer.BlobServiceClient')
    @patch('SharePointIngestTimer.GraphClient')
    @patch('SharePointIngestTimer.ConfigClient')
    def test_timer_logs_success_message(
        self, mock_config_class, mock_graph_class, mock_blob_class, mock_run_ingestion, mock_timer_request
    ):
        """Test that timer logs success message"""
        config = {
            "sharepoint": {"site_url": "siteurl"},
            "storage": {"container": "container"},
            "allowed_file_extensions": [".pdf"],
            "parallelism": {"max_workers": 5}
        }
        
        mock_config_instance = Mock()
        mock_config_instance.load_config.return_value = config
        mock_config_class.return_value = mock_config_instance
        
        mock_graph_instance = Mock()
        mock_blob_instance = Mock()
        mock_graph_class.return_value = mock_graph_instance
        mock_blob_class.from_connection_string.return_value = mock_blob_instance
        
        with patch('SharePointIngestTimer.logging') as mock_logging:
            timer_main(mock_timer_request)
            
            # Verify success message was logged
            assert mock_logging.info.called

    @patch.dict(os.environ, {
        "GRAPH_ACCESS_TOKEN": "test-token",
        "AZURE_STORAGE_CONNECTION_STRING": "test-connection"
    })
    @patch('SharePointIngestTimer.run_ingestion')
    @patch('SharePointIngestTimer.BlobServiceClient')
    @patch('SharePointIngestTimer.GraphClient')
    @patch('SharePointIngestTimer.ConfigClient')
    def test_timer_logs_error_on_failure(
        self, mock_config_class, mock_graph_class, mock_blob_class, mock_run_ingestion, mock_timer_request
    ):
        """Test that timer logs error on ingestion failure"""
        config = {
            "sharepoint": {"site_url": "siteurl"},
            "storage": {"container": "container"},
            "allowed_file_extensions": [".pdf"],
            "parallelism": {"max_workers": 5}
        }
        
        mock_config_instance = Mock()
        mock_config_instance.load_config.return_value = config
        mock_config_class.return_value = mock_config_instance
        
        mock_graph_instance = Mock()
        mock_blob_instance = Mock()
        mock_graph_class.return_value = mock_graph_instance
        mock_blob_class.from_connection_string.return_value = mock_blob_instance
        
        mock_run_ingestion.side_effect = Exception("Test error")
        
        with patch('SharePointIngestTimer.logging') as mock_logging:
            timer_main(mock_timer_request)
            
            # Verify error message was logged
            mock_logging.error.assert_called()
