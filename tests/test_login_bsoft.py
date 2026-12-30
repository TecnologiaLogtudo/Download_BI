"""Testes unitários para integração de login 2FA via bsoft-auth no Download_BI."""

from __future__ import annotations

from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest
from bsoft_auth import BSoftAuthConfig, BSoftAuthenticator, FileSessionStore

from Automacao.Login import realizar_login_na_pagina


class _FakeContext:
    def __init__(self) -> None:
        self.added_cookies: list[dict[str, Any]] = []

    def add_cookies(self, cookies: list[dict[str, Any]]) -> None:
        self.added_cookies.extend(cookies)


class _FakePage:
    def __init__(self, urls_on_goto: list[str]) -> None:
        self.context = _FakeContext()
        self.urls_on_goto = list(urls_on_goto)
        self.url = "about:blank"

    def goto(self, _url: str, **_kwargs: Any) -> None:
        self.url = self.urls_on_goto.pop(0)


def test_realizar_login_na_pagina_reuses_valid_session(tmp_path: Path) -> None:
    store = FileSessionStore(exact_path=tmp_path / "sessao.json")
    store.save("automacao", {"cookies": [{"name": "PSD", "value": "ok", "domain": "logtudo.e-login.net", "path": "/"}]})
    cfg = BSoftAuthConfig(
        usuario="automacao",
        senha="123",
        mfa_secret="JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP",
        session_path=tmp_path / "sessao.json",
    )
    auth = BSoftAuthenticator(cfg, session_store=store)
    auth.renovar_sessao = MagicMock()  # type: ignore[method-assign]

    page = _FakePage(["https://logtudo.e-login.net/versoes/versao5.0/index.php"])
    realizar_login_na_pagina(page, "automacao", "123", debug=False, authenticator=auth)

    assert len(page.context.added_cookies) == 1
    assert page.context.added_cookies[0]["name"] == "PSD"
    auth.renovar_sessao.assert_not_called()


def test_realizar_login_na_pagina_renews_when_redirected_to_2fa(tmp_path: Path) -> None:
    store = FileSessionStore(exact_path=tmp_path / "sessao.json")
    store.save("automacao", {"cookies": [{"name": "PSD", "value": "stale", "domain": "logtudo.e-login.net", "path": "/"}]})
    cfg = BSoftAuthConfig(
        usuario="automacao",
        senha="123",
        mfa_secret="JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP",
        session_path=tmp_path / "sessao.json",
    )
    auth = BSoftAuthenticator(cfg, session_store=store)

    def fake_renovar() -> dict[str, str]:
        store.save("automacao", {"cookies": [{"name": "PSD", "value": "fresh", "domain": "logtudo.e-login.net", "path": "/"}]})
        return {"PSD": "fresh"}

    auth.renovar_sessao = MagicMock(side_effect=fake_renovar)  # type: ignore[method-assign]

    page = _FakePage([
        "https://logtudo.e-login.net/versoes/versao5.0/rotinas_estrutura/autenticacao/montaTelaDuploFator.php",
        "https://logtudo.e-login.net/versoes/versao5.0/index.php",
    ])
    realizar_login_na_pagina(page, "automacao", "123", debug=False, authenticator=auth)

    assert auth.renovar_sessao.call_count == 1
    assert page.context.added_cookies[-1]["value"] == "fresh"


def test_realizar_login_na_pagina_requires_mfa_secret(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("BSOFT_MFA_SECRET", raising=False)
    monkeypatch.delenv("LOGTUDO_MFA_SECRET", raising=False)

    page = _FakePage(["https://logtudo.e-login.net/versoes/versao5.0/index.php"])
    with pytest.raises(ValueError, match="BSOFT_MFA_SECRET"):
        realizar_login_na_pagina(page, "automacao", "123", debug=False)
