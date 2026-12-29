# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog][keepachangelog],
and this project adheres to [Semantic Versioning][semver].

## [Unreleased]

### Added

- The updater refuses repositories that declare a taf spec version ([844])
- ECDSA, Ed25519 and ML-DSA keys, not only RSA (ML-DSA needs taf 0.43.0 or newer to validate). YubiKeys can hold ECDSA (P-256, P-384) and Ed25519 keys ([839])
- `--slot` for `taf yubikey export-pub-key` and `taf yubikey export-certificate` ([839])
- `--serial` for `taf yubikey setup-signing-key` and `taf yubikey setup-test-key` ([839])

### Changed


- Commit faster in repositories with many changed files ([863])
- New YubiKey keys are generated on the YubiKey, so their private keys never leave it ([862])
- Certificates of YubiKey keys don't expire ([862])
- Refuse duplicate keys, NaN and infinite numbers in signed JSON files ([857])
- Upgrade to python-tuf 7, securesystemslib 1.6, yubikey-manager 5.9 and cryptography 50 ([838], [839])
- Generating a key and adding an RSA key need a signing scheme (`--scheme`) ([839])
- New RSA keys are 3072 bits by default, also on YubiKeys (`--key-size`) ([839])
- `taf keystore generate` asks before overwriting key files ([839])
- Keystore paths can't contain '#' or '?' ([839])
- Improve the signing user experience, e.g. ask for another keystore when keys can't be loaded ([839])
- `taf roles rotate-key` makes one commit, `--commit-msg` replaces `--add-commit-msg` and `--revoke-commit-msg`, `--new-key-path` or `--new-key-serial` and `--new-key-slot` replace `--pub-key-path` ([858])
- Ask whether to load more keys only when that needs a YubiKey to be inserted ([858])

### Removed

- Password-protected keystore files, `--prompt-for-keys`, and generating keys that are not written to a keystore ([839])
- `pyOpenSSL` dependency ([839])

### Fixed

- `create_local_branch_from_remote_tracking` no longer fails when the branch exists only locally
- Set the upstream of branches with a slash in their name after a clone ([865])
- Before validation, read the user's auth repo only at its last validated commit ([864])
- List unauthenticated target commits as commit strings in the update output, so lifecycle scripts can run again ([860])
- `taf roles rotate-key` adds the new key and signs with it before revoking the old key, rotates the key in every role it signs, and works with `--no-commit` and with a remote ([858])
- Keep a rotated key's position, so that keys without a name keep their names ([858])
- `taf roles rotate-key` doesn't shorten an expiration date that is later than the default ([858])
- Undo metadata changes when a command is stopped with Ctrl+C ([858])
- Report an inserted YubiKey as skipped once per command, not for every role it does not sign ([858])
- Load a YubiKey's other keys of a role after one of its keys was loaded for that role ([858])
- Check attrs classes with mypy and list `attrs` as a dependency ([856])
- Target branches added by an update are no longer reported as out of sync with the remote ([855])
- Match exact ref in `get_last_remote_commit` ([855])
- Match exact ref in `branch_exists` remote lookup ([851])
- Merge auth commits when updating with `no_targets` ([842])
- Make generated private keys readable only by their owner ([839])
- Show errors of `taf keystore generate` ([839])
- Sign with RSA-PSS keys on YubiKeys ([839])
- Fix finding keys of nested delegated roles ([839])
- Keep loading keystore files when one of them can't be read ([839])
- Fix `taf targets update-and-sign` without `--target-type` and `taf yubikey list-slots --serial` ([839])
- Remove files left behind by a failed command, and keep changes made before it started ([839])
- Use the re-entered PIN after a PIN mismatch ([839])
- Fix `taf metadata add-key-names` and `taf roles add-multiple` with YubiKeys not in metadata yet ([839])

[865]: https://github.com/openlawlibrary/taf/pull/865
[864]: https://github.com/openlawlibrary/taf/pull/864
[863]: https://github.com/openlawlibrary/taf/pull/863
[862]: https://github.com/openlawlibrary/taf/pull/862
[860]: https://github.com/openlawlibrary/taf/pull/860
[858]: https://github.com/openlawlibrary/taf/pull/858
[857]: https://github.com/openlawlibrary/taf/pull/857
[856]: https://github.com/openlawlibrary/taf/pull/856
[855]: https://github.com/openlawlibrary/taf/pull/855
[851]: https://github.com/openlawlibrary/taf/pull/851
[844]: https://github.com/openlawlibrary/taf/pull/844
[842]: https://github.com/openlawlibrary/taf/pull/842
[839]: https://github.com/openlawlibrary/taf/pull/839
[838]: https://github.com/openlawlibrary/taf/pull/838


## [0.42.6]

### Added

### Changed

- List unauthenticated target commits in the update output as objects with `hash` and `tag`, not as strings ([871])

### Removed

### Fixed

[871]: https://github.com/openlawlibrary/taf/pull/871


## [0.42.5]

### Added

### Changed

### Removed

### Fixed

- List unauthenticated target commits as commit strings in the update output, so lifecycle scripts can run again ([860])
- Target branches added by an update are no longer reported as out of sync with the remote ([855])
- Match exact ref in `get_last_remote_commit` ([855])

[860]: https://github.com/openlawlibrary/taf/pull/860
[855]: https://github.com/openlawlibrary/taf/pull/855


## [0.42.4]

### Added

### Changed

### Removed

### Fixed

- Match exact ref in `branch_exists` remote lookup ([851])

[851]: https://github.com/openlawlibrary/taf/pull/851


## [0.42.3]

### Added

### Changed

### Removed

### Fixed

- Merge auth commits when updating with `no_targets` ([842])

[842]: https://github.com/openlawlibrary/taf/pull/842


## [0.42.2]

### Added

### Changed

### Removed

### Fixed

- Run the pre-push hook with the taf that installed it, so pushing works when taf is not on `PATH` ([837])

[837]: https://github.com/openlawlibrary/taf/pull/837


## [0.42.1]

### Added

### Changed

- Run master's benchmarks in the same CI job as the branch's and compare against those ([833])

### Removed

### Fixed

- Fix updates when `/tmp` is on a different filesystem than the library ([834])
- Check a file's size before reading it during validation ([832])
- Refuse to clone into an existing repository without `--path` before validating it ([833])
- Abort the push in the pre-push hook when taf fails ([831])
- Don't delete an existing directory when `repo create` fails ([831])
- Validate a YubiKey PIN from the environment ([831])
- Skip only an invalid dependency instead of all of them ([831])
- Keep uncommitted metadata changes when `repo validate`, `reset` or `status` fails ([831])
- Prefer the keys description's keystore over one found in a parent folder ([831])
- Don't update to an older commit when the newest metadata has expired in strict mode ([831])
- Validate the first commit of the authentication repository ([825])
- Check metadata expiration when there are no new commits ([825])
- Don't require target files listed by a role that is not delegated for them ([825])
- Require an out-of-band commit for every dependency ([825])

[834]: https://github.com/openlawlibrary/taf/pull/834
[833]: https://github.com/openlawlibrary/taf/pull/833
[832]: https://github.com/openlawlibrary/taf/pull/832
[831]: https://github.com/openlawlibrary/taf/pull/831
[825]: https://github.com/openlawlibrary/taf/pull/825


## [0.42.0]

### Added

- Run tests on Windows in CI ([823])
- Add doctests for the attrs models and tests which check that the keys-description examples in the docs and in the commands' help are valid ([819])
- Integrate benchmark tests into CI ([597])

### Changed

- `get_role_repositories` returns the repositories a role signs, so the top-level `targets` role no longer gets every repository ([823])
- Always check that commit metadata matches what TUF validated ([821])
- Print a confirmation when `taf yubikey check-pin` finds the PIN valid ([818])
- Warn when `exclude_filter` is passed to an update instead of just ignoring it ([815])

### Removed

- Unused `checkout` option of `UpdateConfig` ([815])

### Fixed

- Show a clear error instead of `[WinError 2]` when git is not installed or not on PATH ([827])
- Bundle the pre-push hook and package metadata in the standalone executables, fixing `repo clone` and `--version` ([827])
- Finish removing the updater's temp folder when taf exits and print its path in the cleanup warning ([827])
- Check metadata expiration per validation, not process-wide ([824])
- Match target paths to delegated roles the same way python-tuf does ([823])
- Fix cloning from disk across drives ([823])
- Validate delegated roles without targets and expired newest commits ([821])
- Sign new delegated roles with all of their keys ([821])
- Fail validation when a signed target file is missing ([821])
- Fix adding multiple roles from a config file when the parent of a new role is defined in the same file or when `parent_role` is not specified ([819])
- Fix outdated keys-description examples in the help of `repo create`, `keystore generate` and `roles add-multiple` ([819])
- Show a useful error instead of an indexing error when a YubiKey serial number is given but no matching YubiKey is detected ([818])
- Use the repository name from the last validated commit when cloning without a path ([817])
- Check that each target repository's commit is on its branch before resetting ([815])

[827]: https://github.com/openlawlibrary/taf/pull/827
[824]: https://github.com/openlawlibrary/taf/pull/824
[823]: https://github.com/openlawlibrary/taf/pull/823
[821]: https://github.com/openlawlibrary/taf/pull/821
[819]: https://github.com/openlawlibrary/taf/pull/819
[818]: https://github.com/openlawlibrary/taf/pull/818
[817]: https://github.com/openlawlibrary/taf/pull/817
[815]: https://github.com/openlawlibrary/taf/pull/815
[597]: https://github.com/openlawlibrary/taf/pull/597

## [0.41.0]

### Added

- Show live progress of each repository in the terminal during `taf repo clone`, `update` and `validate` ([816])
- Add test coverage for signing with role keys outside the YubiKey SIGNATURE slot ([811])
- Add test coverage for `GitRepository` methods that had none ([808])
- Gracefully handle SIGINT/SIGTERM during an update, running cleanup instead of leaving temp state behind ([769])
- Allow overriding the temp directory used when cloning repositories via an anv var ([771])
- Sign and discover keys across all YubiKey PIV slots, not just SIGNATURE ([767])
- Support choosing a YubiKey PIV slot when setting up signing keys ([759])

### Changed

- Remove unused `scheme` parameters ([757])

### Removed

- `--reset`/`--force` from `taf yubikey setup-signing-key`/`setup-test-key` - an occupied PIV slot is refused instead of being overwritten ([767])

### Fixed

- Fix default branch detection returning the checked-out branch ([810])
- Reject unsafe branch names reported by a remote ([810])
- Fix `clone_or_pull()` dropping the branch argument to `fetch`/`pull` ([808])
- Fix `fetch()` retrying after a successful attempt ([808])
- Fix `NoRemoteError` crashing instead of raising ([808])
- Fix `remove_remote()` leaving a stale cached remote list ([808])
- Fix `set_upstream()` dropping the branch name ([808])
- Populate `UpdateFailedError.update_data` on failure instead of leaving it unset ([807])
- Name the cause in the unauthenticated-commit mismatch error ([807])
- Apply `exclude_filter` to repositories returned from the shared cache, not just freshly loaded ones ([804])
- Fix `list_targets` crash comparing a target repo's last signed commit against local branches ([804])
- A repository created or cloned at a path inside another repository no longer reports the enclosing repository's state, and a linked worktree or submodule is recognized as a repository of its own ([797])
- The default branch comes from the repository at the path, not from one that encloses it, and is read once `init_repo` has created it ([795])
- Fix incorrect "up-to-date" message after cloning a previously excluded repo ([782])
- Report all target repos with disallowed unauthenticated commits, not just the first ([782])
- Fix updater crash when a target repo is missing from last_validated_commit ([782])
- Fix `--force` update crashing on a repo with no commits and uncommitted changes ([782])
- Silence python-tuf's info-level log output by default ([782])
- Warn about a repo added to repositories.json with no target file yet, instead of silently skipping it ([782])
- Fix a dependency update wiping another dependency's data out of a shared cache ([782])
- Determine the default branch from a local (`--from-fs`) path containing a space, instead of failing ([780])
- Fix YubiKey caching bugs that could skip a valid signing key for a delegated role ([775])
- Disallowing unauthenticated commits no longer invalidates already-signed history ([774])
- Allow `--key-pin` with multiple YubiKeys inserted ([770])
- Detect signing scheme from key material instead of assuming RSA ([757])
- Clone no longer fails when the repository path contains a space (e.g. a Windows home directory with a space in the user name) ([762])
- Surface the underlying git error when a clone fails, instead of hiding it behind a generic access message ([762])
- Correct the clone access error that rendered as "Cannot None ..." and stop misattributing a local failure to an access/authentication problem ([762])

[816]: https://github.com/openlawlibrary/taf/pull/816
[811]: https://github.com/openlawlibrary/taf/pull/811
[810]: https://github.com/openlawlibrary/taf/pull/810
[808]: https://github.com/openlawlibrary/taf/pull/808
[807]: https://github.com/openlawlibrary/taf/pull/807
[804]: https://github.com/openlawlibrary/taf/pull/804
[769]: https://github.com/openlawlibrary/taf/pull/769
[797]: https://github.com/openlawlibrary/taf/pull/797
[795]: https://github.com/openlawlibrary/taf/pull/795
[782]: https://github.com/openlawlibrary/taf/pull/782
[780]: https://github.com/openlawlibrary/taf/pull/780
[775]: https://github.com/openlawlibrary/taf/pull/775
[774]: https://github.com/openlawlibrary/taf/pull/774
[771]: https://github.com/openlawlibrary/taf/pull/771
[770]: https://github.com/openlawlibrary/taf/pull/770
[767]: https://github.com/openlawlibrary/taf/pull/767
[762]: https://github.com/openlawlibrary/taf/pull/762
[759]: https://github.com/openlawlibrary/taf/pull/759
[757]: https://github.com/openlawlibrary/taf/pull/757


## [0.40.0]

### Added

- Support Python 3.13 ([800])

### Changed

- Update test and Git dependencies for Python 3.13 compatibility ([800])

### Fixed

- Interpret Git commit timezone offsets correctly when formatting commit dates ([800])


[800]: https://github.com/openlawlibrary/taf/pull/800


## [0.39.3]

### Added

### Changed

### Fixed

- Disallowing unauthenticated commits no longer invalidates already-signed history ([774])

[774]: https://github.com/openlawlibrary/taf/pull/774

## [0.39.2]

### Added

- Allow overriding the temp directory used when cloning repositories via the `TAF_TMP` environment variable ([771])

### Changed

### Fixed

- Pin `securesystemslib` to `1.4.*` to unbreak key loading, which securesystemslib 1.5.0 broke ([771])

[771]: https://github.com/openlawlibrary/taf/pull/771

## [0.39.1]

### Added

### Changed

### Fixed

- Prevent rotating log files from flooding output with "Logging error" messages when the log file is held open by another process

## [0.39.0]

### Added

### Changed

- Reduce `taf repo clone` and `taf repo update` execution time by eliminating redundant network fetches ([743])
- Improve TAF performance by roughly two thirds for both `clone` and `update` ([743])

### Fixed

- Raise clear error when a target repository is missing a branch referenced by the authentication repository's target metadata ([751])
- Don't crash `taf yubikey setup-signing-key` when no authentication repository is involved (`taf_repo` is `None`) ([748])
- Don't validate a new YubiKey's PIN against the card during setup, which could lock the key ([748])
- Validate `config.toml` against a complete schema (strict `[root]`, lenient top level) and raise a clear error on invalid input ([748])

[751]: https://github.com/openlawlibrary/taf/pull/751
[748]: https://github.com/openlawlibrary/taf/pull/748
[743]: https://github.com/openlawlibrary/taf/pull/743



## [0.38.4]

### Added

### Changed

### Fixed


- Fix commits on branch and not other when there is no local merge branch ([744])
- Raise clear error when default branch not found in local repo [(742)]
- Fix false out-of-band authentication failures on update and clone ([740])

[744]: https://github.com/openlawlibrary/taf/pull/744
[742]: https://github.com/openlawlibrary/taf/pull/742
[740]: https://github.com/openlawlibrary/taf/pull/740


## [0.38.3]

### Added

### Changed

### Fixed

- Include expected and actual commit hashes in out-of-band authentication mismatch error message ([739])
- Raise `PygitError` instead of `AttributeError` when pygit2 is unavailable ([732])

[739]: https://github.com/openlawlibrary/taf/pull/739
[732]: https://github.com/openlawlibrary/taf/pull/732


## [0.38.2]

### Added

### Changed

### Fixed

- Do not overwrite exclude filter when running local validation ([727])
- Clear cached repositories before update and validation flows so exclude filters do not reuse stale repository state ([727])
- Allow set literals in exclude_filter expressions ([727])

[727]: https://github.com/openlawlibrary/taf/pull/727


## [0.38.1]

### Added

### Changed

- Rework partial-update check so updates with excluded targets are not considered partial ([724])
- Implmented updater no-op speedup ([723])

### Fixed

- Enable `--exclude-filter` for validation ([724])

[724]: https://github.com/openlawlibrary/taf/pull/724
[723]: https://github.com/openlawlibrary/taf/pull/723


## [0.38.0]

### Added

### Changed

- Use auth repo's last validated commit for reset and partial updates ([713])
- Change excluded target repos handling ([719])

### Fixed

[713]: https://github.com/openlawlibrary/taf/pull/713
[719]: https://github.com/openlawlibrary/taf/pull/719

## [0.37.6]

### Added

### Changed

### Fixed

- Delete TUF Updater after each commit iteration as an attempt to fix file lock errors on Windows  [718]

[718]: https://github.com/openlawlibrary/taf/pull/718

## [0.37.5]

### Added

- A minor `get_merge_base` fix. Return `None` if not found instead of raising an error ([715])
- Add a method for checking if a path is ignore ([714])
- Reset: Handle excluded_target_globs and detached head target ([711])
- Fix reset to commit bug ([703])
- Implement taf repo reset ([703])

### Changed

### Fixed

[715]: https://github.com/openlawlibrary/taf/pull/715
[714]: https://github.com/openlawlibrary/taf/pull/714
[711]: https://github.com/openlawlibrary/taf/pull/711
[703]: https://github.com/openlawlibrary/taf/pull/703

## [0.37.4]

### Added

### Changed


### Fixed

- Fix traverse taf directory ([708])


[708]: https://github.com/openlawlibrary/taf/pull/708

## [0.37.3]

### Added

- Support writing structured clone/update results to a JSON file ([705])

### Changed

### Fixed

[705]: https://github.com/openlawlibrary/taf/pull/705

## [0.37.2]

### Added

### Changed

### Fixed

- Use auth path to detect taf directory ([704])

[704]: https://github.com/openlawlibrary/taf/pull/704

## [0.37.1]

### Added

- Raise validation error when there are additional comments if the `--upstream` flag is provided ([697])

### Changed

### Fixed

- Add the missing `exclude-filter` option to the validate command ([697])

[697]: https://github.com/openlawlibrary/taf/pull/697

## [0.37.0]

### Added

- Add Python expression filtering for repository exclusion ([694])
- Git: add branch fast forward ([691])

### Changed

### Fixed

- Revert changes to global update_from_filesystem after running local validation ([693])
- Fix `commit_exists` ([689])
- Attempt to remove `index.lock` if branch checkout fails ([684])

[694]: https://github.com/openlawlibrary/taf/pull/694
[693]: https://github.com/openlawlibrary/taf/pull/693
[691]: https://github.com/openlawlibrary/taf/pull/691
[689]: https://github.com/openlawlibrary/taf/pull/689
[684]: https://github.com/openlawlibrary/taf/pull/684

## [0.36.3]

### Added

- Add option to specify paths ignored during repo cleanup ([675])
- Add retry logic for git fetch ([678])

### Changed

### Fixed

- Fix unauthenticated commits list ([679])

[679]: https://github.com/openlawlibrary/taf/pull/679
[675]: https://github.com/openlawlibrary/taf/pull/675
[678]: https://github.com/openlawlibrary/taf/pull/678

## [0.36.2]

### Added

### Changed

- Delete `name` unrecognized field from `MetadataRepository` metadata repository ([673])

### Fixed

[673]: https://github.com/openlawlibrary/taf/pull/673

## [0.36.1]

### Added

- Add skip-keygen flag to taf init command ([668])

### Changed

### Fixed

- Correctly set additional commits when cloning ([670])
- fix: resolve circular import in `taf/api/utils/_conf.py` ([667])

[670]: https://github.com/openlawlibrary/taf/pull/670
[668]: https://github.com/openlawlibrary/taf/pull/668
[667]: https://github.com/openlawlibrary/taf/pull/667

## [0.36.0]

### Added

### Changed

- Bump `pyscard` and `yubikey-manager` dependencies ([#666])

### Fixed

[666]: https://github.com/openlawlibrary/taf/pull/666

## [0.35.5]  - 09/02/2025

### Added

### Changed

### Fixed

- Fix(logging): pass on `KeyError` when disabling logging ([#663])

[663]: https://github.com/openlawlibrary/taf/pull/663

## [0.35.4] - 08/14/2025

### Added

### Changed

### Fixed

- Normalize targets file contents prior to hashing ([#660])

[660]: https://github.com/openlawlibrary/taf/pull/660

## [0.35.3] - 06/23/2025

## [Unreleased]

### Added

### Changed

### Fixed

- Fix pyscard in setup.py ([#656])

[655]: https://github.com/openlawlibrary/taf/pull/655

## [0.35.2] - 06/16/2025

### Added

### Changed

### Fixed

- Fix missing `log` file handler ([#655])
- Fix toml import for newer python (>= 3.11) ([#655])

[655]: https://github.com/openlawlibrary/taf/pull/655

## [0.35.1] - 06/13/2025

### Added

- Add `add_tracking_branch` configuration parameter to `synced_with_remote` ([#653])

### Changed

### Fixed

- Fix `taf.log` NOTICE log initialization ([#652])
- Add missing `tomli` dependency and pin `pyscard` ([#652])

[653]: https://github.com/openlawlibrary/taf/pull/653
[652]: https://github.com/openlawlibrary/taf/pull/652

## [0.35.0] - 06/09/2025

### Added

- Fix PIN lookup ([650])
- Unified YubiKey PIN lookup - read key pins from env vars ([643])
- Add `--run-scripts` flag to explicitly execute lifecycle handler scripts ([636])

### Changed

- Make pin interactive in `taf yubikey check-pin` ([634])
- Standardize `--commit-msg` parameter to commands ([634])
- Make `[y/N]` a hidden prompt and not a `click.confirm` prompt on role threshold reached ([634])

### Fixed

- Fix yk imports ([641])
- Fix YubiKey key prompt when incorrect pin entered ([627])
- Pin `pyscard` to `2.2.1` ([639])
- Fix YubiKey key prompt when incorrect pin entered ([627])

[650]: https://github.com/openlawlibrary/taf/pull/650
[643]: https://github.com/openlawlibrary/taf/pull/643
[641]: https://github.com/openlawlibrary/taf/pull/641
[636]: https://github.com/openlawlibrary/taf/pull/636
[639]: https://github.com/openlawlibrary/taf/pull/639
[634]: https://github.com/openlawlibrary/taf/pull/634
[627]: https://github.com/openlawlibrary/taf/pull/627

## [0.35.0a2] - 04/03/2025

### Added

- Add `keyid_hash_algorithms` to metadata keys ([621])

### Changed

### Fixed

- `key_management` decorator fixes ([617])

[621]: https://github.com/openlawlibrary/taf/pull/621
[617]: https://github.com/openlawlibrary/taf/pull/617

## [0.35.0a1] - 03/17/2025

### Added

- Add log rotation and log size limit ([613])
- Add yubikey debug logging statements ([613])
- Implement get all auth repos logic ([599])
- Add Commitish model ([596])
- Aadd tests for part of the git module ([596])
- Add a command for setting names of keys ([594])
- Add an option to specify names of keys using an external file ([594])
- Implement adaptive timeout for Git clone operations ([592])
- Check if repository is synced with remote before running API functions ([592])
- Add key names from config files to metadata during repository setup, following updates to TUF and securesystemslib ([583])
- Implement iteration over all inserted YubiKeys during metadata signing ([583])
- Implement a `PinManager` class to allow secure pin reuse across API functions and eliminated insecure global pin storage ([583])

### Changed

- Re-implement restore without using a feature not available in older versions of git ([592])

### Fixed

- Fix sort order in `manage_repo_and_signers` ([612])
- Optionally include yubikey cli group. Ensures that CLI can be used without ykman ([604])
- Fix setting names of keys when not stored in metadata files ([603])
- Ensure that every target role has a delegations attribute [595]
- Fix wrong default branch assignment for target repos [593]

[613]: https://github.com/openlawlibrary/taf/pull/613
[612]: https://github.com/openlawlibrary/taf/pull/612
[604]: https://github.com/openlawlibrary/taf/pull/604
[603]: https://github.com/openlawlibrary/taf/pull/603
[599]: https://github.com/openlawlibrary/taf/pull/599
[596]: https://github.com/openlawlibrary/taf/pull/596
[595]: https://github.com/openlawlibrary/taf/pull/595
[594]: https://github.com/openlawlibrary/taf/pull/594
[593]: https://github.com/openlawlibrary/taf/pull/593
[592]: https://github.com/openlawlibrary/taf/pull/592
[583]: https://github.com/openlawlibrary/taf/pull/583

## [0.34.1] - 02/11/2025

### Added

- Improved Git error messaging to provide clearer troubleshooting instructions for remote operations ([588])

### Changed


### Fixed

- Fixed loading from repositories cache ([590])

[590]: https://github.com/openlawlibrary/taf/pull/590
[588]: https://github.com/openlawlibrary/taf/pull/588


## [0.34.0] - 02/04/2025

### Added

- Added benchmark testing for test_clone_valid_happy_path ([584])
- Implement removal and rotation of keys ([561])

### Changed

- Transition to the newest version of TUF ([561])

### Fixed

[584]: https://github.com/openlawlibrary/taf/pull/584
[561]: https://github.com/openlawlibrary/taf/pull/561

## [0.33.2] - 02/04/2025

### Added

### Changed

### Fixed

- Fix `_is_repository_in_sync` check ([585])

[585]: https://github.com/openlawlibrary/taf/pull/585


## [0.33.1] - 01/09/2025

### Added

### Changed

### Fixed

- Run validation with --no-deps when pushing ([579])
- Do not update last validated commit if pushing to a branch other than the default branch ([577])
- Fix determining from which commit the update should start if the auth repo is in front of all target repos ([577])

[579]: https://github.com/openlawlibrary/taf/pull/579
[577]: https://github.com/openlawlibrary/taf/pull/577


## [0.33.0] - 12/23/2024

### Added

- Add tests for `get_last_remote_commit` and `reset_to_commit` ([573])
- Remove unused optional parameter from _yk_piv_ctrl ([572])
- Implement full partial update. Store last validated commit per repo ([559]))

### Changed

### Fixed

[573]: https://github.com/openlawlibrary/taf/pull/573
[572]: https://github.com/openlawlibrary/taf/pull/572
[559]: https://github.com/openlawlibrary/taf/pull/559


## [0.32.4] - 12/03/2024

### Added

### Changed

- Change log level for `repositoriesdb` messages ([569])

### Fixed

[569]: https://github.com/openlawlibrary/taf/pull/569

## [0.32.3] - 11/22/2024

### Added

### Changed

### Fixed

- Fix `get_last_remote_commit` - add missing value for parameter ([566])

[566]: https://github.com/openlawlibrary/taf/pull/566

## [0.32.2] - 11/20/2024

### Added

### Changed

- Make url optional for `get_last_remote_commit` ([564])

### Fixed

[564]: https://github.com/openlawlibrary/taf/pull/564

## [0.32.1] - 11/01/2024

### Added

### Changed

### Fixed

- Fix two git methods where `GitError` was not being instantiated correctly ([562])
- Fix determination of auth commits to be validated when starting the update from the beginning ([562])

[562]: https://github.com/openlawlibrary/taf/pull/562

## [0.32.0] - 10/23/2024

### Added


### Changed


### Fixed

- Fix specification of pygit2 version depending on the Python version ([558])
- Fix validation and listing targets of an auth repo that does not contain `mirrors.json` ([558])

[558]: https://github.com/openlawlibrary/taf/pull/558


## [0.31.2] - 10/16/2024

### Added

- Added a function for exporting `keys-description.json` ([550])
- Added support for cloning a new dependency when adding it to `dependencies.json` if it is not on disk ([550])
- Clean up authentication repository if an error occurs while running a cli command ([550])

### Changed

- Return a non-zero exit code with `sys.exit` when updater fails ([550])
- Rework addition of a new role and target repositories. Use `custom.json` files ([550])


### Fixed

- Minor `conf init` and detection of the authentication repository fixes ([550])
- Replace `info` logging calls with `notice` in API functions ([550])
- Use `mirrors.json` urls when cloning dependencies ([551])


[551]: https://github.com/openlawlibrary/taf/pull/551
[550]: https://github.com/openlawlibrary/taf/pull/550


## [0.31.1] - 10/03/2024

### Added

### Changed

### Fixed

- Fix `load_repositories` following a rework needed to support parallelization ([547])
- Fix `clone_from_disk` ([547])
- Fix pre-push hook ([547])

[547]: https://github.com/openlawlibrary/taf/pull/547


## [0.31.0] - 09/28/2024

### Added


- Added lxml to taf pyinstaller to execute arbitrary python scripts ([535])
- Added support for execution of executable files within the scripts directories ([529])
- Added yubikey_present parameter to keys description (Can be specified when generating keys) ([508])
- Removed 2048-bit key restriction [494]
- Allow for the displaying of varied levels of log and debug information based on the verbosity level ([493])
- Added new tests to test out of sync repositories and manual updates ([488], [504])
- Update when auth repo's top commit is behind last validated commit [490]
- Added lazy loading to CLI [481]
- Testing repositories with dependencies ([479], [487])
- Hid plaintext when users are prompted to insert YubiKey and press ENTER ([473])
- Added functionality for parallel execution of child repo during clone and update for performance enhancement ([472])
- New flag --force allowing forced updates ([471])
- Improved usability (TAF finds the repo if current directory has no repo, create a .taf directory to manage keys) ([466])
- Added git hook check for updater ([460])
- New flag --no-deps allowing users to only update the current repository and not update dependent repositories from dependencies.json ([455], [463])
- New flag --no-targets allowing users to skip target repository validation when validating the authentication repo ([455])
- New flag --no-upstream allowing users to skip upstream comparisons ([455], [463])
- Addition of logic to tuples (steps) and the run function in updater_pipeline.py to determine which steps, if any, will be skipped based on the usage of 
  the --no-targets flag ([455])
- Added --bare tags for repository cloning and updating ([459])
- Added workflow to build standalone executable of TAF ([447])

### Changed

- If in detached head state or an older branch, do not automatically checkout the newest one without force ([543])
- Move validation of the last validated commit to the pipeline from the update handler ([543])
- Default verbosity to 0 (NOTICE) level; add notice level update outcome logging ([538])
- Raise a more descriptive error if `pygit2` repository cannot be instantiated  ([485], [489])
- Enhanced commit_and_push for better error logging and update the last validated commit ([469])
- Generate public key from private key if .pub file is missing ([462])
- Port release workflow from Azure Pipelines to GitHub Actions ([458])
- Remove platform-specific builds, do not package DLLs which are no longer necessary ([458])

### Fixed

- Handle invalid last validated commit ([543])
- Fixes to executing taf handler scripts from a pyinstaller executable ([535])
- Fix `persisent` and `transient` NoneType error when running taf handlers ([535])
- Fix update status when a target repo was updated and the auth repo was not ([532])
- Fix merge-commit which wasn't updating the remote-tracking branch ([532])
- Fix removal of additional local commits ([532])
- Fix top-level authentication repository update to correctly update child auth repos ([528])
- Fix setup role when specifying public keys in keys-description ([511])
- `check_if_repositories_clean` error now returns a list of repositories which aren't clean, instead of a single repository ([525])


[543]: https://github.com/openlawlibrary/taf/pull/543
[538]: https://github.com/openlawlibrary/taf/pull/538
[535]: https://github.com/openlawlibrary/taf/pull/535
[532]: https://github.com/openlawlibrary/taf/pull/532
[529]: https://github.com/openlawlibrary/taf/pull/529
[528]: https://github.com/openlawlibrary/taf/pull/528
[525]: https://github.com/openlawlibrary/taf/pull/525
[511]: https://github.com/openlawlibrary/taf/pull/511
[508]: https://github.com/openlawlibrary/taf/pull/508
[504]: https://github.com/openlawlibrary/taf/pull/504
[494]: https://github.com/openlawlibrary/taf/pull/494
[493]: https://github.com/openlawlibrary/taf/pull/493
[490]: https://github.com/openlawlibrary/taf/pull/490
[489]: https://github.com/openlawlibrary/taf/pull/489
[488]: https://github.com/openlawlibrary/taf/pull/488
[487]: https://github.com/openlawlibrary/taf/pull/487
[485]: https://github.com/openlawlibrary/taf/pull/485
[481]: https://github.com/openlawlibrary/taf/pull/481
[479]: https://github.com/openlawlibrary/taf/pull/479
[473]: https://github.com/openlawlibrary/taf/pull/473
[472]: https://github.com/openlawlibrary/taf/pull/472
[471]: https://github.com/openlawlibrary/taf/pull/471
[469]: https://github.com/openlawlibrary/taf/pull/469
[466]: https://github.com/openlawlibrary/taf/pull/466
[463]: https://github.com/openlawlibrary/taf/pull/463
[462]: https://github.com/openlawlibrary/taf/pull/462
[460]: https://github.com/openlawlibrary/taf/pull/460
[459]: https://github.com/openlawlibrary/taf/pull/459
[458]: https://github.com/openlawlibrary/taf/pull/458
[455]: https://github.com/openlawlibrary/taf/pull/455
[447]: https://github.com/openlawlibrary/taf/pull/447


## [0.29.2] - 07/04/2024


### Added

- Use git remote show if symbolic-ref fails for default_branch ([457])
- Add a command for adding delegated paths to a role ([391])
- Check if metadata files at revision match those downloaded by TUF updater ([389])

### Changed

### Fixed
- Checking git repos existence and changing imprecise and undescriptive error messages accordingly 

- Fix `clone_or_pull` ([402])

[457]: https://github.com/openlawlibrary/taf/pull/457
[402]: https://github.com/openlawlibrary/taf/pull/402
[391]: https://github.com/openlawlibrary/taf/pull/391
[389]: https://github.com/openlawlibrary/taf/pull/389

## [0.30.3] - 08/29/2024

### Added

### Changed

### Fixed

- Move `yubikey_utils` module to include it in wheel ([516])

[516]: https://github.com/openlawlibrary/taf/pull/516

## [0.30.2] - 08/20/2024

### Added

- New flag --no-deps allowing users to only update the current repository and not update dependent repositories from dependencies.json ([455])
- New flag --no-targets allowing users to skip target repository validation when validating the authentication repo ([455])
- New flag --no-upstream allowing users to skip upstream comparisons ([455])

- Addition of logic to tuples (steps) and the run function in updater_pipeline.py to determine which steps, if any, will be skipped based on the usage of 
  the --no-targets flag ([455])

### Changed

### Fixed

[463]: https://github.com/openlawlibrary/taf/pull/463
[455]: https://github.com/openlawlibrary/taf/pull/455

## [0.30.1] - 07/23/2024

### Added

- Add info.json data loading ([476])

### Changed

### Fixed

- Build: use correct `sys.version_info` comparison when installing `pygit2` ([470])
- Validate branch can be modified with check branch length function ([470])

[476]: https://github.com/openlawlibrary/taf/pull/476
[470]: https://github.com/openlawlibrary/taf/pull/470


## [0.30.0] - 06/12/2024


### Added

- Support for Yubikey Manager 5.1.x ([444])
- Support for Python 3.11 and 3.12 ([440])
- Fix add_target_repo when signing role is the top-level targets role ([431])
- New git hook that validates repo before push ([423])
- New function taf repo status that prints the state of whole library ([422])
- New function taf roles list that lists all roles in an authentication repository ([421])
- Clone target repositories to temp ([412], [418])
- Add architecture overview documentation ([405])
- Add a command for adding delegated paths to a role ([391])
- Check if metadata files at revision match those downloaded by TUF updater ([389])

### Changed

- Updater testing framework rework [453]
- Update pytest version [453]
- Drop support for Python 3.7 [453]
- Dropped support for Yubikey Manager 4.x [444]
- Only load the latest mirrors.jon ([441])
- Fix generation of keys when they should be printed to the command line ([435])
- Made Updater faster through parallelization ([434])
- Reimplemented get_file_details function to not rely on old securesystemslib functions ([420])
- Check if repositories are clean before running the updater ([416])
- Only show merging commits messages if actually merging commits. Rework logic for checking if a commits should be merged ([404], [415])

### Fixed

- Fix YubiKey setup ([445])
- Fixes repeating error messages in taf repo create and manual entry of keys-description ([432])
- When checking if branch is synced, find first remote that works, instead of only trying the last remote url ([419])
- Disable check if metadata files at revision match ([403])
- Fix `clone_or_pull` ([402])

[453]: https://github.com/openlawlibrary/taf/pull/453
[445]: https://github.com/openlawlibrary/taf/pull/445
[444]: https://github.com/openlawlibrary/taf/pull/444
[440]: https://github.com/openlawlibrary/taf/pull/440
[435]: https://github.com/openlawlibrary/taf/pull/435
[434]: https://github.com/openlawlibrary/taf/pull/434
[432]: https://github.com/openlawlibrary/taf/pull/432
[431]: https://github.com/openlawlibrary/taf/pull/431
[423]: https://github.com/openlawlibrary/taf/pull/423
[422]: https://github.com/openlawlibrary/taf/pull/422
[421]: https://github.com/openlawlibrary/taf/pull/421
[420]: https://github.com/openlawlibrary/taf/pull/420
[419]: https://github.com/openlawlibrary/taf/pull/419
[418]: https://github.com/openlawlibrary/taf/pull/418
[416]: https://github.com/openlawlibrary/taf/pull/416
[415]: https://github.com/openlawlibrary/taf/pull/415
[412]: https://github.com/openlawlibrary/taf/pull/412
[405]: https://github.com/openlawlibrary/taf/pull/405
[404]: https://github.com/openlawlibrary/taf/pull/404
[403]: https://github.com/openlawlibrary/taf/pull/403
[402]: https://github.com/openlawlibrary/taf/pull/402
[391]: https://github.com/openlawlibrary/taf/pull/391
[389]: https://github.com/openlawlibrary/taf/pull/389


## [0.29.1] - 02/07/2024

### Added

- Add a test for updating a repositories which references other authentication repositories. Test repositories are set up programmatically ([386])

### Changed

- Update find_first_branch_matching_pattern return - only return name of the found branch and not all branches whose name did not match the pattern ([387])

### Fixed

- Validation of local repositories should not fail if there are no local branches (e.g. after a fresh clone) ([387])
- Fix GitError exception instantiations ([387])
- -Fix a minor bug where update status was incorrectly being set in case when a repository with only one commit is cloned ([386])

[387]: https://github.com/openlawlibrary/taf/pull/387
[386]: https://github.com/openlawlibrary/taf/pull/386


## [0.29.0] - 01/24/2024

### Added

- Print a warning if the conf file cannot be loaded when executing scripts ([384])
- Git: added a method for finding the newest branch whose name matches a certain pattern ([375])
- Git: added a check if remote already exists ([375])

### Changed

- Only clone repositories if target files exists ([381])
- Do not merge unauthenticated commits which are newer than the last authenticated commit if a repository can contain unauthenticated commits ([381])
- Partially update authentication repositories up to the last valid commit ([381])
- Check if there are uncommitted changes when running the updater ([377])
- Implement updater pipeline ([374])
- Improve error messages and error logging ([374])
- Update target repositories in a breadth-first way ([374])

### Fixed

- Fix update of repositories which reference other repositories ([384])
- Fix imports, do not require installation of yubikey-manager prior to running the update ([376])
- Git: fix the commit method so that it raises an error if nothing is committed ([375])

[381]: https://github.com/openlawlibrary/taf/pull/381
[377]: https://github.com/openlawlibrary/taf/pull/377
[376]: https://github.com/openlawlibrary/taf/pull/376
[375]: https://github.com/openlawlibrary/taf/pull/375
[374]: https://github.com/openlawlibrary/taf/pull/374

## [0.28.0] - 11/10/2023

### Added

- Implement tests for the functions which are directly called by the cli (API package) ([362])
- Add push flag to all functions that used to always automatically push to remote in order to be able to prevent that behavior ([362])
- Add a command for listing all roles (including delegated paths if applicable) whose metadata the inserted YubiKey can sign ([362])
- Added mypy static type checking to pre-commit hook ([360])

### Changed

- Docs: update readme, add acknowledgements ([365])
- Move add/remove dependencies to a separate module ([362])
- Move all API helper functions to separate modules ([362])
- Fixed errors reported by mypy ([360])

### Fixed

- Fix loading of keys and create repo when old yubikey flag is used ([370])
- Fix keys naming issue after adding a new signing key to a role that only had one signing key ([362])
- Fix removal of targets when removing a role ([362])

[370]: https://github.com/openlawlibrary/taf/pull/370
[365]: https://github.com/openlawlibrary/taf/pull/365
[362]: https://github.com/openlawlibrary/taf/pull/362
[360]: https://github.com/openlawlibrary/taf/pull/360

## [0.27.0] - 09/22/2023

### Added

- Automatically commit and push to remote unless a --no-commit flag is specified ([357])
- Adding typing information to api functions and the git module ([357])
- List keys of roles with additional information read from certificates command ([355])
- Export certificate from the inserted YubiKey ([355])
- Add signing keys given a public key when creating a new authentication repository ([354])
- Allow specification of names of YubiKeys in repository description json ([354])
- Model repository description json input using `attrs` and `cattrs` and its validation ([354])
- Add test for repo initialization when it is directly inside drive's root ([352])
- Add functions for adding/updating/removing dependencies to/from dependencies.json ([338])

### Changed

- Split tests into separate packages ([353])
- Minor add/remove target repository improvements ([351])
- Bump `cattrs` ([349])
- Improve CLI error handling ([346])
- Update signing keys loading. Add a flag for specifying if the user will be asked to manually enter a key ([346])
- Remove default branch specification from updater ([343])
- Updater: only load repositories defined in the newest version of repositories.json ([341])
- Updater: automatically determine url if local repository exists ([340])
- Remove hosts and hosts.json ([330])

### Fixed

- Fix list targets in case when the target repo is not up to date with remote ([357])
- Fix repositories.json update when adding new target repository ([351])
- Fix error when keystore path is not provided ([351])
- Make it possible to execute commands that don't require yubikey without installing yubikey-manager ([342])
- Fix commits per repositories function when same target commits are on different branches ([337])
- Add missing `write` flag to `taf targets sign` ([329])

[357]: https://github.com/openlawlibrary/taf/pull/357
[355]: https://github.com/openlawlibrary/taf/pull/355
[354]: https://github.com/openlawlibrary/taf/pull/354
[352]: https://github.com/openlawlibrary/taf/pull/352
[349]: https://github.com/openlawlibrary/taf/pull/349
[346]: https://github.com/openlawlibrary/taf/pull/346
[343]: https://github.com/openlawlibrary/taf/pull/343
[342]: https://github.com/openlawlibrary/taf/pull/342
[341]: https://github.com/openlawlibrary/taf/pull/341
[340]: https://github.com/openlawlibrary/taf/pull/340
[338]: https://github.com/openlawlibrary/taf/pull/338
[337]: https://github.com/openlawlibrary/taf/pull/337
[330]: https://github.com/openlawlibrary/taf/pull/330
[329]: https://github.com/openlawlibrary/taf/pull/329

## [0.26.1] - 08/29/2023

### Added

### Changed

- Bump `cattrs` ([349])

### Fixed


## [0.26.0] - 07/12/2023

### Added

- Add command for adding/removing roles ([314])

### Changed

- Docstirngs logging improvements ([325])
- Keystore path in roles_key_info calculated relative to where the json file is ([321])
- Try to sign using a yubikey before asking the user if they want to use a yubikey ([320])
- Split `developer_tool` into separate modules ([314], [321])

### Fixed

- Fix create repository ([325])

[325]: https://github.com/openlawlibrary/taf/pull/325
[321]: https://github.com/openlawlibrary/taf/pull/321
[320]: https://github.com/openlawlibrary/taf/pull/320
[314]: https://github.com/openlawlibrary/taf/pull/314

## [0.25.0] - 03/31/2023

### Added

### Changed

- Update license, release under agpl ([313])

### Fixed

- Fix execution of scripts ([311])

[313]: https://github.com/openlawlibrary/taf/pull/313
[311]: https://github.com/openlawlibrary/taf/pull/311

## [0.24.0] - 02/21/2023

### Added

- Add git methods for adding an remove remotes and check if merge conflicts occurred ([309])
- Add a command for updating and signing targets of specified typed ([308])

### Changed

### Fixed

- Use `generate_and_write_unencrypted_rsa_keypair` for no provided password ([305])

[309]: https://github.com/openlawlibrary/taf/pull/309
[308]: https://github.com/openlawlibrary/taf/pull/308
[305]: https://github.com/openlawlibrary/taf/pull/305

## [0.23.1] - 01/13/2023

### Added

### Changed

### Fixed

- Fix `clone_or_pull` method ([303])

[303]: https://github.com/openlawlibrary/taf/pull/303

## [0.23.0] - 12/27/2022

### Added

- Auto-detect default branch ([300])

### Changed

### Fixed

- Remove pytest11 default entrypoint ([301])

[301]: https://github.com/openlawlibrary/taf/pull/301
[300]: https://github.com/openlawlibrary/taf/pull/300

## [0.22.4] - 12/15/2022

### Added

### Changed

### Fixed

- Pin `pyOpenSSL` to newer version ([299])

[299]: https://github.com/openlawlibrary/taf/pull/299

## [0.22.3] - 12/14/2022

### Added

### Changed

### Fixed

- Add missing tuf import in `log.py` ([298])

[298]: https://github.com/openlawlibrary/taf/pull/298

## [0.22.2] - 12/14/2022

### Added

### Changed

### Fixed

- Remove _tuf_patches in `__init__.py` ([297])

[297]: https://github.com/openlawlibrary/taf/pull/297

### Added

### Changed

### Fixed

## [0.22.1] - 12/14/2022

### Added

### Changed

### Fixed

- Move _tuf_patches to repository lib ([296])

[296]: https://github.com/openlawlibrary/taf/pull/296

## [0.22.0] - 12/09/2022

### Added

### Changed

- Support first commits on branches with a missing branch file ([292])
- Upgrade cryptography version ([279])
- Turn expired metadata into a warning instead of an error by default ([275])
- Upgraded our TUF fork to newer version ([273])

### Fixed

- Pin securesystemslib and cryptography ([294])
- Use `is_test_repo` AuthRepository property in updater ([293])
- Remove leftover git worktree code in error handling ([291])
- Fix `get_role_repositories` to find common roles in both `repositories.json` and metadata ([286])
- Replace buggy `all_fetched_commits` with `all_commits_on_branch` ([285])
- Fix pygit2 performance regression ([283])
- Fix `taf metadata update-expiration-date --role snapshot` to include `root` ([282])
- Fix `all_commits_since_commit` to validate provided commit ([278])
- Remove pin for `PyOpenSSL` ([273])
- Fix `all_commits_since_commit` to validate provided commit ([278])
- Remove pin for `PyOpenSSL` ([273])

[294]: https://github.com/openlawlibrary/taf/pull/294
[293]: https://github.com/openlawlibrary/taf/pull/293
[292]: https://github.com/openlawlibrary/taf/pull/292
[291]: https://github.com/openlawlibrary/taf/pull/291
[286]: https://github.com/openlawlibrary/taf/pull/286
[285]: https://github.com/openlawlibrary/taf/pull/285
[283]: https://github.com/openlawlibrary/taf/pull/283
[282]: https://github.com/openlawlibrary/taf/pull/282
[279]: https://github.com/openlawlibrary/taf/pull/279
[278]: https://github.com/openlawlibrary/taf/pull/278
[275]: https://github.com/openlawlibrary/taf/pull/275
[273]: https://github.com/openlawlibrary/taf/pull/273

## [0.21.1] - 09/07/2022

### Added

### Changed

### Fixed

- Extended `top_commit_of_branch`, support references which are not branches, like HEAD ([270])
- Add pygit_repo error handling and fix couple of `git.py` logs ([269])

[270]: https://github.com/openlawlibrary/taf/pull/270
[269]: https://github.com/openlawlibrary/taf/pull/269

## [0.21.0] - 08/30/2022

### Added

- Add support for multiple branch and capstone files ([266])
- Add cli metadata command that checks if metadata roles are soon to expire ([261])
- Document a solution to a YubiKey communication issue ([257])

### Changed

- If target role expiration date is being updated, sign timestamp and snapshot automatically ([261])
- `--clients-auth-path` repo command improvements ([260])
- port a number of git functionalities to pygit2 ([227])
- Migrated yubikey-manager from v3.0.0 to v4.0.\* ([191])

### Fixed

- Do not remove authentication repository folder when running `taf repo validate` ([267])
- fix git push - remove pygit2 push implementation which does not fully support ssh ([263])
- Warn when git object cleanup fails (`idx`,`pack`) and include cleanup warning message ([259])

[267]: https://github.com/openlawlibrary/taf/pull/267
[266]: https://github.com/openlawlibrary/taf/pull/266
[263]: https://github.com/openlawlibrary/taf/pull/263
[261]: https://github.com/openlawlibrary/taf/pull/261
[260]: https://github.com/openlawlibrary/taf/pull/260
[259]: https://github.com/openlawlibrary/taf/pull/259
[257]: https://github.com/openlawlibrary/taf/pull/257
[227]: https://github.com/openlawlibrary/taf/pull/227
[191]: https://github.com/openlawlibrary/taf/pull/191

## [0.20.0] - 06/22/2022

### Added

### Changed

- Remove Python 3.6 support ([256])
- Remove pinned pynacl which is incompatible with Python 3.10 ([256])

### Fixed

[256]: https://github.com/openlawlibrary/taf/pull/256

## [0.19.0] - 06/14/2022

### Added

### Changed

- Loosen dependencies and pin pynacl ([254])

### Fixed

[254]: https://github.com/openlawlibrary/taf/pull/254

## [0.18.0] - 05/31/2022

### Added

- Add support for Python 3.10 ([247])

### Changed

- Enable exclusion of certain target repositories from the update process ([250])
- Update `_get_unchanged_targets_metadata` - `updated_roles` is now a list ([246])

### Fixed

- Fix `validate_branch` indentation error caused by [246] ([249])

[250]: https://github.com/openlawlibrary/taf/pull/250
[249]: https://github.com/openlawlibrary/taf/pull/249
[247]: https://github.com/openlawlibrary/taf/pull/247
[246]: https://github.com/openlawlibrary/taf/pull/246

## [0.17.0] - 05/04/2022

### Added

- Add auth commit to sorted_commits_and_branches_per_repositories ([240])
- Add --version option to cli ([239])
- Add TAF's repository classes and repositoriesdb's documentation ([237])
- Add `--ff-only` to git merge ([235])
- Added format-output flag to update repo cli ([234])
- Cache loaded git files ([228])
- Add a flag for generating performance reports of update calls and print total update execution time ([228])

### Changed

- Update `targets_at_revisions` - only update a list of roles if a metadata file was added ([228])

### Fixed

[240]: https://github.com/openlawlibrary/taf/pull/240
[239]: https://github.com/openlawlibrary/taf/pull/239
[237]: https://github.com/openlawlibrary/taf/pull/237
[235]: https://github.com/openlawlibrary/taf/pull/235
[234]: https://github.com/openlawlibrary/taf/pull/234
[228]: https://github.com/openlawlibrary/taf/pull/228

## [0.16.0] - 04/16/2022

### Added

- Add `allow_unsafe` flag to git repo class as a response to a recent git security fix ([229])

### Changed

- Remove `no_checkout=True` from `clone` ([226])
- Remove `--error-if-unauthenticated` flag ([220])
- Change `clients-auth-path` in `taf repo update` to optional. ([213])
- Only clone if directory is empty ([211])

### Fixed

- Fix updates of repos which only contain one commit ([219])
- Fixed `_validate_urls` and local validation ([216])

[229]: https://github.com/openlawlibrary/taf/pull/229
[226]: https://github.com/openlawlibrary/taf/pull/226
[220]: https://github.com/openlawlibrary/taf/pull/220
[219]: https://github.com/openlawlibrary/taf/pull/219
[216]: https://github.com/openlawlibrary/taf/pull/216
[213]: https://github.com/openlawlibrary/taf/pull/213
[211]: https://github.com/openlawlibrary/taf/pull/211

## [0.15.0] - 02/11/2022

### Added

- Docs: add `info.json` example ([236])
- `Update` handler pipeline, showcase mapping dict fields to class types with `attrs` + `cattrs`. ([206])
- Schema for update handler. ([206])
- Add `type` tests for `attrs` structuring. ([206])

### Changed

### Fixed

- perf: re-implementing slow git cmds with pygit2 ([207])
- Specify a list of repositories which shouldn't contain additional commits instead of just specifying a flag ([203])

### Fixed

- Update handler fix: return an empty list of targets if the targets folder does not exist ([208])
- pytest works when taf installed via wheel ([200])

[236]: https://github.com/openlawlibrary/taf/pull/236
[208]: https://github.com/openlawlibrary/taf/pull/208
[207]: https://github.com/openlawlibrary/taf/pull/207
[206]: https://github.com/openlawlibrary/taf/pull/206
[200]: https://github.com/openlawlibrary/taf/pull/200

## [0.14.0] - 01/25/2022

### Added

### Changed

- Specify a list of repositories which shouldn't contain additional commits instead of just specifying a flag ([203])

### Fixed

- Raise an error if a repository which should not contain additional commits does so ([203])
- Do not merge target commits if update as a whole will later fail ([203])

[203]: https://github.com/openlawlibrary/taf/pull/203

## [0.13.4] - 01/20/2022

### Added

### Changed

- Trim text read from the last_validated_commit file ([201])

### Fixed

[201]: https://github.com/openlawlibrary/taf/pull/201

## [0.13.3] - 11/18/2021

### Added

### Changed

- Update create local branch git command - remove checkout ([197])
- Iterate throuh all urls when checking if a local repo is synced with remote ([197])

### Fixed

[197]: https://github.com/openlawlibrary/taf/pull/197

## [0.13.2] - 11/11/2021

### Added

### Changed

- Remove commit checkout and checkout the latest branch for each target repository ([195])
- If top commit of the authentication repository is not the same as the `last_validated_commit`, validate the newer commits as if they were just pulled ([195])

### Fixed

[195]: https://github.com/openlawlibrary/taf/pull/195

## [0.13.1] - 10/22/2021

### Added

### Changed

### Fixed

- Pass default branch to sorted_commits_and_branches_per_repositories ([185])

[185]: https://github.com/openlawlibrary/taf/pull/185

## [0.13.0] - 10/20/2021

### Added

### Changed

- Pin cryptography and pyOpenSSL versions to keep compatibility with yubikey-manager 3.0.0 ([184])

### Fixed

[184]: https://github.com/openlawlibrary/taf/pull/184

## [0.12.0] - 10/18/2021

### Added

### Changed

- Updated cryptography version ([183])

### Fixed

- Fix validate local repo command ([183])

[183]: https://github.com/openlawlibrary/taf/pull/183

## [0.11.2] - 09/29/2021

### Added

### Changed

- Exclude test date from wheels ([182])

### Fixed

[182]: https://github.com/openlawlibrary/taf/pull/182

## [0.11.1] - 09/29/2021

### Added

### Changed

- Removed generate schema docs due to their long names causing issues on Windows when installing taf ([181])

### Fixed

[181]: https://github.com/openlawlibrary/taf/pull/181

## [0.11.0] - 09/28/2021

### Added

- Added support for skipping automatic checkout ([179])

### Changed

- Compare current head commit according to the auth repo and top commit of target repo and raise an error if they are different ([179])

### Fixed

- Automatically remove current and previous directories if they exist before instantiating tuf repo ([179])
- Fixed branch exists check. Avoid wrongly returning true if there is a warning ([179])
- Fixed update of repos which can contain unauhtenticated commits - combine fetched and existing commits ([179])
- Fixed handling of additional commits on a branch ([179])

[179]: https://github.com/openlawlibrary/taf/pull/179

## [0.10.1] - 08/16/2021

### Added

### Changed

- Do not raise an error if the hosts file is missing ([177])

### Fixed

[177]: https://github.com/openlawlibrary/taf/pull/177

## [0.10.0] - 07/20/2021

### Added

### Changed

- Update click to 7.1 ([176])

### Fixed

## [0.9.0] - 06/30/2021

### Added

- Initial support for executing handlers. Handlers are scripts contained by auth repos which can be used to execute some code after successful/failed update of a repository and/or a host. ([164])
- Implemented delegation of auth repositories - an auth repository can reference others by defining a special target file `dependencies.json`. Updater will pull all referenced repositories. ([164])
- Provided a way of specifying hosts of repositories though a special target file called `hosts.json` ([164])
- Verification of the initial commit of a repository given `out-of-band-authentication` commit either directly passed into the udater or stored in `dependencies.json` of the parent auth repo. ([164])

### Changed

- Renamed `repo_name` and `repo_urls` attributes to `name` and `urls` and `additional_info` to `custom` ([164])
- Reworked repository classes ([164])
- Transition from TravisCI to Github Actions ([173])

### Fixed

[176]: https://github.com/openlawlibrary/taf/pull/176
[173]: https://github.com/openlawlibrary/taf/pull/173
[164]: https://github.com/openlawlibrary/taf/pull/164

## [0.8.1] - 04/14/2021

### Added

- Added a command for checking validity of the inserted YubiKey's pin ([165])
- Raise an error if there are additional commits newer than the last authenticated commit if the updater is called with the check-authenticated flag ([161])
- Added initial worktrees support to the updater ([161])
- Added support for specifying location of the conf directory ([161])
- Added a function for disabling fie logging ([161])

### Changed

- Raise keystore error when key not found in keystore directory [166]
- Replaced authenticate-test-repo flag with an enum ([161])

### Fixed

- Minor validation command fix ([161])

[166]: https://github.com/openlawlibrary/taf/pull/166
[165]: https://github.com/openlawlibrary/taf/pull/165
[161]: https://github.com/openlawlibrary/taf/pull/161

## [0.8.0] - 02/09/2021

### Added

### Changed

- Pin cryptography version ([162])

### Fixed

[162]: https://github.com/openlawlibrary/taf/pull/162

## [0.7.2] - 11/11/2020

### Added

- Add a command for adding new new delegated roles ([158])

### Changed

### Fixed

[158]: https://github.com/openlawlibrary/taf/pull/158

## [0.7.1] - 10/28/2020

### Added

### Changed

- Small branches_containing_commit git method fix following git changes ([156])

### Fixed

[156]: https://github.com/openlawlibrary/taf/pull/156

## [0.7.0] - 10/16/2020

### Added

- Add support for fully disabling tuf logging ([154])
- Add support for including additional custom information when exporting historical data ([147])

### Changed

- Store authentication repo's path as key in `repositoriesdb` instead of its name ([153])

### Fixed

- Minor YubiKey mock fix ([153])
- Updated some git methods so that it is checked if the returned value is not `None` before calling strip ([153])

[154]: https://github.com/openlawlibrary/taf/pull/154
[153]: https://github.com/openlawlibrary/taf/pull/153
[147]: https://github.com/openlawlibrary/taf/pull/147

## [0.6.1] - 09/09/2020

### Added

- Get binary file from git (skip encoding) ([148])

### Changed

### Fixed

[148]: https://github.com/openlawlibrary/taf/pull/148

## [0.6.0] - 08/11/2020

### Added

- Git method for getting the first commit on a branch ([145])

### Changed

- Minor check capstone validation update ([145])
- Check if specified target repositories exist before trying to export historical commits data ([144])

### Fixed

[145]: https://github.com/openlawlibrary/taf/pull/145
[144]: https://github.com/openlawlibrary/taf/pull/144

## [0.5.2] - 07/21/2020

### Added

- Git method for removing remote tracking branches ([142])

### Changed

- Check remote repository when checking if a branch already exists ([142])

### Fixed

[142]: https://github.com/openlawlibrary/taf/pull/142

## [0.5.1] - 06/25/2020

### Added

### Changed

- Documentation updates ([140])
- Set `only_load_targets` parameter to `True` by default in `repositoriesdb` ([139])
- Use `_load_signing_keys` in `add_signing_key` ([138])
- Raise a nicer error when instantiating a TUF repository if it is invalid ([137])

### Fixed

- Fix loading targets metadata files in `repositoriesdb` ([139])

[140]: https://github.com/openlawlibrary/taf/pull/140
[139]: https://github.com/openlawlibrary/taf/pull/139
[138]: https://github.com/openlawlibrary/taf/pull/138
[137]: https://github.com/openlawlibrary/taf/pull/137

## [0.5.0] - 06/04/2020

### Added

- Add `repositoriesdb` tests ([134])
- Add support for defining urls using a separate `mirrors.json` file ([134])
- Add a command for exporting targets historical data ([133])

### Changed

- Updated `repositoriesdb` so that delegated target roles are taken into considerations when finding targets data ([134])
- `sorted_commits_and_branches_per_repositories` returns additional targets data and not just commits ([133])

### Fixed

[134]: https://github.com/openlawlibrary/taf/pull/134
[133]: https://github.com/openlawlibrary/taf/pull/133

## [0.4.1] - 05/12/2020

### Added

### Changed

- Error handling and logging improvements ([131])

### Fixed

[131]: https://github.com/openlawlibrary/taf/pull/131

## [0.4.0] - 05/01/2020

### Added

- Git method to create orphan branch ([129])
- Added updater check which verifies that metadata corresponding to the last commit has not yet expired ([124])
- Additional updater tests ([124])
- Added command for validating repositories without updating them ([124])
- Import error handling for `taf.yubikey` module ([120])
- Updater tests which validate updated root metadata ([118])
- New test cases for updating targets/delegations metadata ([116])
- Create empty targets directory before instantiating tuf repository if it does not exist ([114])
- When creating a new repository, print user's answers to setup question as json ([114])
- Sign all target files which are found inside the targets directory when creating a new repository ([114])

### Changed

- Minor logging updates ([126])
- Updater: Partial repo factory ([125])
- Logging formats ([120])
- Use common role of given targets during update of targets/delegations metadata ([116])
- Changed format of keys description json, as it can now contain roles' description under "roles" key and keystore path under "keystore" key ([114])

### Fixed

- Import errors (ykman) inside tests ([129])
- Fixed addition of new signing key so that this functionality works in case of delegated roles ([128])
- Fixed synced_with_remote ([121])
- Signing fixes with keystore keys ([120])
- Load signing keys minor fixes ([120] [117])
- Normalize target files when creating a new repository ([117])

[129]: https://github.com/openlawlibrary/taf/pull/129
[128]: https://github.com/openlawlibrary/taf/pull/128
[126]: https://github.com/openlawlibrary/taf/pull/126
[125]: https://github.com/openlawlibrary/taf/pull/125
[124]: https://github.com/openlawlibrary/taf/pull/124
[121]: https://github.com/openlawlibrary/taf/pull/121
[120]: https://github.com/openlawlibrary/taf/pull/120
[118]: https://github.com/openlawlibrary/taf/pull/118
[117]: https://github.com/openlawlibrary/taf/pull/117
[116]: https://github.com/openlawlibrary/taf/pull/116
[114]: https://github.com/openlawlibrary/taf/pull/114

## [0.3.1] - 03/21/2020

### Added

### Changed

- Move safely_get_json to base git repository class ([105])

### Fixed

- `update_role_keystores` fix ([112])
- `create_repo` fix ([111])
- Load repositories exits early if the authentication repo has not commits ([106])
- Fix `clone_or_pull` ([105])

[112]: https://github.com/openlawlibrary/taf/pull/112
[111]: https://github.com/openlawlibrary/taf/pull/111
[106]: https://github.com/openlawlibrary/taf/pull/106
[105]: https://github.com/openlawlibrary/taf/pull/105

## [0.3.0] - 03/03/2020

### Added

- Add a check if at least one rpeository was loaded ([102])
- Add `*args` and `**kwargs` arguments to repository classes ([102])
- Add a method for instantiating TUF repository at a given revision ([101])
- Add support for validating delegated target repositories to the updater ([101])
- Add delegations tests ([98])
- Add support for delegated targets roles ([97], [98], [99], [100])

### Changed

- Renamed `repo_name` to `name` and `repo_path` to `path` ([101])
- Updated `add_targets` so that it fully supports delegated roles ([98])
- Refactored tests so that it is possible to create and use more than one taf repository ([98])
- Separated commands into sub-commands ([96])
- Use `root-dir` and `namespace` instead of `target-dir` ([96])

### Fixed

- Fix init and create repo commands ([96])

[102]: https://github.com/openlawlibrary/taf/pull/102
[101]: https://github.com/openlawlibrary/taf/pull/101
[100]: https://github.com/openlawlibrary/taf/pull/100
[98]: https://github.com/openlawlibrary/taf/pull/98
[97]: https://github.com/openlawlibrary/taf/pull/97
[96]: https://github.com/openlawlibrary/taf/pull/96

## [0.2.2] - 01/06/2020

### Added

- Updater: support validation of multiple branches of target repositories ([91])
- Add a method which deletes all target files which are not specified in targets.json ([90])

### Changed

### Fixed

- Fix `update_target_repos_from_repositories_json` ([91])

[91]: https://github.com/openlawlibrary/taf/pull/91
[90]: https://github.com/openlawlibrary/taf/pull/90

## [0.2.1] - 12/19/2019

### Added

- Add `update_expiration_date` CLI command ([86])
- Add `set_remote_url` git method and branch as the input parameter of `list_commits` ([84])

### Changed

- Logging rework - use loguru library ([83])

### Fixed

- Fix `update_expiration_date_keystore` and `get_signable_metadata` ([86])
- Fix branch exists git function ([82])

[86]: https://github.com/openlawlibrary/taf/pull/86
[84]: https://github.com/openlawlibrary/taf/pull/84
[83]: https://github.com/openlawlibrary/taf/pull/83
[82]: https://github.com/openlawlibrary/taf/pull/82

## [0.2.0] - 11/30/2019

### Added

- Added commands for setting up yubikeys, exporting public keys and adding new signing keys ([79])
- Created standardized yubikey prompt ([79])

### Changed

### Fixed

- Creation of new repositories made more robust ([79])

[79]: https://github.com/openlawlibrary/taf/pull/79

## [0.1.8] - 11/12/2019

### Added

- Numerous new git methods ([74], [75])
- Initial [pre-commit](https://pre-commit.com/) configuration (black + flake8 + bandit) ([69])
- Add changelog ([69])
- Add pull request template ([69])

### Changed

- Updated validation of branches ([73])
- Move tests to the main package ([72])
- Updated _travis_ script ([69])
- Remove python 3.6 support ([69])
- Use _f-strings_ instead of _format_ ([69])

### Fixed

[75]: https://github.com/openlawlibrary/taf/pull/75
[74]: https://github.com/openlawlibrary/taf/pull/74
[73]: https://github.com/openlawlibrary/taf/pull/73
[72]: https://github.com/openlawlibrary/taf/pull/72
[69]: https://github.com/openlawlibrary/taf/pull/69

## [0.1.7] - 09/30/2019

### Added

- Add helper method to check if given commit has ever been validated ([65])

### Changed

- Pass scheme argument when loading _timestamp_ and _snapshot_ keys ([66])
- Updated default logs location ([67])

### Fixed

[65]: https://github.com/openlawlibrary/taf/pull/65
[66]: https://github.com/openlawlibrary/taf/pull/66
[67]: https://github.com/openlawlibrary/taf/pull/67

## [0.1.6] - 09/05/2019

### Added

### Changed

- Update oll-tuf version ([63])
- Remove utils function for importing RSA keys and refactor other files ([63])

### Fixed

- Fix azure pipeline script (include _libusb_ in wheels) ([63])

[63]: https://github.com/openlawlibrary/taf/pull/63

## [0.1.5] - 08/29/2019

- Initial Version

[keepachangelog]: https://keepachangelog.com/en/1.0.0/
[semver]: https://semver.org/spec/v2.0.0.html
[unreleased]: https://github.com/openlawlibrary/taf/compare/v0.42.6...HEAD
[0.42.6]: https://github.com/openlawlibrary/taf/compare/v0.42.5...v0.42.6
[0.42.5]: https://github.com/openlawlibrary/taf/compare/v0.42.4...v0.42.5
[0.42.4]: https://github.com/openlawlibrary/taf/compare/v0.42.3...v0.42.4
[0.42.3]: https://github.com/openlawlibrary/taf/compare/v0.42.2...v0.42.3
[0.42.2]: https://github.com/openlawlibrary/taf/compare/v0.42.1...v0.42.2
[0.42.1]: https://github.com/openlawlibrary/taf/compare/v0.42.0...v0.42.1
[0.42.0]: https://github.com/openlawlibrary/taf/compare/v0.41.0...v0.42.0
[0.41.0]: https://github.com/openlawlibrary/taf/compare/v0.40.0...v0.41.0
[0.40.0]: https://github.com/openlawlibrary/taf/compare/v0.39.3...v0.40.0
[0.39.3]: https://github.com/openlawlibrary/taf/compare/v0.39.2...v0.39.3
[0.39.2]: https://github.com/openlawlibrary/taf/compare/v0.39.1...v0.39.2
[0.39.1]: https://github.com/openlawlibrary/taf/compare/v0.39.0...v0.39.1
[0.39.0]: https://github.com/openlawlibrary/taf/compare/v0.38.4...v0.39.0
[0.38.4]: https://github.com/openlawlibrary/taf/compare/v0.38.3...v0.38.4
[0.38.3]: https://github.com/openlawlibrary/taf/compare/v0.38.2...v0.38.3
[0.38.2]: https://github.com/openlawlibrary/taf/compare/v0.38.1...v0.38.2
[0.38.1]: https://github.com/openlawlibrary/taf/compare/v0.38.0...v0.38.1
[0.38.0]: https://github.com/openlawlibrary/taf/compare/v0.37.6...v0.38.0
[0.37.6]: https://github.com/openlawlibrary/taf/compare/v0.37.5...v0.37.6
[0.37.5]: https://github.com/openlawlibrary/taf/compare/v0.37.4...v0.37.5
[0.37.4]: https://github.com/openlawlibrary/taf/compare/v0.37.3...v0.37.4
[0.37.3]: https://github.com/openlawlibrary/taf/compare/v0.37.2...v0.37.3
[0.37.2]: https://github.com/openlawlibrary/platform/compare/v0.37.1...v0.37.2
[0.37.1]: https://github.com/openlawlibrary/platform/compare/v0.37.0...v0.37.1
[0.37.0]: https://github.com/openlawlibrary/taf/compare/v0.36.3...v0.37.0
[0.36.3]: https://github.com/openlawlibrary/taf/compare/v0.36.2...v0.36.3
[0.36.2]: https://github.com/openlawlibrary/taf/compare/v0.36.1...v0.36.2
[0.36.1]: https://github.com/openlawlibrary/taf/compare/v0.36.0...v0.36.1
[0.36.0]: https://github.com/openlawlibrary/taf/compare/v0.35.5...v0.36.0
[0.35.5]: https://github.com/openlawlibrary/taf/compare/v0.35.4...v0.35.5
[0.35.4]: https://github.com/openlawlibrary/taf/compare/v0.35.3...v0.35.4
[0.35.3]: https://github.com/openlawlibrary/taf/compare/v0.35.2...v0.35.3
[0.35.2]: https://github.com/openlawlibrary/taf/compare/v0.35.1...v0.35.2
[0.35.1]: https://github.com/openlawlibrary/taf/compare/v0.35.0...v0.35.1
[0.35.0]: https://github.com/openlawlibrary/taf/compare/v0.35.0a2...v0.35.0
[0.35.0a2]: https://github.com/openlawlibrary/taf/compare/v0.35.0a1...v0.35.0a2
[0.35.0a1]: https://github.com/openlawlibrary/taf/compare/v0.34.1...v0.35.0a1
[0.34.1]: https://github.com/openlawlibrary/taf/compare/v0.34.0...v0.34.1
[0.34.0]: https://github.com/openlawlibrary/taf/compare/v0.33.2...v0.34.0
[0.33.2]: https://github.com/openlawlibrary/taf/compare/v0.33.1...v0.33.2
[0.33.1]: https://github.com/openlawlibrary/taf/compare/v0.33.0...v0.33.1
[0.33.0]: https://github.com/openlawlibrary/taf/compare/v0.32.4...v0.33.0
[0.32.4]: https://github.com/openlawlibrary/taf/compare/v0.32.3...v0.32.4
[0.32.3]: https://github.com/openlawlibrary/taf/compare/v0.32.2...v0.32.3
[0.32.2]: https://github.com/openlawlibrary/taf/compare/v0.32.1...v0.32.2
[0.32.1]: https://github.com/openlawlibrary/taf/compare/v0.32.0...v0.32.1
[0.32.0]: https://github.com/openlawlibrary/taf/compare/v0.31.2...v0.32.0
[0.31.2]: https://github.com/openlawlibrary/taf/compare/v0.31.1...v0.31.2
[0.31.1]: https://github.com/openlawlibrary/taf/compare/v0.31.0...v0.31.1
[0.31.0]: https://github.com/openlawlibrary/taf/compare/v0.30.2...0.31.0
[0.30.2]: https://github.com/openlawlibrary/taf/compare/v0.30.1...v0.30.2
[0.30.1]: https://github.com/openlawlibrary/taf/compare/v0.30.0...v0.30.1
[0.30.0]: https://github.com/openlawlibrary/taf/compare/v0.29.1...v0.30.0
[0.29.1]: https://github.com/openlawlibrary/taf/compare/v0.29.0...v0.29.1
[0.29.0]: https://github.com/openlawlibrary/taf/compare/v0.28.0...v0.29.0
[0.28.0]: https://github.com/openlawlibrary/taf/compare/v0.27.0...v0.28.0
[0.27.0]: https://github.com/openlawlibrary/taf/compare/v0.26.1...v0.27.0
[0.26.1]: https://github.com/openlawlibrary/taf/compare/v0.26.0...v0.26.1
[0.26.0]: https://github.com/openlawlibrary/taf/compare/v0.25.0...v0.26.0
[0.25.0]: https://github.com/openlawlibrary/taf/compare/v0.24.0...v0.25.0
[0.24.0]: https://github.com/openlawlibrary/taf/compare/v0.23.1...v0.24.0
[0.23.1]: https://github.com/openlawlibrary/taf/compare/v0.23.0...v0.23.1
[0.23.0]: https://github.com/openlawlibrary/taf/compare/v0.22.4...v0.23.0
[0.22.4]: https://github.com/openlawlibrary/taf/compare/v0.22.3...v0.22.4
[0.22.3]: https://github.com/openlawlibrary/taf/compare/v0.22.2...v0.22.3
[0.22.2]: https://github.com/openlawlibrary/taf/compare/v0.22.1...v0.22.2
[0.22.1]: https://github.com/openlawlibrary/taf/compare/v0.22.0...v0.22.1
[0.22.0]: https://github.com/openlawlibrary/taf/compare/v0.21.1...v0.22.0
[0.21.1]: https://github.com/openlawlibrary/taf/compare/v0.20.0...v0.21.1
[0.21.0]: https://github.com/openlawlibrary/taf/compare/v0.20.0...v0.21.0
[0.20.0]: https://github.com/openlawlibrary/taf/compare/v0.19.0...v0.20.0
[0.19.0]: https://github.com/openlawlibrary/taf/compare/v0.18.0...v0.19.0
[0.18.0]: https://github.com/openlawlibrary/taf/compare/v0.17.0...v0.18.0
[0.17.0]: https://github.com/openlawlibrary/taf/compare/v0.16.0...v0.17.0
[0.16.0]: https://github.com/openlawlibrary/taf/compare/v0.15.0...v0.16.0
[0.15.0]: https://github.com/openlawlibrary/taf/compare/v0.14.0...v0.15.0
[0.14.0]: https://github.com/openlawlibrary/taf/compare/v0.13.4...v0.14.0
[0.13.4]: https://github.com/openlawlibrary/taf/compare/v0.13.3...v0.13.4
[0.13.3]: https://github.com/openlawlibrary/taf/compare/v0.13.2...v0.13.3
[0.13.2]: https://github.com/openlawlibrary/taf/compare/v0.13.1...v0.13.2
[0.13.1]: https://github.com/openlawlibrary/taf/compare/v0.13.0...v0.13.1
[0.13.0]: https://github.com/openlawlibrary/taf/compare/v0.12.0...v0.13.0
[0.12.0]: https://github.com/openlawlibrary/taf/compare/v0.11.1...v0.12.0
[0.11.1]: https://github.com/openlawlibrary/taf/compare/v0.11.0...v0.11.1
[0.11.0]: https://github.com/openlawlibrary/taf/compare/v0.10.1...v0.11.0
[0.10.1]: https://github.com/openlawlibrary/taf/compare/v0.10.0...v0.10.1
[0.10.0]: https://github.com/openlawlibrary/taf/compare/v0.9.0...v0.10.0
[0.9.0]: https://github.com/openlawlibrary/taf/compare/v0.8.1...v0.9.0
[0.8.1]: https://github.com/openlawlibrary/taf/compare/v0.8.1...v0.8.1
[0.8.0]: https://github.com/openlawlibrary/taf/compare/v0.7.2...v.0.8.0
[0.7.2]: https://github.com/openlawlibrary/taf/compare/v0.7.1...v0.7.2
[0.7.1]: https://github.com/openlawlibrary/taf/compare/v0.7.0...v0.7.1
[0.7.0]: https://github.com/openlawlibrary/taf/compare/v0.6.1...v0.7.0
[0.6.1]: https://github.com/openlawlibrary/taf/compare/v0.6.0...v0.6.1
[0.6.0]: https://github.com/openlawlibrary/taf/compare/v0.5.2...v0.6.0
[0.5.2]: https://github.com/openlawlibrary/taf/compare/v0.5.1...v0.5.2
[0.5.1]: https://github.com/openlawlibrary/taf/compare/v0.5.0...v0.5.1
[0.5.0]: https://github.com/openlawlibrary/taf/compare/v0.4.1...v0.5.0
[0.4.1]: https://github.com/openlawlibrary/taf/compare/v0.4.0...v0.4.1
[0.4.0]: https://github.com/openlawlibrary/taf/compare/v0.3.1...v0.4.0
[0.3.1]: https://github.com/openlawlibrary/taf/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/openlawlibrary/taf/compare/v0.2.2...v0.3.0
[0.2.2]: https://github.com/openlawlibrary/taf/compare/v0.2.1...v0.2.2
[0.2.1]: https://github.com/openlawlibrary/taf/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/openlawlibrary/taf/compare/v0.1.8...v0.2.0
[0.1.8]: https://github.com/openlawlibrary/taf/compare/v0.1.7...v0.1.8
[0.1.7]: https://github.com/openlawlibrary/taf/compare/v0.1.6...v0.1.7
[0.1.6]: https://github.com/openlawlibrary/taf/compare/v0.1.5...v0.1.6
[0.1.5]: https://github.com/openlawlibrary/taf/compare/7795682e5358f365c140aebde31230602a5d8f0b...v0.1.5
