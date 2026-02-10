"""
Unit tests for bundle_summariser_agent
"""
import pytest
import os
import tempfile
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from Agents.bundle_summariser_agent import (
    prepare_bundle_from_folder,
    validate_bundle_files
)


class TestPrepareBundleFromFolder:
    """Tests for prepare_bundle_from_folder function"""
    
    def test_prepare_bundle_finds_documents(self):
        """Test finding documents in folder"""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create test files
            test_files = ['doc1.pdf', 'doc2.docx', 'doc3.txt']
            for f in test_files[:2]:
                Path(temp_dir, f).touch()
            
            bundle_paths, bundle_name = prepare_bundle_from_folder(
                temp_dir,
                ['pdf', 'docx']
            )
            
            assert len(bundle_paths) == 2
            assert bundle_name == os.path.basename(temp_dir)


class TestValidateBundleFiles:
    """Tests for validate_bundle_files function"""
    
    def test_validate_files_separates_supported(self):
        """Test file validation"""
        file_paths = [
            'doc1.pdf',
            'doc2.docx',
            'image.png',
            'sheet.xlsx'
        ]
        supported = ['pdf', 'docx', 'xlsx']
        
        valid, invalid = validate_bundle_files(file_paths, supported)
        
        assert len(valid) == 3
        assert len(invalid) == 1
        assert 'image.png' in [os.path.basename(p) for p in invalid]
