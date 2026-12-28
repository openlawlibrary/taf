import json

import pytest
from taf.auth_repo import AuthenticationRepository
from taf.constants import INFO_JSON_PATH, SPEC_VERSION_KEY
from taf.exceptions import UpdateFailedError
from taf.tests.test_updater.conftest import (
    DESTINATION_EXISTS_PATTERN,
    TARGET_FILE_MISSING_PATTERN,
    UNSUPPORTED_SPEC_VERSION_PATTERN,
    sign_target_repositories,
    GIT_NOT_FOUND_PATTERN,
    KEYSTORE_PATH,
    TARGET_HASH_MISMATCH_PATTERN,
    INVALID_KEYS_PATTERN,
    INVALID_METADATA_PATTERN,
    METADATA_EXPIRED,
    NO_INFO_JSON,
    TARGET_COMMIT_AFTER_LAST_VALIDATED_PATTERN,
    TARGET_COMMIT_MISMATCH_PATTERN,
    TARGET_MISSMATCH_PATTERN,
    UPDATE_ERROR_PATTERN,
    WRONG_UPDATE_TYPE_OFFICIAL_REPO,
    WRONG_UPDATE_TYPE_TEST_REPO,
    SetupManager,
    add_new_role_and_target_repo,
    SetupState,
    add_unauthenticated_commit_to_target_repo,
    add_unauthenticated_commits_to_all_target_repos,
    add_valid_target_commits,
    add_valid_unauthenticated_commits,
    clone_client_repo,
    point_target_to_unsigned_commit,
    set_allow_unauthenticated_commits,
    squash_into_one_commit,
    swap_last_two_commits,
    update_metadata_invalid_signature,
    update_expiration_dates,
    update_info_json,
    update_role_metadata_without_signing,
    update_timestamp_metadata_invalid_signature,
)
from taf.tests.test_updater.update_utils import (
    check_if_last_validated_commit_exists,
    clone_repositories,
    update_invalid_repos_and_check_if_repos_exist,
    verify_repos_exist,
)
from taf.updater.types.update import OperationType, UpdateType
from taf.updater.updater import UpdateConfig, clone_repository


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [{"name": "target1"}, {"name": "target2"}],
        },
    ],
    indirect=True,
)
def test_clone_invalid_target_repositories_top_commits_unsigned(
    origin_auth_repo, client_dir
):

    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(add_unauthenticated_commits_to_all_target_repos)
    setup_manager.execute_tasks()

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.CLONE,
        origin_auth_repo,
        client_dir,
        TARGET_COMMIT_AFTER_LAST_VALIDATED_PATTERN,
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
def test_clone_invalid_target_repositories_reports_all_unsigned_repos(
    origin_auth_repo, client_dir
):
    # both target1 and target2 get an unauthenticated commit - the error
    # raised for the clone must name both, not just the first one found
    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(add_unauthenticated_commits_to_all_target_repos)
    setup_manager.execute_tasks()

    config = UpdateConfig(
        operation=OperationType.CLONE,
        remote_url=str(origin_auth_repo.path),
        update_from_filesystem=True,
        path=str(client_dir / origin_auth_repo.name),
        library_dir=str(client_dir),
        no_upstream=False,
    )
    with pytest.raises(UpdateFailedError) as exc_info:
        clone_repository(config)

    message = str(exc_info.value)
    assert "target1" in message
    assert "target2" in message


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [{"name": "target1"}, {"name": "target2"}],
        },
    ],
    indirect=True,
)
def test_clone_invalid_target_repositories_contain_unsigned_commits(
    origin_auth_repo, client_dir
):

    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(add_unauthenticated_commits_to_all_target_repos)
    setup_manager.add_task(add_valid_target_commits)
    setup_manager.execute_tasks()

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.CLONE,
        origin_auth_repo,
        client_dir,
        TARGET_MISSMATCH_PATTERN,
        True,
    )
    client_auth_repo = AuthenticationRepository(client_dir, origin_auth_repo.name)
    # make sure that the last validated commit does not exist
    check_if_last_validated_commit_exists(client_auth_repo, True)


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [
                {"name": "target1", "allow_unauthenticated_commits": True},
                {"name": "target2"},
            ],
        },
    ],
    indirect=True,
)
def test_clone_invalid_unauthenticated_commits_after_disallowing(
    origin_auth_repo, client_dir
):
    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(add_valid_target_commits)
    setup_manager.add_task(
        set_allow_unauthenticated_commits,
        kwargs={"allow": False, "target_name": "target1"},
    )
    setup_manager.add_task(
        add_unauthenticated_commit_to_target_repo, kwargs={"target_name": "target1"}
    )
    setup_manager.add_task(add_valid_target_commits)
    setup_manager.execute_tasks()

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.CLONE,
        origin_auth_repo,
        client_dir,
        TARGET_MISSMATCH_PATTERN,
        True,
    )
    client_auth_repo = AuthenticationRepository(client_dir, origin_auth_repo.name)
    # make sure that the last validated commit does not exist
    check_if_last_validated_commit_exists(client_auth_repo, True)


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [
                {"name": "target1", "allow_unauthenticated_commits": True},
                {"name": "target2"},
            ],
        },
    ],
    indirect=True,
)
def test_clone_invalid_unauthenticated_commits_after_removing_allow_key(
    origin_auth_repo, client_dir
):
    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(add_valid_target_commits)
    setup_manager.add_task(
        set_allow_unauthenticated_commits,
        kwargs={"allow": None, "target_name": "target1"},
    )
    setup_manager.add_task(
        add_unauthenticated_commit_to_target_repo, kwargs={"target_name": "target1"}
    )
    setup_manager.add_task(add_valid_target_commits)
    setup_manager.execute_tasks()

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.CLONE,
        origin_auth_repo,
        client_dir,
        TARGET_MISSMATCH_PATTERN,
        True,
    )
    client_auth_repo = AuthenticationRepository(client_dir, origin_auth_repo.name)
    # make sure that the last validated commit does not exist
    check_if_last_validated_commit_exists(client_auth_repo, True)


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [
                {"name": "target1", "allow_unauthenticated_commits": True},
                {"name": "target2"},
            ],
        },
    ],
    indirect=True,
)
def test_clone_invalid_disallowing_unauthenticated_commits_with_pending_gap(
    origin_auth_repo, client_dir
):
    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(add_valid_target_commits)
    setup_manager.add_task(add_valid_unauthenticated_commits, kwargs={"repetitions": 2})
    setup_manager.add_task(
        set_allow_unauthenticated_commits,
        kwargs={
            "allow": False,
            "target_name": "target1",
            "sign_target_pointers": True,
        },
    )
    setup_manager.execute_tasks()

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.CLONE,
        origin_auth_repo,
        client_dir,
        TARGET_MISSMATCH_PATTERN,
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
        }
    ],
    indirect=True,
)
def test_clone_invalid_delegation_loop_added_without_signing(
    origin_auth_repo, client_dir
):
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
        OperationType.CLONE,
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
def test_clone_invalid_metadata_added_without_updating_snapshot(
    origin_auth_repo, client_dir
):
    metadata_dir = origin_auth_repo.path / "metadata"
    (metadata_dir / "new_role.json").write_text(
        (metadata_dir / "targets.json").read_text()
    )
    origin_auth_repo.commit("Add metadata without updating snapshot")

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.CLONE,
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
def test_clone_invalid_metadata_changed_without_updating_snapshot(
    origin_auth_repo, client_dir
):
    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(
        update_role_metadata_without_signing, kwargs={"role": "targets"}
    )
    setup_manager.execute_tasks()
    origin_auth_repo.commit("Update targets metadata without updating snapshot")

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.CLONE,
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
def test_clone_invalid_name_changed_in_unsigned_commit(origin_auth_repo, client_dir):
    info_json_path = origin_auth_repo.path / INFO_JSON_PATH
    info_json_path.write_text(json.dumps({"namespace": "other", "name": "auth"}))
    origin_auth_repo.commit("Change info.json without signing")

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.CLONE,
        origin_auth_repo,
        client_dir,
        UPDATE_ERROR_PATTERN,
        expect_partial_update=True,
        auth_repo_name_exists=False,
    )

    assert not (client_dir / "other").exists()
    assert (client_dir / origin_auth_repo.name).is_dir()


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [{"name": "target1"}, {"name": "target2"}],
        }
    ],
    indirect=True,
)
def test_clone_invalid_repositories_json_deleted_without_signing(
    origin_auth_repo, client_dir
):
    (origin_auth_repo.path / "targets" / "repositories.json").unlink()
    origin_auth_repo.commit("Delete repositories.json without signing")

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.CLONE,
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
def test_clone_invalid_snapshot_changed_without_updating_timestamp(
    origin_auth_repo, client_dir
):
    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(
        update_metadata_invalid_signature, kwargs={"role": "snapshot"}
    )
    setup_manager.execute_tasks()

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.CLONE,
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
def test_clone_invalid_target_changed_in_unsigned_commit_when_delegated_metadata_expired(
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

    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(
        add_unauthenticated_commit_to_target_repo, kwargs={"target_name": "target3"}
    )
    setup_manager.add_task(
        point_target_to_unsigned_commit, kwargs={"target_name": "target3"}
    )
    setup_manager.execute_tasks()

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.CLONE,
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
def test_clone_invalid_target_changed_in_unsigned_commit_when_metadata_expired(
    origin_auth_repo, client_dir
):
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
        OperationType.CLONE,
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
def test_clone_invalid_target_file_deleted_without_signing(
    origin_auth_repo, client_dir
):
    namespace = origin_auth_repo.name.split("/")[0]
    (origin_auth_repo.path / "targets" / namespace / "target1").unlink()
    origin_auth_repo.commit("Delete a target file without signing")

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.CLONE,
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
        }
    ],
    indirect=True,
)
def test_clone_invalid_target_invalid_metadata(origin_auth_repo, client_dir):

    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(update_expiration_dates, kwargs={"repetitions": 2})
    setup_manager.add_task(swap_last_two_commits)
    setup_manager.execute_tasks()

    # On CI, the error message is not always the same, but always reports that the metadata is invalid
    # so use a more generic error pattern for now
    update_invalid_repos_and_check_if_repos_exist(
        OperationType.CLONE,
        origin_auth_repo,
        client_dir,
        UPDATE_ERROR_PATTERN,
        True,
    )
    client_auth_repo = AuthenticationRepository(client_dir, origin_auth_repo.name)
    # make sure that the last validated commit does not exist
    check_if_last_validated_commit_exists(client_auth_repo, True)


@pytest.mark.parametrize(
    "origin_auth_repo, existing_target_repositories",
    [
        (
            {
                "targets_config": [{"name": "target1"}, {"name": "target2"}],
            },
            ["target1"],
        ),
        (
            {
                "targets_config": [{"name": "target1"}, {"name": "target2"}],
            },
            ["target1", "target2"],
        ),
    ],
    indirect=["origin_auth_repo"],
)
def test_clone_invalid_target_repositories_targets_exist(
    origin_auth_repo, existing_target_repositories, client_dir
):

    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(add_unauthenticated_commits_to_all_target_repos)
    setup_manager.add_task(add_valid_target_commits)
    setup_manager.execute_tasks()

    for existing_repository in existing_target_repositories:
        repo_name = f"{origin_auth_repo.name.split('/')[0]}/{existing_repository}"
        client_repo = clone_client_repo(
            repo_name, origin_auth_repo.path.parent.parent, client_dir
        )
        assert client_repo.path.is_dir()

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.CLONE,
        origin_auth_repo,
        client_dir,
        TARGET_COMMIT_MISMATCH_PATTERN,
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
        }
    ],
    indirect=True,
)
def test_clone_invalid_target_invalid_singature(origin_auth_repo, client_dir):

    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(update_timestamp_metadata_invalid_signature)
    setup_manager.execute_tasks()

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.CLONE,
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
        }
    ],
    indirect=True,
)
def test_clone_invalid_single_commit(origin_auth_repo, client_dir):
    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(update_timestamp_metadata_invalid_signature)
    setup_manager.add_task(squash_into_one_commit)
    setup_manager.execute_tasks()

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.CLONE,
        origin_auth_repo,
        client_dir,
        INVALID_KEYS_PATTERN,
        False,
    )


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [{"name": "target1"}, {"name": "target2"}],
            "is_test_repo": False,
        }
    ],
    indirect=True,
)
def test_clone_invalid_wrong_update_type_when_official_repo(
    origin_auth_repo, client_dir
):

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.CLONE,
        origin_auth_repo,
        client_dir,
        WRONG_UPDATE_TYPE_OFFICIAL_REPO,
        False,
        expected_repo_type=UpdateType.TEST,
    )
    client_auth_repo = AuthenticationRepository(client_dir, origin_auth_repo.name)
    # make sure that the last validated commit does not exist
    check_if_last_validated_commit_exists(client_auth_repo, False)


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [{"name": "target1"}, {"name": "target2"}],
            "is_test_repo": True,
        },
    ],
    indirect=True,
)
def test_clone_invalid_wrong_update_type_when_test_repo(origin_auth_repo, client_dir):
    update_invalid_repos_and_check_if_repos_exist(
        OperationType.CLONE,
        origin_auth_repo,
        client_dir,
        WRONG_UPDATE_TYPE_TEST_REPO,
        False,
        expected_repo_type=UpdateType.OFFICIAL,
    )
    client_auth_repo = AuthenticationRepository(client_dir, origin_auth_repo.name)
    # make sure that the last validated commit does not exist
    check_if_last_validated_commit_exists(client_auth_repo, False)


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
def test_clone_invalid_when_expired_metadata_strict_flag(origin_auth_repo, client_dir):
    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(update_expiration_dates, kwargs={"date": "2021-01-01"})
    setup_manager.execute_tasks()

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.CLONE,
        origin_auth_repo,
        client_dir,
        METADATA_EXPIRED,
        False,
        strict=True,
    )


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "setup_type": SetupState.NO_INFO_JSON,
            "targets_config": [{"name": "target1"}, {"name": "target2"}],
        },
    ],
    indirect=True,
)
def test_clone_invalid_when_no_info_json_and_no_path(origin_auth_repo, client_dir):

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.CLONE,
        origin_auth_repo,
        client_dir,
        NO_INFO_JSON,
        expect_partial_update=False,
        auth_repo_name_exists=False,
    )
    client_auth_repo = AuthenticationRepository(client_dir, origin_auth_repo.name)
    # make sure that the last validated commit does not exist
    check_if_last_validated_commit_exists(client_auth_repo, False)


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [{"name": "target1"}, {"name": "target2"}],
        },
    ],
    indirect=True,
)
def test_clone_invalid_when_repo_exists_and_no_path(origin_auth_repo, client_dir):
    clone_repositories(origin_auth_repo, client_dir)
    client_auth_repo = AuthenticationRepository(client_dir, origin_auth_repo.name)
    head_commit = client_auth_repo.head_commit()

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.CLONE,
        origin_auth_repo,
        client_dir,
        DESTINATION_EXISTS_PATTERN,
        expect_partial_update=False,
        auth_repo_name_exists=False,
    )
    assert client_auth_repo.head_commit() == head_commit


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [{"name": "target1"}, {"name": "target2"}],
        },
    ],
    indirect=True,
)
def test_clone_invalid_when_git_is_not_installed(
    origin_auth_repo, client_dir, tmp_path, monkeypatch
):
    monkeypatch.setenv("PATH", str(tmp_path))

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.CLONE,
        origin_auth_repo,
        client_dir,
        GIT_NOT_FOUND_PATTERN,
        expect_partial_update=False,
    )


# # @pytest.mark.parametrize(
# #     "test_name, expected_error, repo_name_exists, expect_partial_update, should_last_validated_exist",
# #     [
# #         # TODO: re-enable when old-snapshot validation is fully supported
# #         # Issue: https://github.com/openlawlibrary/taf/issues/385
# #         # (
# #         #     "test-updater-updated-root-old-snapshot",
# #         #     INVALID_METADATA_PATTERN,
# #         #     True,
# #         #     False,
# #         #     False,
# #         # ),
# # )


@pytest.mark.parametrize(
    "origin_auth_repo",
    [{"targets_config": [{"name": "target1"}]}],
    indirect=True,
)
def test_clone_invalid_when_spec_version_declared(origin_auth_repo, client_dir):
    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(add_valid_target_commits)
    setup_manager.add_task(
        update_info_json, kwargs={"fields": {SPEC_VERSION_KEY: "1.0"}}
    )
    setup_manager.execute_tasks()
    last_legacy_commit = origin_auth_repo.all_commits_on_branch()[-2]

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.CLONE,
        origin_auth_repo,
        client_dir,
        UNSUPPORTED_SPEC_VERSION_PATTERN,
        True,
    )
    client_auth_repo = AuthenticationRepository(client_dir, origin_auth_repo.name)
    assert client_auth_repo.last_validated_commit == last_legacy_commit.hash
