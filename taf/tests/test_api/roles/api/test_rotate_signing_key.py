from pathlib import Path
from unittest import mock

import pytest

from taf.api.api_workflow import load_signers_of_roles
from taf.api.metadata import update_metadata_expiration_date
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
    new_key_path: Path,
    keystore: Path,
    **kwargs,
):
    rotate_signing_key(
        path=repo_path,
        pin_manager=pin_manager,
        key_id=old_keyid,
        new_key_path=str(new_key_path),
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
    keystore_delegations: Path,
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
        keystore_delegations / "innermost_role",
        keystore_delegations,
    )

    auth_repo = AuthenticationRepository(path=repo_path)
    assert auth_repo.get_keyids_of_role(role) == [new_keyid, *old_keyids[1:]]
    assert old_keyid not in auth_repo.open(role).signatures
    assert len(auth_repo.list_pygit_commits()) == initial_commits_num + 1
    validate_repository(repo_path)


def test_rotate_signing_key_of_multiple_roles(
    auth_repo_with_delegations: AuthenticationRepository,
    keystore_delegations: Path,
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
        pub_key_path=str(keystore_delegations / "root1.pub"),
        keystore=str(keystore_delegations),
        push=False,
        commit_msg="Add root1 key to targets and delegated_role",
        scheme=DEFAULT_RSA_SIGNATURE_SCHEME,
    )
    initial_commits_num = len(auth_repo_with_delegations.list_pygit_commits())

    with mock.patch("click.confirm", return_value=True):
        _rotate_rsa_key_without_push(
            repo_path,
            pin_manager,
            old_keyid,
            keystore_delegations / "innermost_role",
            keystore_delegations,
        )

    auth_repo = AuthenticationRepository(path=repo_path)
    for role in ["root", "targets", "delegated_role"]:
        keyids = auth_repo.get_keyids_of_role(role)
        assert old_keyid not in keyids
        assert new_keyid in keyids
        assert old_keyid not in auth_repo.open(role).signatures
    assert len(auth_repo.list_pygit_commits()) == initial_commits_num + 1
    validate_repository(repo_path)


def test_rotate_signing_key_keeps_later_expiration_date(
    auth_repo_with_delegations: AuthenticationRepository,
    keystore_delegations: Path,
    pin_manager: PinManager,
):
    repo_path = str(auth_repo_with_delegations.path)
    old_keyid = auth_repo_with_delegations.get_keyids_of_role("targets")[0]
    update_metadata_expiration_date(
        path=repo_path,
        pin_manager=pin_manager,
        roles=["targets"],
        interval=365,
        keystore=str(keystore_delegations),
        push=False,
        commit_msg="Set targets expiration date",
    )
    expiration_date = AuthenticationRepository(path=repo_path).get_expiration_date(
        "targets"
    )

    _rotate_rsa_key_without_push(
        repo_path,
        pin_manager,
        old_keyid,
        keystore_delegations / "innermost_role",
        keystore_delegations,
    )

    auth_repo = AuthenticationRepository(path=repo_path)
    assert auth_repo.get_expiration_date("targets") == expiration_date


def test_rotate_signing_key_without_commit(
    auth_repo_with_delegations: AuthenticationRepository,
    keystore_delegations: Path,
    pin_manager: PinManager,
):
    repo_path = str(auth_repo_with_delegations.path)
    old_keyid = auth_repo_with_delegations.get_keyids_of_role("delegated_role")[0]
    head_commit = auth_repo_with_delegations.head_commit()

    _rotate_rsa_key_without_push(
        repo_path,
        pin_manager,
        old_keyid,
        keystore_delegations / "innermost_role",
        keystore_delegations,
        commit=False,
    )

    auth_repo = AuthenticationRepository(path=repo_path)
    assert old_keyid not in auth_repo.get_keyids_of_role("delegated_role")
    assert auth_repo.head_commit() == head_commit
    assert auth_repo.something_to_commit()


def test_rotate_signing_key_when_interrupted_after_revoking(
    auth_repo_with_delegations: AuthenticationRepository,
    keystore_delegations: Path,
    pin_manager: PinManager,
):
    repo_path = str(auth_repo_with_delegations.path)
    old_keyid = auth_repo_with_delegations.get_keyids_of_role("targets")[0]
    head_commit = auth_repo_with_delegations.head_commit()
    calls = []

    def load_signers_until_ctrl_c(*args, **kwargs):
        calls.append(args)
        if len(calls) == 2:
            raise KeyboardInterrupt
        return load_signers_of_roles(*args, **kwargs)

    with mock.patch(
        "taf.api.roles.load_signers_of_roles", side_effect=load_signers_until_ctrl_c
    ), pytest.raises(KeyboardInterrupt):
        _rotate_rsa_key_without_push(
            repo_path,
            pin_manager,
            old_keyid,
            keystore_delegations / "innermost_role",
            keystore_delegations,
        )

    auth_repo = AuthenticationRepository(path=repo_path)
    assert auth_repo.head_commit() == head_commit
    assert not auth_repo.something_to_commit()


def test_rotate_signing_key_when_old_key_is_lost(
    auth_repo_with_delegations: AuthenticationRepository,
    keystore_delegations_copy: Path,
    pin_manager: PinManager,
    real_public_key,
):
    repo_path = str(auth_repo_with_delegations.path)
    old_keyid = real_public_key("delegated_role1").keyid
    (keystore_delegations_copy / "delegated_role1").unlink()

    _rotate_rsa_key_without_push(
        repo_path,
        pin_manager,
        old_keyid,
        keystore_delegations_copy / "innermost_role",
        keystore_delegations_copy,
    )

    auth_repo = AuthenticationRepository(path=repo_path)
    assert old_keyid not in auth_repo.get_keyids_of_role("delegated_role")
    validate_repository(repo_path)


def test_rotate_lost_key_of_targets_and_its_delegated_role(
    auth_repo_with_delegations: AuthenticationRepository,
    keystore_delegations_copy: Path,
    pin_manager: PinManager,
    real_public_key,
):
    repo_path = str(auth_repo_with_delegations.path)
    old_keyid = real_public_key("targets1").keyid
    new_keyid = real_public_key("innermost_role").keyid
    add_signing_key(
        path=repo_path,
        pin_manager=pin_manager,
        roles=["delegated_role"],
        pub_key_path=str(keystore_delegations_copy / "targets1.pub"),
        keystore=str(keystore_delegations_copy),
        push=False,
        commit_msg="Add targets1 key to delegated_role",
        scheme=DEFAULT_RSA_SIGNATURE_SCHEME,
    )
    # targets can then only be signed by the new key
    (keystore_delegations_copy / "targets1").unlink()
    (keystore_delegations_copy / "targets2").unlink()

    with mock.patch("click.confirm", return_value=True), mock.patch(
        "taf.signers.loaders.secret_yes_no_prompt", return_value=False
    ):
        _rotate_rsa_key_without_push(
            repo_path,
            pin_manager,
            old_keyid,
            keystore_delegations_copy / "innermost_role",
            keystore_delegations_copy,
        )

    auth_repo = AuthenticationRepository(path=repo_path)
    for role in ["targets", "delegated_role"]:
        assert old_keyid not in auth_repo.get_keyids_of_role(role)
        assert new_keyid in auth_repo.get_keyids_of_role(role)
    validate_repository(repo_path)


@pytest.mark.parametrize("role", ["snapshot", "timestamp", "inner_role"])
def test_rotate_only_key_of_role_when_it_is_lost(
    role: str,
    auth_repo_with_delegations: AuthenticationRepository,
    keystore_delegations_copy: Path,
    pin_manager: PinManager,
    real_public_key,
):
    repo_path = str(auth_repo_with_delegations.path)
    old_keyid = real_public_key(role).keyid
    (keystore_delegations_copy / role).unlink()

    _rotate_rsa_key_without_push(
        repo_path,
        pin_manager,
        old_keyid,
        keystore_delegations_copy / "innermost_role",
        keystore_delegations_copy,
    )

    auth_repo = AuthenticationRepository(path=repo_path)
    assert auth_repo.get_keyids_of_role(role) == [
        real_public_key("innermost_role").keyid
    ]
    validate_repository(repo_path)


def test_rotate_root_key_when_previous_threshold_needs_old_key(
    auth_repo_with_delegations: AuthenticationRepository,
    keystore_delegations_copy: Path,
    pin_manager: PinManager,
    real_public_key,
):
    repo_path = str(auth_repo_with_delegations.path)
    old_keyid = real_public_key("root1").keyid
    (keystore_delegations_copy / "root2").unlink()

    with mock.patch("taf.signers.loaders.secret_yes_no_prompt", return_value=False):
        _rotate_rsa_key_without_push(
            repo_path,
            pin_manager,
            old_keyid,
            keystore_delegations_copy / "innermost_role",
            keystore_delegations_copy,
        )

    auth_repo = AuthenticationRepository(path=repo_path)
    assert old_keyid not in auth_repo.get_keyids_of_role("root")
    assert old_keyid in auth_repo.open("root").signatures
    validate_repository(repo_path)


def test_rotate_root_key_when_previous_threshold_cannot_be_loaded(
    auth_repo_with_delegations: AuthenticationRepository,
    keystore_delegations_copy: Path,
    pin_manager: PinManager,
    real_public_key,
):
    repo_path = str(auth_repo_with_delegations.path)
    old_keyid = real_public_key("root1").keyid
    (keystore_delegations_copy / "root2").unlink()
    (keystore_delegations_copy / "root3").unlink()
    head_commit = auth_repo_with_delegations.head_commit()

    with mock.patch("click.confirm", return_value=False), pytest.raises(TAFError):
        _rotate_rsa_key_without_push(
            repo_path,
            pin_manager,
            old_keyid,
            keystore_delegations_copy / "innermost_role",
            keystore_delegations_copy,
        )

    auth_repo = AuthenticationRepository(path=repo_path)
    assert auth_repo.head_commit() == head_commit
    assert not auth_repo.something_to_commit()
