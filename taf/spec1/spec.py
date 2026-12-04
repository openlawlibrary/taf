"""
The taf spec version an auth repo declares (spec 1.0 §2).
"""

import re
from typing import NamedTuple, Optional

_VERSION = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")


class SpecVersion(NamedTuple):
    major: int
    minor: int


SPEC_1_0 = SpecVersion(1, 0)
KNOWN_MAJOR_VERSIONS = frozenset({SPEC_1_0.major})


def parse_spec_version(value: object) -> Optional[SpecVersion]:
    """The version written as `MAJOR.MINOR`, or None if `value` isn't one."""
    if not isinstance(value, str):
        return None
    match = _VERSION.fullmatch(value)
    if match is None:
        return None
    return SpecVersion(int(match.group(1)), int(match.group(2)))


def is_known(version: SpecVersion) -> bool:
    """Whether this taf implements the version's major version."""
    return version.major in KNOWN_MAJOR_VERSIONS
