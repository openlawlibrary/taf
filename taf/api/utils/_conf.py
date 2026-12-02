import json

from taf.exceptions import TAFError
from taf.tuf.keys import get_metadata_key, _get_legacy_keyid
from taf.log import taf_logger
from pathlib import Path
from typing import TYPE_CHECKING, Dict, Optional, Union

if TYPE_CHECKING:
    from securesystemslib.signer import SSlibKey
    from taf.auth_repo import AuthenticationRepository


def find_taf_directory(path: Union[Path, str]) -> Optional[Path]:
    """Look for the .taf directory within the archive root.

    Args:
        path (Path): The current path to do the lookup.

    Returns:
        Optional[Path]: The path to the .taf directory if found, otherwise None.
    """
    # Check the parent directory of the authentication repository
    current_dir = Path(path).absolute()
    while True:
        taf_directory = current_dir / ".taf"
        if taf_directory.exists() and taf_directory.is_dir():
            return taf_directory

        parent = current_dir.parent
        if parent == current_dir:
            break
        current_dir = parent

    taf_logger.debug(f"No .taf directory found starting from {Path(path)}")
    return None


def find_keystore(path: Union[str, Path]) -> Optional[Path]:
    """Find keystore starting from the given path and traversing parent directories if needed."""
    taf_directory = find_taf_directory(Path(path))
    if taf_directory:
        keystore_path = taf_directory / "keystore"
        if keystore_path.exists() and keystore_path.is_dir():
            taf_logger.debug(f"Found keystore at {keystore_path}")
            return keystore_path
    taf_logger.debug(f"No keystore found starting from {path}")
    return None


def enter_keystore_path(default: Optional[str] = None) -> Optional[str]:
    """Ask the user to enter a keystore path. Return default if nothing is
    entered"""
    if default is None:
        prompt = "Enter keystore path: "
    else:
        prompt = f"Enter keystore path (default {default}): "
    return input(prompt).strip() or default


def missing_keystore_message(path: Union[str, Path]) -> str:
    """Message saying that no keystore was given, and where find_keystore
    looked for the default one"""
    taf_directory = find_taf_directory(Path(path))
    if taf_directory is None:
        return (
            "No keystore provided, and no .taf directory with a default keystore "
            f"found in {Path(path).absolute()} or its parent directories"
        )
    return f"No keystore provided, and no default keystore found at {taf_directory / 'keystore'}"


def build_keys_name_mapping(
    raw_mapping: Dict, metadata_keys: Optional[Dict[str, "SSlibKey"]] = None
) -> Dict[str, str]:
    """
    Internal helper to turn a raw key_name -> key_data mapping into the
    legacy key_id -> key_name mapping used elsewhere. A key listed in
    metadata_keys gets the scheme listed there, even if key_data has another.
    """
    keys_name_mappings: Dict[str, str] = {}

    for key_name, key_data in raw_mapping.items():
        scheme = key_data.get("scheme")

        if "public" in key_data:
            pub_key = key_data["public"]
            try:
                ssl_pub_key = get_metadata_key(pub_key, metadata_keys or {}, scheme)
                key_id = _get_legacy_keyid(ssl_pub_key)
                keys_name_mappings[key_id] = key_name
            except TAFError as e:
                taf_logger.log("NOTICE", f"Skipping key {key_name}: {e}")

        elif "keyid" in key_data:
            key_id = key_data["keyid"]
            keys_name_mappings[key_id] = key_name

    return keys_name_mappings


def read_keys_name_mapping(
    keys_description: Optional[Union[str, Path, Dict]],
    auth_repo: Optional["AuthenticationRepository"] = None,
) -> Dict:
    """Return the key id -> key name mapping of the keys description's
    YubiKeys. Keys listed in auth_repo's metadata get the scheme listed there"""
    keys_name_mappings: Dict = {}
    if keys_description is None:
        return keys_name_mappings

    if isinstance(keys_description, dict):
        keys_description_data = keys_description
    else:
        keys_description_path = Path(keys_description)
        if not keys_description_path.is_file():
            return keys_name_mappings

        try:
            keys_description_data = json.loads(keys_description_path.read_text())
        except json.decoder.JSONDecodeError:
            return keys_name_mappings

    key_names_mapping = keys_description_data.get("yubikeys")
    if not key_names_mapping:
        return {}
    metadata_keys = auth_repo.get_metadata_keys() if auth_repo is not None else None
    return build_keys_name_mapping(key_names_mapping, metadata_keys)
