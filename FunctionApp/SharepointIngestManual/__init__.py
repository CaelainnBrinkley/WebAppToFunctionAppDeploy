import azure.functions as func
import json
import os
from Ingestion.run_ingestion import run_ingestion
from Shared.graph_client import GraphClient
from azure.storage.blob import BlobServiceClient
import logging

def main(req: func.HttpRequest) -> func.HttpResponse:

    logging.info("Manual SharePoint ingestion triggered.")

    with open("config/ingest_config.json") as f:
        pipeline_config = json.load(f)

    graph_token = os.environ["GRAPH_ACCESS_TOKEN"]
    blob_connection_string = os.environ["AZURE_STORAGE_CONNECTION_STRING"]

    graph_client = GraphClient(graph_token)
    blob_service_client = BlobServiceClient.from_connection_string(blob_connection_string)

    try:
        run_ingestion(graph_client, blob_service_client, pipeline_config)
        logging.info("Manual ingestion completed successfully.")
        return func.HttpResponse("SharePoint ingestion completed", status_code=200)
    except Exception as e:
        logging.error(f"Ingestion failed: {e}")
        return func.HttpResponse(f"Ingestion failed: {e}", status_code=500)