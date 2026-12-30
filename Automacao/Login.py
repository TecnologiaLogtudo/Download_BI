import os
from pathlib import Path
from typing import Any, Dict

from bsoft_auth import BSoftAuthConfig, BSoftAuthenticator, load_dotenv_if_present
from dotenv import load_dotenv

from Automacao.config_loader import carregar_mapeamento, obter_origem_mapeamento
from Automacao.logger_config import get_logger
from Conectividade.playwright_vps_connect import PlaywrightVPSClient, PlaywrightVPSConfig

logger = get_logger(__name__)


def _is_login_or_mfa_url(url: str) -> bool:
    """Retorna True se a URL indicar redirecionamento para login ou tela de 2FA."""
    return (
        "authentication.php" in url
        or "montaTelaDuploFator" in url
        or url.rstrip("/") in {"https://logtudo.e-login.net", "https://e-login.net"}
    )


def _resolver_mfa_secret() -> str:
    """Obtém o segredo TOTP de BSOFT_MFA_SECRET ou LOGTUDO_MFA_SECRET."""
    load_dotenv_if_present()
    secret = (
        os.getenv("BSOFT_MFA_SECRET", "").strip()
        or os.getenv("LOGTUDO_MFA_SECRET", "").strip()
    )
    if not secret:
        raise ValueError(
            "Segredo MFA ausente: defina BSOFT_MFA_SECRET (ou LOGTUDO_MFA_SECRET) no .env ou ambiente."
        )
    return secret


def realizar_login_na_pagina(
    page: Any,
    usuario: str,
    senha: str,
    mapeamento: Dict[str, Any] | None = None,
    debug: bool = True,
    authenticator: BSoftAuthenticator | None = None,
) -> None:
    """Autentica no BSoft com 2FA via bsoft-auth usando a própria página Playwright ativa."""
    config_login = mapeamento or carregar_mapeamento()
    url_login = str(config_login.get("urls", {}).get("login") or "https://logtudo.e-login.net")

    if debug:
        origem = obter_origem_mapeamento()
        logger.info("Configuração carregada de: %s", origem)

    auth = authenticator
    if auth is None:
        mfa_secret = _resolver_mfa_secret()
        session_path = Path(os.getenv("BSOFT_SESSION_PATH", "data/sessao_bsoft.json").strip())
        headless_env = os.getenv("HEADLESS", "true").lower() == "true"
        cfg = BSoftAuthConfig(
            usuario=usuario,
            senha=senha,
            mfa_secret=mfa_secret,
            base_url=url_login,
            session_path=session_path,
            headless=headless_env,
        )
        auth = BSoftAuthenticator(cfg)

    url_destino = f"{auth.config.base_url}/versoes/versao5.0/"
    state = auth.session_store.load(auth.config.usuario)
    if state is not None and state.get("cookies"):
        page.context.add_cookies(state["cookies"])
        page.goto(url_destino, wait_until="domcontentloaded")
        if not _is_login_or_mfa_url(page.url):
            logger.info("✓ Sessão existente reutilizada com sucesso via bsoft-auth!")
            return
        logger.warning("Sessão salva expirou; autenticando na página via bsoft-auth...")

    auth.autenticar_pagina(page)
    logger.info("✓ Login com 2FA concluído com sucesso via bsoft-auth!")


def realizar_login(usuario: str, senha: str, headless: bool = False, debug: bool = True) -> None:
    """Executa o login no Logtudo com suporte a 2FA."""
    mapeamento = carregar_mapeamento()
    config = PlaywrightVPSConfig(headless=headless, timeout_ms=60000)

    with PlaywrightVPSClient(config) as client:
        realizar_login_na_pagina(
            page=client.page,
            usuario=usuario,
            senha=senha,
            mapeamento=mapeamento,
            debug=debug,
        )


if __name__ == "__main__":
    load_dotenv()
    usuario = os.getenv("LOGTUDO_USER", "automacao")
    senha = os.getenv("LOGTUDO_PASS", "sua_senha_aqui")
    realizar_login(usuario, senha, headless=False, debug=True)
