"""
Read the ref files of an auth repo at an auth commit (spec 1.0 §3).
"""

import dataclasses
import json
from pathlib import Path
from typing import Any, Dict, Iterator, List, Mapping, Optional, Tuple, cast

from taf.auth_repo import AuthenticationRepository
from taf.constants import TARGETS_DIRECTORY_NAME
from taf.exceptions import GitError, InvalidOrMissingMetadataError
from taf.git import is_repo_name_valid
from taf.models.types import Commitish
from taf.repositoriesdb import (
    REPOSITORIES_JSON_PATH,
    get_repository_custom_at,
    load_repositories_json,
)
from taf.spec1.model import (
    SPEC_VERSION_CHECK,
    Finding,
    Info,
    RefFile,
    SignedRefs,
    RepoRefs,
    assemble_repo_refs,
    parse_info,
    parse_ref_file,
)
from taf.spec1.names import ALLOW_UNAUTHENTICATED, CUSTOM, GIT_REF_PREFIX, REPOSITORIES
from taf.spec1.paths import split_ref_file_path


class SignedRefsError(Exception):
    """The auth commit's signed refs can't be read: its list of data repos is unreadable."""


class SignedRefsReader:
    """
    Reads the signed refs of one auth repo. It trusts every file of the auth commit, so it
    must only be given auth commits that TUF has already validated. Parsed ref files are kept
    by path and blob id, so reading consecutive auth commits parses only the files that
    changed.
    """

    def __init__(self, auth_repo: AuthenticationRepository):
        self._auth_repo = auth_repo
        self._parsed: Dict[Tuple[str, str], Tuple[Optional[RefFile], List[Finding]]] = (
            {}
        )

    def read(self, auth_commit: Commitish) -> Tuple[SignedRefs, List[Finding]]:
        """
        The signed refs at `auth_commit`, and the findings of parsing it, with the auth commit
        filled in. Only repos listed in repositories.json are read (§3.1).
        """
        info, findings = self._read_info(auth_commit)
        data_repos = self._read_data_repos(auth_commit, info)

        repos: Dict[str, RepoRefs] = {}
        for repo in sorted(data_repos):
            parsed = dict(self._parse_ref_files(auth_commit, repo))
            repos[repo], repo_findings = assemble_repo_refs(repo, parsed)
            findings.extend(repo_findings)

        signed_refs = SignedRefs(
            auth_commit,
            info,
            repos,
            frozenset(name for name, allow in data_repos.items() if allow),
        )
        return signed_refs, [
            dataclasses.replace(finding, auth_commit=auth_commit)
            for finding in findings
        ]

    def _read_info(self, auth_commit: Commitish) -> Tuple[Info, List[Finding]]:
        try:
            content = self._auth_repo.get_info_json(auth_commit, safely=False)
        except GitError:
            return Info(), []
        except json.JSONDecodeError as e:
            message = f"info.json isn't JSON: {e}"
            return Info(), [Finding(SPEC_VERSION_CHECK, None, None, None, message)]
        return parse_info(content)

    def _read_data_repos(self, auth_commit: Commitish, info: Info) -> Dict[str, bool]:
        """
        The listed data repos, each with whether it allows unauthenticated commits. Before
        1.0, a legacy target file's own custom data takes precedence (§5).
        """
        unreadable = SignedRefsError(
            f"{REPOSITORIES_JSON_PATH} at {auth_commit} doesn't list data repos"
        )
        try:
            content = load_repositories_json(self._auth_repo, auth_commit)
        except InvalidOrMissingMetadataError:
            raise unreadable
        if content is None:
            return {}
        repositories = content.get(REPOSITORIES) if isinstance(content, dict) else None
        if not isinstance(repositories, dict) or not all(
            is_repo_name_valid(name) and isinstance(data, dict)
            for name, data in repositories.items()
        ):
            raise unreadable
        data_repos = {}
        for name in repositories:
            target_custom = None
            if info.spec_version is None:
                target_custom = _custom(self._auth_repo.get_target(name, auth_commit))
            custom = get_repository_custom_at(
                self._auth_repo, name, auth_commit, target_custom
            )
            allow = (
                custom.get(ALLOW_UNAUTHENTICATED, False)
                if isinstance(custom, dict)
                else None
            )
            if not isinstance(allow, bool):
                raise unreadable
            data_repos[name] = allow
        return data_repos

    def _parse_ref_files(
        self, auth_commit: Commitish, repo: str
    ) -> Iterator[Tuple[str, Tuple[Optional[RefFile], List[Finding]]]]:
        """Every ref file of the repo, by target path, parsed."""
        directory = f"{repo}/{GIT_REF_PREFIX}".rstrip("/")
        try:
            names = self._auth_repo.list_files_at_revision(
                auth_commit, f"{TARGETS_DIRECTORY_NAME}/{directory}"
            )
        except GitError:
            return
        for name in names:
            path = f"{directory}/{Path(name).as_posix()}"
            if split_ref_file_path(path) is None:
                continue
            blob_id, data = cast(
                Tuple[str, bytes],
                self._auth_repo.get_file(
                    auth_commit,
                    f"{TARGETS_DIRECTORY_NAME}/{path}",
                    raw=True,
                    with_id=True,
                ),
            )
            key = (path, blob_id)
            if key not in self._parsed:
                self._parsed[key] = parse_ref_file(path, data)
            yield path, self._parsed[key]


def _custom(target: Optional[Mapping[str, Any]]) -> Optional[Dict[str, Any]]:
    custom = target.get(CUSTOM) if isinstance(target, dict) else None
    return custom if isinstance(custom, dict) else None
