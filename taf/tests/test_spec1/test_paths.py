import pytest

from taf.spec1.paths import (
    FileKind,
    RefFilePath,
    current_file_path,
    git_ref,
    moves_file_path,
    ref_file_path,
    ref_name_from_git_ref,
    split_ref_file_path,
)


@pytest.mark.parametrize(
    "path, expected",
    [
        (
            ref_file_path("ns/site", "builds/1"),
            RefFilePath(
                "ns/site", "refs/heads/builds/1.json", FileKind.REF, "builds/1"
            ),
        ),
        (
            moves_file_path("ns/site", "release/1"),
            RefFilePath(
                "ns/site",
                "refs/heads/release/1.moves.json",
                FileKind.MOVES,
                "release/1",
            ),
        ),
        (
            current_file_path("ns/site"),
            RefFilePath("ns/site", "refs/heads/current.json", FileKind.CURRENT, None),
        ),
        (
            "ns/site/refs/heads/a/current.json",
            RefFilePath(
                "ns/site", "refs/heads/a/current.json", FileKind.REF, "a/current"
            ),
        ),
        (
            "ns/site/refs/heads/main",
            RefFilePath("ns/site", "refs/heads/main", FileKind.REF, None),
        ),
        (
            "ns/site/refs/heads/../x.json",
            RefFilePath("ns/site", "refs/heads/../x.json", FileKind.REF, None),
        ),
    ],
)
def test_split_ref_file_path(path, expected):
    assert split_ref_file_path(path) == expected


@pytest.mark.parametrize(
    "path", ["repositories.json", "protected/info.json", "ns/site", "ns/site/refs/x"]
)
def test_split_ref_file_path_not_a_ref_file(path):
    assert split_ref_file_path(path) is None


@pytest.mark.parametrize("name", ["main", "builds/2026-01-20-01", "a/b/c"])
def test_ref_name_round_trip(name):
    assert ref_name_from_git_ref(git_ref(name)) == name


@pytest.mark.parametrize(
    "full_ref",
    [
        "main",
        "refs/tags/v1",
        "refs/heads/",
        "refs/heads/a//b",
        "refs/heads/.x",
        "refs/heads/x.lock",
        "refs/heads/a..b",
        "refs/heads/a/b.",
    ],
)
def test_ref_name_from_git_ref_invalid(full_ref):
    assert ref_name_from_git_ref(full_ref) is None
