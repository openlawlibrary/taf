from taf.models.types import Commitish
from taf.spec1.graph import CommitGraph, read_commit_graph
from taf.tests.test_spec1.conftest import commit_files, init_repo

GRAPH = CommitGraph(
    parents={"a": (), "b": ("a",), "c": ("a",), "m": ("b", "c")},
    refs={"main": "m"},
)


def test_first_parent():
    assert GRAPH.first_parent("m") == "b"
    assert GRAPH.first_parent("a") is None
    assert GRAPH.first_parent("unknown") is None


def test_is_first_parent_ancestor():
    assert GRAPH.is_first_parent_ancestor("a", "m")
    assert GRAPH.is_first_parent_ancestor("b", "m")
    assert not GRAPH.is_first_parent_ancestor("c", "m")
    assert not GRAPH.is_first_parent_ancestor("m", "m")
    assert not GRAPH.is_first_parent_ancestor("m", "a")


def test_read_commit_graph(tmp_path):
    repo = init_repo(tmp_path / "data")
    a = commit_files(repo, {"f": b"1"})
    b = commit_files(repo, {"f": b"2"})
    main = repo.get_current_branch()
    repo.create_branch("side", Commitish.from_hash(a))
    repo.checkout_branch("side")
    c = commit_files(repo, {"g": b"1"})
    repo.checkout_branch(main)
    repo.merge_branch("side")
    m = repo.head_commit().hash

    graph = read_commit_graph(repo)

    assert graph.refs == {main: m, "side": c}
    assert graph.parents == {a: (), b: (a,), c: (a,), m: (b, c)}


def test_read_commit_graph_of_empty_repo(tmp_path):
    graph = read_commit_graph(init_repo(tmp_path / "data"))

    assert graph == CommitGraph()
