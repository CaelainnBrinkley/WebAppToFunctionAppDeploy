import pytest
from Agents.document_agent import DocumentAgent


class TestDocumentAgent:
    """Test suite for DocumentAgent"""

    @pytest.fixture
    def doc_agent(self):
        """Create a DocumentAgent with standard allowed extensions"""
        extensions = [".docx", ".xlsx", ".pptx", ".pdf", ".json"]
        return DocumentAgent(extensions)

    @pytest.fixture
    def custom_extensions_agent(self):
        """Create a DocumentAgent with custom extensions"""
        extensions = [".txt", ".csv", ".log"]
        return DocumentAgent(extensions)

    # ---------- is_allowed Tests ----------
    
    def test_is_allowed_docx(self, doc_agent):
        """Test that .docx files are allowed"""
        assert doc_agent.is_allowed("document.docx") is True

    def test_is_allowed_xlsx(self, doc_agent):
        """Test that .xlsx files are allowed"""
        assert doc_agent.is_allowed("spreadsheet.xlsx") is True

    def test_is_allowed_pdf(self, doc_agent):
        """Test that .pdf files are allowed"""
        assert doc_agent.is_allowed("report.pdf") is True

    def test_is_allowed_pptx(self, doc_agent):
        """Test that .pptx files are allowed"""
        assert doc_agent.is_allowed("presentation.pptx") is True

    def test_is_allowed_json(self, doc_agent):
        """Test that .json files are allowed"""
        assert doc_agent.is_allowed("config.json") is True

    def test_is_not_allowed_image(self, doc_agent):
        """Test that image files are not allowed"""
        assert doc_agent.is_allowed("image.png") is False
        assert doc_agent.is_allowed("photo.jpg") is False
        assert doc_agent.is_allowed("graphic.gif") is False

    def test_is_not_allowed_executable(self, doc_agent):
        """Test that executable files are not allowed"""
        assert doc_agent.is_allowed("program.exe") is False
        assert doc_agent.is_allowed("script.bat") is False

    def test_is_not_allowed_archive(self, doc_agent):
        """Test that archive files are not allowed"""
        assert doc_agent.is_allowed("archive.zip") is False
        assert doc_agent.is_allowed("backup.tar") is False

    def test_is_allowed_case_insensitive(self, doc_agent):
        """Test that file extension check is case insensitive"""
        assert doc_agent.is_allowed("DOCUMENT.DOCX") is True
        assert doc_agent.is_allowed("Spreadsheet.XLSX") is True
        assert doc_agent.is_allowed("Report.PDF") is True
        assert doc_agent.is_allowed("Report.Pdf") is True

    def test_is_allowed_with_path(self, doc_agent):
        """Test that is_allowed works with full file paths"""
        assert doc_agent.is_allowed("path/to/document.docx") is True
        assert doc_agent.is_allowed("/absolute/path/file.pdf") is True
        assert doc_agent.is_allowed("../relative/path/report.xlsx") is True

    def test_is_allowed_with_multiple_dots(self, doc_agent):
        """Test handling of filenames with multiple dots"""
        assert doc_agent.is_allowed("archive.backup.docx") is True
        assert doc_agent.is_allowed("data.2026.02.01.xlsx") is True
        assert doc_agent.is_allowed("photo.old.png") is False

    def test_is_allowed_custom_extensions(self, custom_extensions_agent):
        """Test is_allowed with custom extensions"""
        assert custom_extensions_agent.is_allowed("notes.txt") is True
        assert custom_extensions_agent.is_allowed("data.csv") is True
        assert custom_extensions_agent.is_allowed("debug.log") is True
        assert custom_extensions_agent.is_allowed("document.docx") is False

    def test_is_allowed_no_extension(self, doc_agent):
        """Test file without extension is not allowed"""
        assert doc_agent.is_allowed("README") is False
        assert doc_agent.is_allowed("Makefile") is False

    def test_is_allowed_hidden_file(self, doc_agent):
        """Test hidden files are not allowed"""
        assert doc_agent.is_allowed(".gitignore") is False
        assert doc_agent.is_allowed(".DS_Store") is False

    # ---------- should_ingest Tests ----------

    def test_should_ingest_no_existing_metadata(self, doc_agent):
        """Test that file should be ingested when no existing metadata exists"""
        current = {"lastModifiedDateTime": "2026-02-01T10:00:00Z"}
        assert doc_agent.should_ingest(current, None) is True

    def test_should_ingest_newer_file(self, doc_agent):
        """Test that newer file should be ingested"""
        current = {"lastModifiedDateTime": "2026-02-02T10:00:00Z"}
        existing = {"lastModifiedDateTime": "2026-02-01T10:00:00Z"}
        assert doc_agent.should_ingest(current, existing) is True

    def test_should_not_ingest_older_file(self, doc_agent):
        """Test that older file should not be ingested"""
        current = {"lastModifiedDateTime": "2026-02-01T10:00:00Z"}
        existing = {"lastModifiedDateTime": "2026-02-02T10:00:00Z"}
        assert doc_agent.should_ingest(current, existing) is False

    def test_should_not_ingest_same_timestamp(self, doc_agent):
        """Test that file with same timestamp should not be ingested"""
        current = {"lastModifiedDateTime": "2026-02-01T10:00:00Z"}
        existing = {"lastModifiedDateTime": "2026-02-01T10:00:00Z"}
        assert doc_agent.should_ingest(current, existing) is False

    def test_should_ingest_significantly_newer(self, doc_agent):
        """Test ingestion with significantly newer file"""
        current = {"lastModifiedDateTime": "2026-02-15T15:30:45Z"}
        existing = {"lastModifiedDateTime": "2026-02-01T10:00:00Z"}
        assert doc_agent.should_ingest(current, existing) is True

    def test_should_ingest_minimal_time_difference(self, doc_agent):
        """Test ingestion with minimal time difference (1 second)"""
        current = {"lastModifiedDateTime": "2026-02-01T10:00:01Z"}
        existing = {"lastModifiedDateTime": "2026-02-01T10:00:00Z"}
        assert doc_agent.should_ingest(current, existing) is True

    def test_should_ingest_different_dates(self, doc_agent):
        """Test ingestion comparison across different dates"""
        current = {"lastModifiedDateTime": "2026-02-02T00:00:00Z"}
        existing = {"lastModifiedDateTime": "2026-02-01T23:59:59Z"}
        assert doc_agent.should_ingest(current, existing) is True

    def test_should_ingest_empty_existing_metadata(self, doc_agent):
        """Test with empty existing metadata dict (no lastModifiedDateTime)"""
        current = {"lastModifiedDateTime": "2026-02-01T10:00:00Z"}
        existing = {}
        # Should fall back to treating as no metadata
        assert doc_agent.should_ingest(current, existing) is True

    def test_should_ingest_with_extra_metadata_fields(self, doc_agent):
        """Test that extra metadata fields don't affect comparison"""
        current = {
            "lastModifiedDateTime": "2026-02-02T10:00:00Z",
            "name": "file.pdf",
            "size": 1024,
            "webUrl": "https://..."
        }
        existing = {
            "lastModifiedDateTime": "2026-02-01T10:00:00Z",
            "name": "file.pdf",
            "size": 512,
            "webUrl": "https://..."
        }
        assert doc_agent.should_ingest(current, existing) is True

    def test_should_ingest_iso8601_format_comparison(self, doc_agent):
        """Test that ISO 8601 timestamps are compared correctly"""
        # These are different formats but same time - should rely on string comparison
        current = {"lastModifiedDateTime": "2026-02-02T10:00:00Z"}
        existing = {"lastModifiedDateTime": "2026-02-01T10:00:00Z"}
        assert doc_agent.should_ingest(current, existing) is True

    def test_initialization_with_empty_list(self):
        """Test DocumentAgent with empty allowed extensions"""
        agent = DocumentAgent([])
        assert agent.is_allowed("anything.pdf") is False

    def test_initialization_with_single_extension(self):
        """Test DocumentAgent with single extension"""
        agent = DocumentAgent([".pdf"])
        assert agent.is_allowed("document.pdf") is True
        assert agent.is_allowed("document.docx") is False

    def test_initialization_stores_extensions(self):
        """Test that initialization stores extensions correctly"""
        extensions = [".docx", ".xlsx", ".pdf"]
        agent = DocumentAgent(extensions)
        assert agent.allowed_extensions == extensions
