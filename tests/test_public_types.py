"""Static checks that public signatures stay explicit.

Pytest does not collect this module: nothing here is named test_*.
ty still checks it.
"""

from typing import assert_type

import click

import aiautocommit
from aiautocommit import main
from aiautocommit.version import (
    get_cli_version,
    get_installed_version,
    is_local_source_checkout,
)


def check_public_api() -> None:
    assert_type(aiautocommit.__version__, str)
    assert_type(get_installed_version(), str)
    assert_type(get_cli_version(), str)
    assert_type(is_local_source_checkout(), bool)

    assert_type(main, click.Group)
