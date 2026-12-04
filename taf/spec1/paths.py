"""
Where spec 1.0 keeps ref files, and how their paths map to git refs (spec 1.0 §3.1).

Paths are target paths: relative to the targets directory and separated by "/".
"""

import re
from enum import Enum
from typing import NamedTuple, Optional

from taf.spec1.names import (
    CURRENT_FILE_NAME,
    GIT_REF_PREFIX,
    MOVES_FILE_SUFFIX,
    REF_FILE_SUFFIX,
)

_REF_NAME_SEGMENT = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._-]*")


class FileKind(Enum):
    """A ref file's kind as far as its name decides it (spec 1.0 §3.2)."""

    REF = "ref"
    MOVES = "moves"
    CURRENT = "current"


class RefFilePath(NamedTuple):
    """
    A target path under a data repo's ref directory.

    `name` is the ref the file is about: the ref itself, the pointer a moves file belongs to,
    or None for the current pointer. It is None as well when the file name isn't valid.
    """

    repo: str
    path: str
    kind: FileKind
    name: Optional[str]


def split_ref_file_path(target_path: str) -> Optional[RefFilePath]:
    """
    Split a target path of the form `<namespace>/<repo>/refs/heads/<file>`, or return None
    for any other target path.
    """
    segments = target_path.split("/")
    if len(segments) < 5 or segments[2:4] != GIT_REF_PREFIX.split("/")[:2]:
        return None
    repo = "/".join(segments[:2])
    path = "/".join(segments[2:])
    file_name = "/".join(segments[4:])
    if file_name == CURRENT_FILE_NAME:
        return RefFilePath(repo, path, FileKind.CURRENT, None)
    if file_name.endswith(MOVES_FILE_SUFFIX):
        stem = file_name[: -len(MOVES_FILE_SUFFIX)]
        return RefFilePath(repo, path, FileKind.MOVES, _valid_name(stem))
    if file_name.endswith(REF_FILE_SUFFIX):
        stem = file_name[: -len(REF_FILE_SUFFIX)]
        return RefFilePath(repo, path, FileKind.REF, _valid_name(stem))
    return RefFilePath(repo, path, FileKind.REF, None)


def ref_file_path(repo: str, name: str) -> str:
    """Target path of the ref file of ref `name` in data repo `repo`."""
    return f"{repo}/{GIT_REF_PREFIX}{name}{REF_FILE_SUFFIX}"


def moves_file_path(repo: str, pointer: str) -> str:
    """Target path of the moves file of pointer `pointer` in data repo `repo`."""
    return f"{repo}/{GIT_REF_PREFIX}{pointer}{MOVES_FILE_SUFFIX}"


def current_file_path(repo: str) -> str:
    """Target path of the current pointer of data repo `repo`."""
    return f"{repo}/{GIT_REF_PREFIX}{CURRENT_FILE_NAME}"


def git_ref(name: str) -> str:
    """Full git ref of ref `name`."""
    return f"{GIT_REF_PREFIX}{name}"


def ref_name_from_git_ref(full_ref: str) -> Optional[str]:
    """Ref name of a full git ref such as `refs/heads/a/b`, or None if it isn't a valid one."""
    if not full_ref.startswith(GIT_REF_PREFIX):
        return None
    return _valid_name(full_ref[len(GIT_REF_PREFIX) :])


def _valid_name(name: str) -> Optional[str]:
    if ".." in name or name.endswith("."):
        return None
    if all(
        _REF_NAME_SEGMENT.fullmatch(segment) and not segment.endswith(".lock")
        for segment in name.split("/")
    ):
        return name
    return None
