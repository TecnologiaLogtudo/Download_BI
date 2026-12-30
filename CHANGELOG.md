# Changelog

## [1.3.0] - 2026-12-30

### Adicionado
- **Autenticação 2FA via `bsoft-auth`**: `Automacao/Login.py` agora utiliza `BSoftAuthenticator` (com TOTP sincronizado e persistência de sessão em `data/sessao_bsoft.json`), injetando os cookies autenticados no `PlaywrightVPSClient` e renovando automaticamente se a sessão expirar.
- **Dependência e Configuração**: adicionada `bsoft-auth` em `requirements.txt` e `BSOFT_MFA_SECRET` / `BSOFT_SESSION_PATH` em `.env.example`.
- **Testes Unitários**: adicionado `tests/test_login_bsoft.py` cobrindo injeção de cookies, renovação em sessão expirada e erro quando `BSOFT_MFA_SECRET` está ausente.

## [1.2.1] - 2026-11-12

### Corrigido
- **Estabilidade no Download 4 (Conhecimento Frete)**: Substituído o aguardo rígido de `networkidle` por `load` (timeout de 15s) na nova janela (popup) do relatório em `transp_rel_cotacoes_frete_download4.py`. Evita timeout de 30s causado por conexões persistentes/background do ERP, aproveitando o auto-wait nativo dos locators Playwright.
- **Testes Unitários**: Adicionado `tests/test_download4.py` cobrindo a rotina de download e validação do estado de carregamento do popup.
 
## [1.2.0] - 2026-10-02

### Removido
- **Manipulação Automática de Filtros e Datas**: Removida a injeção automática de datas do mês atual e seleção de talões via JavaScript na página de relatórios. O robô agora mantém os filtros nativos da rotina/URL sem alteração.
 
## [1.1.0] - 2026-10-01
 
### Adicionado
- **Configuração de URLs via Variáveis de Ambiente**: Suporte completo a URLs de relatórios através de variáveis no `.env` e ambiente do sistema com nomes semânticos correspondentes ao relatório baixado (`LOGTUDO_URL_FATURADOS`, `LOGTUDO_URL_NAO_FATURADOS`, `LOGTUDO_URL_CANCELADOS`, `LOGTUDO_URL_CONHECIMENTO_FRETE`, `LOGTUDO_URL_LOGIN`) além de aliases retrocompatíveis.
- **Inversão de Prioridade no `config_loader.py`**: Variáveis de ambiente agora possuem prioridade máxima sobre o `mapeamento.json` e fallbacks padrão.
- **Arquivo `.env.example`**: Modelo documentado com todas as variáveis suportadas.
- **Suíte de Testes Automatizados**: Criados testes unitários em `tests/test_config_loader.py` para validar a resolução e precedência de variáveis de ambiente.
 
## [1.0.1] - 2026-08-24

### Corrigido
- **Logs no terminal do VPS**: Implementado `FlushingStreamHandler` no `logger_config.py` direcionado para `sys.stdout` com flush imediato a cada mensagem emitida, garantindo exibição em tempo real do fluxo de execução em agendamentos/schedulers.
- **Suporte UTF-8 no Windows**: Reconfiguração automática de `sys.stdout` e `sys.stderr` para UTF-8 (`errors="replace"`), evitando `UnicodeEncodeError` ao emitir caracteres como `✓` ou `✗` em consoles do Windows.
- **Auto-inicialização de logs**: `get_logger()` agora garante que o logging seja configurado automaticamente caso o script seja invocado via schedule/cron ou executado diretamente.
