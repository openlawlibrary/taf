# TAF specification 1.0: changes and security considerations

**Status:** draft, informative. It goes with the [1.0 specification](taf-spec-1.0.md), which is the
normative text. Where the two differ, the specification wins.

This document is for reviewers and implementers. Each change starts with the problem it solves.
Then it says what taf does before 1.0, what version 1.0 does, what that protects against or
weakens, and what an implementation must get right. The document ends with the risks of moving
existing repositories, the risks the design accepts, and questions for review.

"Before 1.0" means the layout and behavior described in the [TAF specification](taf-spec.md), as
taf implements them before version 1.0.

## Why 1.0

taf's job is to say which commits of the data repos are authentic, and which version of each repo
is official. Before 1.0, each data repo has one signed branch. The commit its target file names is
the newest version, the current one and the official one at the same time.

Some repositories need several branches signed at once. For example, each build of a site
can be its own branch, and an older build stays signed after a newer one exists. Then the newest,
current and official versions are no longer the same commit. Something signed has to say which is
which, because otherwise a mirror could present an older signed build as the current one.

Version 1.0 does this in three parts. Every authenticated ref gets its own signed file, so that
several branches can be signed at once and each keeps a full record
([2.1](#21-one-append-only-file-per-ref)). Pointers say which branch is current, and `current.json`
says which pointer is current ([2.4](#24-pointers-and-moves)). Every check a reader runs has an id,
so that implementations and tests refer to the same checks.

Pointers also record when they moved, and entries may carry a `publish-date`. These dates serve
the publication history, which goes beyond what taf did before 1.0. taf checks that the dates are
consistent, but it doesn't vouch that they are true.

Version 1.0 doesn't change how auth commits are made. The auth repo keeps one default branch with
a linear history, and readers validate its commits with TUF in order.

## 1 Summary

| # | Change | Effect |
| --- | --- | --- |
| [2.1](#21-one-append-only-file-per-ref) | One append-only file per ref, instead of one overwritten file per repo | Stronger |
| [2.2](#22-several-commits-per-auth-commit) | An auth commit may list several new commits of a ref | Neutral |
| [2.3](#23-where-a-ref-starts) | A ref may start from a commit of another ref | Looser |
| [2.4](#24-pointers-and-moves) | Pointers and signed moves are new signed objects | New surface |
| [2.5](#25-expired-metadata) | An expired timestamp at the newest auth commit is always an error | Stronger |
| [2.6](#26-spec-version) | The spec version is declared and never goes down | Stronger, with a transition gap |
| [2.7](#27-the-migration-commit) | The migration commit must equal the conversion of the pre-1.0 history | New trust bridge |
| [2.8](#28-unauthenticated-commits) | Allowing unauthenticated commits is read per auth commit, and can only be turned off | Stronger |
| [2.9](#29-git-refs) | Every signed ref and pointer is compared with its git ref | Wider scope |
| [2.10](#210-when-an-auth-commit-is-added) | A move isn't compared with when its auth commit was added | Known gap, out of scope |
| [2.11](#211-ref-ownership) | A ref file signed by the top-level `targets` role is only a warning | Neutral |
| [2.12](#212-metadata-versions) | Metadata versions only have to go up | Neutral |
| [2.13](#213-refs-outside-refsheads) | Refs outside `refs/heads/` can be signed | Stronger |

## 2 Changes

We assume the same attacker as TAF does before 1.0. They can control the servers that host the auth
repo and the data repos, serve any git objects or refs, and withhold updates. They may also hold
some of the keys that are kept online. They can't forge signatures with keys they don't hold.

### 2.1 One append-only file per ref

- **Why:** several branches of a data repo have to be signed at once, and each one's signed commits
  should be on record in the auth repo's current state, not only in its git history.
- **Before 1.0:** each data repo has one target file, `targets/<namespace>/<repo>`, which names one
  branch and one commit. Each update overwrites it, so earlier states exist only in the auth repo's
  git history. At each auth commit, readers check only the branch that the file names.
- **1.0:** each authenticated ref has its own file. The file lists every commit of that ref and only
  grows (spec [3](taf-spec-1.0.md#3-ref-files)).
- **Effect:** stronger in two ways. A later auth commit can't remove or change an entry
  (`ref.append-only`). And a ref that stops being updated is still checked (`ref.no-disappear`),
  while before 1.0 only the branch that the target file currently names is checked. A rewrite of
  the auth repo's history is detected as before 1.0: existing clones refuse it.
- **Implementations must:** compare each auth commit's ref files with the previous auth commit's.
  Every auth commit re-signs a ref's whole history, so a key that signs ref files could rewrite a
  ref's past in one auth commit. Only that comparison catches it. Reading only the newest ref file,
  for example to look up a past state quickly, is safe only after every auth commit up to it has
  been validated (spec [9](taf-spec-1.0.md#9-security-considerations)).

### 2.2 Several commits per auth commit

- **Why:** a branch can gain several commits between two signings, and each of them should be a
  signed state without allowing unauthenticated commits.
- **Before 1.0:** each auth commit moves a data repo at most one commit forward on its branch,
  unless the repo allows unauthenticated commits.
- **1.0:** one auth commit may add several entries to a ref (`ref.follows`).
- **Effect:** neutral. Each added entry is a signed commit, and each must have the previous entry as
  its first parent, so no commit between them is left unlisted.

### 2.3 Where a ref starts

- **Why:** a new branch is often made from a signed commit of another branch, for example a build
  that starts from the previous build. Its earlier commits are already signed, as entries of the
  other ref.
- **Before 1.0:** the updater validates a branch it hasn't seen from the branch's root commit. When
  a target file switches to a new branch made from the signed tip of the old one, cloning fails,
  because the new branch's earlier commits were signed for the old branch.
- **1.0:** a branch ref may start from a commit of another ref. A `fork` header records which ref
  and which commit it started from (`ref.fork-listed`, `ref.fork-tip`), and that commit is an entry
  of the other ref. In a repo that doesn't allow unauthenticated commits, a ref without a fork, and
  every list ref, starts at a root commit or at a commit whose first parent another ref lists
  (`ref.follows`).
- **Effect:** looser, since 1.0 accepts a branch that taf before 1.0 rejects when cloning. In a repo
  that doesn't allow unauthenticated commits, every commit of every ref is still listed by some auth
  commit, because the earlier commits are entries of the other ref. In a repo that allows them, a
  ref's first entry may have unlisted parents, like the gaps that the setting already allows
  between entries ([2.8](#28-unauthenticated-commits)).
- **Implementations must:** never present a commit as authenticated just because it is an ancestor
  of an entry.

### 2.4 Pointers and moves

- **Why:** once several branches are signed at the same time, something signed has to say which
  state is current. Otherwise an older signed build could be presented as the current one.
- **Before 1.0:** nothing is needed, because the target file names the current state.
- **1.0:** a pointer follows a line of commits across branch refs, and its moves file records each
  move with a time (spec [3.6](taf-spec-1.0.md#36-pointers-and-moves)). `current.json` names the
  current pointer (spec [3.7](taf-spec-1.0.md#37-the-current-pointer)).
- **What the checks guarantee,** even against someone who holds the key that signs pointers:
  - A pointer only covers commits that a ref file lists (`pointer.targets`).
  - It never moves backwards or off its line (`moves.forward`).
  - It never moves onto a commit before that commit's `publish-date`, or to a time after the
    reader's reference time (`moves.not-early`).
  - Nothing is added to it after it is frozen (`pointer.frozen`).
  - `current.json` only switches to a newer pointer, at that pointer's first move
    (`current.forward`).
- **What they don't guarantee:** why a pointer was created or re-targeted. Whoever holds the pointer
  key can create a new pointer over any authenticated branch, including one with older content, and
  switch `current.json` to it. Readers accept it, because no check re-derives pointers from the
  branches' contents. That policy belongs to the writer, the program that makes auth commits
  (spec [1](taf-spec-1.0.md#1-terms)). See [4](#4-accepted-risks-and-open-items).
- **Dates:** the move times and `publish-date` serve the publication history, not authenticity.
  Readers check that they are consistent, as listed above, but not that they are true.
- **Implementations must:** use the signed position, never a git ref, and take the reference time
  as an input, so that a past state can be checked as of a past time.

### 2.5 Expired metadata

- **Why:** a mirror can keep serving an old state that was validly signed, which is called a freeze
  attack. Expiry is the only defense against it.
- **Before 1.0:** taf's updater logs expired metadata at the newest auth commit as a warning, unless
  it runs in strict mode.
- **1.0:** an expired timestamp at the newest auth commit is an error (`metadata.expiry`), and
  readers must not turn it into a warning. The timestamp is signed with an online key and refreshed
  automatically, so keeping it current doesn't need key holders. Other roles keep the behavior from
  before 1.0, a warning unless the reader runs in strict mode. That way a lapsed role signed with
  offline keys doesn't make a repository unusable until its key holders can re-sign it.
- **Effect:** stronger against freeze attacks. The cost is that a repository whose timestamp isn't
  refreshed in time can't be updated until it is.

### 2.6 Spec version

- **Why:** a reader that doesn't know 1.0 finds no pre-1.0 target files in a 1.0 repository. It
  would authenticate no data repo and still report success.
- **Before 1.0:** nothing is declared.
- **1.0:** `protected/info.json` declares `taf-spec-version`. The version never goes down, and a
  reader refuses a major version it doesn't know (`spec.version`). A reader that only knows the
  pre-1.0 layout must refuse any declared version (spec [2](taf-spec-1.0.md#2-spec-version)).
- **Effect:** a repository can't be downgraded from 1.0 to the pre-1.0 rules.
- **Gap:** readers released before this rule existed don't refuse a declared version, and that
  can't be fixed in those releases. See [3](#3-moving-an-existing-repository).

### 2.7 The migration commit

- **Why:** existing repositories move to 1.0 in place, and a reader has to be able to trust the
  converted history without a new signature over the past.
- **1.0:** an existing repository moves to 1.0 in one auth commit. Its ref files must equal the
  conversion of the pre-1.0 target files of every earlier auth commit (`spec.migration`, spec
  [7](taf-spec-1.0.md#7-migration-from-the-pre-10-layout)). Auth commits before it are validated
  with the pre-1.0 rules, as before 1.0. At the migration commit, the 1.0 checks also run on the
  converted entries (spec [8](taf-spec-1.0.md#8-validation)).
- **Effect:** from then on, the ref files that readers use say exactly what the pre-1.0 target files
  said. Without this rule, a migration could add entries that the pre-1.0 history never signed.
- **Implementations must:** run the conversion from the signed pre-1.0 target files themselves, with
  the renames that the migration commit's pointers show, and compare the result ref file by ref
  file.

### 2.8 Unauthenticated commits

- **Why:** once a repo requires every commit to be listed, it shouldn't be possible to allow gaps
  again later.
- **Before 1.0:** a repo may allow commits between the listed ones. The setting is read at each auth
  commit, and it can be turned on and off.
- **1.0:** the setting is still read at each auth commit. From the migration commit on, it can be
  turned off but never back on (`ref.follows`). Entries listed while it was on aren't checked again.
- **Effect:** stronger, because gaps can't be reopened.

### 2.9 Git refs

- **Why:** a data repo's git refs aren't signed, so whoever serves the repo can point them at any
  commit.
- **Before 1.0:** readers only use validated commits, and they fail when the branch that a target
  file names doesn't contain the signed commit. Commits past the signed one are an error only when
  the updater runs with `--upstream`. By default they are left unmerged. When there are no new auth
  commits, the updater doesn't look at the data repos at all, unless it runs with `--upstream`.
- **1.0:** the git ref of every signed ref and every pointer is compared with its signed position
  (`gitref.branch`, `gitref.pointer`). Behind is a warning, and ahead or off is an error. The
  comparison happens when a reader checks the data repos, as before 1.0: when there are new auth
  commits, or when asked to. It isn't needed on every run (spec [6](taf-spec-1.0.md#6-git-refs)).
- **Effect:** a wider scope with the same strength. Every signed ref and pointer is compared, not
  only the branch that a target file names.

### 2.10 When an auth commit is added

- **Why this is a gap:** an auth commit can be made on another branch of the auth repo and added to
  the default branch later. So the time a move was signed and the time its auth commit was added to
  the default branch can differ, and nothing signed records the second one. Its git date can be set
  to anything.
- **1.0:** `moves.not-backdated` only checks that a move isn't dated before the previous move.
- **Effect:** a known gap. A key that signs moves can date a move earlier than its auth commit was
  added to the default branch.
- **Out of scope:** recording that time in a signed form would need a signature at the moment an
  auth commit is added to the default branch, which happens outside the readers.

### 2.11 Ref ownership

- **Why:** a ref file should be signed by the role that is delegated for it.
- **1.0:** a ref file signed by the top-level `targets` role instead of the delegated role whose
  paths cover it fails `ref.owner`, as a warning.
- **Effect:** neutral. TUF already stops a role from signing a path that isn't delegated to it. The
  check only catches path patterns that don't cover a ref name, for example a name with more
  segments than any pattern.

### 2.12 Metadata versions

- **Why:** independent updates to different roles should be possible to add to the default branch
  in any order, and each version of a role should identify one signed content.
- **Before 1.0:** the updater enforces what TUF does: the root role goes up one version at a time,
  and no role's version goes down. Only `validate_branch` in `taf/validation.py`, which checks
  branches outside the updater, requires each role's version to go up by exactly one.
- **1.0:** a role's version must go up whenever its metadata changes, and never go down
  (`metadata.version`). It doesn't have to go up by exactly one.
- **Effect:** neutral. For readers, the only addition is that metadata which changes without a new
  version is an error. For `validate_branch`, the rule of exactly one goes away.

### 2.13 Refs outside refs/heads

- **Why:** signed commits can name objects that they don't reach, such as trees that files name only
  by hash. A mirror could serve the commits without those objects.
- **Before 1.0:** only the branch that a target file names is authenticated. Other refs of a data
  repo are neither signed nor checked.
- **1.0:** a ref file may also sign a ref outside `refs/heads/`, under the same rules as any other
  ref (spec [3.1](taf-spec-1.0.md#31-paths)). Refs under `refs/remotes/` can't be signed, because
  each clone keeps its own.
- **Effect:** stronger availability. The integrity of those objects already follows from the signed
  commit, because the hash is in it. A reader that fetches the signed position of a ref that reaches
  them now gets every one, or the fetch fails.
- **Still unsigned:** refs that no ref file names, such as refs a tool keeps locally.
- **Implementations must:** fetch every signed ref at its signed position, not only branches.

## 3 Moving an existing repository

The specification can't protect readers that don't implement it. Before an existing repository's
migration commit is published, every reader of that repository must refuse spec versions it doesn't
know ([2.6](#26-spec-version)). That includes taf's updater, any tool that reads target files
through taf, and any program that reads `targets/<namespace>/<repo>` itself.

The order is:

1. Release taf readers that refuse a declared spec version they don't implement.
2. Upgrade every reader of the repository to such a release, or to one that implements 1.0.
3. Push to the data repos the new git refs that renames need.
4. Publish the migration commit.

Readers should run in strict mode, so that expired metadata is an error
([2.5](#25-expired-metadata)). An attacker who keeps serving the last pre-1.0 auth commit can only
be stopped by expiry.

A migration can be undone until it is published. After that it only goes forward, because the spec
version and the role versions never go down.

## 4 Accepted risks and open items

| Item | Status |
| --- | --- |
| A key that signs pointers can switch `current.json` to a new pointer over any authenticated branch ([2.4](#24-pointers-and-moves)) | Accepted. Readers check the guarantees listed in 2.4. When a pointer is created or re-targeted is the writer's policy |
| Move times and `publish-date` are signed claims ([2.4](#24-pointers-and-moves)) | Accepted. Readers check that they are consistent, not that they are true |
| In a repo that allows unauthenticated commits, commits that no entry lists are unsigned, including any before a ref's first entry ([2.3](#23-where-a-ref-starts), [2.8](#28-unauthenticated-commits)) | Accepted. It is what the setting allows, as before 1.0 |
| The time an auth commit is added to the default branch is unsigned ([2.10](#210-when-an-auth-commit-is-added)) | Out of scope. Signing it would need a signature outside the readers |
| Readers released without 1.0 support report success on 1.0 repositories ([2.6](#26-spec-version)) | Accepted. Mitigated by the order in [3](#3-moving-an-existing-repository) |
| How the moves of converted pointers are dated | Decided: from a date field of the pre-1.0 target files, one move per day, or one move at the migration (spec [7.3](taf-spec-1.0.md#73-moves-of-converted-pointers)). Either way the dates are a signed claim, like any later move |
| Git uses SHA-1 commit ids | Unchanged from before 1.0. See the TAF specification |

## 5 Questions for review

1. **Pre-migration history.** Decided: auth commits before the migration commit are validated with
   the pre-1.0 rules. At the migration commit, `ref.follows` runs over every converted entry, with
   the unauthenticated-commits setting of the auth commit that listed it (spec
   [8](taf-spec-1.0.md#8-validation)).
2. **Pointer key compromise.** Is it acceptable that readers don't re-derive pointers
   ([2.4](#24-pointers-and-moves)), given that the pointer key is likely kept online?
3. **Expiry.** Only an expired timestamp at the newest auth commit is always an error, and other
   roles keep the behavior from before 1.0 ([2.5](#25-expired-metadata)). Is that the right line?
