from setuptools import find_packages, setup

PACKAGE_NAME = "taf"
VERSION = "0.42.4"
AUTHOR = "Open Law Library"
AUTHOR_EMAIL = "info@openlawlib.org"
DESCRIPTION = "Implementation of archival authentication"
KEYWORDS = "update updater secure authentication archival"
URL = "https://github.com/openlawlibrary/taf/tree/master"

with open("README.md", encoding="utf-8") as file_object:
    long_description = file_object.read()

packages = find_packages()

ci_require = [
    "bandit>=1.6.0",
    "black==26.10.1",
    "coverage==4.5.3",
    "pre-commit>=1.18.3",
    "pytest-cov==2.7.1",
    "freezegun==1.5.*",
]

executable_require = ["lxml"]

dev_require = ["bandit>=1.6.0", "black==26.10.1", "pre-commit>=1.18.3"]

tests_require = [
    "pytest==8.*",
    "freezegun==1.5.*",
    "jsonschema==3.2.0",
    "jinja2==3.1.*",
    "pytest-mock==3.14.*",
    "pytest-benchmark==4.0.0",
]

yubikey_require = [
    "yubikey-manager==5.9.*",
    "pyscard==2.3.*",
]

hsm_require = ["securesystemslib[hsm]==1.6.*"]


kwargs = {
    "name": PACKAGE_NAME,
    "version": VERSION,
    "description": DESCRIPTION,
    "long_description": long_description,
    "long_description_content_type": "text/markdown",
    "url": URL,
    "author": AUTHOR,
    "author_email": AUTHOR_EMAIL,
    "keywords": KEYWORDS,
    "packages": packages,
    "include_package_data": True,
    "data_files": [("lib/site-packages/taf", ["./LICENSE.md", "./README.md"])],
    "zip_safe": False,
    "python_requires": ">=3.10",
    "install_requires": [
        "attrs>=21.3.0",
        "cattrs>=23.1.2",
        "click==8.*",
        "colorama>=0.3.9",
        "tuf==7.*",
        "requests==2.*",
        "cryptography==50.0.*",
        "securesystemslib[crypto]==1.6.*",
        "loguru==0.7.*",
        'pygit2==1.9.*; python_version < "3.11"',
        'pygit2==1.16.*; python_version >= "3.11"',
        "logdecorator==2.*",
        "tomli==2.0.*",
        "rich==15.*",
    ],
    "extras_require": {
        "ci": ci_require,
        "test": tests_require,
        "dev": dev_require,
        "yubikey": yubikey_require,
        "hsm": hsm_require,
        "executable": executable_require,
    },
    "tests_require": tests_require,
    "entry_points": {
        "console_scripts": [
            "taf = taf.tools.cli.taf:taf",
            "olc = taf.tools.cli.olc:main",
        ],
    },
    "classifiers": [
        "Development Status :: 2 - Pre-Alpha",
        "Intended Audience :: Developers",
        "Intended Audience :: Information Technology",
        "Topic :: Security",
        "Topic :: Software Development",
        "License :: OSI Approved :: GNU Affero General Public License v3 or later (AGPLv3+)",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "Programming Language :: Python :: Implementation :: CPython",
    ],
}

setup(**kwargs)
