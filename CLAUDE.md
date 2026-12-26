# taf - guidelines for coding agents

> This file is also available as `AGENTS.md` (symlink).

## Changes

- Make the smallest change that solves the problem, by reusing the existing code
  as much as possible. If the existing way looks wrong, say so and ask before
  changing it.
- Before committing, check whether the change can be simpler (less new API, fewer
  helpers, smaller tests).
- Do only what was asked: no options, fields, flags or query conditions the task
  doesn't need, and no refactors or new designs unless asked.
- Use descriptive names. Functions preferably start with a verb, such as `get_`
  or `create_`.
- Keep important names and constants in one module, not scattered through the code.
- Changes and tests have to work on Windows as well as Linux. Store and compare
  git and TUF paths with `/` separators (`Path(...).as_posix()`).

## Tests

### Reuse what exists

- Before writing setup, check the fixtures and helpers in `taf/tests/conftest.py`
  and in the `conftest.py` files of the test's folder and its parents.
  Updater tests also have helpers in `taf/tests/test_updater/update_utils.py`.
- Use the committed test data instead of creating it in the test: keystores in
  `taf/tests/data/keystores/`, keys descriptions in
  `taf/tests/data/repository_description_inputs/`.
- Create test data where the tests already store similar data, not in `tmp_path`.
- If setup is needed by more than one test, put it in a fixture or helper in the
  nearest `conftest.py` that covers those tests. Don't copy low-level setup
  (creating repositories, writing or signing metadata) into each test.

### What to test

- For a bug, first write a test that fails on master, then fix it.
- Small fixes get one focused test, not a new CLI or integration test suite.
- Unit tests can use mocks, but they are not enough on their own when a change
  can affect a whole feature (signing, cloning, updating, validation). Then also
  test it with real repositories created through taf's API or the fixtures above.
- Only fake what tests can't have, such as YubiKeys and prompts, and use the
  existing fakes for that.
- No tests that add nothing: no tests for trivial guards, output formatting, the
  wording of an error on a rare failure path, or tests that only check mocked
  prompts or strings.
- Before saying a change works, run it through the real code path, the CLI or
  API on real repositories, and say what you ran and what you didn't. Passing
  unit tests with mocks don't show that a feature works.

## Where code goes

- Before adding code to a module, check the existing patterns in the related
  code and follow them: what the module is responsible for, and how similar
  things are added there.
- Where taf has to behave like python-tuf, compare the whole procedure with
  python-tuf's source (traversal order, nested delegations, path separators,
  what happens to the value afterwards), not only the function being replaced.

## Updater

- Pipeline steps don't run in isolation. Later steps use the state earlier
  steps set, such as `repos_on_disk`, and an error in one step can come from
  another step or from a gap in the pipeline itself. Find the cause and fix
  that, not the symptom.
- Follow the pipeline's existing infrastructure. Decide carefully whether
  something is a new step, with its own run condition, or belongs in an
  existing one.
- Before validation, read signed data (metadata, `repositories.json`, target
  files) of the user's repositories only at the auth repo's last validated
  commit, if it's on the default branch. Otherwise wait for validation. That
  commit is the auth repo's own entry in `last_validated_data`.
- A step catches its errors, adds them to `state.errors` and returns
  `UpdateStatus.FAILED`.

## Comments, docstrings and docs

- Don't add comments that explain why the code was changed; that goes in the
  commit body or the PR. A short comment is fine when the reason for the code
  itself isn't clear from reading it. No comments that repeat the code or a
  test's name.
- Keep comments and docstrings short, two or three lines, in plain everyday
  words, without bold or all caps for emphasis (including "MUST" or "SHOULD").
- No issue or PR numbers in code comments or docstrings.
- Every parameter and every claim about trust in a docstring or in the specs in
  `specification/` must be accurate and needed. Don't add a parameter whose use the docstring can't
  explain.
- taf is public: don't reference private repositories, closed-source paths, or
  how a downstream product uses taf internally. Describe the behaviour instead.
- Write specs, docs, PR bodies and review replies for a reader who doesn't know
  the design yet. Start with the problem a change solves. Put one idea in each
  sentence, and connect sentences with words such as "because" or "so" instead
  of colons and semicolons. Define a term before using it, and avoid phrases
  that AI overuses, such as "lands" or "lives in".

## Changelog, commits and PRs

- `CHANGELOG.md` is edited by hand (Keep a Changelog). Add one short line per
  change at the top of the right section under `## [Unreleased]`, ending in a PR
  link like `([842])`. Add the link definition at the end of the
  `## [Unreleased]` block, where link definitions are sorted by PR number,
  highest first.
- One commit with a Conventional Commits subject (`fix:`, `feat(updater):`,
  `test:`, ...). The reasoning for the change goes in the commit body.
- Whether to create or switch branches, or split work into stacked PRs, is up to
  the developer. Don't do it unless asked.
- Pre-commit runs black, flake8 (complexity limit 18), bandit and mypy. Run
  `pre-commit run --all-files` before pushing.
- PR bodies follow `.github/PULL_REQUEST_TEMPLATE.md`: replace the description
  placeholder with a short description, with `Closes #N` when the PR fixes an
  issue. The checklist is for the reviewer.
