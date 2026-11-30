import urllib.request
from dataclasses import dataclass

from gitops_updater.hooks.hook import Hook


@dataclass
class ArgoCDProjectRefresh(Hook):
    def __init__(self, apiUrl, application_name, token_path):
        self.apiUrl = apiUrl
        self.application_name = application_name
        self.token_path = token_path

    def execute(self):

        url = f"{self.apiUrl}/applications/{self.application_name}?refresh=normal"
        with open(self.token_path, "r") as file:
            argocd_token = file.read()

        req = urllib.request.Request(
            url,
            headers={
                "Authorization": f"Bearer {argocd_token}",
                "Content-Type": "application/json",
            },
        )

        try:
            with urllib.request.urlopen(req, timeout=10):
                pass
        except urllib.error.HTTPError as e:
            print(f"HTTP-error {e.code}: {e.read().decode('utf-8')}")
        except urllib.error.URLError as e:
            print(f"Connection error: {e.reason}")
