import pytest

from taf.spec1.spec import SpecVersion, is_known, parse_spec_version


@pytest.mark.parametrize(
    "value, expected",
    [
        ("1.0", SpecVersion(1, 0)),
        ("1.12", SpecVersion(1, 12)),
        ("2.0", SpecVersion(2, 0)),
    ],
)
def test_parse_spec_version(value, expected):
    assert parse_spec_version(value) == expected


@pytest.mark.parametrize("value", [None, 1, 1.0, "1", "1.0.0", "01.0", "v1.0", " 1.0"])
def test_parse_spec_version_invalid(value):
    assert parse_spec_version(value) is None


def test_versions_compare_numerically():
    assert SpecVersion(1, 2) < SpecVersion(1, 10) < SpecVersion(2, 0)


def test_is_known():
    assert is_known(SpecVersion(1, 0))
    assert not is_known(SpecVersion(1, 1))
    assert not is_known(SpecVersion(2, 0))
