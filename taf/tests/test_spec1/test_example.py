from tuf.api.metadata import Metadata

from taf.spec1.paths import current_file_path, moves_file_path, ref_file_path
from taf.tests.test_spec1.conftest import REF_ROLE, SITE, SOURCE


def test_example_ref_files_are_signed_by_the_ref_role(example_repos):
    auth_repo = example_repos.auth_repo
    head = example_repos.auth_commits[-1]

    def signed_targets(role):
        data = auth_repo.get_file(head, f"metadata/{role}.json", raw=True)
        return Metadata.from_bytes(data).signed.targets

    assert set(signed_targets(REF_ROLE)) == {
        ref_file_path(SOURCE, "main"),
        ref_file_path(SITE, "builds/1"),
        ref_file_path(SITE, "builds/2"),
        ref_file_path(SITE, "release/1"),
        moves_file_path(SITE, "release/1"),
        current_file_path(SITE),
    }
    assert not any("/refs/" in path for path in signed_targets("targets"))
