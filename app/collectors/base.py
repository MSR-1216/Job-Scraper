from abc import ABC, abstractmethod

class Collector(ABC):
    name: str

    @abstractmethod
    async def fetch(self) -> list[dict]:
        raise NotImplementedError
