import json

def upload_blob(blob_service_client, container, blob_path, content):
    blob_service_client.get_blob_client(container, blob_path).upload_blob(content, overwrite=True)

def upload_json(blob_service_client, container, blob_path, payload):
    blob_service_client.get_blob_client(container, blob_path).upload_blob(
        json.dumps(payload, indent=2),
        overwrite=True
    )