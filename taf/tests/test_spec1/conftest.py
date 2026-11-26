import json
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Dict, List, Mapping, Union

import pytest

from taf.git import GitRepository
from taf.spec1.paths import current_file_path, moves_file_path, ref_file_path

if TYPE_CHECKING:
    from taf.tests.test_spec1.builders import Library

Content = Union[bytes, dict, list]


def init_repo(path: Path) -> GitRepository:
    """An empty git repository at `path`."""
    path.mkdir(parents=True)
    repo = GitRepository(path=path)
    repo.init_repo()
    return repo


def commit_files(repo: GitRepository, files: Mapping[str, Content]) -> str:
    """Write files, given as bytes or as JSON, commit them, and return the commit."""
    for name, content in files.items():
        path = repo.path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(
            content if isinstance(content, bytes) else json.dumps(content).encode()
        )
    return repo.commit("c").hash


@dataclass
class Example:
    """The example library, its auth commits after the first, and its data commits by name."""

    library: "Library"
    auth_commits: List[str]
    commits: Dict[str, str]


@pytest.fixture(scope="session")
def example_library(tmp_path_factory, pin_manager) -> Example:
    """
    A valid library in three auth commits. `site` has two builds and a pointer with a
    current pointer, and `source` has a list ref:

    1. builds/1 lists d1 and d2, release/1 follows it from d1 and moves there.
    2. builds/2 forks at d1 with d3, and release/1 re-targets to it from d3.
    3. release/1 moves to d3.
    """
    from taf.tests.test_spec1.builders import Library

    library = Library(
        tmp_path_factory.mktemp("example"),
        pin_manager,
        ["site", "source"],
    )
    site, source = library.data["site"], library.data["source"]
    site_repo, source_repo = library.repo("site"), library.repo("source")

    x1 = source.commit("main")
    d1 = site.commit("builds/1")
    d2 = site.commit("builds/1")
    d3 = site.commit("builds/2", start=d1)
    site.set_ref("release/1", d3)

    builds_1 = {"commit": d1, "publish-date": "2026-01-05"}
    move_1 = {"commit": d1, "moved-at": "2026-01-05T06:00:00Z"}
    target_1 = {"target": "refs/heads/builds/1", "commit": d1}
    library.write(
        ref_file_path(source_repo, "main"),
        [{"commit": x1, "publish-date": "2026-01-05"}],
    )
    library.write(
        ref_file_path(site_repo, "builds/1"),
        {"entries": [builds_1, {"commit": d2, "publish-date": "2026-02-01"}]},
    )
    library.write(
        ref_file_path(site_repo, "release/1"), {"type": "sym", "entries": [target_1]}
    )
    library.write(moves_file_path(site_repo, "release/1"), {"moves": [move_1]})
    library.write(
        current_file_path(site_repo),
        {"type": "sym", "entries": [{"target": "refs/heads/release/1", "commit": d1}]},
    )
    first = library.land()

    library.write(
        ref_file_path(site_repo, "builds/2"),
        {
            "fork": {
                "from": "refs/heads/builds/1",
                "commit-from": d1,
                "parent-tip": d2,
            },
            "entries": [{"commit": d3, "publish-date": "2026-02-01"}],
        },
    )
    library.write(
        ref_file_path(site_repo, "release/1"),
        {
            "type": "sym",
            "entries": [target_1, {"target": "refs/heads/builds/2", "commit": d3}],
        },
    )
    second = library.land()

    library.write(
        moves_file_path(site_repo, "release/1"),
        {"moves": [move_1, {"commit": d3, "moved-at": "2026-02-01T06:00:00Z"}]},
    )
    third = library.land()

    return Example(
        library, [first, second, third], {"x1": x1, "d1": d1, "d2": d2, "d3": d3}
    )
