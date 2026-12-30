"""
Read which data repo commits an auth commit signs, from its target files.
"""

from typing import TYPE_CHECKING, Any, Dict, List, Optional

import attrs

from taf.models.types import Commitish

# auth_repo imports this module, so importing it here at runtime would be circular
if TYPE_CHECKING:
    from taf.auth_repo import AuthenticationRepository


@attrs.define(frozen=True)
class SignedRef:
    """
    A ref of a data repo, named by its branch, the commit signed for it, and the other data
    signed with it.
    """

    ref: Optional[str]
    commit: Commitish
    custom: Dict[str, Any]


class PreV1TargetsReader:
    """Reads pre-1.0 target files, which name one branch and one commit per data repo."""

    def __init__(self, auth_repo: "AuthenticationRepository"):
        self._auth_repo = auth_repo

    def get_signed_refs(
        self,
        repo_name: str,
        auth_commit: Commitish,
        default_branch: Optional[str] = None,
    ) -> List[SignedRef]:
        """
        The signed ref of a data repo at `auth_commit`. Empty if the repo has no target file
        there. If the file names no branch, it is `default_branch`.
        """
        target = self._auth_repo.get_target(repo_name, auth_commit)
        if target is None:
            return []
        commit = Commitish.from_hash(target.pop("commit"))
        branch = target.pop("branch", None) or default_branch
        return [SignedRef(branch, commit, custom=target)]
