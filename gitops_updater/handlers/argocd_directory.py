from dataclasses import dataclass

import semver

from gitops_updater.config import ConfigEntry
from gitops_updater.handlers.argocd import ArgoCDYamlFile
from gitops_updater.hooks.hook import Hook
from gitops_updater.providers.gitprovider import GitFile, GitProvider


@dataclass
class ArgoCDDirectory:
    config: ConfigEntry
    provider: GitProvider
    hooks: list[Hook]

    def handle(self, application: str, version: str) -> dict:

        file: GitFile
        file = self.provider.get_file(f"{self.config.path}/{application}.yaml")

        yaml_file = ArgoCDYamlFile(file.content(), application)
        current_version = yaml_file.current_version()
        target_version = semver.VersionInfo.parse(version)

        if target_version == current_version:
            return {"message": "Already up-to-date"}

        updated_content = yaml_file.update(version)
        message = f"Update {self.config.name}:{application} to {target_version}"
        self.provider.update_file(file, message, updated_content)

        for hook in self.hooks:
            hook.execute()

        return {
            "message": "updated successfully",
            "old_version": str(current_version),
            "new_version": version,
        }
