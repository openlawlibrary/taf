import datetime
import json
from typing import Any, Dict

import pytest

from taf.spec1.model import (
    BranchRef,
    CurrentRef,
    Entry,
    Fork,
    Frozen,
    Info,
    ListRef,
    Move,
    MovesRef,
    PointerRef,
    PointerTarget,
    RepoRefs,
    parse_info,
    parse_ref_file,
    parse_repo_ref_files,
)
from taf.spec1.paths import current_file_path, moves_file_path, ref_file_path
from taf.spec1.spec import SpecVersion

REPO = "ns/site"
A, B, C = "a" * 40, "b" * 40, "c" * 64
UTC = datetime.timezone.utc


def _bytes(content):
    return content if isinstance(content, bytes) else json.dumps(content).encode()


def _parse(name, content):
    return parse_ref_file(ref_file_path(REPO, name), _bytes(content))


def test_parse_list_ref():
    content = [{"commit": A}, {"commit": B, "publish-date": "2026-01-05", "note": 1}]
    assert _parse("main", content) == (
        ListRef(
            (Entry(A), Entry(B, datetime.date(2026, 1, 5), {"note": 1})),
        ),
        [],
    )


def test_parse_branch_ref():
    content = {
        "fork": {"from": "refs/heads/builds/1", "commit-from": A, "parent-tip": B},
        "intent": "anything",
        "entries": [{"commit": C}],
    }
    assert _parse("builds/2", content) == (
        BranchRef((Entry(C),), Fork("builds/1", A, B), {"intent": "anything"}),
        [],
    )


def test_parse_pointer():
    content = {
        "type": "sym",
        "entries": [
            {"target": "refs/heads/builds/1", "commit": A},
            {"target": "refs/heads/builds/2", "commit": B},
            {"frozen-at": B},
        ],
    }
    pointer, findings = _parse("release/1", content)
    assert findings == []
    assert pointer == PointerRef(
        (PointerTarget("builds/1", A), PointerTarget("builds/2", B), Frozen(B))
    )
    assert pointer.targets == (
        PointerTarget("builds/1", A),
        PointerTarget("builds/2", B),
    )


def test_parse_moves():
    content = {"moves": [{"commit": A, "moved-at": "2026-01-05T06:00:00Z"}]}
    assert parse_ref_file(moves_file_path(REPO, "release/1"), _bytes(content)) == (
        MovesRef((Move(A, datetime.datetime(2026, 1, 5, 6, tzinfo=UTC)),)),
        [],
    )


def test_parse_current():
    content = {
        "type": "sym",
        "entries": [{"target": "refs/heads/release/1", "commit": A}],
    }
    assert parse_ref_file(current_file_path(REPO), _bytes(content)) == (
        CurrentRef((PointerTarget("release/1", A),)),
        [],
    )


POINTER: Dict[str, Any] = {
    "type": "sym",
    "entries": [{"target": "refs/heads/b", "commit": A}],
}
MOVES = {"moves": [{"commit": A, "moved-at": "2026-01-05T06:00:00Z"}]}
REF_PATH = ref_file_path(REPO, "x")
CURRENT_PATH = current_file_path(REPO)
MOVES_PATH = moves_file_path(REPO, "p")


@pytest.mark.parametrize(
    "path, content",
    [
        pytest.param(REF_PATH, b"\xff", id="not-utf8"),
        pytest.param(REF_PATH, b"[", id="not-json"),
        pytest.param(REF_PATH, "text", id="not-array-or-object"),
        pytest.param(
            REF_PATH, b'[{"commit": "%s", "note": NaN}]' % A.encode(), id="nan"
        ),
        pytest.param(REF_PATH, b"[" * 100000 + b"]" * 100000, id="too-deep"),
        pytest.param(
            REF_PATH,
            b'{"entries": [{"commit": "%s", "commit": "%s"}]}'
            % (A.encode(), B.encode()),
            id="duplicate-key",
        ),
        pytest.param("ns/site/refs/heads/x", [{"commit": A}], id="no-json-suffix"),
        pytest.param(
            "ns/site/refs/heads/a//b.json", [{"commit": A}], id="bad-ref-name"
        ),
        pytest.param(REF_PATH, [], id="list-empty"),
        pytest.param(REF_PATH, ["x"], id="entry-not-object"),
        pytest.param(REF_PATH, [{}], id="entry-no-commit"),
        pytest.param(REF_PATH, [{"commit": A.upper()}], id="commit-uppercase"),
        pytest.param(
            REF_PATH,
            [{"commit": A, "publish-date": "2026-02-30"}],
            id="publish-date-invalid",
        ),
        pytest.param(
            REF_PATH,
            [{"commit": A, "publish-date": "2026-01-05T00:00:00Z"}],
            id="publish-date-time",
        ),
        pytest.param(REF_PATH, {"header": 1}, id="branch-no-entries"),
        pytest.param(
            REF_PATH,
            {
                "fork": {"from": "refs/heads/y", "commit-from": A},
                "entries": [{"commit": B}],
            },
            id="fork-missing-field",
        ),
        pytest.param(
            REF_PATH,
            {
                "fork": {"from": "y", "commit-from": A, "parent-tip": A},
                "entries": [{"commit": B}],
            },
            id="fork-from-not-ref",
        ),
        pytest.param(REF_PATH, {**POINTER, "name": "x"}, id="pointer-extra-field"),
        pytest.param(
            REF_PATH,
            {"type": "sym", "entries": [{"frozen-at": A}]},
            id="pointer-starts-frozen",
        ),
        pytest.param(
            REF_PATH,
            {"type": "sym", "entries": [{"target": "refs/heads/b"}]},
            id="pointer-target-no-commit",
        ),
        pytest.param(
            REF_PATH,
            {"type": "sym", "entries": [{"target": "b", "commit": A}]},
            id="pointer-target-not-ref",
        ),
        pytest.param(
            REF_PATH,
            {
                "type": "sym",
                "entries": [POINTER["entries"][0], {"frozen-at": A, "commit": A}],
            },
            id="frozen-extra-field",
        ),
        pytest.param(
            CURRENT_PATH,
            {**POINTER, "entries": POINTER["entries"] + [{"frozen-at": A}]},
            id="current-frozen",
        ),
        pytest.param(CURRENT_PATH, [{"commit": A}], id="current-list"),
        pytest.param(CURRENT_PATH, {**POINTER, "type": "list"}, id="current-type"),
        pytest.param(MOVES_PATH, {"moves": []}, id="moves-empty"),
        pytest.param(
            MOVES_PATH,
            {"moves": [{"commit": A, "moved-at": "2026-01-05T06:00:00+01:00"}]},
            id="moved-at-not-utc",
        ),
        pytest.param(MOVES_PATH, {"moves": [{"commit": A}]}, id="move-no-moved-at"),
    ],
)
def test_parse_ref_file_schema_finding(path, content):
    ref_file, findings = parse_ref_file(path, _bytes(content))
    assert ref_file is None
    assert [(f.check, f.repo, f.ref) for f in findings] == [
        ("ref.schema", REPO, path[len(REPO) + 1 :])
    ]


def test_parse_repo_ref_files():
    files = {
        ref_file_path(REPO, "b"): _bytes({"entries": [{"commit": A}]}),
        ref_file_path(REPO, "p"): _bytes(POINTER),
        moves_file_path(REPO, "p"): _bytes(MOVES),
        current_file_path(REPO): _bytes(
            {"type": "sym", "entries": [{"target": "refs/heads/p", "commit": A}]}
        ),
    }
    repo_refs, findings = parse_repo_ref_files(REPO, files)
    assert findings == []
    assert set(repo_refs.refs) == {"b", "p"}
    assert set(repo_refs.moves) == {"p"}
    assert repo_refs.current == CurrentRef((PointerTarget("p", A),))


def test_parse_repo_ref_files_leaves_out_invalid_files():
    files = {
        ref_file_path(REPO, "good"): _bytes([{"commit": A}]),
        ref_file_path(REPO, "bad"): _bytes([]),
    }
    repo_refs, findings = parse_repo_ref_files(REPO, files)
    assert repo_refs == RepoRefs({"good": ListRef((Entry(A),))})
    assert [(f.check, f.ref) for f in findings] == [
        ("ref.schema", "refs/heads/bad.json")
    ]


@pytest.mark.parametrize(
    "files",
    [
        pytest.param({moves_file_path(REPO, "p"): _bytes(MOVES)}, id="no-pointer"),
        pytest.param(
            {
                ref_file_path(REPO, "p"): _bytes([{"commit": A}]),
                moves_file_path(REPO, "p"): _bytes(MOVES),
            },
            id="pointer-is-a-list",
        ),
    ],
)
def test_parse_repo_ref_files_moves_without_pointer(files):
    repo_refs, findings = parse_repo_ref_files(REPO, files)
    assert repo_refs.moves == {}
    assert [(f.check, f.ref) for f in findings] == [
        ("ref.schema", "refs/heads/p.moves.json")
    ]


def test_parse_repo_ref_files_moves_of_an_invalid_pointer():
    files = {
        ref_file_path(REPO, "p"): _bytes({"type": "sym", "entries": []}),
        moves_file_path(REPO, "p"): _bytes(MOVES),
    }
    repo_refs, findings = parse_repo_ref_files(REPO, files)
    assert repo_refs.moves == {}
    assert [(f.check, f.ref) for f in findings] == [("ref.schema", "refs/heads/p.json")]


def test_parse_repo_ref_files_ref_under_another_ref():
    files = {
        ref_file_path(REPO, "builds"): _bytes([{"commit": A}]),
        ref_file_path(REPO, "builds/1"): _bytes([{"commit": A}]),
        ref_file_path(REPO, "builds/1/x"): _bytes(POINTER),
        moves_file_path(REPO, "builds/1/x"): _bytes(MOVES),
    }
    repo_refs, findings = parse_repo_ref_files(REPO, files)
    assert set(repo_refs.refs) == {"builds"}
    assert repo_refs.moves == {}
    assert [(f.check, f.ref) for f in findings] == [
        ("ref.schema", "refs/heads/builds/1.json"),
        ("ref.schema", "refs/heads/builds/1/x.json"),
    ]


def test_parse_info():
    data = {"namespace": "ns", "name": "auth", "taf-spec-version": "1.0"}
    assert parse_info(_bytes(data)) == (Info(SpecVersion(1, 0)), [])


def test_parse_info_legacy():
    data = {"namespace": "ns", "name": "auth"}
    assert parse_info(_bytes(data)) == (Info(None), [])


@pytest.mark.parametrize(
    "data",
    [
        pytest.param(b"{", id="not-json"),
        pytest.param([], id="not-object"),
        pytest.param({"taf-spec-version": 1.0}, id="version-not-string"),
        pytest.param({"taf-spec-version": "1"}, id="version-no-minor"),
    ],
)
def test_parse_info_finding(data):
    info, findings = parse_info(_bytes(data))
    assert info.spec_version is None
    assert [f.check for f in findings] == ["spec.version"]
