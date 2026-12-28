import json
from pathlib import Path

from taf.models.types import Commitish
import pytest
from taf.auth_repo import AuthenticationRepository
from taf.constants import SPEC_VERSION_KEY
from taf.tests.test_updater.conftest import (
    TARGET_FILE_MISSING_PATTERN,
    UNSUPPORTED_SPEC_VERSION_PATTERN,
    sign_target_repositories,
    KEYSTORE_PATH,
    TARGET_HASH_MISMATCH_PATTERN,
    DEFAULT_BRANCH_NOT_FOUND_PATTERN,
    INVALID_KEYS_PATTERN,
    INVALID_METADATA_PATTERN,
    LVC_NOT_IN_REMOTE_PATTERN,
    METADATA_EXPIRED,
    FILE_TOO_LARGE_PATTERN,
    TARGET_MISSING_BRANCH_PATTERN,
    TARGET_MISSMATCH_PATTERN,
    TARGET_MISSMATCH_UNAUTHENTICATED_PATTERN,
    UNCOMMITTED_CHANGES,
    OLD_LVC_FORMAT_ERROR_PATTERN,
    SetupManager,
    add_new_role_and_target_repo,
    add_unauthenticated_commit_to_target_repo,
    add_unauthenticated_commits_to_all_target_repos,
    add_valid_target_commits,
    create_file_without_committing,
    delete_target_branch,
    pad_file_without_signing,
    point_target_to_unsigned_commit,
    set_last_validated_commit_of_auth_repo,
    switch_target_branch_and_sign,
    update_expiration_dates,
    update_info_json,
    update_metadata_invalid_signature,
    update_role_metadata_without_signing,
    update_timestamp_metadata_invalid_signature,
    replace_with_old_last_validated_commit_format,
)
from taf.tests.test_updater.update_utils import (
    check_if_last_validated_commit_exists,
    clone_repositories,
    update_invalid_repos_and_check_if_repos_exist,
    verify_repos_exist,
)
from taf.updater.types.update import OperationType
from taf.updater.updater import (
    UpdateConfig,
    update_repository,
    validate_repository,
)
from taf.updater.lifecycle_handlers import Event
from taf.exceptions import UpdateFailedError, ValidationFailedError

from taf.git import GitRepository
from taf.pygit import PyGitRepository


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [{"name": "target1"}, {"name": "target2"}],
        }
    ],
    indirect=True,
)
def test_update_invalid_metadata_larger_than_allowed(origin_auth_repo, client_dir):
    clone_repositories(origin_auth_repo, client_dir)

    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(
        pad_file_without_signing,
        kwargs={"file_path": "metadata/timestamp.json", "size": 20000},
    )
    setup_manager.execute_tasks()
    padded_blob_id = origin_auth_repo._git("rev-parse HEAD:metadata/timestamp.json")

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.UPDATE,
        origin_auth_repo,
        client_dir,
        FILE_TOO_LARGE_PATTERN,
        True,
    )
    assert padded_blob_id not in PyGitRepository._files_cache


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [{"name": "target1"}, {"name": "target2"}],
        }
    ],
    indirect=True,
)
def test_update_invalid_target_file_larger_than_signed(origin_auth_repo, client_dir):
    clone_repositories(origin_auth_repo, client_dir)

    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(
        pad_file_without_signing,
        kwargs={"file_path": "targets/repositories.json", "size": 1},
    )
    setup_manager.execute_tasks()

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.UPDATE,
        origin_auth_repo,
        client_dir,
        FILE_TOO_LARGE_PATTERN,
        True,
    )


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [{"name": "target1"}, {"name": "target2"}],
        }
    ],
    indirect=True,
)
def test_update_invalid_delegation_loop_added_without_signing(
    origin_auth_repo, client_dir
):
    clone_repositories(origin_auth_repo, client_dir)

    metadata_dir = origin_auth_repo.path / "metadata"
    targets = json.loads((metadata_dir / "targets.json").read_text())
    targets["signed"]["delegations"] = {
        "keys": {},
        "roles": [
            {
                "name": "loop",
                "keyids": [],
                "threshold": 1,
                "paths": ["loop/*"],
                "terminating": False,
            }
        ],
    }
    # the new role delegates to itself
    (metadata_dir / "targets.json").write_text(json.dumps(targets))
    (metadata_dir / "loop.json").write_text(json.dumps(targets))
    origin_auth_repo.commit("Add a delegation loop without signing")

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.UPDATE,
        origin_auth_repo,
        client_dir,
        INVALID_METADATA_PATTERN,
        True,
    )
    client_auth_repo = AuthenticationRepository(client_dir, origin_auth_repo.name)
    assert (
        client_auth_repo.last_validated_commit != origin_auth_repo.head_commit().value
    )


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [{"name": "target1"}, {"name": "target2"}],
        }
    ],
    indirect=True,
)
def test_update_invalid_metadata_added_without_updating_snapshot(
    origin_auth_repo, client_dir
):
    clone_repositories(origin_auth_repo, client_dir)

    metadata_dir = origin_auth_repo.path / "metadata"
    (metadata_dir / "new_role.json").write_text(
        (metadata_dir / "targets.json").read_text()
    )
    origin_auth_repo.commit("Add metadata without updating snapshot")

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.UPDATE,
        origin_auth_repo,
        client_dir,
        INVALID_METADATA_PATTERN,
        True,
    )
    client_auth_repo = AuthenticationRepository(client_dir, origin_auth_repo.name)
    assert (
        client_auth_repo.last_validated_commit != origin_auth_repo.head_commit().value
    )


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [{"name": "target1"}, {"name": "target2"}],
        }
    ],
    indirect=True,
)
def test_update_invalid_metadata_changed_without_updating_snapshot(
    origin_auth_repo, client_dir
):
    clone_repositories(origin_auth_repo, client_dir)

    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(
        update_role_metadata_without_signing, kwargs={"role": "targets"}
    )
    setup_manager.execute_tasks()
    origin_auth_repo.commit("Update targets metadata without updating snapshot")

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.UPDATE,
        origin_auth_repo,
        client_dir,
        INVALID_METADATA_PATTERN,
        True,
    )
    client_auth_repo = AuthenticationRepository(client_dir, origin_auth_repo.name)
    assert (
        client_auth_repo.last_validated_commit != origin_auth_repo.head_commit().value
    )


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [{"name": "target1"}, {"name": "target2"}],
        }
    ],
    indirect=True,
)
def test_update_invalid_repositories_json_deleted_without_signing(
    origin_auth_repo, client_dir
):
    clone_repositories(origin_auth_repo, client_dir)

    (origin_auth_repo.path / "targets" / "repositories.json").unlink()
    origin_auth_repo.commit("Delete repositories.json without signing")

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.UPDATE,
        origin_auth_repo,
        client_dir,
        TARGET_FILE_MISSING_PATTERN,
        True,
    )
    client_auth_repo = AuthenticationRepository(client_dir, origin_auth_repo.name)
    assert (
        client_auth_repo.last_validated_commit != origin_auth_repo.head_commit().value
    )
    verify_repos_exist(client_dir, origin_auth_repo)


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [{"name": "target1"}, {"name": "target2"}],
        }
    ],
    indirect=True,
)
def test_update_invalid_snapshot_changed_without_updating_timestamp(
    origin_auth_repo, client_dir
):
    clone_repositories(origin_auth_repo, client_dir)

    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(
        update_metadata_invalid_signature, kwargs={"role": "snapshot"}
    )
    setup_manager.execute_tasks()

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.UPDATE,
        origin_auth_repo,
        client_dir,
        INVALID_METADATA_PATTERN,
        True,
    )
    client_auth_repo = AuthenticationRepository(client_dir, origin_auth_repo.name)
    assert (
        client_auth_repo.last_validated_commit != origin_auth_repo.head_commit().value
    )


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [{"name": "target1"}, {"name": "target2"}],
        }
    ],
    indirect=True,
)
def test_update_invalid_target_changed_in_unsigned_commit_when_delegated_metadata_expired(
    origin_auth_repo, origin_dir, client_dir
):
    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(
        add_new_role_and_target_repo,
        kwargs={
            "date": "2021-01-01",
            "target_name": "target3",
            "role_name": "delegated_role1",
        },
    )
    setup_manager.add_task(
        sign_target_repositories,
        kwargs={
            "date": "2021-01-01",
            "library_dir": origin_dir,
            "repo_name": origin_auth_repo.name,
            "keystore": KEYSTORE_PATH,
        },
    )
    setup_manager.add_task(
        update_expiration_dates, kwargs={"roles": ["targets", "snapshot", "timestamp"]}
    )
    setup_manager.execute_tasks()

    clone_repositories(origin_auth_repo, client_dir)

    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(
        add_unauthenticated_commit_to_target_repo, kwargs={"target_name": "target3"}
    )
    setup_manager.add_task(
        point_target_to_unsigned_commit, kwargs={"target_name": "target3"}
    )
    setup_manager.execute_tasks()

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.UPDATE,
        origin_auth_repo,
        client_dir,
        TARGET_HASH_MISMATCH_PATTERN,
        True,
    )
    client_auth_repo = AuthenticationRepository(client_dir, origin_auth_repo.name)
    assert (
        client_auth_repo.last_validated_commit != origin_auth_repo.head_commit().value
    )


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "date": "2020-01-01",
            "targets_config": [{"name": "target1"}, {"name": "target2"}],
        }
    ],
    indirect=True,
)
def test_update_invalid_target_changed_in_unsigned_commit_when_metadata_expired(
    origin_auth_repo, client_dir
):
    clone_repositories(origin_auth_repo, client_dir)

    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(update_expiration_dates, kwargs={"date": "2021-01-01"})
    setup_manager.add_task(
        add_unauthenticated_commit_to_target_repo, kwargs={"target_name": "target1"}
    )
    setup_manager.add_task(
        point_target_to_unsigned_commit, kwargs={"target_name": "target1"}
    )
    setup_manager.execute_tasks()

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.UPDATE,
        origin_auth_repo,
        client_dir,
        TARGET_HASH_MISMATCH_PATTERN,
        True,
    )
    client_auth_repo = AuthenticationRepository(client_dir, origin_auth_repo.name)
    assert (
        client_auth_repo.last_validated_commit != origin_auth_repo.head_commit().value
    )


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [{"name": "target1"}, {"name": "target2"}],
        }
    ],
    indirect=True,
)
def test_update_invalid_when_no_new_commits_and_metadata_expired_strict_flag(
    origin_auth_repo, client_dir
):
    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(update_expiration_dates, kwargs={"date": "2021-01-01"})
    setup_manager.execute_tasks()
    clone_repositories(origin_auth_repo, client_dir)

    for no_upstream in (True, False):
        update_invalid_repos_and_check_if_repos_exist(
            OperationType.UPDATE,
            origin_auth_repo,
            client_dir,
            METADATA_EXPIRED,
            True,
            strict=True,
            no_upstream=no_upstream,
        )


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [{"name": "target1"}, {"name": "target2"}],
        }
    ],
    indirect=True,
)
def test_update_invalid_target_file_deleted_without_signing(
    origin_auth_repo, client_dir
):
    clone_repositories(origin_auth_repo, client_dir)

    namespace = origin_auth_repo.name.split("/")[0]
    (origin_auth_repo.path / "targets" / namespace / "target1").unlink()
    origin_auth_repo.commit("Delete a target file without signing")

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.UPDATE,
        origin_auth_repo,
        client_dir,
        TARGET_FILE_MISSING_PATTERN,
        True,
    )
    client_auth_repo = AuthenticationRepository(client_dir, origin_auth_repo.name)
    assert (
        client_auth_repo.last_validated_commit != origin_auth_repo.head_commit().value
    )


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [{"name": "target1"}, {"name": "target2"}],
        },
    ],
    indirect=True,
)
def test_update_invalid_target_repositories_contain_unsigned_commits(
    origin_auth_repo, client_dir
):

    clone_repositories(
        origin_auth_repo,
        client_dir,
    )

    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(add_valid_target_commits)
    setup_manager.add_task(add_unauthenticated_commits_to_all_target_repos)
    setup_manager.add_task(add_valid_target_commits)
    setup_manager.execute_tasks()

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.UPDATE,
        origin_auth_repo,
        client_dir,
        TARGET_MISSMATCH_PATTERN,
        True,
    )


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [{"name": "target1"}, {"name": "target2"}],
        },
    ],
    indirect=True,
)
def test_update_invalid_unauthenticated_commit_error_names_the_cause(
    origin_auth_repo, client_dir
):
    clone_repositories(
        origin_auth_repo,
        client_dir,
    )

    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(add_valid_target_commits)
    setup_manager.add_task(add_unauthenticated_commits_to_all_target_repos)
    setup_manager.add_task(add_valid_target_commits)
    setup_manager.execute_tasks()

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.UPDATE,
        origin_auth_repo,
        client_dir,
        TARGET_MISSMATCH_UNAUTHENTICATED_PATTERN,
        True,
    )


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [{"name": "target1"}, {"name": "target2"}],
        },
    ],
    indirect=True,
)
def test_update_with_uncommitted_target_changes_and_upstream_updates_fails(
    origin_auth_repo, client_dir
):
    clone_repositories(
        origin_auth_repo,
        client_dir,
    )

    create_file_without_committing(origin_auth_repo, client_dir)

    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(add_valid_target_commits)
    setup_manager.execute_tasks()

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.UPDATE,
        origin_auth_repo,
        client_dir,
        UNCOMMITTED_CHANGES,
        True,
    )


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [{"name": "target1"}, {"name": "target2"}],
        },
    ],
    indirect=True,
)
def test_update_failure_populates_update_data_on_raised_error(
    origin_auth_repo, client_dir
):
    clone_repositories(
        origin_auth_repo,
        client_dir,
    )

    create_file_without_committing(origin_auth_repo, client_dir)

    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(add_valid_target_commits)
    setup_manager.execute_tasks()

    config = UpdateConfig(
        operation=OperationType.UPDATE,
        remote_url=str(origin_auth_repo.path),
        update_from_filesystem=True,
        path=str(client_dir / origin_auth_repo.name),
        library_dir=str(client_dir),
    )

    with pytest.raises(UpdateFailedError) as exc_info:
        update_repository(config)

    update_data = exc_info.value.update_data
    assert update_data is not None
    assert update_data["event"] == f"event/{Event.FAILED.value}"
    assert update_data["error_msg"]


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [{"name": "target1"}, {"name": "target2"}],
        },
    ],
    indirect=True,
)
def test_update_with_invalid_last_validated_commit(origin_auth_repo, client_dir):
    clone_repositories(origin_auth_repo, client_dir)

    invalid_commit_sha = Commitish.from_hash("66d7f48e972f9fa25196523f469227dfcd85c994")
    client_auth_repo = AuthenticationRepository(client_dir, origin_auth_repo.name)
    clients_setup_manager = SetupManager(client_auth_repo)
    clients_setup_manager.add_task(
        set_last_validated_commit_of_auth_repo, kwargs={"commit": invalid_commit_sha}
    )
    clients_setup_manager.execute_tasks()

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.UPDATE,
        origin_auth_repo,
        client_dir,
        LVC_NOT_IN_REMOTE_PATTERN,
        True,
    )


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [{"name": "target1"}, {"name": "target2"}],
        }
    ],
    indirect=True,
)
def test_update_invalid_target_invalid_singature(origin_auth_repo, client_dir):

    clone_repositories(origin_auth_repo, client_dir)

    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(update_timestamp_metadata_invalid_signature)
    setup_manager.add_task(update_expiration_dates)
    setup_manager.execute_tasks()

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.UPDATE,
        origin_auth_repo,
        client_dir,
        INVALID_KEYS_PATTERN,
        True,
    )
    client_auth_repo = AuthenticationRepository(client_dir, origin_auth_repo.name)
    # make sure that the last validated commit does not exist
    check_if_last_validated_commit_exists(client_auth_repo, True)


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [{"name": "target1"}, {"name": "target2"}],
        },
    ],
    indirect=True,
)
def test_update_when_old_last_validated_commit(origin_auth_repo, client_dir):
    clone_repositories(
        origin_auth_repo,
        client_dir,
    )

    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(add_valid_target_commits)
    setup_manager.execute_tasks()

    client_auth_repo = AuthenticationRepository(client_dir, origin_auth_repo.name)
    client_setup_manager = SetupManager(client_auth_repo)
    client_setup_manager.add_task(replace_with_old_last_validated_commit_format)
    client_setup_manager.execute_tasks()

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.UPDATE,
        origin_auth_repo,
        client_dir,
        OLD_LVC_FORMAT_ERROR_PATTERN,
        True,
    )


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [{"name": "target1"}, {"name": "target2"}],
        },
    ],
    indirect=True,
)
def test_update_fails_when_target_repo_missing_referenced_branch(
    origin_auth_repo, client_dir
):
    """The auth repo's target metadata pins target1 at a commit on a branch that
    is not present in the target repository. The updater must fail with a clear
    error naming the target repo and the missing branch, not an IndexError/KeyError."""
    clone_repositories(origin_auth_repo, client_dir)

    missing_branch = "missing-branch"

    setup_manager = SetupManager(origin_auth_repo)
    # record a commit on `missing_branch` of target1 in the auth metadata
    setup_manager.add_task(
        switch_target_branch_and_sign,
        kwargs={"target_name": "target1", "branch_name": missing_branch},
    )
    # then remove that branch from the target repo so the auth repo references
    # a branch the target repo no longer contains
    setup_manager.add_task(
        delete_target_branch,
        kwargs={"target_name": "target1", "branch_name": missing_branch},
    )
    setup_manager.execute_tasks()

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.UPDATE,
        origin_auth_repo,
        client_dir,
        TARGET_MISSING_BRANCH_PATTERN,
        True,
    )


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [{"name": "target1"}, {"name": "target2"}],
        },
    ],
    indirect=True,
)
def test_update_fails_when_default_branch_not_in_local_repo(
    origin_auth_repo, client_dir, monkeypatch
):
    clone_repositories(origin_auth_repo, client_dir)

    monkeypatch.setattr(
        GitRepository,
        "get_default_branch",
        lambda self, url=None: "non-existent-branch",
    )

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.UPDATE,
        origin_auth_repo,
        client_dir,
        DEFAULT_BRANCH_NOT_FOUND_PATTERN,
        True,
    )


@pytest.mark.parametrize(
    "origin_auth_repo",
    [{"targets_config": [{"name": "target1"}]}],
    indirect=True,
)
def test_update_invalid_when_spec_version_declared(origin_auth_repo, client_dir):
    clone_repositories(origin_auth_repo, client_dir)

    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(add_valid_target_commits)
    setup_manager.add_task(
        update_info_json, kwargs={"fields": {SPEC_VERSION_KEY: "1.0"}}
    )
    setup_manager.execute_tasks()
    last_legacy_commit = origin_auth_repo.all_commits_on_branch()[-2]

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.UPDATE,
        origin_auth_repo,
        client_dir,
        UNSUPPORTED_SPEC_VERSION_PATTERN,
        True,
    )
    client_auth_repo = AuthenticationRepository(client_dir, origin_auth_repo.name)
    assert client_auth_repo.last_validated_commit == last_legacy_commit.hash


@pytest.mark.parametrize(
    "origin_auth_repo",
    [{"targets_config": [{"name": "target1"}]}],
    indirect=True,
)
def test_update_and_validate_when_a_step_crashes(origin_auth_repo, client_dir):
    clone_repositories(origin_auth_repo, client_dir)

    client_auth_repo = AuthenticationRepository(client_dir, origin_auth_repo.name)
    Path(
        client_auth_repo.conf_dir, client_auth_repo.LAST_VALIDATED_FILENAME
    ).write_text("not a commit")

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.UPDATE,
        origin_auth_repo,
        client_dir,
        "failed due to error: .+",
        True,
    )
    with pytest.raises(ValidationFailedError, match="failed due to error: .+"):
        validate_repository(client_auth_repo.path, client_dir)
