import requests

class GraphClient:

    def __init__(self, token):
        self.headers = {"Authorization": f"Bearer {token}"}

    def get_site(self, site_url):
        response = requests.get(f"https://graph.microsoft.com/v1.0/sites/{site_url}", headers=self.headers)
        response.raise_for_status()
        return response.json()

    def list_children(self, drive_id, item_id=None):
        url = f"https://graph.microsoft.com/v1.0/drives/{drive_id}/root/children" if not item_id else \
              f"https://graph.microsoft.com/v1.0/drives/{drive_id}/items/{item_id}/children"
        response = requests.get(url, headers=self.headers)
        response.raise_for_status()
        return response.json()["value"]

    def download_file(self, drive_id, item_id):
        url = f"https://graph.microsoft.com/v1.0/drives/{drive_id}/items/{item_id}/content"
        response = requests.get(url, headers=self.headers)
        response.raise_for_status()
        return response

    def extract_metadata(self, item, full_path):
        return {
            "id": item["id"],
            "name": item["name"],
            "path": full_path,
            "size": item["size"],
            "lastModifiedDateTime": item["lastModifiedDateTime"],
            "webUrl": item["webUrl"]
        }