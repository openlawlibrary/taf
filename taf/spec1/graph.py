"""
The commits and git refs of a data repo, read once so that checks can query them without
touching git (spec 1.0 §5, §6).
"""

from dataclasses import dataclass, field
from typing import Mapping, Optional, Tuple

import pygit2

from taf.git import GitRepository


@dataclass(frozen=True)
class CommitGraph:
    """
    `parents` maps each commit to its parents, first parent first, and `refs` maps branch
    names to the commit they point at.
    """

    parents: Mapping[str, Tuple[str, ...]] = field(default_factory=dict)
    refs: Mapping[str, str] = field(default_factory=dict)

    def has(self, commit: str) -> bool:
        return commit in self.parents

    def first_parent(self, commit: str) -> Optional[str]:
        parents = self.parents.get(commit, ())
        return parents[0] if parents else None

    def is_first_parent_ancestor(self, ancestor: str, descendant: str) -> bool:
        """Whether `ancestor` is reached by following first parents from `descendant`."""
        commit = self.first_parent(descendant)
        while commit is not None:
            if commit == ancestor:
                return True
            commit = self.first_parent(commit)
        return False


def read_commit_graph(repo: GitRepository) -> CommitGraph:
    """Every commit reachable from the repo's local branches, and the branches."""
    pygit_repo = repo.pygit_repo
    refs = {
        name: str(pygit_repo.branches.local[name].peel(pygit2.Commit).id)
        for name in pygit_repo.branches.local
    }
    parents = {}
    if refs:
        tips = iter(set(refs.values()))
        walker = pygit_repo.walk(next(tips))
        for tip in tips:
            walker.push(tip)
        for commit in walker:
            parents[str(commit.id)] = tuple(str(p) for p in commit.parent_ids)
    return CommitGraph(parents, refs)
