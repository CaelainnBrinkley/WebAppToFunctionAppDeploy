from concurrent.futures import ThreadPoolExecutor, as_completed
from Agents.audit_agent import AuditAgent
from Agents.document_agent import DocumentAgent
from Shared.blob_client import upload_blob, upload_json
import json

def run_ingestion(graph_client, blob_service_client, config):

    audit = AuditAgent()
    doc_agent = DocumentAgent(config["allowed_file_extensions"])

    container = config["storage"]["container"]
    base_path = config["storage"]["base_path"]

    site = graph_client.get_site(config["sharepoint"]["site_url"])
    drive_id = site["drive"]["id"]

    files = []

    def recurse_folder(items, current_path):
        for item in items:
            new_path = f"{current_path}/{item['name']}"
            if "folder" in item:
                children = graph_client.list_children(drive_id, item["id"])
                recurse_folder(children, new_path)
            else:
                files.append((item, new_path))

    root_items = graph_client.list_children(drive_id)
    recurse_folder(root_items, "")

    def process_file(item, full_path):
        filename = item["name"]
        metadata = graph_client.extract_metadata(item, full_path)

        if not doc_agent.is_allowed(filename):
            audit.log(full_path, "SKIPPED", metadata, "File type not allowed")
            return

        blob_path = f"{base_path}{full_path}"
        metadata_blob = f"{blob_path}.metadata.json"

        try:
            existing_metadata = json.loads(
                blob_service_client.get_blob_client(container, metadata_blob).download_blob().readall()
            )
        except Exception:
            existing_metadata = None

        if not doc_agent.should_ingest(metadata, existing_metadata):
            audit.log(full_path, "SKIPPED", metadata, "Already ingested")
            return

        response = graph_client.download_file(drive_id, item["id"])
        upload_blob(blob_service_client, container, blob_path, response.content)
        upload_json(blob_service_client, container, metadata_blob, metadata)

        audit.log(full_path, "INGESTED", metadata)

    with ThreadPoolExecutor(max_workers=config["parallelism"]["max_workers"]) as executor:
        futures = [executor.submit(process_file, item, path) for item, path in files]
        for future in as_completed(futures):
            try:
                future.result()
            except Exception as ex:
                audit.log("UNKNOWN", "FAILED", reason=str(ex))

    audit.flush(blob_service_client, container, base_path)