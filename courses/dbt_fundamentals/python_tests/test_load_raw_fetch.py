"""Test the loader's fetch step with httpx2.MockTransport: no network, no waits.

Lives in courses/dbt_fundamentals/python_tests/.
Run: uv run pytest courses/dbt_fundamentals/python_tests
"""

from __future__ import annotations

import errno
import hashlib
import importlib.util
import sys
from collections.abc import Callable, Iterator
from pathlib import Path
from types import ModuleType
from typing import Final

import httpx2
import pytest
import stamina

from learning_journey.errors import DataContractError, InputNotFoundError, SourceUnavailableError

SCRIPT: Final[Path] = Path(__file__).resolve().parents[1] / "scripts" / "load_raw.py"
CSV: Final[bytes] = b"ID,FIRST_NAME,LAST_NAME\n1,Michael,P.\n"
SHA: Final[str] = hashlib.sha256(CSV).hexdigest()


def _import_loader() -> ModuleType:
    spec = importlib.util.spec_from_file_location("load_raw", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses look the module up by name
    spec.loader.exec_module(module)
    return module


loader = _import_loader()


# The function is a pytest yield fixture:
# - A function that contains yield is a generator. pytest runs it up to yield, pauses it,
#   runs your test, and then continues it from where it stopped.
# - So the code before yield is setup and the code after it is cleanup. Cleanup runs once
#   the test has finished. It's typed Iterator[None] because it produces no value: the
#   test only needs the side effect.
# - autouse=True means tests get the fixture automatically without listing it in their
#   arguments, so all 16 tests run in test mode.
@pytest.fixture(autouse=True)
def _one_table(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """One table, and stamina in test mode: no backoff, at most 3 attempts."""
    table = loader.RawTable(
        "customers", schema="test", file="customers.csv", sha256=SHA, columns={"ID": "BIGINT"}
    )
    monkeypatch.setattr(loader, "TABLES", (table,))

    # test mode means two things: retries happen with no waiting in between, and the number
    # of attempts is forced to the value you pass (3 here), overriding the attempts=4 in your
    # real code. That's why the "503, 503, then 200" test succeeds on its third try, and the
    # "server down" test sees exactly 3 requests.
    #
    # stamina.set_testing(...) is a context manager that turns on stamina's test mode when the
    # with starts and restores the previous setting when it ends. Because the with block wraps
    # the yield, test mode is on for exactly one test at a time.
    with stamina.set_testing(True, attempts=3):
        yield


def client_for(handler: Callable[[httpx2.Request], httpx2.Response]) -> httpx2.Client:
    return httpx2.Client(transport=httpx2.MockTransport(handler))


def respond(
    *responses: httpx2.Response,
) -> tuple[Callable[[httpx2.Request], httpx2.Response], list[str]]:
    """Return a handler that serves `responses` in order, plus the list of URLs it saw."""
    seen: list[str] = []
    queue = list(responses)

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(str(request.url))
        return queue.pop(0)

    return handler, seen


def test_downloads_verifies_and_leaves_no_part_file(tmp_path: Path) -> None:
    handler, seen = respond(httpx2.Response(200, content=CSV))
    fetches = loader.fetch_all(tmp_path, client_for(handler))
    assert (tmp_path / "customers.csv").read_bytes() == CSV
    assert not list(tmp_path.glob("*.part"))
    assert seen == [f"{loader.BASE_URL}/customers.csv"]
    assert fetches[0].downloaded and fetches[0].size_bytes == len(CSV)


def test_valid_cache_makes_no_request(tmp_path: Path) -> None:
    (tmp_path / "customers.csv").write_bytes(CSV)
    handler, seen = respond()
    fetches = loader.fetch_all(tmp_path, client_for(handler))
    assert seen == [] and not fetches[0].downloaded


def test_edited_cache_is_downloaded_again(tmp_path: Path) -> None:
    (tmp_path / "customers.csv").write_bytes(b"edited by hand\n")
    handler, seen = respond(httpx2.Response(200, content=CSV))
    loader.fetch_all(tmp_path, client_for(handler))
    assert (tmp_path / "customers.csv").read_bytes() == CSV and len(seen) == 1


def test_refresh_downloads_even_when_cache_is_valid(tmp_path: Path) -> None:
    (tmp_path / "customers.csv").write_bytes(CSV)
    handler, seen = respond(httpx2.Response(200, content=CSV))
    loader.fetch_all(tmp_path, client_for(handler), refresh=True)
    assert len(seen) == 1


def test_hash_mismatch_keeps_old_file_and_quarantines_new_one(tmp_path: Path) -> None:
    handler, seen = respond(httpx2.Response(200, content=b"changed upstream\n"))
    with pytest.raises(DataContractError, match="pinned SHA-256"):
        loader.fetch_all(tmp_path, client_for(handler))
    assert not (tmp_path / "customers.csv").exists()
    assert (tmp_path / "customers.csv.rejected").read_bytes() == b"changed upstream\n"
    assert len(seen) == 1  # a contract failure is never retried


def test_404_is_not_retried(tmp_path: Path) -> None:
    handler, seen = respond(httpx2.Response(404))
    with pytest.raises(InputNotFoundError, match="HTTP 404"):
        loader.fetch_all(tmp_path, client_for(handler))
    assert len(seen) == 1


def test_503_is_retried_then_succeeds(tmp_path: Path) -> None:
    handler, seen = respond(
        httpx2.Response(503), httpx2.Response(503), httpx2.Response(200, content=CSV)
    )
    loader.fetch_all(tmp_path, client_for(handler))
    assert len(seen) == 3


def test_dropped_connection_is_retried(tmp_path: Path) -> None:
    calls: list[int] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        calls.append(1)
        if len(calls) == 1:
            raise httpx2.ReadTimeout("slow", request=request)
        return httpx2.Response(200, content=CSV)

    loader.fetch_all(tmp_path, client_for(handler))
    assert len(calls) == 2


def test_server_down_becomes_source_unavailable(tmp_path: Path) -> None:
    handler, seen = respond(*(httpx2.Response(503) for _ in range(3)))
    with pytest.raises(SourceUnavailableError) as info:
        loader.fetch_all(tmp_path, client_for(handler))
    assert int(info.value.exit_code) == 75
    assert len(seen) == 3


def test_offline_never_touches_the_network(tmp_path: Path) -> None:
    handler, seen = respond()
    with pytest.raises(InputNotFoundError, match="not found"):
        loader.fetch_all(tmp_path, client_for(handler), offline=True)
    (tmp_path / "customers.csv").write_bytes(b"edited\n")
    with pytest.raises(DataContractError, match="does not match"):
        loader.fetch_all(tmp_path, client_for(handler), offline=True)
    assert seen == []


def test_refresh_and_offline_together_is_a_bug(tmp_path: Path) -> None:
    handler, _ = respond()
    with pytest.raises(ValueError, match="cannot both"):
        loader.fetch_all(tmp_path, handler, refresh=True, offline=True)


def test_cli_rejects_both_flags() -> None:
    with pytest.raises(SystemExit) as info:
        loader.build_parser().parse_args(["--refresh", "--offline"])
    assert info.value.code == 2


# --- durable sync ----------------------------------------------------------


class FakeFcntl(ModuleType):
    """Stand-in for macOS's fcntl module: records calls, can raise like a drive that refuses."""

    F_FULLFSYNC: Final[int] = 51

    def __init__(self, error: OSError | None = None) -> None:
        super().__init__("fcntl")
        self.calls: list[tuple[int, int]] = []
        self.error = error

    def fcntl(self, fd: int, cmd: int) -> int:
        self.calls.append((fd, cmd))
        if self.error is not None:
            raise self.error
        return 0


def _pretend_macos(monkeypatch: pytest.MonkeyPatch, fake: FakeFcntl) -> list[int]:
    """Make the loader think it runs on macOS; return the list of plain fsync calls."""
    fsyncs: list[int] = []
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setitem(sys.modules, "fcntl", fake)
    monkeypatch.setattr(loader.os, "fsync", fsyncs.append)
    return fsyncs


def test_durable_on_macos_uses_full_fsync(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = FakeFcntl()
    fsyncs = _pretend_macos(monkeypatch, fake)
    assert loader._sync_file(7, durable=True) == "F_FULLFSYNC"
    assert fake.calls == [(7, FakeFcntl.F_FULLFSYNC)]
    assert fsyncs == []


def test_full_fsync_unsupported_falls_back_to_fsync(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = FakeFcntl(error=OSError(errno.ENOTSUP, "not supported"))
    fsyncs = _pretend_macos(monkeypatch, fake)
    assert loader._sync_file(7, durable=True) == "fsync"
    assert fsyncs == [7]


def test_not_durable_never_touches_fcntl(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = FakeFcntl()
    fsyncs = _pretend_macos(monkeypatch, fake)
    assert loader._sync_file(7, durable=False) == "fsync"
    assert fake.calls == []
    assert fsyncs == [7]


def test_durable_download_syncs_file_and_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    synced: list[bool] = []
    real_sync = loader._sync_file

    def spy(fd: int, *, durable: bool) -> str:
        synced.append(durable)
        return real_sync(fd, durable=durable)

    monkeypatch.setattr(loader, "_sync_file", spy)
    handler, _ = respond(httpx2.Response(200, content=CSV))
    loader.fetch_all(tmp_path, client_for(handler), durable=True)
    assert synced == [True, True]  # the file, then its folder
    assert (tmp_path / "customers.csv").read_bytes() == CSV
