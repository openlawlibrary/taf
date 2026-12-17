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


def _assert_schema_finding(path, content):
    ref_file, findings = parse_ref_file(path, _bytes(content))
    assert ref_file is None
    assert [(f.check, f.repo, f.ref) for f in findings] == [
        ("ref.schema", REPO, path[len(REPO) + 1 :])
    ]


@pytest.mark.parametrize(
    "data",
    [
        pytest.param(b"\xff", id="not-utf8"),
        pytest.param(b"[", id="not-json"),
        pytest.param(b"[" * 100000 + b"]" * 100000, id="too-deep"),
    ],
)
def test_parse_ref_file_where_data_unreadable_expect_schema_finding(data):
    _assert_schema_finding(REF_PATH, data)


def test_parse_ref_file_where_nan_expect_schema_finding():
    data = b'[{"commit": "%s", "note": NaN}]' % A.encode()
    _assert_schema_finding(REF_PATH, data)


def test_parse_ref_file_where_duplicate_key_expect_schema_finding():
    data = b'[{"commit": "%s", "commit": "%s"}]' % (A.encode(), B.encode())
    _assert_schema_finding(REF_PATH, data)


@pytest.mark.parametrize(
    "path",
    [
        pytest.param("ns/site/refs/heads/x", id="no-json-suffix"),
        pytest.param("ns/site/refs/heads/a//b.json", id="bad-ref-name"),
    ],
)
def test_parse_ref_file_where_file_name_invalid_expect_schema_finding(path):
    _assert_schema_finding(path, [{"commit": A}])


@pytest.mark.parametrize(
    "content",
    [
        pytest.param("text", id="not-array-or-object"),
        pytest.param([], id="list-empty"),
        pytest.param({"header": 1}, id="branch-no-entries"),
    ],
)
def test_parse_ref_file_where_no_entries_expect_schema_finding(content):
    _assert_schema_finding(REF_PATH, content)


@pytest.mark.parametrize(
    "entry",
    [
        pytest.param("x", id="not-object"),
        pytest.param({}, id="no-commit"),
        pytest.param({"commit": A.upper()}, id="commit-uppercase"),
        pytest.param({"commit": A, "publish-date": "2026-02-30"}, id="no-such-date"),
        pytest.param(
            {"commit": A, "publish-date": "2026-01-05T00:00:00Z"}, id="date-with-time"
        ),
    ],
)
def test_parse_ref_file_where_list_entry_invalid_expect_schema_finding(entry):
    _assert_schema_finding(REF_PATH, [entry])


def test_parse_ref_file_where_fork_has_no_parent_tip_expect_schema_finding():
    content = {
        "fork": {"from": "refs/heads/y", "commit-from": A},
        "entries": [{"commit": B}],
    }
    _assert_schema_finding(REF_PATH, content)


def test_parse_ref_file_where_fork_from_not_a_git_ref_expect_schema_finding():
    content = {
        "fork": {"from": "y", "commit-from": A, "parent-tip": A},
        "entries": [{"commit": B}],
    }
    _assert_schema_finding(REF_PATH, content)


def test_parse_ref_file_where_pointer_has_extra_field_expect_schema_finding():
    _assert_schema_finding(REF_PATH, {**POINTER, "name": "x"})


@pytest.mark.parametrize(
    "entries",
    [
        pytest.param([{"frozen-at": A}], id="starts-frozen"),
        pytest.param([{"target": "refs/heads/b"}], id="target-no-commit"),
        pytest.param([{"target": "b", "commit": A}], id="target-not-ref"),
        pytest.param(
            POINTER["entries"] + [{"frozen-at": A, "commit": A}],
            id="frozen-extra-field",
        ),
    ],
)
def test_parse_ref_file_where_pointer_entries_invalid_expect_schema_finding(entries):
    _assert_schema_finding(REF_PATH, {"type": "sym", "entries": entries})


def test_parse_ref_file_where_current_is_frozen_expect_schema_finding():
    content = {"type": "sym", "entries": POINTER["entries"] + [{"frozen-at": A}]}
    _assert_schema_finding(CURRENT_PATH, content)


def test_parse_ref_file_where_current_is_a_list_expect_schema_finding():
    _assert_schema_finding(CURRENT_PATH, [{"commit": A}])


def test_parse_ref_file_where_current_has_wrong_type_expect_schema_finding():
    _assert_schema_finding(CURRENT_PATH, {**POINTER, "type": "list"})


@pytest.mark.parametrize(
    "moves",
    [
        pytest.param([], id="empty"),
        pytest.param([{"commit": A}], id="no-moved-at"),
        pytest.param(
            [{"commit": A, "moved-at": "2026-01-05T06:00:00+01:00"}], id="not-utc"
        ),
    ],
)
def test_parse_ref_file_where_moves_invalid_expect_schema_finding(moves):
    _assert_schema_finding(MOVES_PATH, {"moves": moves})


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
    assert parse_info(data) == (Info(SpecVersion(1, 0)), [])


def test_parse_info_legacy():
    data = {"namespace": "ns", "name": "auth"}
    assert parse_info(data) == (Info(None), [])


@pytest.mark.parametrize(
    "data",
    [
        pytest.param([], id="not-object"),
        pytest.param({"taf-spec-version": 1.0}, id="version-not-string"),
        pytest.param({"taf-spec-version": "1"}, id="version-no-minor"),
    ],
)
def test_parse_info_finding(data):
    info, findings = parse_info(data)
    assert info.spec_version is None
    assert [f.check for f in findings] == ["spec.version"]
