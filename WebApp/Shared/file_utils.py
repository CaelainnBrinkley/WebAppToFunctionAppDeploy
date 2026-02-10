
import os
import tempfile
from typing import List
import uuid

def save_uploaded_files(uploaded_files) -> tuple[List[str], str]:
    """
    Save multiple uploaded files to a temporary directory.
    """
    upload_id = str(uuid.uuid4())[:8]
    temp_dir = os.path.join(tempfile.gettempdir(), "streamlit_uploads", upload_id)
    os.makedirs(temp_dir, exist_ok=True)
    
    file_paths = []
    for uploaded_file in uploaded_files:
        file_path = os.path.join(temp_dir, uploaded_file.name)
        with open(file_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
        file_paths.append(file_path)
    
    return file_paths, upload_id


def get_folder_name_from_paths(file_paths: List[str]) -> str:
    """
    Extract common parent folder name from file paths.
    If files are from different folders, returns None.
    """
    if not file_paths:
        return None
    
    # Get parent directories
    parent_dirs = [os.path.dirname(fp) for fp in file_paths]
    
    # If all files are in the same directory
    if len(set(parent_dirs)) == 1:
        return os.path.basename(parent_dirs[0])
    
    # Find common parent
    common_parent = os.path.commonpath(parent_dirs)
    return os.path.basename(common_parent) if common_parent else None