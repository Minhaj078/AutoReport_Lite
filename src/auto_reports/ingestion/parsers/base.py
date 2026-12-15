from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Iterator


class BaseParser(ABC):

    @abstractmethod
    def parse(self, file_path: Path) -> Iterator[dict[str, Any]]:
        """
        Read a file and yield normalized sales records.
        """
        pass
