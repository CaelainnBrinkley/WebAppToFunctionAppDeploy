import datetime
import logging
import os
import azure.functions as func
from Ingestion.run_ingestion import run_ingestion
from Shared.graph_client import GraphClient
from Shared.config_client import ConfigClient
from azure.storage.blob import BlobServiceClient

def main(mytimer: func.TimerRequest) -> None:
    utc_timestamp = datetime.datetime.utcnow().replace(
        tzinfo=datetime.timezone.utc
    ).isoformat()

    if mytimer.past_due:
        logging.warning("The timer is past due!")

    logging.info("SharePoint timer function ran at %s", utc_timestamp)

    # Load config dynamically from Blob Storage
    blob_connection_string = os.environ["AZURE_STORAGE_CONNECTION_STRING"]
    config_client = ConfigClient(blob_connection_string)
    pipeline_config = config_client.load_config()

    graph_token = os.environ["GRAPH_ACCESS_TOKEN"]
    graph_client = GraphClient(graph_token)
    blob_service_client = BlobServiceClient.from_connection_string(blob_connection_string)

    try:
        run_ingestion(graph_client, blob_service_client, pipeline_config)
        logging.info("SharePoint ingestion completed successfully.")
    except Exception as e:
        logging.error(f"Ingestion failed: {e}")