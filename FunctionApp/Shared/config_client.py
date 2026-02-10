import json
from azure.storage.blob import BlobServiceClient

class ConfigClient:
    def __init__(self, connection_string, container_name="config", blob_name="ingest_config.json"):
        self.blob_service_client = BlobServiceClient.from_connection_string(connection_string)
        self.container_name = container_name
        self.blob_name = blob_name

    def load_config(self):
        blob_client = self.blob_service_client.get_blob_client(self.container_name, self.blob_name)
        data = blob_client.download_blob().readall()
        return json.loads(data)