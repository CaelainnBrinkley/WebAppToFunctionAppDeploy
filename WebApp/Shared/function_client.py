import requests
from AzureResources.keyvault import FUNCTION_URL


def call_azure_function(file_bytes):
    try:
        response = requests.post(
            FUNCTION_URL,
            data=file_bytes,
            headers={"Content-Type": "application/pdf"}
        )
        response.raise_for_status()
        return response.json()
    except Exception as e:
        return {"error": str(e)}