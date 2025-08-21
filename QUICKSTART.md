# 🚀 Quick Start - Risk Data Pipeline & API

Este guia te ajudará a executar o projeto rapidamente em seu ambiente local.

## 📋 Pré-requisitos

- **Python 3.9+**
- **Git**
- **Docker** (opcional, para execução em container)

## ⚡ Execução Rápida

### 1. Clone o Repositório
```bash
git clone <url-do-repositorio>
cd Gestao-de-Riscos
```

### 2. Instalar Dependências
```bash
pip install -r requirements.txt
pip install -r api/requirements.txt
```

### 3. Executar Pipeline de Dados
```bash
python scripts/run_pipeline.py --data-dir ./data --num-clients 100 --num-transactions 1000
```

### 4. Iniciar API
```bash
cd api
python -m uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

### 5. Acessar a Aplicação
- **API**: http://localhost:8000
- **Documentação**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

## 🎯 Testando a API

### Endpoints Principais

#### 1. Health Check
```bash
curl http://localhost:8000/health
```

#### 2. Métricas de Risco
```bash
curl http://localhost:8000/risks/metrics
```

#### 3. Dados de um Cliente
```bash
curl http://localhost:8000/risks/client/12345
```

#### 4. Análise por Segmentos
```bash
curl http://localhost:8000/risks/segments
```

#### 5. Alertas de Risco
```bash
curl http://localhost:8000/risks/alerts
```

## 🧪 Executando Testes

### Testes Unitários
```bash
python -m pytest tests/test_etl.py -v
python -m pytest tests/test_api.py -v
```

### Testes com Cobertura
```bash
python -m pytest tests/ -v --cov=ingestao --cov=processamento --cov=api --cov-report=html
```

## 🐳 Execução com Docker

### Build da Imagem
```bash
docker build -t risk-pipeline .
```

### Executar Container
```bash
docker run -p 8000:8000 risk-pipeline
```

## 📊 Estrutura de Dados Gerados

Após executar o pipeline, você encontrará:

```
data/
├── raw/
│   ├── oracle/
│   │   ├── clients_20240115.parquet
│   │   ├── transactions_20240115.parquet
│   │   └── risk_metrics_20240115.json
│   ├── api/
│   │   ├── exchange_rates_20240115.parquet
│   │   ├── market_indicators_20240115.parquet
│   │   └── credit_risk_20240115.parquet
│   └── logs/
│       ├── transaction_logs_20240115.parquet
│       ├── security_logs_20240115.parquet
│       └── log_metrics_20240115.json
└── processed/
    ├── enriched_clients_20240115.parquet
    ├── portfolio_metrics_20240115.json
    ├── segment_analysis_20240115.json
    └── risk_alerts_20240115.json
```

## 🔧 Configurações Avançadas

### Variáveis de Ambiente
```bash
export MONGODB_URI="mongodb://localhost:27017/risk_pipeline"
export AWS_ACCESS_KEY_ID="your-access-key"
export AWS_SECRET_ACCESS_KEY="your-secret-key"
export AWS_DEFAULT_REGION="us-east-1"
```

### Execução com Parâmetros Personalizados
```bash
python scripts/run_pipeline.py \
  --data-dir ./data \
  --num-clients 500 \
  --num-transactions 5000 \
  --days-back 60 \
  --verbose
```

## 🚨 Solução de Problemas

### Erro: Módulo não encontrado
```bash
# Certifique-se de estar no diretório raiz do projeto
cd Gestao-de-Riscos

# Instale as dependências novamente
pip install -r requirements.txt
```

### Erro: Porta 8000 em uso
```bash
# Use uma porta diferente
python -m uvicorn app:app --host 0.0.0.0 --port 8001 --reload
```

### Erro: Dados não encontrados
```bash
# Execute o pipeline primeiro
python scripts/run_pipeline.py --data-dir ./data
```

## 📈 Monitoramento

### Logs da Aplicação
```bash
tail -f pipeline.log
```

### Métricas de Performance
```bash
# Verificar uso de memória
ps aux | grep python

# Verificar uso de CPU
top -p $(pgrep -f uvicorn)
```

## 🔄 Deploy Automatizado

### Deploy Local (Windows)
```bash
scripts\deploy.bat -e local
```

### Deploy Local (Linux/Mac)
```bash
chmod +x scripts/deploy.sh
./scripts/deploy.sh -e local
```

## 📚 Próximos Passos

1. **Explorar a Documentação**: Acesse http://localhost:8000/docs
2. **Executar Testes**: Verifique a cobertura de código
3. **Personalizar Dados**: Modifique os geradores de dados sintéticos
4. **Adicionar Autenticação**: Implemente JWT tokens
5. **Configurar MongoDB**: Conecte com um banco real
6. **Deploy na AWS**: Use o Terraform para infraestrutura

## 🆘 Suporte

- **Issues**: Abra uma issue no GitHub
- **Documentação**: Consulte o README.md principal
- **Arquitetura**: Veja docs/ARQUITETURA.md

---

🎉 **Parabéns!** Você executou com sucesso o Risk Data Pipeline & API!

Agora você pode:
- Explorar os dados gerados
- Testar os endpoints da API
- Modificar o código conforme necessário
- Deployar em ambiente de produção
