from dataclasses import dataclass

from ruamel.yaml import YAML

from gitops_updater.hooks.argocd_application_refresh import ArgoCDPApplicationRefresh
from gitops_updater.hooks.hook import Hook
from gitops_updater.providers.bitbucket import BitbucketProvider
from gitops_updater.providers.github import GitHubProvider
from gitops_updater.providers.gitlab import GitLabProvider


@dataclass
class ConfigEntry:
    name: str
    path: str
    secret_path: str
    handler: str
    provider: str
    hooks: list[str]

    def valid_secret(self, secret: str) -> bool:
        with open(self.secret_path, "r") as file:
            stored_secret = file.read()
            return stored_secret == secret

    def secret(self) -> str:
        with open(self.secret_path, "r") as file:
            return file.read()


class ConfigReader:
    def find(self, filename: str, name: str) -> ConfigEntry:
        yaml = YAML()
        with open(filename, "r") as file:
            yamlfile = yaml.load(file)

            if "config" not in yamlfile:
                raise Exception("Couldn't read config: Unable to locate config section")

            for row in yamlfile["config"]:
                if row["name"] == name:
                    return ConfigEntry(
                        row["name"],
                        row["path"],
                        row["secretPath"],
                        row["handler"],
                        row["provider"],
                        list(row.get("hooks") or []),
                    )

        raise Exception(
            f"Couldn't read config: Unable to locate entry with the name '{name}'"
        )

    def find_provider(self, filename: str, name: str):
        yaml = YAML()
        with open(filename, "r") as file:
            yamlfile = yaml.load(file)
            for row in yamlfile["providers"]:
                if row["name"] == name:
                    if row["type"] == "GitHub":
                        return GitHubProvider(
                            row["tokenPath"], row["branch"], row["repository"]
                        )
                    if row["type"] == "GitLab":
                        return GitLabProvider(
                            row["url"], row["tokenPath"], row["branch"], row["project"]
                        )
                    if row["type"] == "Bitbucket":
                        return BitbucketProvider(
                            row["tokenPath"],
                            row["branch"],
                            row["repository"],
                            row.get("email"),
                        )

                    raise Exception(
                        f"Couldn't read config: Unable to resolve provider type '{row['type']}'"
                    )

        raise Exception(
            f"Couldn't read config: The provider with name '{name}' could not be found"
        )

    def find_hooks(self, filename: str, hooks: list[str]) -> list[Hook]:
        return [self.find_hook(filename, hook) for hook in hooks]

    def find_hook(self, filename: str, name: str) -> Hook:
        yaml = YAML()
        with open(filename, "r") as file:
            yamlfile = yaml.load(file)

            hooks = yamlfile.get("hooks")

            if not isinstance(hooks, list):
                raise TypeError(
                    f"Couldn't read config: 'hooks' must be a list, got {type(hooks).__name__}"
                )

            for row in hooks:
                if row["name"] == name:
                    if row["type"] == "argocd-application-refresh":
                        return ArgoCDPApplicationRefresh(
                            row["apiUrl"], row["applicationName"], row["tokenPath"]
                        )

                    raise Exception(
                        f"Couldn't read config: Unable to resolve hook type '{row['type']}'"
                    )

        raise Exception(
            f"Couldn't read config: The hook with name '{name}' could not be found"
        )
