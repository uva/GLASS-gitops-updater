from abc import ABC, abstractmethod


class Hook(ABC):
    @abstractmethod
    def execute(self):
        pass
