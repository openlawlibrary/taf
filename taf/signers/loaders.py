"""Load the signers of a role from the storages that hold its keys."""

import click
from logging import INFO
from pathlib import Path
from typing import Dict, List, Optional

from logdecorator import log_on_start
from securesystemslib.signer import Signer, SSlibKey

from taf.api.utils._conf import find_keystore, missing_keystore_message
from taf.auth_repo import AuthenticationRepository
from taf.exceptions import SigningError
from taf.log import taf_logger
from taf.signers.base import InputNeeded, KeyStorage
from taf.signers.keystore import KeystoreStorage
from taf.signers.yubikey import YubiKeyStorage
from taf.utils import secret_yes_no_prompt


@log_on_start(INFO, "Loading signing keys of '{role:s}'", logger=taf_logger)
def load_signers(
    taf_repo: AuthenticationRepository,
    role: str,
    keystore: Optional[str] = None,
    key_id_pins: Optional[Dict] = None,
    use_yubikeys_to_sign: bool = False,
    loaded_signers: Optional[List[Signer]] = None,
    ask_to_load_more: bool = False,
) -> List[Signer]:
    """
    Load role's signing keys. Make sure that at least the threshold of keys was
    loaded, but allow loading more keys (so that a metadata file can be signed
    by all of the role's keys if the user wants that). Keys of loaded_signers
    are not loaded again and count towards the threshold. If ask_to_load_more
    is True, the user is asked whether to load more keys as soon as the
    threshold is reached
    """
    taf_repo.add_default_names_of_role(role)
    return load_role_signers(
        taf_repo,
        role,
        _get_storages(taf_repo, keystore, key_id_pins=key_id_pins),
        ask_before_input=not use_yubikeys_to_sign,
        loaded_signers=loaded_signers,
        ask_to_load_more=ask_to_load_more,
    )


def load_signer_of_new_key(
    taf_repo: AuthenticationRepository,
    roles: List[str],
    key: SSlibKey,
    keystore: Optional[str] = None,
) -> Signer:
    """
    Load the signer of a key that is not one of the roles' keys yet. Storages
    that need no input, like keystore files, are tried for each of the roles
    before the user is asked for anything
    """
    # shown in prompts, since the key is not named in the metadata yet
    taf_repo.add_key_name("new signing key", key.keyid)
    storages = _get_storages(
        taf_repo,
        keystore,
        prompt_message="Please insert the YubiKey with the new signing key and press ENTER",
    )
    storages_without_input = [
        storage for storage in storages if storage.input_needed == InputNeeded.NONE
    ]
    attempts = [(role, storages_without_input) for role in roles]
    attempts.append((roles[0], storages))
    for role, role_storages in attempts:
        try:
            signer = load_role_signers(
                taf_repo, role, role_storages, keys=[key], threshold=1
            )[0]
        except SigningError:
            continue
        key_name = taf_repo.keys_name_mappings[key.keyid]
        key_data = taf_repo.yubikey_store.get_key_data(key_name)
        if key_data is not None:
            # it signs all of the roles, not only the one it was loaded for
            _, serial_num, slot = key_data
            for other_role in roles:
                taf_repo.yubikey_store.add_key_data(
                    key_name, serial_num, key, other_role, slot=slot
                )
        return signer
    raise SigningError("Cannot load the new signing key")


def _get_storages(
    taf_repo: AuthenticationRepository,
    keystore: Optional[str],
    key_id_pins: Optional[Dict] = None,
    prompt_message: Optional[str] = None,
) -> List[KeyStorage]:
    if keystore is None:
        keystore_path = find_keystore(taf_repo.path)
        if keystore_path is None:
            taf_logger.warning(missing_keystore_message(taf_repo.path))
        else:
            keystore = str(keystore_path)

    keystore_path = Path(keystore).expanduser().resolve() if keystore else None

    return [
        KeystoreStorage(taf_repo, keystore_path),
        YubiKeyStorage(taf_repo, insert=False, key_id_pins=key_id_pins),
        YubiKeyStorage(
            taf_repo,
            insert=True,
            key_id_pins=key_id_pins,
            prompt_message=prompt_message,
        ),
    ]


def load_role_signers(
    taf_repo,
    role: str,
    storages: List[KeyStorage],
    ask_before_input: bool = True,
    loaded_signers: Optional[List[Signer]] = None,
    keys: Optional[List[SSlibKey]] = None,
    threshold: Optional[int] = None,
    ask_to_load_more: bool = False,
) -> List[Signer]:
    """
    Load signers of a role, trying the storages in order of their priority.
    Storages that need no input or only a secret, like inserted YubiKeys, load
    every key they can. Storages that need a device to be inserted are used
    until the threshold of signers is reached, and after that only if the user
    wants to load more keys. They are asked that once a storage that needs input
    was used, or right away if ask_to_load_more is True. Before the first storage that needs a device is
    used, the user is asked if they want to sign with it, unless
    ask_before_input is False. Those of loaded_signers whose keys are the
    role's keys are returned too, and count towards the threshold. keys and
    threshold replace the role's keys and threshold, to load keys that are
    not in its metadata yet.
    """
    if keys is None:
        keys = taf_repo.get_public_keys_of_role(role)
    if threshold is None:
        threshold = taf_repo.get_role_threshold(role)
    keyids = {key.keyid for key in keys}
    signers: Dict[str, Signer] = {
        signer.public_key.keyid: signer
        for signer in loaded_signers or []
        if signer.public_key.keyid in keyids
    }
    used_storages = set()
    used_input = False

    def _missing_keys():
        return [key for key in keys if key.keyid not in signers]

    for storage in sorted(storages, key=lambda storage: storage.priority):
        while _missing_keys():
            threshold_reached = len(signers) >= threshold
            if storage.input_needed == InputNeeded.DEVICE and threshold_reached:
                if not _load_more_keys(
                    taf_repo,
                    role,
                    used_input or not ask_before_input or ask_to_load_more,
                ):
                    return list(signers.values())
            if (
                storage.input_needed == InputNeeded.DEVICE
                and ask_before_input
                and storage.name not in used_storages
                and not click.confirm(f"Sign {role} using {storage.name}(s)?")
            ):
                break

            missing_keyids = {key.keyid for key in _missing_keys()}
            new_signers = [
                signer
                for signer in storage.load_signers(
                    role, _missing_keys(), threshold_reached
                )
                if signer.public_key.keyid in missing_keyids
            ]
            for signer in new_signers:
                signers[signer.public_key.keyid] = signer
            if new_signers:
                used_storages.add(storage.name)
                used_input = used_input or storage.input_needed != InputNeeded.NONE
            if not new_signers or not storage.repeat:
                break

    if len(signers) < threshold:
        raise SigningError(f"Cannot load keys of role {role}")
    return list(signers.values())


def log_unused_yubikeys(taf_repo: AuthenticationRepository) -> None:
    """Log the inserted YubiKeys that did not hold a key of any of the loaded
    roles"""
    unused_serials = taf_repo.yubikey_store.get_unused_serials()
    if unused_serials:
        taf_logger.log(
            "NOTICE",
            f"YubiKey(s) with serial(s) {', '.join(str(s) for s in unused_serials)} "
            "do not hold a signing key of any of the loaded roles and were not used.",
        )


def _load_more_keys(taf_repo, role: str, may_ask: bool) -> bool:
    if not may_ask or taf_repo.pin_manager.auto_continue:
        return False
    return secret_yes_no_prompt(
        f"Threshold of {role} keys reached. "
        f"Do you want to load more {role} keys? [y/N]"
    )
