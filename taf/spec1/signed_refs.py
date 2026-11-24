"""
Read the ref files of an auth repo at an auth commit (spec 1.0 §3).
"""

import dataclasses
from typing import Dict, Iterator, List, Optional, Tuple

import pygit2

from taf.constants import INFO_JSON_PATH, TARGETS_DIRECTORY_NAME
from taf.git import GitRepository
from taf.repositoriesdb import REPOSITORIES_JSON_PATH
from taf.spec1.model import (
    Finding,
    Info,
    RefFile,
    SignedRefs,
    RepoRefs,
    assemble_repo_refs,
    parse_data_repos,
    parse_info,
    parse_ref_file,
)
from taf.spec1.names import GIT_REF_PREFIX


class SignedRefsError(Exception):
    """The auth commit's signed refs can't be read: its list of data repos is unreadable."""


class SignedRefsReader:
    """
    Reads the signed refs of one auth repo. Parsed ref files are kept by path and blob id, so
    reading consecutive auth commits parses only the files that changed.
    """

    def __init__(self, auth_repo: GitRepository):
        self._repo = auth_repo.pygit_repo
        self._parsed: Dict[Tuple[str, str], Tuple[Optional[RefFile], List[Finding]]] = (
            {}
        )

    def read(self, auth_commit: str) -> Tuple[SignedRefs, List[Finding]]:
        """
        The signed refs at `auth_commit`, and the findings of parsing it, with the auth commit
        filled in. Only repos listed in repositories.json are read (§3.1).
        """
        tree = self._repo[auth_commit].peel(pygit2.Commit).tree
        findings: List[Finding] = []

        info = Info()
        info_blob = _blob(tree, INFO_JSON_PATH)
        if info_blob is not None:
            info, info_findings = parse_info(info_blob.data)
            findings.extend(info_findings)

        data_repos: Optional[Dict[str, bool]] = {}
        repositories_blob = _blob(tree, REPOSITORIES_JSON_PATH)
        if repositories_blob is not None:
            data_repos = parse_data_repos(repositories_blob.data)
        if data_repos is None or not all(_is_repo_name(n) for n in data_repos):
            raise SignedRefsError(
                f"{REPOSITORIES_JSON_PATH} at {auth_commit} doesn't list data repos"
            )

        repos: Dict[str, RepoRefs] = {}
        for repo in sorted(data_repos):
            parsed = {
                path: self._parse(path, blob)
                for path, blob in _ref_file_blobs(tree, repo)
            }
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

    def _parse(
        self, path: str, blob: pygit2.Blob
    ) -> Tuple[Optional[RefFile], List[Finding]]:
        key = (path, str(blob.id))
        if key not in self._parsed:
            self._parsed[key] = parse_ref_file(path, blob.data)
        return self._parsed[key]


def _is_repo_name(name: str) -> bool:
    return len(name.split("/")) == 2 and "" not in name.split("/")


def _object(tree: pygit2.Tree, path: str) -> Optional[pygit2.Object]:
    obj: pygit2.Object = tree
    for name in path.split("/"):
        if not isinstance(obj, pygit2.Tree):
            return None
        try:
            obj = obj[name]
        except KeyError:
            return None
    return obj


def _blob(tree: pygit2.Tree, path: str) -> Optional[pygit2.Blob]:
    obj = _object(tree, path)
    return obj if isinstance(obj, pygit2.Blob) else None


def _ref_file_blobs(tree: pygit2.Tree, repo: str) -> Iterator[Tuple[str, pygit2.Blob]]:
    """Every blob under the repo's ref directory, by target path."""
    prefix = f"{repo}/{GIT_REF_PREFIX}".rstrip("/")
    root = _object(tree, f"{TARGETS_DIRECTORY_NAME}/{prefix}")
    stack = [(prefix, root)] if isinstance(root, pygit2.Tree) else []
    while stack:
        path, obj = stack.pop()
        if isinstance(obj, pygit2.Tree):
            stack.extend((f"{path}/{e.name}", obj[e.name]) for e in obj)
        elif isinstance(obj, pygit2.Blob):
            yield path, obj
