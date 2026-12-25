import attrs
import datetime
from typing import Optional

TARGETS_DIRECTORY_NAME = "targets"
METADATA_DIRECTORY_NAME = "metadata"


DEFAULT_RSA_SIGNATURE_SCHEME = "rsa-pkcs1v15-sha256"
DEFAULT_ECDSA_SIGNATURE_SCHEME = "ecdsa-sha2-nistp256"
DEFAULT_RSA_KEY_SIZE = 3072
# older taf versions can't read metadata that lists ML-DSA keys
ML_DSA_MIN_TAF_VERSION = "0.43.0"

CAPSTONE = "capstone"
PROTECTED_DIRECTORY_NAME = "protected"
INFO_JSON_PATH = f"{TARGETS_DIRECTORY_NAME}/{PROTECTED_DIRECTORY_NAME}/info.json"
SPEC_VERSION_KEY = "taf-spec-version"
KEYS_MAPPING_PATH = f"{TARGETS_DIRECTORY_NAME}/keys-mapping.json"


@attrs.define
class RoleSetupParams:
    number: int = attrs.field(default=1)
    threshold: int = attrs.field(default=1)
    yubikey: bool = attrs.field(default=False)
    scheme: Optional[str] = attrs.field(default=None)
    # RSA key size, 3072 bits if not set
    length: Optional[int] = attrs.field(default=None)
    terminating: bool = attrs.field(default=True)

    def __getitem__(self, key):
        return getattr(self, key, None)


DEFAULT_ROLE_SETUP_PARAMS = RoleSetupParams()

# end date of the certificates of YubiKey keys, which RFC 5280 defines as
# no expiration date
YUBIKEY_CERTIFICATE_END_DATE = datetime.datetime(
    9999, 12, 31, 23, 59, 59, tzinfo=datetime.timezone.utc
)
