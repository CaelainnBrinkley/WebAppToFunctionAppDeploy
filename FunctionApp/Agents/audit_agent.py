import json
from datetime import datetime

class AuditAgent:

    def __init__(self):
        self.records = []

    def log(self, file_path, status, metadata=None, reason=None):
        self.records.append({
            "filePath": file_path,
            "fileName": metadata.get("name") if metadata else None,
            "status": status,
            "reason": reason,
            "sharepointLastModified": metadata.get("lastModifiedDateTime") if metadata else None,
            "timestamp": datetime.utcnow().isoformat()
        })

    def flush(self, blob_service_client, container, base_path):
        blob_path = f"{base_path}/audit/audit_log.json"
        blob_service_client.get_blob_client(container, blob_path).upload_blob(
            json.dumps(self.records, indent=2),
            overwrite=True
        )