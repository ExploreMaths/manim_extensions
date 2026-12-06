# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Extra branch coverage for the PubChem API manager."""

from types import SimpleNamespace

import pytest

from manim_extensions.chemistry.utils import pubchem_api
from manim_extensions.chemistry.utils.pubchem_api import PubchemAPIManager


class _JSONDecodeError(Exception):
    pass


class _FakeResponse:
    def __init__(
        self, status_code=200, payload=None, json_error=None, content=b""
    ) -> None:
        self.status_code = status_code
        self._payload = payload
        self._json_error = json_error
        self.content = content

    def json(self):
        if self._json_error is not None:
            raise self._json_error
        return {} if self._payload is None else self._payload

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise RuntimeError(f"status {self.status_code}")


class _FakeRequests(SimpleNamespace):
    exceptions = SimpleNamespace(JSONDecodeError=_JSONDecodeError)


@pytest.fixture()
def fake_requests(monkeypatch):
    module = _FakeRequests(get=None, post=None)
    calls = {"get": [], "post": []}

    def _get(url):
        calls["get"].append(url)
        return module.response

    def _post(url, data=None):
        calls["post"].append((url, data))
        return module.response

    module.get = _get
    module.post = _post
    monkeypatch.setattr(pubchem_api, "require", lambda extra, name: module)
    monkeypatch.setattr(pubchem_api.time, "sleep", lambda seconds: None)
    return module, calls


def test_failed_json_decoding_returns_raw_content(fake_requests) -> None:
    module, _ = fake_requests
    module.response = _FakeResponse(
        json_error=_JSONDecodeError("bad json"), content=b"<xml/>"
    )
    manager = PubchemAPIManager(name="aspirin")

    assert manager.handle_request(module.response, "aspirin") == "<xml/>"


def test_unexpected_json_errors_are_reraised(fake_requests) -> None:
    module, _ = fake_requests
    module.response = _FakeResponse(json_error=RuntimeError("boom"))
    manager = PubchemAPIManager(name="aspirin")

    with pytest.raises(RuntimeError, match="boom"):
        manager.handle_request(module.response, "aspirin")


def test_three_d_requests_append_the_record_type(fake_requests) -> None:
    module, calls = fake_requests
    module.response = _FakeResponse(payload={"ok": True})

    name_manager = PubchemAPIManager(name="aspirin", three_d=True)
    smiles_manager = PubchemAPIManager(smiles="CC(=O)O", three_d=True)
    inchi_manager = PubchemAPIManager(inchi="InChIKey=BSYNRYMUTXBXSQ", three_d=True)

    name_manager.from_name()
    smiles_manager.from_smiles()
    inchi_manager.from_inchi()

    assert calls["get"][0].endswith("?record_type=3d")
    assert calls["get"][1].endswith("?record_type=3d")
    assert calls["get"][2].endswith("?record_type=3d")


def test_inchi_lookup_posts_the_raw_value_and_uses_the_first_cid(fake_requests) -> None:
    module, calls = fake_requests
    module.response = _FakeResponse(payload={"IdentifierList": {"CID": [2244]}})
    manager = PubchemAPIManager(
        inchi="InChI=1S/C9H8O4/c1-6(10)13-8-5-3-2-4-7(8)9(11)12/h2-5H,1H3,(H,11,12)"
    )

    manager.from_inchi()

    url, data = calls["post"][0]
    assert url.endswith("inchi/cids/JSON")
    assert data.startswith("inchi=InChI=")
    assert "/cid/2244/" in calls["get"][0]


def test_inchi_lookup_without_cids_raises(fake_requests) -> None:
    module, _ = fake_requests
    module.response = _FakeResponse(payload={"IdentifierList": {}})
    manager = PubchemAPIManager(inchi="InChI=1S/CH4/h1H4")

    with pytest.raises(Exception, match="not found"):
        manager.from_inchi()


def test_inchi_lookup_requires_an_identifier(fake_requests) -> None:
    module, _ = fake_requests
    module.response = _FakeResponse(payload={})
    manager = PubchemAPIManager(name="aspirin")
    manager.inchi = None

    with pytest.raises(Exception, match="No InChI"):
        manager.from_inchi()


def test_dispatch_without_any_identifier_raises() -> None:
    manager = PubchemAPIManager(name="aspirin")
    manager.name = None

    with pytest.raises(Exception, match="No identifier"):
        manager.get_molecule()
