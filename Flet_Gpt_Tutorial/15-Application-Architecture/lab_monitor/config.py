import os
from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True)
class Config:
    api_url: str
    cache_path: Path

    @classmethod
    def from_env(cls):
        return cls(os.getenv('LAB_API_URL', 'http://127.0.0.1:8000'), Path(os.getenv('LAB_CLIENT_DIR', 'data/client')) / 'inventory.json')
