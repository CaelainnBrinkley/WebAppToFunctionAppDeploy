import pytest
import json
from datetime import datetime
from unittest.mock import Mock, MagicMock, patch
from Agents.audit_agent import AuditAgent


class TestAuditAgent:
    """Test suite for AuditAgent"""

    def test_audit_agent_initialization(self):
        """Test that AuditAgent initializes with empty records"""
        audit = AuditAgent()
        assert audit.records == []

    def test_log_simple_record(self):
        """Test logging a simple record without metadata"""
        audit = AuditAgent()
        audit.log("path/to/file.pdf", "SKIPPED", reason="Test skip")
        
        assert len(audit.records) == 1
        record = audit.records[0]
        assert record["filePath"] == "path/to/file.pdf"
        assert record["status"] == "SKIPPED"
        assert record["reason"] == "Test skip"
        assert record["fileName"] is None
        assert "timestamp" in record

    def test_log_record_with_metadata(self):
        """Test logging a record with metadata"""
        audit = AuditAgent()
        metadata = {
            "name": "document.docx",
            "lastModifiedDateTime": "2026-02-01T10:00:00Z"
        }
        audit.log("path/to/document.docx", "INGESTED", metadata=metadata)
        
        assert len(audit.records) == 1
        record = audit.records[0]
        assert record["fileName"] == "document.docx"
        assert record["sharepointLastModified"] == "2026-02-01T10:00:00Z"
        assert record["status"] == "INGESTED"

    def test_log_multiple_records(self):
        """Test logging multiple records"""
        audit = AuditAgent()
        
        audit.log("file1.pdf", "INGESTED")
        audit.log("file2.xlsx", "SKIPPED", reason="Type not allowed")
        audit.log("file3.docx", "INGESTED")
        
        assert len(audit.records) == 3
        assert audit.records[0]["filePath"] == "file1.pdf"
        assert audit.records[1]["filePath"] == "file2.xlsx"
        assert audit.records[2]["filePath"] == "file3.docx"

    def test_log_with_all_parameters(self):
        """Test logging with all parameters specified"""
        audit = AuditAgent()
        metadata = {
            "name": "test.pdf",
            "lastModifiedDateTime": "2026-02-01T15:30:45Z"
        }
        
        audit.log(
            file_path="docs/test.pdf",
            status="FAILED",
            metadata=metadata,
            reason="Download error"
        )
        
        record = audit.records[0]
        assert record["filePath"] == "docs/test.pdf"
        assert record["fileName"] == "test.pdf"
        assert record["status"] == "FAILED"
        assert record["reason"] == "Download error"
        assert record["sharepointLastModified"] == "2026-02-01T15:30:45Z"

    def test_timestamp_format(self):
        """Test that timestamps are in ISO format"""
        audit = AuditAgent()
        audit.log("file.pdf", "INGESTED")
        
        timestamp = audit.records[0]["timestamp"]
        # Should be parseable as ISO format
        parsed = datetime.fromisoformat(timestamp)
        assert isinstance(parsed, datetime)

    def test_flush_uploads_audit_log(self):
        """Test that flush uploads audit log to blob storage"""
        audit = AuditAgent()
        audit.log("file1.pdf", "INGESTED")
        audit.log("file2.xlsx", "SKIPPED", reason="Type not allowed")
        
        # Mock blob service client
        mock_blob_service = Mock()
        mock_blob_client = Mock()
        mock_blob_service.get_blob_client.return_value = mock_blob_client
        
        # Perform flush
        audit.flush(mock_blob_service, "raw-ingestion", "sharepoint")
        
        # Verify blob client was called correctly
        mock_blob_service.get_blob_client.assert_called_once_with(
            "raw-ingestion",
            "sharepoint/audit/audit_log.json"
        )
        
        # Verify upload was called with JSON data
        mock_blob_client.upload_blob.assert_called_once()
        uploaded_data = mock_blob_client.upload_blob.call_args[0][0]
        
        # Verify uploaded data is valid JSON
        parsed = json.loads(uploaded_data)
        assert len(parsed) == 2
        assert parsed[0]["filePath"] == "file1.pdf"
        assert parsed[1]["filePath"] == "file2.xlsx"

    def test_flush_with_different_paths(self):
        """Test flush with different container and base path"""
        audit = AuditAgent()
        audit.log("test.pdf", "INGESTED")
        
        mock_blob_service = Mock()
        mock_blob_client = Mock()
        mock_blob_service.get_blob_client.return_value = mock_blob_client
        
        audit.flush(mock_blob_service, "custom-container", "custom/base/path")
        
        mock_blob_service.get_blob_client.assert_called_once_with(
            "custom-container",
            "custom/base/path/audit/audit_log.json"
        )

    def test_flush_with_overwrite(self):
        """Test that flush uses overwrite flag"""
        audit = AuditAgent()
        audit.log("file.pdf", "INGESTED")
        
        mock_blob_service = Mock()
        mock_blob_client = Mock()
        mock_blob_service.get_blob_client.return_value = mock_blob_client
        
        audit.flush(mock_blob_service, "container", "path")
        
        # Verify upload_blob was called with overwrite=True
        call_kwargs = mock_blob_client.upload_blob.call_args[1]
        assert call_kwargs.get("overwrite") is True

    def test_flush_empty_records(self):
        """Test flushing with no records"""
        audit = AuditAgent()
        
        mock_blob_service = Mock()
        mock_blob_client = Mock()
        mock_blob_service.get_blob_client.return_value = mock_blob_client
        
        audit.flush(mock_blob_service, "container", "path")
        
        # Should still upload (empty list)
        mock_blob_client.upload_blob.assert_called_once()
        uploaded_data = mock_blob_client.upload_blob.call_args[0][0]
        parsed = json.loads(uploaded_data)
        assert parsed == []

    def test_log_handles_missing_metadata_fields(self):
        """Test that log handles metadata with missing fields gracefully"""
        audit = AuditAgent()
        metadata = {"name": "test.pdf"}  # Missing lastModifiedDateTime
        
        audit.log("file.pdf", "INGESTED", metadata=metadata)
        
        record = audit.records[0]
        assert record["fileName"] == "test.pdf"
        assert record["sharepointLastModified"] is None

    def test_log_handles_empty_metadata(self):
        """Test logging with empty metadata dict"""
        audit = AuditAgent()
        audit.log("file.pdf", "INGESTED", metadata={})
        
        record = audit.records[0]
        assert record["fileName"] is None
        assert record["sharepointLastModified"] is None
