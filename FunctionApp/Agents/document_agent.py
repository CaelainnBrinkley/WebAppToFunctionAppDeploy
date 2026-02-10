class DocumentAgent:

    def __init__(self, allowed_extensions):
        self.allowed_extensions = allowed_extensions

    def is_allowed(self, filename):
        return any(filename.lower().endswith(ext) for ext in self.allowed_extensions)

    def should_ingest(self, current_metadata, existing_metadata):
        if not existing_metadata:
            return True
        # Compare last modified datetime
        return current_metadata["lastModifiedDateTime"] > existing_metadata["lastModifiedDateTime"]