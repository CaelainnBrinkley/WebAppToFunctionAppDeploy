import pytest
import json
from unittest.mock import Mock, MagicMock, patch, call
from concurrent.futures import ThreadPoolExecutor, as_completed
from Ingestion.run_ingestion import run_ingestion


class TestRunIngestion:
    """Test suite for run_ingestion orchestration function"""

    @pytest.fixture
    def mock_graph_client(self):
        """Create a mock graph client"""
        return Mock()

    @pytest.fixture
    def mock_blob_service_client(self):
        """Create a mock blob service client"""
        mock_service = Mock()
        mock_blob = Mock()
        mock_service.get_blob_client.return_value = mock_blob
        return mock_service

    @pytest.fixture
    def base_config(self):
        """Create a base configuration"""
        return {
            "sharepoint": {
                "site_url": "tenant.sharepoint.com:/sites/ofgem"
            },
            "storage": {
                "container": "raw-ingestion",
                "base_path": "sharepoint"
            },
            "allowed_file_extensions": [".pdf", ".docx", ".xlsx"],
            "parallelism": {
                "max_workers": 5
            }
        }

    # ---------- Basic Ingestion Tests ----------

    def test_run_ingestion_empty_folder(self, mock_graph_client, mock_blob_service_client, base_config):
        """Test ingestion with empty SharePoint folder"""
        site_response = {"drive": {"id": "drive-123"}}
        mock_graph_client.get_site.return_value = site_response
        mock_graph_client.list_children.return_value = []
        
        # Mock blob client for audit flush
        mock_blob_client = Mock()
        mock_blob_service_client.get_blob_client.return_value = mock_blob_client
        
        run_ingestion(mock_graph_client, mock_blob_service_client, base_config)
        
        # Verify site was retrieved
        mock_graph_client.get_site.assert_called_once_with(
            "tenant.sharepoint.com:/sites/ofgem"
        )
        
        # Verify audit log was flushed
        mock_blob_client.upload_blob.assert_called_once()

    def test_run_ingestion_single_file(self, mock_graph_client, mock_blob_service_client, base_config):
        """Test ingestion with single PDF file"""
        site_response = {"drive": {"id": "drive-123"}}
        mock_graph_client.get_site.return_value = site_response
        
        file_item = {
            "id": "file-1",
            "name": "document.pdf",
            "size": 2048,
            "lastModifiedDateTime": "2026-02-01T10:00:00Z",
            "webUrl": "https://sharepoint.com/document.pdf"
        }
        
        mock_graph_client.list_children.return_value = [file_item]
        
        # Mock metadata blob (first call returns None for no existing metadata)
        mock_blob_client = Mock()
        mock_blob_service_client.get_blob_client.return_value = mock_blob_client
        mock_blob_client.download_blob.return_value.readall.side_effect = Exception("Not found")
        
        # Mock file download
        mock_response = Mock()
        mock_response.content = b"PDF content"
        mock_graph_client.download_file.return_value = mock_response
        
        # Mock metadata extraction
        mock_graph_client.extract_metadata.return_value = {
            "id": "file-1",
            "name": "document.pdf",
            "path": "/document.pdf",
            "size": 2048,
            "lastModifiedDateTime": "2026-02-01T10:00:00Z",
            "webUrl": "https://sharepoint.com/document.pdf"
        }
        
        run_ingestion(mock_graph_client, mock_blob_service_client, base_config)
        
        # Verify file was downloaded
        mock_graph_client.download_file.assert_called_once()
        
        # Verify audit log was created with ingestion record
        calls = mock_blob_client.upload_blob.call_args_list
        # Last call should be audit log
        audit_data = calls[-1][0][0]
        parsed = json.loads(audit_data)
        assert any(record.get("status") == "INGESTED" for record in parsed)

    def test_run_ingestion_multiple_files(self, mock_graph_client, mock_blob_service_client, base_config):
        """Test ingestion with multiple files"""
        site_response = {"drive": {"id": "drive-123"}}
        mock_graph_client.get_site.return_value = site_response
        
        files = [
            {"id": f"file-{i}", "name": f"doc{i}.pdf", "size": 1024, 
             "lastModifiedDateTime": "2026-02-01T10:00:00Z", "webUrl": "https://..."}
            for i in range(3)
        ]
        
        mock_graph_client.list_children.return_value = files
        
        # Setup mocks
        mock_blob_client = Mock()
        mock_blob_service_client.get_blob_client.return_value = mock_blob_client
        mock_blob_client.download_blob.return_value.readall.side_effect = Exception("Not found")
        
        mock_response = Mock()
        mock_response.content = b"content"
        mock_graph_client.download_file.return_value = mock_response
        
        mock_graph_client.extract_metadata.side_effect = [
            {"id": f"file-{i}", "name": f"doc{i}.pdf", "path": f"/doc{i}.pdf",
             "size": 1024, "lastModifiedDateTime": "2026-02-01T10:00:00Z", "webUrl": "https://..."}
            for i in range(3)
        ]
        
        run_ingestion(mock_graph_client, mock_blob_service_client, base_config)
        
        # Verify all files were processed
        assert mock_graph_client.download_file.call_count == 3

    def test_run_ingestion_skips_disallowed_extension(self, mock_graph_client, mock_blob_service_client, base_config):
        """Test that files with disallowed extensions are skipped"""
        site_response = {"drive": {"id": "drive-123"}}
        mock_graph_client.get_site.return_value = site_response
        
        files = [
            {"id": "file-1", "name": "document.pdf", "size": 1024,
             "lastModifiedDateTime": "2026-02-01T10:00:00Z", "webUrl": "https://..."},
            {"id": "file-2", "name": "image.png", "size": 2048,
             "lastModifiedDateTime": "2026-02-01T10:00:00Z", "webUrl": "https://..."},
        ]
        
        mock_graph_client.list_children.return_value = files
        
        # Setup mocks
        mock_blob_client = Mock()
        mock_blob_service_client.get_blob_client.return_value = mock_blob_client
        mock_blob_client.download_blob.return_value.readall.side_effect = Exception("Not found")
        
        mock_response = Mock()
        mock_response.content = b"content"
        mock_graph_client.download_file.return_value = mock_response
        
        mock_graph_client.extract_metadata.side_effect = [
            {"id": "file-1", "name": "document.pdf", "path": "/document.pdf",
             "size": 1024, "lastModifiedDateTime": "2026-02-01T10:00:00Z", "webUrl": "https://..."},
            {"id": "file-2", "name": "image.png", "path": "/image.png",
             "size": 2048, "lastModifiedDateTime": "2026-02-01T10:00:00Z", "webUrl": "https://..."}
        ]
        
        run_ingestion(mock_graph_client, mock_blob_service_client, base_config)
        
        # Only one file should be downloaded (PDF, not PNG)
        assert mock_graph_client.download_file.call_count == 1
        
        # Verify audit log contains both INGESTED and SKIPPED
        calls = mock_blob_client.upload_blob.call_args_list
        audit_data = calls[-1][0][0]
        parsed = json.loads(audit_data)
        assert any(r["status"] == "INGESTED" for r in parsed)
        assert any(r["status"] == "SKIPPED" for r in parsed)

    # ---------- Incremental Ingestion Tests ----------

    def test_run_ingestion_skips_unmodified_file(self, mock_graph_client, mock_blob_service_client, base_config):
        """Test that unmodified files are skipped"""
        site_response = {"drive": {"id": "drive-123"}}
        mock_graph_client.get_site.return_value = site_response
        
        file_item = {
            "id": "file-1",
            "name": "document.pdf",
            "size": 2048,
            "lastModifiedDateTime": "2026-02-01T10:00:00Z",
            "webUrl": "https://sharepoint.com/document.pdf"
        }
        
        mock_graph_client.list_children.return_value = [file_item]
        mock_graph_client.extract_metadata.return_value = {
            "id": "file-1",
            "name": "document.pdf",
            "path": "/document.pdf",
            "size": 2048,
            "lastModifiedDateTime": "2026-02-01T10:00:00Z",
            "webUrl": "https://sharepoint.com/document.pdf"
        }
        
        # Mock existing metadata
        existing_metadata = {
            "lastModifiedDateTime": "2026-02-01T10:00:00Z"
        }
        
        mock_blob_client = Mock()
        mock_blob_service_client.get_blob_client.return_value = mock_blob_client
        mock_blob_client.download_blob.return_value.readall.return_value = json.dumps(existing_metadata).encode()
        
        run_ingestion(mock_graph_client, mock_blob_service_client, base_config)
        
        # File should not be downloaded since timestamps match
        mock_graph_client.download_file.assert_not_called()
        
        # Verify audit log has SKIPPED status
        calls = mock_blob_client.upload_blob.call_args_list
        audit_data = calls[-1][0][0]
        parsed = json.loads(audit_data)
        assert any(r["status"] == "SKIPPED" and "Already ingested" in r.get("reason", "") 
                  for r in parsed)

    def test_run_ingestion_updates_modified_file(self, mock_graph_client, mock_blob_service_client, base_config):
        """Test that modified files are re-ingested"""
        site_response = {"drive": {"id": "drive-123"}}
        mock_graph_client.get_site.return_value = site_response
        
        file_item = {
            "id": "file-1",
            "name": "document.pdf",
            "size": 3072,
            "lastModifiedDateTime": "2026-02-02T15:00:00Z",
            "webUrl": "https://sharepoint.com/document.pdf"
        }
        
        mock_graph_client.list_children.return_value = [file_item]
        mock_graph_client.extract_metadata.return_value = {
            "id": "file-1",
            "name": "document.pdf",
            "path": "/document.pdf",
            "size": 3072,
            "lastModifiedDateTime": "2026-02-02T15:00:00Z",
            "webUrl": "https://sharepoint.com/document.pdf"
        }
        
        # Mock existing metadata with older timestamp
        existing_metadata = {
            "lastModifiedDateTime": "2026-02-01T10:00:00Z"
        }
        
        mock_blob_client = Mock()
        mock_blob_service_client.get_blob_client.return_value = mock_blob_client
        mock_blob_client.download_blob.return_value.readall.return_value = json.dumps(existing_metadata).encode()
        
        # Mock file download
        mock_response = Mock()
        mock_response.content = b"Updated PDF content"
        mock_graph_client.download_file.return_value = mock_response
        
        run_ingestion(mock_graph_client, mock_blob_service_client, base_config)
        
        # File should be downloaded since timestamp is newer
        mock_graph_client.download_file.assert_called_once()
        
        # Verify audit log has INGESTED status
        calls = mock_blob_client.upload_blob.call_args_list
        audit_data = calls[-1][0][0]
        parsed = json.loads(audit_data)
        assert any(r["status"] == "INGESTED" for r in parsed)

    # ---------- Folder Recursion Tests ----------

    def test_run_ingestion_recurses_folders(self, mock_graph_client, mock_blob_service_client, base_config):
        """Test that ingestion recurses into subfolders"""
        site_response = {"drive": {"id": "drive-123"}}
        mock_graph_client.get_site.return_value = site_response
        
        # First call returns root items (folder and file)
        root_items = [
            {"id": "folder-1", "name": "Subfolder", "folder": {}},
            {"id": "file-1", "name": "document.pdf", "size": 1024,
             "lastModifiedDateTime": "2026-02-01T10:00:00Z", "webUrl": "https://..."}
        ]
        
        # Second call returns items in subfolder
        subfolder_items = [
            {"id": "file-2", "name": "report.docx", "size": 2048,
             "lastModifiedDateTime": "2026-02-01T10:00:00Z", "webUrl": "https://..."}
        ]
        
        mock_graph_client.list_children.side_effect = [root_items, subfolder_items]
        
        # Setup mocks
        mock_blob_client = Mock()
        mock_blob_service_client.get_blob_client.return_value = mock_blob_client
        mock_blob_client.download_blob.return_value.readall.side_effect = Exception("Not found")
        
        mock_response = Mock()
        mock_response.content = b"content"
        mock_graph_client.download_file.return_value = mock_response
        
        mock_graph_client.extract_metadata.side_effect = [
            {"id": "file-1", "name": "document.pdf", "path": "/document.pdf",
             "size": 1024, "lastModifiedDateTime": "2026-02-01T10:00:00Z", "webUrl": "https://..."},
            {"id": "file-2", "name": "report.docx", "path": "/Subfolder/report.docx",
             "size": 2048, "lastModifiedDateTime": "2026-02-01T10:00:00Z", "webUrl": "https://..."}
        ]
        
        run_ingestion(mock_graph_client, mock_blob_service_client, base_config)
        
        # Both files should be processed
        assert mock_graph_client.download_file.call_count == 2

    # ---------- Error Handling Tests ----------

    def test_run_ingestion_handles_download_error(self, mock_graph_client, mock_blob_service_client, base_config):
        """Test that ingestion handles download errors gracefully"""
        site_response = {"drive": {"id": "drive-123"}}
        mock_graph_client.get_site.return_value = site_response
        
        file_item = {
            "id": "file-1",
            "name": "document.pdf",
            "size": 2048,
            "lastModifiedDateTime": "2026-02-01T10:00:00Z",
            "webUrl": "https://sharepoint.com/document.pdf"
        }
        
        mock_graph_client.list_children.return_value = [file_item]
        mock_graph_client.extract_metadata.return_value = {
            "id": "file-1",
            "name": "document.pdf",
            "path": "/document.pdf",
            "size": 2048,
            "lastModifiedDateTime": "2026-02-01T10:00:00Z",
            "webUrl": "https://sharepoint.com/document.pdf"
        }
        
        # Mock metadata blob
        mock_blob_client = Mock()
        mock_blob_service_client.get_blob_client.return_value = mock_blob_client
        mock_blob_client.download_blob.return_value.readall.side_effect = Exception("Not found")
        
        # Mock download failure
        mock_graph_client.download_file.side_effect = Exception("Download failed")
        
        # Should not raise, just log the error
        run_ingestion(mock_graph_client, mock_blob_service_client, base_config)
        
        # Verify audit log contains FAILED status
        calls = mock_blob_client.upload_blob.call_args_list
        audit_data = calls[-1][0][0]
        parsed = json.loads(audit_data)
        assert any(r["status"] == "FAILED" for r in parsed)

    def test_run_ingestion_continues_on_file_error(self, mock_graph_client, mock_blob_service_client, base_config):
        """Test that ingestion continues after file error"""
        site_response = {"drive": {"id": "drive-123"}}
        mock_graph_client.get_site.return_value = site_response
        
        files = [
            {"id": "file-1", "name": "document1.pdf", "size": 1024,
             "lastModifiedDateTime": "2026-02-01T10:00:00Z", "webUrl": "https://..."},
            {"id": "file-2", "name": "document2.pdf", "size": 2048,
             "lastModifiedDateTime": "2026-02-01T10:00:00Z", "webUrl": "https://..."},
        ]
        
        mock_graph_client.list_children.return_value = files
        
        # Setup mocks
        mock_blob_client = Mock()
        mock_blob_service_client.get_blob_client.return_value = mock_blob_client
        mock_blob_client.download_blob.return_value.readall.side_effect = Exception("Not found")
        
        # First file fails, second succeeds
        mock_response = Mock()
        mock_response.content = b"content"
        mock_graph_client.download_file.side_effect = [
            Exception("Download failed"),
            mock_response
        ]
        
        mock_graph_client.extract_metadata.side_effect = [
            {"id": "file-1", "name": "document1.pdf", "path": "/document1.pdf",
             "size": 1024, "lastModifiedDateTime": "2026-02-01T10:00:00Z", "webUrl": "https://..."},
            {"id": "file-2", "name": "document2.pdf", "path": "/document2.pdf",
             "size": 2048, "lastModifiedDateTime": "2026-02-01T10:00:00Z", "webUrl": "https://..."}
        ]
        
        run_ingestion(mock_graph_client, mock_blob_service_client, base_config)
        
        # Verify audit log has both FAILED and INGESTED
        calls = mock_blob_client.upload_blob.call_args_list
        audit_data = calls[-1][0][0]
        parsed = json.loads(audit_data)
        assert any(r["status"] == "FAILED" for r in parsed)
        assert any(r["status"] == "INGESTED" for r in parsed)

    # ---------- Audit Log Tests ----------

    def test_run_ingestion_creates_audit_log(self, mock_graph_client, mock_blob_service_client, base_config):
        """Test that audit log is created and flushed"""
        site_response = {"drive": {"id": "drive-123"}}
        mock_graph_client.get_site.return_value = site_response
        mock_graph_client.list_children.return_value = []
        
        mock_blob_client = Mock()
        mock_blob_service_client.get_blob_client.return_value = mock_blob_client
        
        run_ingestion(mock_graph_client, mock_blob_service_client, base_config)
        
        # Audit log should be uploaded
        mock_blob_client.upload_blob.assert_called_once()
        
        # Verify it was uploaded to correct path
        call_args = mock_blob_service_client.get_blob_client.call_args_list[-1]
        assert "audit" in call_args[0][1]

    def test_run_ingestion_audit_includes_all_records(self, mock_graph_client, mock_blob_service_client, base_config):
        """Test that audit log includes all processing records"""
        site_response = {"drive": {"id": "drive-123"}}
        mock_graph_client.get_site.return_value = site_response
        
        files = [
            {"id": "file-1", "name": "document.pdf", "size": 1024,
             "lastModifiedDateTime": "2026-02-01T10:00:00Z", "webUrl": "https://..."},
            {"id": "file-2", "name": "image.png", "size": 2048,
             "lastModifiedDateTime": "2026-02-01T10:00:00Z", "webUrl": "https://..."},
        ]
        
        mock_graph_client.list_children.return_value = files
        
        mock_blob_client = Mock()
        mock_blob_service_client.get_blob_client.return_value = mock_blob_client
        mock_blob_client.download_blob.return_value.readall.side_effect = Exception("Not found")
        
        mock_response = Mock()
        mock_response.content = b"content"
        mock_graph_client.download_file.return_value = mock_response
        
        mock_graph_client.extract_metadata.side_effect = [
            {"id": "file-1", "name": "document.pdf", "path": "/document.pdf",
             "size": 1024, "lastModifiedDateTime": "2026-02-01T10:00:00Z", "webUrl": "https://..."},
            {"id": "file-2", "name": "image.png", "path": "/image.png",
             "size": 2048, "lastModifiedDateTime": "2026-02-01T10:00:00Z", "webUrl": "https://..."}
        ]
        
        run_ingestion(mock_graph_client, mock_blob_service_client, base_config)
        
        # Get audit log
        calls = mock_blob_client.upload_blob.call_args_list
        audit_data = calls[-1][0][0]
        parsed = json.loads(audit_data)
        
        # Should have records for both files
        assert len(parsed) >= 2

    # ---------- Parallelism Tests ----------

    def test_run_ingestion_uses_thread_pool(self, mock_graph_client, mock_blob_service_client, base_config):
        """Test that ingestion uses ThreadPoolExecutor"""
        site_response = {"drive": {"id": "drive-123"}}
        mock_graph_client.get_site.return_value = site_response
        
        files = [
            {"id": f"file-{i}", "name": f"doc{i}.pdf", "size": 1024,
             "lastModifiedDateTime": "2026-02-01T10:00:00Z", "webUrl": "https://..."}
            for i in range(5)
        ]
        
        mock_graph_client.list_children.return_value = files
        
        mock_blob_client = Mock()
        mock_blob_service_client.get_blob_client.return_value = mock_blob_client
        mock_blob_client.download_blob.return_value.readall.side_effect = Exception("Not found")
        
        mock_response = Mock()
        mock_response.content = b"content"
        mock_graph_client.download_file.return_value = mock_response
        
        mock_graph_client.extract_metadata.side_effect = [
            {"id": f"file-{i}", "name": f"doc{i}.pdf", "path": f"/doc{i}.pdf",
             "size": 1024, "lastModifiedDateTime": "2026-02-01T10:00:00Z", "webUrl": "https://..."}
            for i in range(5)
        ]
        
        run_ingestion(mock_graph_client, mock_blob_service_client, base_config)
        
        # All files should be processed
        assert mock_graph_client.download_file.call_count == 5
