from click.testing import CliRunner

from taf.auth_repo import AuthenticationRepository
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
