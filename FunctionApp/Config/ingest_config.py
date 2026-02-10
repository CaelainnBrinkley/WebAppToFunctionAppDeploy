{
  "sharepoint": {
    "site_url": "tenant.sharepoint.com:/sites/ofgem"
  },
  "storage": {
    "container": "raw-ingestion",
    "base_path": "sharepoint"
  },
  "allowed_file_extensions": [
    ".docx",
    ".xlsx",
    ".pptx",
    ".pdf",
    ".json"
  ],
  "parallelism": {
    "max_workers": 5
  },
  "timer": {
    "schedule": "0 0 0,12 * * *"
  }
}