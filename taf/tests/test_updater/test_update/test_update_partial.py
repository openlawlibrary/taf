from pathlib import Path

import pytest
from taf.auth_repo import AuthenticationRepository
from taf.git import GitRepository
from taf.tests.test_updater.conftest import (
    TARGET_MISSMATCH_PATTERN,
    SetupManager,
    add_new_target_repo,
    add_unauthenticated_commit_to_target_repo,
    add_valid_target_commits,
    break_all_signed_files,
    clone_client_repo,
    pull_client_auth_repo,
    set_head_commit,
    update_target_repo_without_committing,
)
from taf.tests.test_updater.update_utils import (
    UpdateType,
    clone_repositories,
    load_target_repositories,
    update_and_check_commit_shas,
    update_invalid_repos_and_check_if_repos_exist,
    verify_partial_auth_update,
    verify_excluded_lvc_entries,
    verify_repos_exist,
)
from taf.updater.types.update import OperationType


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [{"name": "target1"}, {"name": "target2"}],
        },
    ],
    indirect=True,
)
def test_update_partial_with_invalid_commits(origin_auth_repo, client_dir):
    clone_repositories(
        origin_auth_repo,
        client_dir,
    )
    client_auth_repo_path = client_dir / origin_auth_repo.name
    client_auth_repo = AuthenticationRepository(path=client_auth_repo_path)

    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(add_valid_target_commits)
    setup_manager.execute_tasks()

    setup_manager.add_task(set_head_commit)

    setup_manager.add_task(add_valid_target_commits)
    setup_manager.execute_tasks()

    setup_manager = SetupManager(client_auth_repo)
    setup_manager.add_task(
        update_target_repo_without_committing, kwargs={"target_name": "target1"}
    )
    setup_manager.execute_tasks()

    update_and_check_commit_shas(
        OperationType.UPDATE,
        origin_auth_repo,
        client_dir,
        force=True,
    )


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [
                {"name": "target_same1"},
                {"name": "target_same2"},
                {"name": "target_different"},
            ],
        },
    ],
    indirect=True,
)
def test_update_when_clone_with_excluded_update_all(origin_auth_repo, client_dir):

    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(add_valid_target_commits)
    setup_manager.execute_tasks()

    is_test_repo = origin_auth_repo.is_test_repo
    expected_repo_type = UpdateType.TEST if is_test_repo else UpdateType.OFFICIAL
    update_and_check_commit_shas(
        OperationType.CLONE,
        origin_auth_repo,
        client_dir,
        expected_repo_type=expected_repo_type,
        exclude_filter="'target_same' in repo['name']",
    )
    verify_excluded_lvc_entries(client_dir, origin_auth_repo, excluded=["target_same"])

    update_and_check_commit_shas(
        OperationType.UPDATE,
        origin_auth_repo,
        client_dir,
        expected_repo_type=expected_repo_type,
    )


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [
                {"name": "target_same1"},
                {"name": "target_same2"},
                {"name": "target_different"},
            ],
        },
    ],
    indirect=True,
)
def test_full_update_after_partial_clone(origin_auth_repo, client_dir):
    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(add_valid_target_commits)
    setup_manager.add_task(add_valid_target_commits)
    setup_manager.execute_tasks()
    is_test_repo = origin_auth_repo.is_test_repo
    expected_repo_type = UpdateType.TEST if is_test_repo else UpdateType.OFFICIAL

    update_and_check_commit_shas(
        OperationType.CLONE,
        origin_auth_repo,
        client_dir,
        expected_repo_type=expected_repo_type,
        exclude_filter="'target_same' in repo['name']",
    )
    excluded = ["target_same1", "target_same2"]
    verify_repos_exist(client_dir, origin_auth_repo, excluded)
    verify_excluded_lvc_entries(client_dir, origin_auth_repo, excluded)
    # this update should be successful because we are skipping the invalid repo
    update_and_check_commit_shas(
        OperationType.UPDATE,
        origin_auth_repo,
        client_dir,
        no_upstream=False,
        expected_repo_type=expected_repo_type,
    )
    verify_repos_exist(client_dir, origin_auth_repo, excluded)
    verify_excluded_lvc_entries(client_dir, origin_auth_repo, excluded)


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [
                {"name": "target_same1"},
                {"name": "target_same2"},
                {"name": "target_different"},
            ],
        },
    ],
    indirect=True,
)
def test_update_after_partial_clone_with_deleted_lvc(origin_auth_repo, client_dir):
    """Clone with exclude_filter, delete last_validated_commit, then update."""
    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(add_valid_target_commits)
    setup_manager.execute_tasks()

    is_test_repo = origin_auth_repo.is_test_repo
    expected_repo_type = UpdateType.TEST if is_test_repo else UpdateType.OFFICIAL

    update_and_check_commit_shas(
        OperationType.CLONE,
        origin_auth_repo,
        client_dir,
        expected_repo_type=expected_repo_type,
        exclude_filter="'target_same' in repo['name']",
    )

    excluded = ["target_same1", "target_same2"]
    verify_repos_exist(client_dir, origin_auth_repo, excluded)
    verify_excluded_lvc_entries(client_dir, origin_auth_repo, excluded)

    # Delete the last_validated_commit file
    client_auth_repo = AuthenticationRepository(path=client_dir / origin_auth_repo.name)
    lvc_path = Path(client_auth_repo.conf_dir, client_auth_repo.LAST_VALIDATED_FILENAME)
    assert lvc_path.is_file()
    lvc_path.unlink()

    # Update should still succeed — re-validates from scratch
    update_and_check_commit_shas(
        OperationType.UPDATE,
        origin_auth_repo,
        client_dir,
        expected_repo_type=expected_repo_type,
        skip_check_last_validated=True,
    )
    verify_repos_exist(client_dir, origin_auth_repo)


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [
                {"name": "target_type1", "custom": {"type": "type1"}},
                {"name": "target_type2", "custom": {"type": "type2"}},
            ],
        },
    ],
    indirect=True,
)
def test_update_after_clone_with_type1_filter_remove_exclude_from_lvc(
    origin_auth_repo, client_dir
):
    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(add_valid_target_commits)
    setup_manager.execute_tasks()

    is_test_repo = origin_auth_repo.is_test_repo
    expected_repo_type = UpdateType.TEST if is_test_repo else UpdateType.OFFICIAL

    update_and_check_commit_shas(
        OperationType.CLONE,
        origin_auth_repo,
        client_dir,
        expected_repo_type=expected_repo_type,
        exclude_filter="repo['type'] == 'type1'",
    )
    verify_repos_exist(client_dir, origin_auth_repo, excluded=["target_type1"])
    verify_excluded_lvc_entries(client_dir, origin_auth_repo, excluded=["target_type1"])

    # Remove exclude_filter from LVC so the next update includes all repos
    client_auth_repo = AuthenticationRepository(path=client_dir / origin_auth_repo.name)
    lvc_data = client_auth_repo.last_validated_data
    lvc_data.pop("exclude_filter", None)
    client_auth_repo.set_last_validated_data(lvc_data, set_last_validated_commit=False)

    # Update should now clone and validate all repos, including type1
    update_ret = update_and_check_commit_shas(
        OperationType.UPDATE,
        origin_auth_repo,
        client_dir,
        expected_repo_type=expected_repo_type,
    )
    verify_repos_exist(client_dir, origin_auth_repo)
    # cloning target_type1 counts as a change, even though the auth repo has no new commits
    assert update_ret["changed"] is True


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [
                {"name": "target_type1", "custom": {"type": "type1"}},
                {"name": "target_type2a"},
                {"name": "target_type2b"},
            ],
        },
    ],
    indirect=True,
)
def test_last_validated_commit_set_on_exclude_not_updated_on_partial_error(
    origin_auth_repo, client_dir
):
    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(add_valid_target_commits)
    setup_manager.execute_tasks()

    is_test_repo = origin_auth_repo.is_test_repo
    expected_repo_type = UpdateType.TEST if is_test_repo else UpdateType.OFFICIAL

    update_and_check_commit_shas(
        OperationType.CLONE,
        origin_auth_repo,
        client_dir,
        expected_repo_type=expected_repo_type,
        exclude_filter="repo['type'] == 'type1'",
    )

    client_auth_repo = AuthenticationRepository(path=client_dir / origin_auth_repo.name)
    lvc_data = client_auth_repo.last_validated_data
    assert client_auth_repo.LAST_VALIDATED_KEY in lvc_data
    assert (
        lvc_data[client_auth_repo.LAST_VALIDATED_KEY]
        == client_auth_repo.head_commit().hash
    )

    # Sandwich target_type2b: valid -> unsigned -> valid again, so there is an unsigned commit
    setup_manager.add_task(add_valid_target_commits)
    setup_manager.add_task(
        add_unauthenticated_commit_to_target_repo,
        kwargs={"target_name": "target_type2b"},
    )
    setup_manager.add_task(add_valid_target_commits)
    setup_manager.execute_tasks()

    client_target_repos = load_target_repositories(
        origin_auth_repo, library_dir=client_dir
    )
    client_type2a = next(
        repo for name, repo in client_target_repos.items() if "target_type2a" in name
    )

    # Update partially fails: type2b has an unsigned commit sandwiched between two signed commits
    update_invalid_repos_and_check_if_repos_exist(
        OperationType.UPDATE,
        origin_auth_repo,
        client_dir,
        TARGET_MISSMATCH_PATTERN,
        expect_partial_update=True,
    )

    # target_type2a (only valid commits) was fully updated to match the origin
    origin_type2a = GitRepository(
        origin_auth_repo.path.parent.parent, client_type2a.name
    )
    assert client_type2a.head_commit() == origin_type2a.head_commit()

    # last_validated_commit was not updated to the latest origin auth head —
    # it reflects only the last auth commit where all repos were fully consistent
    assert (
        client_auth_repo.last_validated_data[client_auth_repo.LAST_VALIDATED_KEY]
        != origin_auth_repo.head_commit().hash
    )


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [
                {"name": "target_same1"},
                {"name": "target_same2"},
                {"name": "target_different"},
            ],
        },
    ],
    indirect=True,
)
def test_update_with_target_repo_entirely_missing_from_lvc(
    origin_auth_repo, client_dir
):
    """A target repo's entry can be entirely absent from last_validated_commit
    (not even set to None) - e.g. whatever last wrote the file dropped it -
    while the repo is already on the client's filesystem and other repos have
    differing recorded commits. This must not crash the updater."""
    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(add_valid_target_commits)
    setup_manager.execute_tasks()
    is_test_repo = origin_auth_repo.is_test_repo
    expected_repo_type = UpdateType.TEST if is_test_repo else UpdateType.OFFICIAL

    update_and_check_commit_shas(
        OperationType.CLONE,
        origin_auth_repo,
        client_dir,
        expected_repo_type=expected_repo_type,
        exclude_filter="'target_same' in repo['name']",
    )

    setup_manager.add_task(add_valid_target_commits)
    setup_manager.execute_tasks()

    # still excluding target_same1/2 - exclude_filter persists via LVC
    update_and_check_commit_shas(
        OperationType.UPDATE,
        origin_auth_repo,
        client_dir,
        expected_repo_type=expected_repo_type,
    )

    namespace = origin_auth_repo.name.split("/")[0]
    target_same1_name = f"{namespace}/target_same1"

    client_auth_repo = AuthenticationRepository(path=client_dir / origin_auth_repo.name)
    lvc_data = client_auth_repo.last_validated_data
    lvc_data.pop("exclude_filter", None)
    # target_same1's entry is entirely missing, not just excluded (None) -
    # target_same2 keeps its stale excluded (None) entry, so recorded commits
    # differ across repos
    lvc_data.pop(target_same1_name)
    client_auth_repo.set_last_validated_data(lvc_data, set_last_validated_commit=False)

    # target_same1 already exists on the client's filesystem
    origin_root_dir = origin_auth_repo.path.parent.parent
    clone_client_repo(target_same1_name, origin_root_dir, client_dir)

    # must not raise a KeyError - target_same1 should just get re-validated
    update_and_check_commit_shas(
        OperationType.UPDATE,
        origin_auth_repo,
        client_dir,
        expected_repo_type=expected_repo_type,
    )


@pytest.mark.parametrize(
    "origin_auth_repo",
    [
        {
            "targets_config": [
                {"name": "target_same1"},
                {"name": "target_same2"},
                {"name": "target_different"},
            ],
        },
    ],
    indirect=True,
)
def test_update_after_adding_new_target_repo_present_on_disk(
    origin_auth_repo, client_dir
):
    # target_new doesn't exist yet at clone time, and only gets added to the
    # auth repo afterwards; it's already on the client's filesystem via some
    # other process, with no lvc entry
    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(add_valid_target_commits)
    setup_manager.execute_tasks()
    is_test_repo = origin_auth_repo.is_test_repo
    expected_repo_type = UpdateType.TEST if is_test_repo else UpdateType.OFFICIAL

    update_and_check_commit_shas(
        OperationType.CLONE,
        origin_auth_repo,
        client_dir,
        expected_repo_type=expected_repo_type,
        exclude_filter="'target_same' in repo['name']",
    )

    namespace = origin_auth_repo.name.split("/")[0]
    target_new_name = f"{namespace}/target_new"

    setup_manager.add_task(add_valid_target_commits)
    setup_manager.add_task(add_new_target_repo, kwargs={"target_name": "target_new"})
    setup_manager.execute_tasks()

    origin_root_dir = origin_auth_repo.path.parent.parent
    clone_client_repo(target_new_name, origin_root_dir, client_dir)

    # drop the exclude filter so target_same1/2 (still None in the lvc) come
    # back alongside target_new, which was never in the lvc at all
    client_auth_repo = AuthenticationRepository(path=client_dir / origin_auth_repo.name)
    lvc_data = client_auth_repo.last_validated_data
    lvc_data.pop("exclude_filter", None)
    client_auth_repo.set_last_validated_data(lvc_data, set_last_validated_commit=False)

    update_and_check_commit_shas(
        OperationType.UPDATE,
        origin_auth_repo,
        client_dir,
        expected_repo_type=expected_repo_type,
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
def test_update_partial_unreadable_auth_commit(origin_auth_repo, client_dir):
    clone_repositories(
        origin_auth_repo, client_dir, exclude_filter="'target2' in repo['name']"
    )

    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(add_valid_target_commits)
    setup_manager.add_task(break_all_signed_files)
    setup_manager.add_task(pull_client_auth_repo, kwargs={"client_dir": client_dir})
    setup_manager.execute_tasks()

    update_invalid_repos_and_check_if_repos_exist(
        OperationType.UPDATE,
        origin_auth_repo,
        client_dir,
        f"failed at revision {origin_auth_repo.head_commit()}",
        True,
        commits=[origin_auth_repo.all_commits_on_branch()[-2]],
    )
    verify_partial_auth_update(client_dir, origin_auth_repo)
