import pytest

import taf.spec1.signed_refs as signed_refs_module
from taf.auth_repo import AuthenticationRepository
from taf.spec1.model import Entry, ListRef, RepoRefs
from taf.spec1.paths import ref_file_path
from taf.spec1.signed_refs import SignedRefsError, SignedRefsReader
from taf.spec1.spec import SpecVersion
from taf.tests.test_spec1.conftest import commit_files, init_repo

SITE, DOCS = "ns/site", "ns/docs"
A, B = "a" * 40, "b" * 40
INFO = {"namespace": "ns", "name": "auth", "taf-spec-version": "1.0"}
REPOSITORIES = {
    "repositories": {
        SITE: {"custom": {"allow-unauthenticated-commits": True}},
        DOCS: {},
    }
}


def _target(path):
    return f"targets/{path}"


@pytest.fixture
def auth_repo(tmp_path):
    return AuthenticationRepository(path=init_repo(tmp_path / "auth").path)


def test_read_signed_refs(auth_repo):
    auth_commit = commit_files(
        auth_repo,
        {
            "targets/protected/info.json": INFO,
            "targets/repositories.json": REPOSITORIES,
            _target(ref_file_path(SITE, "builds/1")): [{"commit": A}],
            _target(ref_file_path(SITE, "bad")): [],
            _target(ref_file_path(DOCS, "main")): [{"commit": B}],
            _target(ref_file_path("ns/unlisted", "x")): [],
        },
    )

    signed_refs, findings = SignedRefsReader(auth_repo).read(auth_commit)

    assert signed_refs.auth_commit == auth_commit
    assert signed_refs.info.spec_version == SpecVersion(1, 0)
    assert signed_refs.repos == {
        SITE: RepoRefs({"builds/1": ListRef((Entry(A),))}),
        DOCS: RepoRefs({"main": ListRef((Entry(B),))}),
    }
    assert signed_refs.allow_unauthenticated == {SITE}
    assert [(f.check, f.repo, f.ref, f.auth_commit) for f in findings] == [
        ("ref.schema", SITE, "refs/heads/bad.json", auth_commit)
    ]


def test_read_signed_refs_parses_only_changed_files(auth_repo, monkeypatch):
    parsed_paths = []
    parse_ref_file = signed_refs_module.parse_ref_file

    def counting_parse(path, data):
        parsed_paths.append(path)
        return parse_ref_file(path, data)

    monkeypatch.setattr(signed_refs_module, "parse_ref_file", counting_parse)
    first = commit_files(
        auth_repo,
        {
            "targets/repositories.json": REPOSITORIES,
            _target(ref_file_path(SITE, "b")): [{"commit": A}],
            _target(ref_file_path(SITE, "c")): [{"commit": A}],
        },
    )
    second = commit_files(
        auth_repo,
        {
            _target(ref_file_path(SITE, "b")): [{"commit": A}, {"commit": B}],
            _target(ref_file_path(DOCS, "main")): [{"commit": B}],
        },
    )
    reader = SignedRefsReader(auth_repo)

    reader.read(first)
    parsed_paths.clear()
    signed_refs, _ = reader.read(second)

    assert sorted(parsed_paths) == sorted(
        [ref_file_path(SITE, "b"), ref_file_path(DOCS, "main")]
    )
    assert len(signed_refs.repos[SITE].refs["b"].entries) == 2
    assert set(signed_refs.repos[SITE].refs) == {"b", "c"}


def test_read_signed_refs_ignores_a_file_in_place_of_the_ref_directory(auth_repo):
    auth_commit = commit_files(
        auth_repo,
        {
            "targets/repositories.json": REPOSITORIES,
            _target(f"{SITE}/refs/heads"): b"[]",
        },
    )

    signed_refs, findings = SignedRefsReader(auth_repo).read(auth_commit)

    assert signed_refs.repos[SITE] == RepoRefs()
    assert findings == []


def test_read_legacy_commit(auth_repo):
    allow = {"custom": {"allow-unauthenticated-commits": True}}
    auth_commit = commit_files(
        auth_repo,
        {
            "targets/protected/info.json": {"namespace": "ns", "name": "auth"},
            "targets/repositories.json": {"repositories": {SITE: {}, DOCS: allow}},
            _target(SITE): {"branch": "main", "commit": A, **allow},
            _target(DOCS): {"branch": "main", "commit": B, "custom": {}},
        },
    )

    signed_refs, findings = SignedRefsReader(auth_repo).read(auth_commit)

    assert signed_refs.info.spec_version is None
    assert signed_refs.repos == {SITE: RepoRefs(), DOCS: RepoRefs()}
    assert signed_refs.allow_unauthenticated == {SITE, DOCS}
    assert findings == []


def test_read_info_json_that_isnt_json(auth_repo):
    auth_commit = commit_files(auth_repo, {"targets/protected/info.json": b"{"})

    signed_refs, findings = SignedRefsReader(auth_repo).read(auth_commit)

    assert signed_refs.info.spec_version is None
    assert [(f.check, f.auth_commit) for f in findings] == [
        ("spec.version", auth_commit)
    ]


def test_read_commit_without_repositories_json(auth_repo):
    auth_commit = commit_files(auth_repo, {"targets/protected/info.json": INFO})

    signed_refs, findings = SignedRefsReader(auth_repo).read(auth_commit)

    assert signed_refs.repos == {}
    assert findings == []


@pytest.mark.parametrize(
    "repositories",
    [
        pytest.param(b"{", id="not-json"),
        pytest.param({"repositories": []}, id="not-object"),
        pytest.param({"repositories": {"site": {}}}, id="no-namespace"),
        pytest.param({"repositories": {"ns/a/b": {}}}, id="too-many-segments"),
        pytest.param({"repositories": {"ns/a.b": {}}}, id="invalid-name"),
        pytest.param({"repositories": {SITE: []}}, id="repo-not-object"),
        pytest.param(
            {
                "repositories": {
                    SITE: {"custom": {"allow-unauthenticated-commits": "yes"}}
                }
            },
            id="flag-not-bool",
        ),
    ],
)
def test_read_signed_refs_unreadable_repositories_json(auth_repo, repositories):
    auth_commit = commit_files(auth_repo, {"targets/repositories.json": repositories})

    with pytest.raises(SignedRefsError):
        SignedRefsReader(auth_repo).read(auth_commit)
