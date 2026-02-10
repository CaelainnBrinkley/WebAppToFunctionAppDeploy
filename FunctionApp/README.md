# SharePoint to Azure Blob Ingestion

This solution ingests documents from SharePoint into Azure Blob Storage using Microsoft Graph API, with full support for Azure Functions (manual and timer triggers), scheduling, and robust configuration.

## Features
- Allowed file type filtering
- Metadata capture per file
- Incremental ingestion using SharePoint timestamps
- Audit logging for all files (ingested or skipped)
- Config-driven pipeline (via `ingest_config.json` in Blob Storage)
- Azure Function triggers (manual HTTP and scheduled timer)
- Scheduling via Azure Functions timer trigger
- Comprehensive unit tests for all components

## Azure Functions

### Manual Trigger
Run the ingestion manually via HTTP request to the `SharePointIngestManual` function.

### Timer Trigger
Ingestion can be scheduled using the `SharePointIngestTimer` function, which runs on a configurable schedule (see `ingest_config.json`).

## Configuration

All pipeline settings are managed via `config/ingest_config.json` (or in Blob Storage for timer trigger). Example:

```json
{
	"sharepoint": {
		"site_url": "tenant.sharepoint.com:/sites/ofgem"
	},
	"storage": {
		"container": "raw-ingestion",
		"base_path": "sharepoint"
	},
	"allowed_file_extensions": [".docx", ".xlsx", ".pptx", ".pdf", ".json"],
	"parallelism": {
		"max_workers": 5
	},
	"timer": {
		"schedule": "0 0 0,12 * * *"
	}
}
```

## Environment Variables

Set the following environment variables for Azure Functions:
- `GRAPH_ACCESS_TOKEN`: Microsoft Graph API access token
- `AZURE_STORAGE_CONNECTION_STRING`: Azure Blob Storage connection string

## Running Tests

All logic is covered by unit tests. To run all tests:

```bash
pytest tests/ -v
```

## Project Structure

- `agents/` - Core logic for document and audit handling
- `shared/` - Blob, config, and Graph API clients
- `ingestion/` - Orchestration logic
- `SharePointIngestManual/` - Manual HTTP-triggered Azure Function
- `SharePointIngestTimer/` - Timer-triggered Azure Function
- `tests/` - Unit tests for all components

## Audit Log

All ingestion and skip events are logged to Blob Storage as `audit_log.json` for traceability.