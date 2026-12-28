import json
from dataclasses import dataclass
from itertools import count
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Union

import pytest

from taf.api.targets import register_target_files
from taf.auth_repo import AuthenticationRepository
from taf.constants import DEFAULT_RSA_SIGNATURE_SCHEME as SCHEME
from taf.git import GitRepository
from taf.models.types import Commitish
from taf.spec1.paths import current_file_path, moves_file_path, ref_file_path
from taf.tests.conftest import KEYSTORE_PATH, create_authentication_repository
from taf.yubikey.yubikey_manager import PinManager

Content = Union[bytes, dict, list]

AUTH_REPO_NAME = "ns/auth"
SITE, SOURCE = "ns/site", "ns/source"
REF_ROLE = "delegated_role1"
ROLES = {
    "roles": {
        "root": {"number": 3, "threshold": 1, "scheme": SCHEME},
        "targets": {
            "number": 1,
            "threshold": 1,
            "scheme": SCHEME,
            "delegations": {
                REF_ROLE: {
                    "paths": ["*/*/refs/heads/*", "*/*/refs/heads/*/*"],
                    "scheme": SCHEME,
                }
            },
        },
        "snapshot": {"scheme": SCHEME},
        "timestamp": {"scheme": SCHEME},
    }
}

_contents = count()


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


def create_auth_repo(
    library_dir: Path,
    pin_manager: PinManager,
    data_repos: Mapping[str, dict],
    name: str = AUTH_REPO_NAME,
    roles: dict = ROLES,
    spec_version: Optional[str] = None,
) -> AuthenticationRepository:
    """
    An auth repo signed with the test keystore. Its second auth commit adds info.json,
    repositories.json listing `data_repos` with their custom data, and mirrors.json.
    info.json declares `spec_version` if one is given, or no version: the pre-1.0 layout.
    """
    auth_repo = create_authentication_repository(library_dir, pin_manager, name, roles)
    namespace, repo_name = name.split("/")
    info = {"namespace": namespace, "name": repo_name}
    if spec_version is not None:
        info["taf-spec-version"] = spec_version
    write_target_file(auth_repo, "protected/info.json", info)
    repositories = {
        repo: {"custom": custom} if custom else {}
        for repo, custom in data_repos.items()
    }
    write_target_file(auth_repo, "repositories.json", {"repositories": repositories})
    mirror = f"{library_dir.as_posix()}/{{org_name}}/{{repo_name}}"
    write_target_file(auth_repo, "mirrors.json", {"mirrors": [mirror]})
    commit_target_files(auth_repo)
    return auth_repo


def write_target_file(
    auth_repo: AuthenticationRepository, target_path: str, content: Content
) -> None:
    """Write a target file, given by its path under targets/, as JSON."""
    path = auth_repo.path / "targets" / target_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(content, indent=2, default=str))


def commit_target_files(auth_repo: AuthenticationRepository) -> Commitish:
    """Sign the target files changed since the last auth commit, commit them, and return it."""
    register_target_files(
        str(auth_repo.path),
        auth_repo.pin_manager,
        str(KEYSTORE_PATH),
        commit=True,
        push=False,
    )
    head = auth_repo.head_commit()
    if head is None:
        raise ValueError(f"{auth_repo.name} has no commit")
    return head


def create_data_repo(library_dir: Path, name: str) -> GitRepository:
    """An empty data repo `name` under `library_dir`."""
    return init_repo(library_dir / name)


def commit_on_branch(
    repo: GitRepository, branch: str, start: Optional[Commitish] = None
) -> Commitish:
    """
    Commit a new file content on `branch` and return the commit. A new branch starts at
    `start`, or has no parent if `start` is None.
    """
    if repo.branch_exists(branch, include_remotes=False):
        repo.checkout_branch(branch)
    elif start is not None:
        repo.create_branch(branch, start)
        repo.checkout_branch(branch)
    else:
        repo.checkout_orphan_branch(branch)
    return commit_files(repo, {"content": str(next(_contents)).encode()})


@dataclass
class Example:
    """The example repos, the auth commits after the first, and data commits by name."""

    auth_repo: AuthenticationRepository
    library_dir: Path
    auth_commits: List[Commitish]
    commits: Dict[str, Commitish]


@pytest.fixture(scope="session")
def example_repos(tmp_path_factory, pin_manager) -> Example:
    """
    A valid spec 1.0 auth repo in three auth commits after its setup. `ns/site` has two
    builds and a pointer with a current pointer, and `ns/source` has a list ref:

    1. builds/1 lists d1 and d2, release/1 follows it from d1 and moves there.
    2. builds/2 forks at d1 with d3, and release/1 re-targets to it from d3.
    3. release/1 moves to d3.
    """
    library_dir = tmp_path_factory.mktemp("example")
    site = create_data_repo(library_dir, SITE)
    source = create_data_repo(library_dir, SOURCE)
    auth_repo = create_auth_repo(
        library_dir, pin_manager, {SITE: {}, SOURCE: {}}, spec_version="1.0"
    )

    x1 = commit_on_branch(source, "main")
    d1 = commit_on_branch(site, "builds/1")
    d2 = commit_on_branch(site, "builds/1")
    d3 = commit_on_branch(site, "builds/2", start=d1)
    site.create_branch("release/1", d3)

    builds_1 = {"commit": d1, "publish-date": "2026-01-05"}
    move_1 = {"commit": d1, "moved-at": "2026-01-05T06:00:00Z"}
    target_1 = {"target": "refs/heads/builds/1", "commit": d1}
    write_target_file(
        auth_repo,
        ref_file_path(SOURCE, "main"),
        [{"commit": x1, "publish-date": "2026-01-05"}],
    )
    write_target_file(
        auth_repo,
        ref_file_path(SITE, "builds/1"),
        {"entries": [builds_1, {"commit": d2, "publish-date": "2026-02-01"}]},
    )
    write_target_file(
        auth_repo,
        ref_file_path(SITE, "release/1"),
        {"type": "sym", "entries": [target_1]},
    )
    write_target_file(
        auth_repo, moves_file_path(SITE, "release/1"), {"moves": [move_1]}
    )
    write_target_file(
        auth_repo,
        current_file_path(SITE),
        {"type": "sym", "entries": [{"target": "refs/heads/release/1", "commit": d1}]},
    )
    first = commit_target_files(auth_repo)

    write_target_file(
        auth_repo,
        ref_file_path(SITE, "builds/2"),
        {
            "fork": {
                "from": "refs/heads/builds/1",
                "commit-from": d1,
                "parent-tip": d2,
            },
            "entries": [{"commit": d3, "publish-date": "2026-02-01"}],
        },
    )
    write_target_file(
        auth_repo,
        ref_file_path(SITE, "release/1"),
        {
            "type": "sym",
            "entries": [target_1, {"target": "refs/heads/builds/2", "commit": d3}],
        },
    )
    second = commit_target_files(auth_repo)

    write_target_file(
        auth_repo,
        moves_file_path(SITE, "release/1"),
        {"moves": [move_1, {"commit": d3, "moved-at": "2026-02-01T06:00:00Z"}]},
    )
    third = commit_target_files(auth_repo)

    return Example(
        auth_repo,
        library_dir,
        [first, second, third],
        {"x1": x1, "d1": d1, "d2": d2, "d3": d3},
    )
