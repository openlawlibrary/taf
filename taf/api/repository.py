from logging import ERROR, INFO
import shutil
from typing import Dict, Iterator, Optional, Tuple, Union
import click
from logdecorator import log_on_end, log_on_error, log_on_start
from taf.git import GitRepository
from taf.messages import git_commit_message
from taf.models.types import RolesKeysData
from taf.models.converter import from_dict

from pathlib import Path
from taf.api.roles import (
    initialize_roles_and_keystore,
)
from rich.console import Console
from rich.text import Text
from taf.api.targets import (
    list_targets,
    print_targets_status,
    register_target_files,
)

from taf.auth_repo import AuthenticationRepository
from taf.display import default_console, print_properties, up_to_date, yes_no
from taf.exceptions import TAFError, ResetFailedError
from taf.keys import load_sorted_keys_of_new_roles
import taf.repositoriesdb as repositoriesdb
from taf.api.utils._conf import find_keystore
from taf.tuf.repository import METADATA_DIRECTORY_NAME
from taf.utils import ensure_pre_push_hook, read_input_dict
from taf.log import taf_logger
from taf.yubikey.yubikey_manager import PinManager
from taf.models.types import Commitish


@log_on_start(
    INFO, "Creating a new authentication repository {path:s}", logger=taf_logger
)
@log_on_end(INFO, "Finished creating a new repository", logger=taf_logger)
@log_on_error(
    ERROR,
    "An error occurred while creating a new repository: {e}",
    logger=taf_logger,
    on_exceptions=TAFError,
    reraise=True,
)
def create_repository(
    path: str,
    pin_manager: PinManager,
    keystore: Optional[str] = None,
    roles_key_infos: Optional[Union[str, Dict]] = None,
    commit: Optional[bool] = False,
    test: Optional[bool] = False,
) -> None:
    """
    Create a new authentication repository. Generate initial metadata files.
    If target files already exist, add corresponding targets information to
    targets metadata files.

    Arguments:
        path: Authentication repository's location.
        keystore: Location of the keystore files.
        roles_key_infos: Path to a json file, or a dictionary, which contains information about repository's roles and keys.
        commit (optional): Indicates if the changes should be committed and pushed automatically.
        test (optional): Specifies if the created repository is a test authentication repository.

    Side Effects:
        Creates a new authentication repository (initializes a new git repository and generates tuf metadata)

    Returns:
        None
    """
    if not _check_if_can_create_repository(Path(path)):
        return

    if (
        not keystore
        and path is not None
        and not read_input_dict(roles_key_infos).get("keystore")
    ):
        keystore_path = find_keystore(path)
        if keystore_path is not None:
            keystore = str(keystore_path)
            taf_logger.log("NOTICE", f"Using keystore found at {keystore}")
    roles_key_infos_dict, keystore, skip_prompt = initialize_roles_and_keystore(
        roles_key_infos, keystore
    )

    roles_keys_data = from_dict(roles_key_infos_dict, RolesKeysData)
    auth_repo = AuthenticationRepository(path=path, pin_manager=pin_manager)
    signers, verification_keys = load_sorted_keys_of_new_roles(
        roles=roles_keys_data.roles,
        auth_repo=auth_repo,
        yubikeys_data=roles_keys_data.yubikeys,
        keystore=keystore,
        skip_prompt=skip_prompt,
        certs_dir=auth_repo.certs_dir,
    )
    if signers is None:
        return

    auth_repo.create(roles_keys_data, signers, verification_keys)
    if commit:
        auth_repo.init_repo()
        commit_msg = git_commit_message("create-repo")
        auth_repo.commit(commit_msg, ["metadata"])

    if test:
        auth_repo.targets_path.mkdir(exist_ok=True)
        test_auth_file = auth_repo.targets_path / auth_repo.TEST_REPO_FLAG_FILE
        test_auth_file.touch()

    register_target_files(
        path,
        pin_manager,
        keystore=keystore,
        roles_key_infos=roles_key_infos,
        commit=commit,
        auth_repo=auth_repo,
        update_snapshot_and_timestamp=True,
        no_commit_warning=True,
    )

    ensure_pre_push_hook(auth_repo.path)

    if not commit:
        print("\nPlease commit manually.\n")


def _check_if_can_create_repository(path: Path) -> bool:
    """
    Check if a new authentication repository can be created at the specified location.
    A repository can be created if there is not directory at the repository's location
    or if it does exists, is not the root of a git repository.

    Arguments:
        auth_repo: Authentication repository.

    Side Effects:
        None

    Returns:
        True if a new authentication repository can be created, False otherwise.
    """
    repo = GitRepository(path=path)
    if path.is_dir():
        # check if there is non-empty metadata directory
        metadata_dir = path / METADATA_DIRECTORY_NAME
        if metadata_dir.is_dir() and any(metadata_dir.iterdir()):
            if repo.is_git_repository:
                print(
                    f'"{path}" is a git repository containing the metadata directory. Generating new metadata files could make the repository invalid. Aborting.'
                )
                return False
            if not click.confirm(
                f'Metadata directory found inside "{path}". Recreate metadata files?'
            ):
                return False
            else:
                shutil.rmtree(metadata_dir)
    return True


def get_status(path: str, library_dir: Optional[str] = None) -> Optional[Dict]:
    """
    Returns the state of an authentication repository, of its target repositories
    and of its dependencies.

    Arguments:
        path: Authentication repository's location
        library_dir (optional): Path to the library's root directory. Determined based on the authentication repository's path if not provided.

    Side Effects:
       None

    Returns:
        A dictionary containing the repository's name, path and state, the states of its
        target repositories (see `list_targets`) and a list of the same dictionaries for
        its dependencies. None if the repository is empty.
    """
    auth_repo = AuthenticationRepository(path=path)
    head_commit = auth_repo.head_commit()
    if head_commit is None:
        return None

    has_remote = auth_repo.has_remote()
    status: Dict = {
        "name": auth_repo.name,
        "path": str(auth_repo.path.resolve()),
        "head-commit": str(head_commit),
        "bare": auth_repo.is_bare_repository,
        "has-remote": has_remote,
        "up-to-date": auth_repo.synced_with_remote() if has_remote else None,
        "something-to-commit": auth_repo.something_to_commit(),
        "targets": dict(list_targets(path=path)),
        "dependencies": [],
    }

    repositoriesdb.load_dependencies(auth_repo, library_dir=library_dir)
    dependencies = repositoriesdb.get_auth_repositories(auth_repo, head_commit)
    for dep_repo in dependencies.values():
        dependency_status = get_status(str(dep_repo.path), library_dir)
        if dependency_status is not None:
            status["dependencies"].append(dependency_status)
    return status


def _with_dependencies(status: Dict, depth: int = 0) -> Iterator[Tuple[Dict, int]]:
    """Go through the status of a repository and of all of its dependencies,
    each followed by its own dependencies, together with how deeply it is nested."""
    yield status, depth
    for dependency_status in status["dependencies"]:
        yield from _with_dependencies(dependency_status, depth + 1)


def taf_status(
    path: str, library_dir: Optional[str] = None, console: Optional[Console] = None
) -> None:
    """
    Prints the state of an authentication repository and of its target repositories,
    followed by the same for each of its dependencies.

    Arguments:
        path: Authentication repository's location
        library_dir (optional): Path to the library's root directory. Determined based on the authentication repository's path if not provided.
        console (optional): Where to print. The terminal by default.

    Side Effects:
       None

    Returns:
        None
    """
    console = console or default_console()
    status = get_status(path, library_dir)
    if status is None:
        console.print("Repository is empty")
        return
    for repo_status, depth in _with_dependencies(status):
        print_properties(
            console,
            "Authentication repository",
            repo_status["name"],
            [
                ("Path", Text(repo_status["path"])),
                ("Head commit", Text(repo_status["head-commit"])),
                ("Bare", yes_no(repo_status["bare"])),
                ("Up to date", up_to_date(repo_status)),
                (
                    "Uncommitted changes",
                    yes_no(repo_status["something-to-commit"], ok_when=False),
                ),
            ],
            depth,
        )
        print_targets_status(repo_status["targets"], console, depth + 1)


def reset_repository(
    auth_repo: AuthenticationRepository,
    commit: str,
    override_lvc: bool,
    force: bool,
) -> bool:
    """
    Resets auth and target repos to a snapshot in the past.
    Arguments:
        auth_repo: authentication repository
        commit: auth commit to reset to
        lvc: override last validated commit
        force: forcefully reset (clean repositories if dirty)
    """
    try:
        bare = auth_repo.is_bare_repository

        # Handle auth repo:
        # Check specified commit:
        last_validated_commit = (
            Commitish.from_hash(auth_repo.last_validated_data[auth_repo.name])
            if auth_repo.last_validated_data
            else None
        )
        if commit is None:
            auth_commit = (
                auth_repo.resolve_commit(last_validated_commit)
                if last_validated_commit
                else None
            )
        else:
            auth_commit = auth_repo.resolve_commit(commit)

        # Fail early if auth commit is not resolved properly or LVC is invalid:
        if auth_commit is None:
            raise ResetFailedError(
                "An error occured during auth repo commit check - make sure you either have a valid last validated commit or specify a commitish via --commit flag."
            )

        last_validated_data = auth_repo.last_validated_data
        if last_validated_data is not None:
            exclude_filter = last_validated_data.get("exclude_filter")
        # Load corresponding target repos and their commits
        repositoriesdb.load_repositories(auth_repo, exclude_filter=exclude_filter)
        target_repos = repositoriesdb.get_deduplicated_repositories(
            auth_repo, exclude_filter=exclude_filter
        )

        _perform_checks(auth_repo, auth_commit, bare, force, target_repos)

        # All checks passed, reset repositories:
        if force and not bare:
            # Remove uncommited changes and untracked files if any
            auth_repo.clean_and_reset()
        # Reset to the specified commit
        auth_repo.reset_to_commit(auth_commit, hard=False if bare else True)
        taf_logger.info(
            f"{auth_repo.name} successfully reset to commit {auth_commit.hash}"
        )

        should_override_lvc = _should_override_lvc(
            override_lvc,
            auth_repo,
            auth_commit,
            last_validated_commit.hash if last_validated_commit else None,
        )

        # Override LVC:
        if should_override_lvc:
            auth_repo.set_last_validated_of_repo(auth_repo.name, auth_commit, True)
            taf_logger.info(
                f"Last validated commit successfully overridden to {auth_commit.hash} for repository {auth_repo.name}"
            )

        # Reset target repos:
        for repo_name, repo in target_repos.items():
            target = auth_repo.get_target(repo_name, auth_commit)
            if target is None:
                raise ResetFailedError(
                    f"Target repository {repo_name} could not be loaded, aborting reset."
                )

            target_branch = target["branch"]
            target_commit = Commitish.from_hash(target["commit"])

            if bare:
                # Set HEAD to the target branch, since checkout is not possible in bare repo:
                repo._git(f"symbolic-ref HEAD refs/heads/{target_branch}")
            else:
                if force:
                    # Remove uncommited changes and untracked files if any
                    auth_repo.clean_and_reset()
                repo.checkout_branch(target_branch)

            # Reset to the specified commit
            repo.reset_to_commit(target_commit, hard=False if bare else True)
            taf_logger.info(
                f"{repo_name} successfully reset to commit {target_commit.hash}"
            )

            # Override LVC:
            if should_override_lvc:
                auth_repo.set_last_validated_of_repo(repo_name, auth_commit, True)
                taf_logger.info(
                    f"Last validated commit successfully overridden to value {auth_commit.hash} for repository {repo_name}"
                )

        return True
    except Exception as e:
        raise ResetFailedError(
            f"Reset of repository {auth_repo.name or ''} failed due to error: {e}"
        )


def _perform_checks(
    auth_repo: AuthenticationRepository,
    auth_commit: Commitish,
    bare: bool,
    force: bool,
    target_repos: Dict[str, GitRepository],
):
    """
    Perform auth and target repos checks so we can exit early if repos are in an inconsistent state.
    """
    # Fail early if there are uncommited changes or unstaged files:
    if not bare and not force:
        if auth_repo.something_to_commit():
            raise ResetFailedError(
                f"There are uncommited changes in {auth_repo.name}. Please commit/stash changes or run reset with force flag."
            )

    # Fail early if repo is in detached head state:
    if auth_repo.is_detached_head:
        if not force:
            raise ResetFailedError(
                f"{auth_repo.name} is in detached head state. Fix the state manually or run reset with force flag."
            )

    # Handle target repos:
    # Perform checks for each target repo:
    for repo_name, repo in target_repos.items():
        target = auth_repo.get_target(repo_name, auth_commit)
        # Fail early if target repo can't be loaded:
        if target is None:
            raise ResetFailedError(f"Error, target {repo_name} could not be loaded!")

        # Fail early if the target commit is not on the target branch:
        target_branch = target["branch"]
        target_commit = Commitish.from_hash(target["commit"])
        if target_commit not in repo.all_commits_on_branch(target_branch):
            raise ResetFailedError(
                f"Target repo {repo.name} commit {target_commit.hash} not found on branch ({target_branch})."
            )

        if not bare and not force:
            # Fail early if there are uncommited changes or unstaged files
            if repo.something_to_commit():
                raise ResetFailedError(
                    f"There are uncommited changes in {repo.name}. Please commit/stash changes or run reset with force flag."
                )

        # Fail early if repo is in detached head state:
        if repo.is_detached_head:
            if not force:
                raise ResetFailedError(
                    f"{repo.name} is in detached head state. Fix the state manually or run reset with force flag."
                )

    # If repo is in detached head and force flag is set, reset it to the specified commit
    # This check is put at the last place since it modifies the state of the repository and there might be
    # target repo changes that would lead to early failure and therefore exit before these changes
    if auth_repo.is_detached_head:
        auth_repo.reset_to_commit(auth_commit, hard=True)
    # Fail early if commit is not on the default branch:
    default_branch = auth_repo.get_default_branch()
    if auth_commit not in auth_repo.all_commits_on_branch(default_branch):
        raise ResetFailedError(
            f"Auth repo commit {auth_commit.hash} not found on branch ({default_branch})."
        )


def _should_override_lvc(
    lvc_flag: bool,
    auth_repo: AuthenticationRepository,
    auth_commit: Commitish,
    lvc: str | None,
) -> bool:
    if lvc is None:
        return False
    if lvc_flag:
        if not auth_repo.is_commit_an_ancestor_of_a_commit_or_branch(auth_commit, lvc):
            print(
                "Specified commit is not the ancestor of last validated commit. Last validated commit will not be overriden."
            )
        else:
            return True
    return False
