import logging
import urllib.error
import urllib.request
from dataclasses import dataclass

from gitops_updater.hooks.hook import Hook

logger = logging.getLogger("gunicorn.error")


@dataclass
class ArgoCDApplicationRefresh(Hook):
    def __init__(self, api_url, application_name, token_path):
        self.apiUrl = api_url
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
                logger.info("ArgoCD application '%s' refreshed", self.application_name)
        except urllib.error.HTTPError as e:
            logger.error(
                "ArgoCD refresh of '%s' failed with HTTP-error %s: %s",
                self.application_name,
                e.code,
                e.read().decode("utf-8"),
            )
        except urllib.error.URLError as e:
            logger.error(
                "ArgoCD refresh of '%s' failed with connection error: %s",
                self.application_name,
                e.reason,
            )
