from click.testing import CliRunner

from taf.auth_repo import AuthenticationRepository
from taf.constants import TARGETS_DIRECTORY_NAME
from taf.tools.cli.taf import taf


def test_update_expiration_dates_cmd_keeps_changes_of_an_earlier_no_commit_run(
    auth_repo: AuthenticationRepository, keystore_delegations
):
    command = [
        "metadata",
        "update-expiration-dates",
        "--path",
        str(auth_repo.path),
        "--keystore",
        str(keystore_delegations),
        "--role",
        "root",
        "--no-commit",
    ]
    new_root = auth_repo.path / "metadata" / "2.root.json"

    result = CliRunner().invoke(taf, command)
    assert result.exit_code == 0, result.output
    assert new_root.is_file()

    # refused, since the repository has uncommitted changes
    CliRunner().invoke(taf, command)

    assert new_root.is_file()
    assert auth_repo.something_to_commit()


def test_targets_sign_cmd_that_fails_keeps_changes_of_an_earlier_no_commit_run(
    auth_repo: AuthenticationRepository, keystore_delegations, empty_keystore
):
    path = str(auth_repo.path)
    result = CliRunner().invoke(
        taf,
        [
            "metadata",
            "update-expiration-dates",
            "--path",
            path,
            "--keystore",
            str(keystore_delegations),
            "--role",
            "root",
            "--no-commit",
        ],
    )
    assert result.exit_code == 0, result.output
    new_root = auth_repo.path / "metadata" / "2.root.json"
    assert new_root.is_file()
    root = auth_repo.path / "metadata" / "root.json"
    updated_root = root.read_text()
    auth_repo._git("add {}", "metadata")
    (auth_repo.path / TARGETS_DIRECTORY_NAME / "test.txt").write_text("test")

    CliRunner().invoke(
        taf, ["targets", "sign", "--path", path, "--keystore", str(empty_keystore)]
    )

    assert new_root.is_file()
    assert root.read_text() == updated_root
