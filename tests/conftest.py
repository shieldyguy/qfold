"""The tests keep the kernel's cache in a folder of their own, new each run:
they must not pass on answers left by an earlier kernel, nor leave theirs in
the user's cache."""

import os

import pytest


@pytest.fixture(scope="session", autouse=True)
def _own_cache(tmp_path_factory):
    old = os.environ.get("QFOLD_CACHE")
    os.environ["QFOLD_CACHE"] = str(tmp_path_factory.mktemp("qfold-cache"))
    yield
    if old is None:
        os.environ.pop("QFOLD_CACHE", None)
    else:
        os.environ["QFOLD_CACHE"] = old
