# Base de build para projetos Python + Playwright em VPS
FROM mcr.microsoft.com/playwright/python:v1.58.0-noble

WORKDIR /app

# Dependencias Python
# Usando o requirements.txt da raiz se existir, ou o específico da conectividade
ARG GITHUB_TOKEN
COPY requirements.txt /tmp/requirements.txt
RUN if [ -n "$GITHUB_TOKEN" ]; then \
      git config --global url."https://x-access-token:${GITHUB_TOKEN}@github.com/".insteadOf "https://github.com/"; \
    fi \
    && pip install --no-cache-dir -r /tmp/requirements.txt \
    && rm -f /root/.gitconfig

# Garante binarios do Chromium
RUN playwright install chromium

# Copie seu projeto
COPY . /app

# Permissoes para usuario nao-root (pwuser ja existe na imagem base)
RUN mkdir -p /app/data /app/downloads && chown -R pwuser:pwuser /app
USER pwuser

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PLAYWRIGHT_HEADLESS=true \
    PYTHONIOENCODING=utf-8 \
    PYTHONUTF8=1

# Porta exposta para o Coolify (Proxy reverso)
EXPOSE 8000

# Healthcheck básico usando o server http
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8000/ || exit 1

# Comando para manter um serviço rodando e servir arquivos se necessário
CMD ["python", "-m", "http.server", "8000"]
