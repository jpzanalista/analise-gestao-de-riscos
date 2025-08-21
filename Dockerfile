# Dockerfile para Risk Data Pipeline & API
# Multi-stage build para otimizar tamanho da imagem

# Estágio 1: Build das dependências Python
FROM python:3.9-slim as builder

# Define variáveis de ambiente
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PIP_NO_CACHE_DIR=1
ENV PIP_DISABLE_PIP_VERSION_CHECK=1

# Instala dependências do sistema
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Cria diretório de trabalho
WORKDIR /app

# Copia arquivos de dependências
COPY requirements.txt .
COPY ingestao/requirements.txt ./ingestao/
COPY api/requirements.txt ./api/

# Instala dependências Python
RUN pip install --user -r requirements.txt
RUN pip install --user -r ingestao/requirements.txt
RUN pip install --user -r api/requirements.txt

# Estágio 2: Imagem final
FROM python:3.9-slim

# Define variáveis de ambiente
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PATH=/root/.local/bin:$PATH

# Instala dependências do sistema necessárias para runtime
RUN apt-get update && apt-get install -y \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Cria usuário não-root para segurança
RUN groupadd -r appuser && useradd -r -g appuser appuser

# Cria diretório de trabalho
WORKDIR /app

# Copia dependências Python do estágio anterior
COPY --from=builder /root/.local /root/.local

# Copia código da aplicação
COPY . .

# Cria diretórios necessários
RUN mkdir -p data/raw/oracle data/raw/api data/raw/logs data/processed \
    && chown -R appuser:appuser /app

# Muda para usuário não-root
USER appuser

# Expõe porta da API
EXPOSE 8000

# Define variáveis de ambiente padrão
ENV HOST=0.0.0.0
ENV PORT=8000
ENV RELOAD=false
ENV MONGODB_URI=mongodb://localhost:27017/risk_analysis
ENV MONGODB_DATABASE=risk_analysis

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Comando padrão para executar a API
CMD ["python", "-m", "uvicorn", "api.app:app", "--host", "0.0.0.0", "--port", "8000"]
