import json

import pytest

from taf.auth_repo import AuthenticationRepository
from taf.constants import INFO_JSON_PATH
from taf.tests.test_updater.conftest import (
    KEYSTORE_PATH,
    TEST_DATA_ORIGIN_PATH,
    SetupManager,
    add_valid_target_commits,
    sign_target_files,
)
from taf.tests.test_updater.update_utils import (
    clone_repositories,
    update_invalid_repos_and_check_if_repos_exist,
)
from taf.exceptions import UpdateFailedError
from taf.updater.types.update import OperationType
from taf.updater.updater_pipeline import _refuse_declared_spec_version

SPEC_VERSION_PATTERN = r"declares taf spec version 1\.0"


def declare_spec_version(auth_repo, pin_manager):
    info_path = auth_repo.path / INFO_JSON_PATH
    info = json.loads(info_path.read_text())
    info["taf-spec-version"] = "1.0"
    info_path.write_text(json.dumps(info))
    sign_target_files(TEST_DATA_ORIGIN_PATH, auth_repo.name, KEYSTORE_PATH, pin_manager)


@pytest.mark.parametrize(
    "origin_auth_repo",
    [{"targets_config": [{"name": "target1"}]}],
    indirect=True,
)
@pytest.mark.parametrize(
    "operation", [OperationType.CLONE, OperationType.UPDATE], ids=["clone", "update"]
)
def test_stop_before_commit_declaring_spec_version(
    origin_auth_repo, client_dir, operation
):
    if operation == OperationType.UPDATE:
        clone_repositories(origin_auth_repo, client_dir)

    setup_manager = SetupManager(origin_auth_repo)
    setup_manager.add_task(add_valid_target_commits)
    setup_manager.add_task(declare_spec_version)
    setup_manager.execute_tasks()
    last_legacy_commit = origin_auth_repo.all_commits_on_branch()[-2]

    update_invalid_repos_and_check_if_repos_exist(
        operation, origin_auth_repo, client_dir, SPEC_VERSION_PATTERN, True
    )

    client_auth_repo = AuthenticationRepository(client_dir, origin_auth_repo.name)
    assert client_auth_repo.head_commit() == last_legacy_commit
    assert client_auth_repo.last_validated_commit == last_legacy_commit.hash


@pytest.mark.parametrize(
    "info",
    [
        pytest.param(b'{"taf-spec-version": "1.0"}', id="declared"),
        pytest.param(
            b'{"taf-spec-version": "1.0", "taf-spec-version": null}', id="null-repeated"
        ),
    ],
)
def test_refuse_declared_spec_version(info):
    with pytest.raises(UpdateFailedError):
        _refuse_declared_spec_version(info)


def test_accept_info_without_spec_version():
    _refuse_declared_spec_version(b'{"namespace": "ns", "name": "auth"}')
