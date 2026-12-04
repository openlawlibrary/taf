"""
Every file and field name taf spec 1.0 defines (spec 1.0 §2, §3). Other modules use these
constants, so a name change in the spec is a change here only.
"""

GIT_REF_PREFIX = "refs/heads/"
REF_FILE_SUFFIX = ".json"
MOVES_FILE_SUFFIX = ".moves.json"
CURRENT_FILE_NAME = "current.json"

COMMIT = "commit"
PUBLISH_DATE = "publish-date"
ENTRIES = "entries"
FORK = "fork"
FORK_FROM = "from"
FORK_COMMIT_FROM = "commit-from"
FORK_PARENT_TIP = "parent-tip"
TYPE = "type"
POINTER_TYPE = "sym"
TARGET = "target"
FROZEN_AT = "frozen-at"
MOVES = "moves"
MOVED_AT = "moved-at"
SPEC_VERSION = "taf-spec-version"
