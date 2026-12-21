from pathlib import Path
from unittest import mock

import pytest

from taf.api.roles import add_signing_key, rotate_signing_key
from taf.auth_repo import AuthenticationRepository
from taf.constants import DEFAULT_RSA_SIGNATURE_SCHEME
from taf.exceptions import TAFError
from taf.updater.updater import validate_repository
from taf.yubikey.yubikey_manager import PinManager


def _rotate_rsa_key_without_push(
    repo_path: str,
    pin_manager: PinManager,
    old_keyid: str,
    new_key_name: str,
    keystore: Path,
    **kwargs,
):
    rotate_signing_key(
        path=repo_path,
        pin_manager=pin_manager,
        key_id=old_keyid,
        pub_key_path=str(keystore / f"{new_key_name}.pub"),
        keystore=str(keystore),
        push=False,
        commit_msg="Rotate key",
        scheme=DEFAULT_RSA_SIGNATURE_SCHEME,
        **kwargs,
    )


@pytest.mark.parametrize(
    "role", ["root", "targets", "delegated_role", "snapshot", "timestamp"]
)
def test_rotate_signing_key_of_role(
    role: str,
    auth_repo_with_delegations: AuthenticationRepository,
    keystore_with_innermost_role_key: Path,
    pin_manager: PinManager,
    real_public_key,
):
    repo_path = str(auth_repo_with_delegations.path)
    old_keyids = auth_repo_with_delegations.get_keyids_of_role(role)
    old_keyid = old_keyids[0]
    new_keyid = real_public_key("innermost_role").keyid
    initial_commits_num = len(auth_repo_with_delegations.list_pygit_commits())

    _rotate_rsa_key_without_push(
        repo_path,
        pin_manager,
        old_keyid,
        "innermost_role",
        keystore_with_innermost_role_key,
    )

    auth_repo = AuthenticationRepository(path=repo_path)
    keyids = auth_repo.get_keyids_of_role(role)
    assert old_keyid not in keyids
    assert new_keyid in keyids
    assert len(keyids) == len(old_keyids)
    assert old_keyid not in auth_repo.open(role).signatures
    assert len(auth_repo.list_pygit_commits()) == initial_commits_num + 1
    validate_repository(repo_path)


def test_rotate_signing_key_of_multiple_roles(
    auth_repo_with_delegations: AuthenticationRepository,
    keystore_with_innermost_role_key: Path,
    pin_manager: PinManager,
    real_public_key,
):
    repo_path = str(auth_repo_with_delegations.path)
    old_keyid = real_public_key("root1").keyid
    new_keyid = real_public_key("innermost_role").keyid
    add_signing_key(
        path=repo_path,
        pin_manager=pin_manager,
        roles=["targets", "delegated_role"],
        pub_key_path=str(keystore_with_innermost_role_key / "root1.pub"),
        keystore=str(keystore_with_innermost_role_key),
        push=False,
        commit_msg="Add root1 key to targets and delegated_role",
        scheme=DEFAULT_RSA_SIGNATURE_SCHEME,
    )
    # the new key's keystore file is then named after targets, not root
    (keystore_with_innermost_role_key / "root4").unlink()
    initial_commits_num = len(auth_repo_with_delegations.list_pygit_commits())

    with mock.patch("click.confirm", return_value=True):
        _rotate_rsa_key_without_push(
            repo_path,
            pin_manager,
            old_keyid,
            "innermost_role",
            keystore_with_innermost_role_key,
        )

    auth_repo = AuthenticationRepository(path=repo_path)
    for role in ["root", "targets", "delegated_role"]:
        keyids = auth_repo.get_keyids_of_role(role)
        assert old_keyid not in keyids
        assert new_keyid in keyids
        assert old_keyid not in auth_repo.open(role).signatures
    assert len(auth_repo.list_pygit_commits()) == initial_commits_num + 1
    validate_repository(repo_path)


def test_rotate_signing_key_when_new_key_cannot_be_loaded(
    auth_repo_with_delegations: AuthenticationRepository,
    keystore_delegations: Path,
    pin_manager: PinManager,
):
    repo_path = str(auth_repo_with_delegations.path)
    old_keyid = auth_repo_with_delegations.get_keyids_of_role("delegated_role")[0]
    head_commit = auth_repo_with_delegations.head_commit()

    with mock.patch("click.confirm", return_value=False), pytest.raises(TAFError):
        _rotate_rsa_key_without_push(
            repo_path,
            pin_manager,
            old_keyid,
            "innermost_role",
            keystore_delegations,
        )

    auth_repo = AuthenticationRepository(path=repo_path)
    assert auth_repo.head_commit() == head_commit
    assert not auth_repo.something_to_commit()


def test_rotate_signing_key_without_commit(
    auth_repo_with_delegations: AuthenticationRepository,
    keystore_with_innermost_role_key: Path,
    pin_manager: PinManager,
):
    repo_path = str(auth_repo_with_delegations.path)
    old_keyid = auth_repo_with_delegations.get_keyids_of_role("delegated_role")[0]
    head_commit = auth_repo_with_delegations.head_commit()

    _rotate_rsa_key_without_push(
        repo_path,
        pin_manager,
        old_keyid,
        "innermost_role",
        keystore_with_innermost_role_key,
        commit=False,
    )

    auth_repo = AuthenticationRepository(path=repo_path)
    assert old_keyid not in auth_repo.get_keyids_of_role("delegated_role")
    assert auth_repo.head_commit() == head_commit
    assert auth_repo.something_to_commit()


def test_rotate_signing_key_when_old_key_is_lost(
    auth_repo_with_delegations: AuthenticationRepository,
    keystore_with_innermost_role_key: Path,
    pin_manager: PinManager,
    real_public_key,
):
    repo_path = str(auth_repo_with_delegations.path)
    old_keyid = real_public_key("delegated_role1").keyid
    (keystore_with_innermost_role_key / "delegated_role1").unlink()

    _rotate_rsa_key_without_push(
        repo_path,
        pin_manager,
        old_keyid,
        "innermost_role",
        keystore_with_innermost_role_key,
    )

    auth_repo = AuthenticationRepository(path=repo_path)
    assert old_keyid not in auth_repo.get_keyids_of_role("delegated_role")
    validate_repository(repo_path)


def test_rotate_root_key_when_previous_threshold_needs_old_key(
    auth_repo_with_delegations: AuthenticationRepository,
    keystore_with_innermost_role_key: Path,
    pin_manager: PinManager,
    real_public_key,
):
    repo_path = str(auth_repo_with_delegations.path)
    old_keyid = real_public_key("root1").keyid
    (keystore_with_innermost_role_key / "root2").unlink()

    with mock.patch("taf.signers.loaders.secret_yes_no_prompt", return_value=False):
        _rotate_rsa_key_without_push(
            repo_path,
            pin_manager,
            old_keyid,
            "innermost_role",
            keystore_with_innermost_role_key,
        )

    auth_repo = AuthenticationRepository(path=repo_path)
    assert old_keyid not in auth_repo.get_keyids_of_role("root")
    assert old_keyid in auth_repo.open("root").signatures
    validate_repository(repo_path)


def test_rotate_root_key_when_previous_threshold_cannot_be_loaded(
    auth_repo_with_delegations: AuthenticationRepository,
    keystore_with_innermost_role_key: Path,
    pin_manager: PinManager,
    real_public_key,
):
    repo_path = str(auth_repo_with_delegations.path)
    old_keyid = real_public_key("root1").keyid
    (keystore_with_innermost_role_key / "root2").unlink()
    (keystore_with_innermost_role_key / "root3").unlink()
    head_commit = auth_repo_with_delegations.head_commit()

    with mock.patch("click.confirm", return_value=False), pytest.raises(TAFError):
        _rotate_rsa_key_without_push(
            repo_path,
            pin_manager,
            old_keyid,
            "innermost_role",
            keystore_with_innermost_role_key,
        )

    auth_repo = AuthenticationRepository(path=repo_path)
    assert auth_repo.head_commit() == head_commit
    assert not auth_repo.something_to_commit()
