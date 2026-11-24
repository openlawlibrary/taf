import json
from pathlib import Path
from typing import Mapping, Union

from taf.git import GitRepository
from taf.models.types import Commitish

Content = Union[bytes, dict, list]


def init_repo(path: Path) -> GitRepository:
    """An empty git repository at `path`."""
    path.mkdir(parents=True)
    repo = GitRepository(path=path)
    repo.init_repo()
    return repo


def commit_files(repo: GitRepository, files: Mapping[str, Content]) -> Commitish:
    """
    Write files, given as bytes or as JSON, commit them, and return the commit. Commits in
    the JSON are written as their hash.
    """
    for name, content in files.items():
        path = repo.path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(
            content
            if isinstance(content, bytes)
            else json.dumps(content, default=str).encode()
        )
    return repo.commit("c")
