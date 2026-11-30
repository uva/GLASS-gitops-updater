import os.path
from dataclasses import dataclass

import jinja2

from gitops_updater.config import ConfigEntry
from gitops_updater.hooks.hook import Hook
from gitops_updater.providers.gitprovider import GitFile, GitProvider


@dataclass
class Template:
    config: ConfigEntry
    provider: GitProvider
    hooks: list[Hook]

    def handle(self, id_: int, version: str) -> dict:

        target_path = self.get_target_path(self.config.path, id_)
        target_exists = self.provider.file_exists(target_path)

        template: GitFile
        template = self.provider.get_file(self.config.path)
        content = self.apply_template(template.content(), id_, version)

        if not target_exists:
            message = f"Create {self.config.name}:{id_} with version {version}"
            self.provider.create_file(target_path, content, message)
            for hook in self.hooks:
                hook.execute()
            return {"message": "File created"}

        else:
            message = f"Update {self.config.name}:{id_} to {version}"
            file: GitFile
            file = self.provider.get_file(target_path)
            if file.content() == content:
                return {"message": "Already up-to-date"}
            else:
                self.provider.update_file(file, message, content)
                for hook in self.hooks:
                    hook.execute()
                return {"message": "Version updated"}

    def apply_template(self, content: str, id_: int, version) -> str:
        tm = jinja2.Template(content)
        return tm.render(id=id_, version=version)

    def get_target_path(self, source_path: str, id_: int) -> str:

        directory = os.path.dirname(source_path)
        filename = os.path.basename(source_path)

        filename_segments = filename.split(".")
        filename_segments[0] = f"{filename_segments[0]}-{id_}"

        return os.path.join(
            directory,
            ".".join([segment for segment in filename_segments if segment != "j2"]),
        )

    def handle_closed_pr(self, id_: int):
        target_path = self.get_target_path(self.config.path, id_)
        target_exists = self.provider.file_exists(target_path)

        if not target_exists:
            return {"message": "target not deployed"}

        file: GitFile
        file = self.provider.get_file(target_path)
        message = f"Delete {self.config.name}:{id_}"

        self.provider.delete_file(file, message)

        return {"message": "removed feature deployment"}
