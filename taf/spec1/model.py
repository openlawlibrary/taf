"""
Ref files of spec 1.0 as data (spec 1.0 §3), and the findings of parsing them.

Parsing never raises on bad input: every problem with a ref file is a `ref.schema` finding,
and the file is left out of the result.
"""

import datetime
import json
import re
from dataclasses import dataclass, field
from typing import (
    Any,
    Dict,
    FrozenSet,
    Iterable,
    List,
    Mapping,
    Optional,
    Tuple,
    Union,
)

from taf.spec1.names import (
    ALLOW_UNAUTHENTICATED,
    COMMIT,
    CUSTOM,
    ENTRIES,
    FORK,
    FORK_COMMIT_FROM,
    FORK_FROM,
    FORK_PARENT_TIP,
    FROZEN_AT,
    MOVED_AT,
    MOVES,
    POINTER_TYPE,
    PUBLISH_DATE,
    REPOSITORIES,
    SPEC_VERSION,
    TARGET,
    TYPE,
)
from taf.spec1.paths import (
    FileKind,
    git_ref,
    ref_name_from_git_ref,
    split_ref_file_path,
)
from taf.spec1.spec import SpecVersion, parse_spec_version

REF_SCHEMA = "ref.schema"
SPEC_VERSION_CHECK = "spec.version"

_COMMIT = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_TIMESTAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")


@dataclass(frozen=True)
class Finding:
    """
    A failed check. `repo` is None for findings about the auth repo itself, `ref` is a path
    relative to the data repo, and `auth_commit` is None until the reader that found it
    knows which auth commit it is about.
    """

    check: str
    repo: Optional[str]
    ref: Optional[str]
    auth_commit: Optional[str]
    message: str


@dataclass(frozen=True)
class Entry:
    """A listed data repo commit. `extra` holds every other field, untouched (§3.3)."""

    commit: str
    publish_date: Optional[datetime.date] = None
    extra: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Fork:
    """Where a branch ref was started from (§3.5). `from_ref` is a ref name."""

    from_ref: str
    commit_from: str
    parent_tip: str


@dataclass(frozen=True)
class ListRef:
    """A list ref (§3.4)."""

    entries: Tuple[Entry, ...]


@dataclass(frozen=True)
class BranchRef:
    """A branch ref (§3.5). `header` holds the fields other than the entries and the fork."""

    entries: Tuple[Entry, ...]
    fork: Optional[Fork] = None
    header: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PointerTarget:
    """A pointer entry that follows ref `ref` from `commit` on (§3.6)."""

    ref: str
    commit: str


@dataclass(frozen=True)
class Frozen:
    """A pointer's `frozen-at` entry (§3.6)."""

    commit: str


@dataclass(frozen=True)
class PointerRef:
    """A pointer (§3.6). The first entry is a target."""

    entries: Tuple[Union[PointerTarget, Frozen], ...]

    @property
    def targets(self) -> Tuple[PointerTarget, ...]:
        return tuple(e for e in self.entries if isinstance(e, PointerTarget))


@dataclass(frozen=True)
class CurrentRef:
    """A data repo's current pointer (§3.7). Its targets are pointers."""

    entries: Tuple[PointerTarget, ...]


@dataclass(frozen=True)
class Move:
    """A pointer move to `commit` at `moved_at`, in UTC (§3.6)."""

    commit: str
    moved_at: datetime.datetime


@dataclass(frozen=True)
class MovesRef:
    """A pointer's moves file (§3.6)."""

    moves: Tuple[Move, ...]


RefFile = Union[ListRef, BranchRef, PointerRef, CurrentRef, MovesRef]


@dataclass(frozen=True)
class RepoRefs:
    """
    The valid ref files of one data repo. `refs` maps ref names to branch refs, list refs
    and pointers, and `moves` maps pointer names to their moves files.
    """

    refs: Mapping[str, Union[ListRef, BranchRef, PointerRef]] = field(
        default_factory=dict
    )
    moves: Mapping[str, MovesRef] = field(default_factory=dict)
    current: Optional[CurrentRef] = None


@dataclass(frozen=True)
class Info:
    """The auth repo's protected/info.json."""

    spec_version: Optional[SpecVersion] = None


@dataclass(frozen=True)
class SignedRefs:
    """
    Every ref file at one auth commit, by data repo name, and the data repos that allow
    unauthenticated commits at that auth commit.
    """

    auth_commit: str
    info: Info
    repos: Mapping[str, RepoRefs]
    allow_unauthenticated: FrozenSet[str] = frozenset()


class _SchemaError(Exception):
    pass


def parse_ref_file(path: str, data: bytes) -> Tuple[Optional[RefFile], List[Finding]]:
    """
    Parse one ref file. `path` is its target path, which must be under a data repo's
    `refs/heads/`. Returns the ref file, or None and a `ref.schema` finding.
    """
    ref_path = split_ref_file_path(path)
    if ref_path is None:
        raise ValueError(f"{path} is not a ref file path")

    def finding(message: str) -> List[Finding]:
        return [Finding(REF_SCHEMA, ref_path.repo, ref_path.path, None, message)]

    if ref_path.kind != FileKind.CURRENT and ref_path.name is None:
        return None, finding("the file name isn't a valid ref name")
    try:
        content = _load_json(data)
        ref_file: RefFile
        if ref_path.kind == FileKind.MOVES:
            ref_file = _moves(content)
        elif ref_path.kind == FileKind.CURRENT:
            ref_file = _current(content)
        elif isinstance(content, list):
            ref_file = ListRef(_entries(content))
        elif isinstance(content, dict) and content.get(TYPE) == POINTER_TYPE:
            ref_file = _pointer(content)
        elif isinstance(content, dict):
            ref_file = _branch(content)
        else:
            raise _SchemaError("a ref file is a JSON array or object")
    except _SchemaError as e:
        return None, finding(str(e))
    return ref_file, []


def parse_repo_ref_files(
    repo: str, files: Mapping[str, bytes]
) -> Tuple[RepoRefs, List[Finding]]:
    """
    Parse every ref file of data repo `repo`, given as {target path: content}, with
    `assemble_repo_refs`.
    """
    return assemble_repo_refs(
        repo, {path: parse_ref_file(path, data) for path, data in files.items()}
    )


def assemble_repo_refs(
    repo: str, parsed: Mapping[str, Tuple[Optional[RefFile], List[Finding]]]
) -> Tuple[RepoRefs, List[Finding]]:
    """
    Put together the ref files of data repo `repo`, given as {target path: the result of
    `parse_ref_file`}, and check the rules that span files: no ref is under another ref, and
    a moves file needs its pointer (§3.1, §3.6).
    """
    findings: List[Finding] = []
    refs: Dict[str, Union[ListRef, BranchRef, PointerRef]] = {}
    moves: Dict[str, MovesRef] = {}
    current: Optional[CurrentRef] = None
    file_paths: Dict[Tuple[FileKind, Optional[str]], str] = {}
    for path in sorted(parsed):
        ref_path = split_ref_file_path(path)
        if ref_path is None or ref_path.repo != repo:
            raise ValueError(f"{path} is not a ref file path of {repo}")
        ref_file, file_findings = parsed[path]
        findings.extend(file_findings)
        file_paths[ref_path.kind, ref_path.name] = ref_path.path
        if isinstance(ref_file, CurrentRef):
            current = ref_file
        elif ref_path.name is None:
            continue
        elif isinstance(ref_file, MovesRef):
            moves[ref_path.name] = ref_file
        elif ref_file is not None:
            refs[ref_path.name] = ref_file

    for name, parent in _under_another(refs).items():
        del refs[name]
        message = f"{git_ref(name)} is under {git_ref(parent)}, and git can't hold both"
        findings.append(
            Finding(REF_SCHEMA, repo, file_paths[FileKind.REF, name], None, message)
        )

    for pointer in [
        name for name in moves if not isinstance(refs.get(name), PointerRef)
    ]:
        del moves[pointer]
        if pointer not in refs and (FileKind.REF, pointer) in file_paths:
            continue
        findings.append(
            Finding(
                REF_SCHEMA,
                repo,
                file_paths[FileKind.MOVES, pointer],
                None,
                f"moves file without a pointer {pointer}",
            )
        )
    return RepoRefs(refs, moves, current), findings


def _under_another(names: Iterable[str]) -> Dict[str, str]:
    """Each of `names` that is under another of them, such as `a/b` under `a`, with that one."""
    known = set(names)
    nested = {}
    for name in sorted(known):
        segments = name.split("/")
        parents = ["/".join(segments[:i]) for i in range(1, len(segments))]
        parent = next((p for p in parents if p in known), None)
        if parent is not None:
            nested[name] = parent
    return nested


def parse_info(data: bytes) -> Tuple[Info, List[Finding]]:
    """
    Parse protected/info.json. A missing version is the legacy layout; a version that isn't
    `MAJOR.MINOR` is a `spec.version` finding (§2).
    """

    def finding(message: str) -> List[Finding]:
        return [Finding(SPEC_VERSION_CHECK, None, None, None, message)]

    try:
        content = _load_json(data)
    except _SchemaError as e:
        return Info(), finding(f"info.json: {e}")
    if not isinstance(content, dict):
        return Info(), finding("info.json isn't a JSON object")
    if SPEC_VERSION not in content:
        return Info(), []
    version = parse_spec_version(content[SPEC_VERSION])
    if version is None:
        return Info(), finding(
            f"{SPEC_VERSION} {content[SPEC_VERSION]!r} isn't MAJOR.MINOR"
        )
    return Info(version), []


def parse_data_repos(data: bytes) -> Optional[Dict[str, bool]]:
    """
    The data repos listed in repositories.json, each with whether it allows
    unauthenticated commits (§3.1, §5). None if the file doesn't have that shape.
    """
    try:
        content = _load_json(data)
    except _SchemaError:
        return None
    repos = content.get(REPOSITORIES) if isinstance(content, dict) else None
    if not isinstance(repos, dict):
        return None
    data_repos = {}
    for name, repo in repos.items():
        custom = repo.get(CUSTOM, {}) if isinstance(repo, dict) else None
        allow = (
            custom.get(ALLOW_UNAUTHENTICATED, False)
            if isinstance(custom, dict)
            else None
        )
        if not isinstance(allow, bool):
            return None
        data_repos[name] = allow
    return data_repos


def _load_json(data: bytes) -> Any:
    def no_duplicate_keys(pairs: List[Tuple[str, Any]]) -> Dict[str, Any]:
        keys = [key for key, _ in pairs]
        if len(set(keys)) != len(keys):
            raise _SchemaError("a JSON object has a duplicate key")
        return dict(pairs)

    def no_constants(name: str) -> Any:
        raise _SchemaError(f"{name} isn't JSON")

    try:
        return json.loads(
            data.decode("utf-8"),
            object_pairs_hook=no_duplicate_keys,
            parse_constant=no_constants,
        )
    except UnicodeDecodeError:
        raise _SchemaError("the file isn't UTF-8")
    except json.JSONDecodeError as e:
        raise _SchemaError(f"the file isn't JSON: {e}")
    except RecursionError:
        raise _SchemaError("the file nests too deeply")


def _object(value: Any, what: str, keys: Optional[set] = None) -> Dict[str, Any]:
    if not isinstance(value, dict):
        raise _SchemaError(f"{what} is a JSON object")
    if keys is not None and set(value) != keys:
        raise _SchemaError(f"{what} has exactly the fields {', '.join(sorted(keys))}")
    return value


def _array(value: Any, what: str) -> List[Any]:
    if not isinstance(value, list) or not value:
        raise _SchemaError(f"{what} is a non-empty JSON array")
    return value


def _commit(value: Any, name: str) -> str:
    if not isinstance(value, str) or not _COMMIT.fullmatch(value):
        raise _SchemaError(f"{name} is a lowercase hex object id")
    return value


def _ref(value: Any, name: str) -> str:
    ref = ref_name_from_git_ref(value) if isinstance(value, str) else None
    if ref is None:
        raise _SchemaError(f"{name} is a ref of the form refs/heads/<name>")
    return ref


def _date(value: Any, name: str) -> datetime.date:
    try:
        if isinstance(value, str) and _DATE.fullmatch(value):
            return datetime.date.fromisoformat(value)
    except ValueError:
        pass
    raise _SchemaError(f"{name} is a date written YYYY-MM-DD")


def _timestamp(value: Any, name: str) -> datetime.datetime:
    try:
        if isinstance(value, str) and _TIMESTAMP.fullmatch(value):
            return datetime.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(
                tzinfo=datetime.timezone.utc
            )
    except ValueError:
        pass
    raise _SchemaError(f"{name} is a UTC time written YYYY-MM-DDTHH:MM:SSZ")


def _entries(value: Any) -> Tuple[Entry, ...]:
    return tuple(_entry(item) for item in _array(value, ENTRIES))


def _entry(value: Any) -> Entry:
    entry = _object(value, "an entry")
    publish_date = None
    if PUBLISH_DATE in entry:
        publish_date = _date(entry[PUBLISH_DATE], PUBLISH_DATE)
    extra = {k: v for k, v in entry.items() if k not in (COMMIT, PUBLISH_DATE)}
    return Entry(_commit(entry.get(COMMIT), COMMIT), publish_date, extra)


def _branch(content: Dict[str, Any]) -> BranchRef:
    if ENTRIES not in content:
        raise _SchemaError(f"a branch ref has {ENTRIES}")
    fork = None
    if FORK in content:
        fields = _object(
            content[FORK], FORK, {FORK_FROM, FORK_COMMIT_FROM, FORK_PARENT_TIP}
        )
        fork = Fork(
            _ref(fields[FORK_FROM], f"{FORK}.{FORK_FROM}"),
            _commit(fields[FORK_COMMIT_FROM], f"{FORK}.{FORK_COMMIT_FROM}"),
            _commit(fields[FORK_PARENT_TIP], f"{FORK}.{FORK_PARENT_TIP}"),
        )
    header = {k: v for k, v in content.items() if k not in (ENTRIES, FORK)}
    return BranchRef(_entries(content[ENTRIES]), fork, header)


def _target(value: Any) -> PointerTarget:
    target = _object(value, "a target entry", {TARGET, COMMIT})
    return PointerTarget(_ref(target[TARGET], TARGET), _commit(target[COMMIT], COMMIT))


def _pointer(content: Dict[str, Any]) -> PointerRef:
    _object(content, "a pointer", {TYPE, ENTRIES})
    entries: List[Union[PointerTarget, Frozen]] = []
    for item in _array(content[ENTRIES], ENTRIES):
        if isinstance(item, dict) and FROZEN_AT in item:
            frozen = _object(item, f"a {FROZEN_AT} entry", {FROZEN_AT})
            entries.append(Frozen(_commit(frozen[FROZEN_AT], FROZEN_AT)))
        else:
            entries.append(_target(item))
    if not isinstance(entries[0], PointerTarget):
        raise _SchemaError("a pointer's first entry is a target")
    return PointerRef(tuple(entries))


def _current(content: Any) -> CurrentRef:
    _object(content, "a current pointer", {TYPE, ENTRIES})
    if content[TYPE] != POINTER_TYPE:
        raise _SchemaError(f"a current pointer's {TYPE} is {POINTER_TYPE}")
    return CurrentRef(
        tuple(_target(item) for item in _array(content[ENTRIES], ENTRIES))
    )


def _moves(content: Any) -> MovesRef:
    _object(content, "a moves file", {MOVES})
    moves = []
    for item in _array(content[MOVES], MOVES):
        move = _object(item, "a move", {COMMIT, MOVED_AT})
        moves.append(
            Move(_commit(move[COMMIT], COMMIT), _timestamp(move[MOVED_AT], MOVED_AT))
        )
    return MovesRef(tuple(moves))
