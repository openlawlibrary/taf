"""
Build spec 1.0 libraries on disk for tests: an auth repo signed with the test keystore, and
data repos whose branches the ref files list.

Ref file contents are written as plain JSON, like the spec's examples, so a test reads as the
library it builds.
"""

import json
from itertools import count
from pathlib import Path
from typing import Dict, Iterable, Optional, Union

from taf.api.targets import register_target_files
from taf.constants import DEFAULT_RSA_SIGNATURE_SCHEME as SCHEME
from taf.tests.conftest import KEYSTORE_PATH, create_authentication_repository
from taf.models.types import Commitish
from taf.tests.test_spec1.conftest import commit_files, init_repo
from taf.yubikey.yubikey_manager import PinManager

NAMESPACE = "ns"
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

Json = Union[dict, list]


class DataRepo:
    """A data repo whose commits are made one per call, on the branch asked for."""

    _contents = count()

    def __init__(self, path: Path):
        self.path = path
        self.git = init_repo(path)

    def commit(self, branch: str, start: Optional[str] = None) -> str:
        """
        Commit on `branch` and return the commit. A new branch starts at `start`, or has
        no parent if `start` is None.
        """
        if self.head(branch) is not None:
            self.git.checkout_branch(branch)
        elif start is not None:
            self.git.create_branch(branch, Commitish.from_hash(start))
            self.git.checkout_branch(branch)
        else:
            self.git.checkout_orphan_branch(branch)
        return commit_files(self.git, {"content": str(next(self._contents)).encode()})

    def set_ref(self, branch: str, target: str) -> None:
        repo = self.git.pygit_repo
        repo.branches.local.create(branch, repo[target], force=True)

    def head(self, branch: str) -> Optional[str]:
        found = self.git.pygit_repo.branches.local.get(branch)
        return str(found.target) if found is not None else None


class Library:
    """
    An auth repo `ns/auth` and its data repos under `root`. The first auth commit
    creates the repo and the second adds info.json, repositories.json and mirrors.json.
    Each `land` signs the target files written since the last one and commits them.
    """

    def __init__(
        self,
        root: Path,
        pin_manager: PinManager,
        repos: Iterable[str],
    ):
        self.root = root
        self.namespace = NAMESPACE
        self.pin_manager = pin_manager
        self.auth_path = root / NAMESPACE / "auth"
        self.data: Dict[str, DataRepo] = {
            name: DataRepo(root / NAMESPACE / name) for name in repos
        }
        self.auth = create_authentication_repository(
            root, pin_manager, f"{NAMESPACE}/auth", ROLES
        )
        self.write(
            "protected/info.json",
            {"namespace": NAMESPACE, "name": "auth", "taf-spec-version": "1.0"},
        )
        self.write(
            "repositories.json",
            {"repositories": {self.repo(name): {} for name in self.data}},
        )
        self.write(
            "mirrors.json",
            {"mirrors": [f"{root.as_posix()}/{{org_name}}/{{repo_name}}"]},
        )
        self.land()

    def repo(self, name: str) -> str:
        """Full name of data repo `name`."""
        return f"{self.namespace}/{name}"

    def write(self, target_path: str, content: Json) -> None:
        """Write a target file, given by its path under targets/, as JSON."""
        path = self.auth_path / "targets" / target_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(content, indent=2))

    def land(self) -> str:
        """Sign the target files changed since the last auth commit, commit, and return it."""
        register_target_files(
            str(self.auth_path),
            self.pin_manager,
            str(KEYSTORE_PATH),
            commit=True,
            push=False,
        )
        return str(self.auth.pygit_repo.head.target)
