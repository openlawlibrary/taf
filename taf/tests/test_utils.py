import json
import os
import subprocess
import sys
import tempfile
import pytest
from pathlib import Path

from taf.exceptions import ExecutableNotFoundError
from taf.utils import (
    TempPartition,
    _background_cleanup_threads,
    format_command_args,
    normalize_line_endings,
    on_rm_error,
    parse_strict_json,
    run,
    safely_save_json_to_disk,
    safely_move_file,
)


def test_format_command_args_fills_placeholders_as_single_tokens():
    tokens = format_command_args("clone {} .", "/path with spaces")
    assert tokens == ["clone", "/path with spaces", "."]


def test_format_command_args_drops_empty_args():
    tokens = format_command_args("push {} {}", "--force", "")
    assert tokens == ["push", "--force"]


def test_format_command_args_fills_multiple_placeholders_in_one_token():
    tokens = format_command_args("update-ref refs/heads/{}/{} {}", "a", "b", "c")
    assert tokens == ["update-ref", "refs/heads/a/b", "c"]


def test_run_raises_executable_not_found_error_when_executable_is_missing(
    tmp_path, monkeypatch
):
    monkeypatch.setenv("PATH", str(tmp_path))
    with pytest.raises(ExecutableNotFoundError, match="Could not run git"):
        run("git", "--version")


def test_on_rm_error_keeps_folder_usable_when_it_cannot_be_removed(tmp_path):
    folder = tmp_path / "client"
    (folder / "leftover").mkdir(parents=True)

    on_rm_error(os.rmdir, str(folder), None)

    (folder / "next_test").mkdir()


def test_normalize_line_ending_extra_lines():
    test_content = b"""This is some text followed by two new lines


"""
    expected_content = b"This is some text followed by two new lines"
    replaced_content = normalize_line_endings(test_content)
    assert replaced_content == expected_content


def test_normalize_line_ending_no_new_line():
    test_content = b"This is some text without new line at the end of the file"
    expected_content = test_content
    replaced_content = normalize_line_endings(test_content)
    assert replaced_content == expected_content


def test_parse_strict_json_where_duplicate_key_expect_error():
    with pytest.raises(json.JSONDecodeError, match="duplicate key"):
        parse_strict_json('{"commit": "a", "commit": "b"}')


def test_parse_strict_json_where_nan_expect_error():
    with pytest.raises(json.JSONDecodeError, match="NaN"):
        parse_strict_json('{"n": NaN}')


def test_parse_strict_json_where_number_too_large_expect_error():
    with pytest.raises(json.JSONDecodeError, match="1e999"):
        parse_strict_json('{"n": 1e999}')


def test_safely_save_json_to_disk_new_file(output_path):
    data = {"a": 1, "b": 2}
    dst_path = output_path / "new_test.json"
    safely_save_json_to_disk(data, dst_path)
    saved_text = dst_path.read_text()
    assert saved_text
    saved_json = json.loads(saved_text)
    assert len(saved_json)
    assert saved_json == data


def test_safely_save_json_to_disk_existing_file(output_path):
    data = {"a": 1, "b": 2}
    dst_path = output_path / "existing_test.json"
    dst_path.touch()
    safely_save_json_to_disk(data, dst_path)
    saved_text = dst_path.read_text()
    assert saved_text
    saved_json = json.loads(saved_text)
    assert len(saved_json)
    assert saved_json == data


def test_temp_partition_cleanup_async(output_path):
    temp_partition = TempPartition(Path(output_path))
    temp_dir = Path(temp_partition.temp_dir)
    for index in range(3):
        subdir = temp_dir / f"repo{index}" / "nested"
        subdir.mkdir(parents=True)
        (subdir / "file.txt").write_text("data")

    temp_partition.cleanup_async()

    # the temp dir is renamed away immediately, so a new TempPartition in the
    # same location would not collide with it
    assert not temp_dir.exists()
    for thread in _background_cleanup_threads:
        thread.join(timeout=30)
    assert not list(temp_dir.parent.glob(f"*{TempPartition.TRASH_SUFFIX}"))


def test_temp_partition_cleanup_async_finishes_at_interpreter_exit(output_path):
    """cleanup_async must remove the temp folder even when the process exits
    right after calling it, as the CLI does at the end of an update.

    cleanup_async renames the temp folder to a trash folder and deletes it in
    a background thread that uses a thread pool. Once Python starts shutting
    down, the pool refuses new work ("cannot schedule new futures after
    interpreter shutdown"), which used to leave the trash folder behind with a
    "Could not remove temp folder" warning.

    The script below reproduces that in a fresh Python process: it creates a
    TempPartition with a few subfolders, prints the temp folder's path,
    starts the asynchronous cleanup and exits immediately. The test then
    checks that no warning was printed and that no trash folder derived from
    that path is left behind.
    """
    script = (
        "import sys\n"
        "from pathlib import Path\n"
        "from taf.utils import TempPartition\n"
        "temp_partition = TempPartition(Path(sys.argv[1]))\n"
        "temp_dir = Path(temp_partition.temp_dir)\n"
        "for index in range(3):\n"
        "    (temp_dir / f'repo{index}' / 'nested').mkdir(parents=True)\n"
        "print(temp_dir)\n"
        "temp_partition.cleanup_async()\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", script, str(output_path)],
        capture_output=True,
        text=True,
        check=True,
    )
    temp_dir = Path(result.stdout.splitlines()[0])

    assert "Could not remove temp folder" not in result.stdout + result.stderr
    assert not list(
        temp_dir.parent.glob(f"{temp_dir.name}*{TempPartition.TRASH_SUFFIX}")
    )


def test_temp_partition_sweeps_stale_trash(output_path):
    first = TempPartition(Path(output_path))
    stale_trash = Path(f"{first.temp_dir}stale{TempPartition.TRASH_SUFFIX}")
    (stale_trash / "leftover").mkdir(parents=True)

    second = TempPartition(Path(output_path))

    assert not stale_trash.exists()
    first.cleanup()
    second.cleanup()


def test_temp_partition_sweep_skips_foreign_owned_trash(output_path, monkeypatch):
    # the sweep must not delete trash dirs owned by a different user (shared
    # /tmp on POSIX); simulate by making os.getuid return a uid that differs
    # from the trash dir's owner
    if not hasattr(os, "getuid"):
        pytest.skip("ownership check is POSIX-only")

    first = TempPartition(Path(output_path))
    foreign_trash = Path(f"{first.temp_dir}foreign{TempPartition.TRASH_SUFFIX}")
    (foreign_trash / "leftover").mkdir(parents=True)

    real_uid = os.stat(foreign_trash).st_uid
    monkeypatch.setattr(os, "getuid", lambda: real_uid + 1)

    second = TempPartition(Path(output_path))

    assert foreign_trash.exists()  # not ours -> left untouched
    import shutil as _shutil

    _shutil.rmtree(foreign_trash)
    first.cleanup()
    second.cleanup()


def test_safely_move_file_same_filesystem(output_path):
    src_path = output_path / "src.txt"
    data = "some test data"
    src_path.write_text(data)
    dst_path = output_path / "dst.txt"
    safely_move_file(src_path, dst_path, overwrite=True)
    assert not src_path.is_file()
    assert dst_path.is_file()
    assert dst_path.read_text() == data


def _simulate_separate_temp_filesystem(monkeypatch, partition_root):
    def get_partition_root(self, path):
        path = Path(path).absolute()
        if path == partition_root or partition_root in path.parents:
            return partition_root
        return Path(tempfile.gettempdir())

    monkeypatch.delenv("TAF_TMP", raising=False)
    monkeypatch.setattr(TempPartition, "get_partition_root", get_partition_root)


def test_temp_partition_skips_unwritable_partition_root(tmp_path, monkeypatch):
    partition_root = tmp_path / "partition"
    home = partition_root / "home"
    auth_path = home / "library" / "namespace" / "auth"
    auth_path.mkdir(parents=True)
    (partition_root / TempPartition.TEMP_DIR_NAME).write_text("")
    _simulate_separate_temp_filesystem(monkeypatch, partition_root)

    temp_partition = TempPartition(auth_path)
    try:
        assert (
            Path(temp_partition.temp_dir).parent == home / TempPartition.TEMP_DIR_NAME
        )
        assert not list(partition_root.rglob(".taf"))
    finally:
        temp_partition.cleanup()


def test_temp_partition_falls_back_to_system_temp(tmp_path, monkeypatch):
    partition_root = tmp_path / "partition"
    auth_path = partition_root / "library" / "namespace" / "auth"
    auth_path.mkdir(parents=True)
    for parent in (
        partition_root,
        partition_root / "library",
        partition_root / "library" / "namespace",
    ):
        (parent / TempPartition.TEMP_DIR_NAME).write_text("")
    _simulate_separate_temp_filesystem(monkeypatch, partition_root)

    temp_partition = TempPartition(auth_path)
    try:
        assert Path(temp_partition.temp_dir).parent == Path(tempfile.gettempdir())
    finally:
        temp_partition.cleanup()


def test_temp_partition_stays_on_library_mount(tmp_path, monkeypatch):
    library_mount = tmp_path / "library"
    library_mount.mkdir()
    (library_mount / TempPartition.TEMP_DIR_NAME).write_text("")
    _simulate_separate_temp_filesystem(monkeypatch, library_mount)

    temp_partition = TempPartition(library_mount)
    try:
        assert Path(temp_partition.temp_dir).parent == Path(tempfile.gettempdir())
        assert not (tmp_path / TempPartition.TEMP_DIR_NAME).exists()
    finally:
        temp_partition.cleanup()


def test_temp_partition_skips_symlinked_temp_folder(tmp_path, monkeypatch):
    partition_root = tmp_path / "partition"
    home = partition_root / "home"
    auth_path = home / "library" / "namespace" / "auth"
    auth_path.mkdir(parents=True)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    try:
        (partition_root / TempPartition.TEMP_DIR_NAME).symlink_to(
            elsewhere, target_is_directory=True
        )
    except OSError:
        pytest.skip("creating symlinks is not permitted")
    _simulate_separate_temp_filesystem(monkeypatch, partition_root)

    temp_partition = TempPartition(auth_path)
    try:
        assert (
            Path(temp_partition.temp_dir).parent == home / TempPartition.TEMP_DIR_NAME
        )
        assert not list(elsewhere.iterdir())
    finally:
        temp_partition.cleanup()


def test_temp_partition_uses_library_dir_when_ancestors_are_unwritable(
    tmp_path, monkeypatch
):
    partition_root = tmp_path / "partition"
    library_dir = partition_root / "srv" / "library"
    library_dir.mkdir(parents=True)
    for parent in (partition_root, partition_root / "srv"):
        (parent / TempPartition.TEMP_DIR_NAME).write_text("")
    _simulate_separate_temp_filesystem(monkeypatch, partition_root)

    temp_partition = TempPartition(library_dir, library_dir=library_dir)
    try:
        assert (
            Path(temp_partition.temp_dir).parent
            == library_dir / TempPartition.TEMP_DIR_NAME
        )
    finally:
        temp_partition.cleanup()


def test_temp_partition_ignores_library_dir_on_another_filesystem(
    tmp_path, monkeypatch
):
    partition_root = tmp_path / "partition"
    auth_path = partition_root / "namespace" / "auth"
    auth_path.mkdir(parents=True)
    (partition_root / TempPartition.TEMP_DIR_NAME).write_text("")
    (partition_root / "namespace" / TempPartition.TEMP_DIR_NAME).write_text("")
    library_dir = tmp_path / "other-library"
    library_dir.mkdir()
    _simulate_separate_temp_filesystem(monkeypatch, partition_root)

    temp_partition = TempPartition(auth_path, library_dir=library_dir)
    try:
        assert Path(temp_partition.temp_dir).parent == Path(tempfile.gettempdir())
        assert not (library_dir / TempPartition.TEMP_DIR_NAME).exists()
    finally:
        temp_partition.cleanup()
