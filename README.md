# Risk Data Pipeline & API

## 📊 Visão Geral

Este projeto implementa um pipeline completo de dados para análise de riscos, automatizando a coleta, transformação, enriquecimento e disponibilização de dados de múltiplas fontes. O sistema foi projetado para atender às necessidades de times de análise de riscos que precisam de dados consolidados e atualizados para alimentar seus modelos de avaliação.

### 🎯 Problema de Negócio Resolvido

Times de análise de riscos frequentemente enfrentam desafios para:
- Consolidar dados de múltiplas fontes (sistemas transacionais, APIs externas, logs)
- Processar grandes volumes de dados de forma eficiente
- Disponibilizar informações atualizadas para análise em tempo real
- Manter a rastreabilidade e qualidade dos dados

Este projeto resolve esses desafios através de um pipeline automatizado que integra dados de Oracle, APIs de mercado e logs de aplicação, processando-os com Spark e disponibilizando-os via API REST.

## 🏗️ Arquitetura do Sistema

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Fontes de     │    │   Ingestão      │    │  Processamento  │
│     Dados       │    │   (Python)      │    │   (Spark)       │
├─────────────────┤    ├─────────────────┤    ├─────────────────┤
│ • Oracle DB     │───▶│ • oracle_extract│───▶│ • Transformação │
│ • API Mercado   │───▶│ • api_extract   │───▶│ • Enriquecimento│
│ • Logs App      │───▶│ • log_extract   │───▶│ • Agregação     │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                                       │
                                                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Armazenamento │    │   API REST      │    │   Usuário Final │
│   (S3/MongoDB)  │◀───│   (FastAPI)     │◀───│   (Analistas)   │
├─────────────────┤    ├─────────────────┤    ├─────────────────┤
│ • S3 (Data Lake)│    │ • /risks/client │    │ • Dashboards    │
│ • MongoDB       │    │ • /risks/metrics│    │ • Relatórios    │
│ • Oracle SQL    │    │ • Swagger UI    │    │ • Alertas       │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## 🛠️ Tecnologias Utilizadas

### Requisitos Técnicos Atendidos:
- **Python**: Linguagem principal para ETL, API e automação
- **SQL**: Consultas complexas para análise de riscos e integração com Oracle
- **Testes Unitários e Integrados**: Cobertura completa com pytest
- **Git**: Controle de versão e colaboração

### Diferenciais Implementados:
- **AWS**: Infraestrutura como código com Terraform (S3, ECS, ECR, VPC)
- **MongoDB**: Armazenamento NoSQL para consultas rápidas da API
- **Spark/Databricks**: Processamento distribuído de grandes volumes de dados
- **FastAPI**: API REST moderna com documentação automática
- **Docker**: Containerização da aplicação
- **CI/CD**: Pipeline automatizado com GitLab CI
- **Terraform**: Infraestrutura como código (IaC)

## 📁 Estrutura do Projeto

```
risk-data-pipeline/
├── infra/                    # Infraestrutura como código (Terraform)
│   ├── main.tf              # Recursos principais da AWS
│   ├── variables.tf         # Variáveis do Terraform
│   └── outputs.tf           # Outputs da infraestrutura
├── ingestao/                # Módulo de ingestão de dados
│   ├── oracle_extract.py    # Extração de dados Oracle
│   ├── api_extract.py       # Extração de dados de API externa
│   ├── log_extract.py       # Extração de logs
│   └── requirements.txt     # Dependências de ingestão
├── processamento/           # Módulo de processamento
│   ├── databricks_notebook.py # Notebook Spark para processamento
│   └── transform.py         # Script Python alternativo
├── api/                     # API REST com FastAPI
│   ├── app.py              # Aplicação principal
│   ├── models.py           # Modelos Pydantic
│   ├── database.py         # Conexão com MongoDB
│   └── requirements.txt    # Dependências da API
├── scripts/                # Scripts auxiliares
│   └── queries_complexas.sql # Consultas SQL avançadas
├── tests/                  # Testes unitários e integrados
│   ├── test_etl.py         # Testes do pipeline ETL
│   ├── test_api.py         # Testes da API
│   └── conftest.py         # Configuração dos testes
├── .gitlab-ci.yml          # Pipeline CI/CD
├── Dockerfile              # Containerização
├── requirements.txt        # Dependências gerais
└── README.md              # Este arquivo
```

## 🚀 Como Executar

### Pré-requisitos
- Python 3.9+
- Git
- Docker (opcional)
- Terraform (opcional, para deploy AWS)
- MongoDB Atlas (opcional, para produção)

### 1. Instalação Rápida

#### Windows:
```bash
install.bat
```

#### Linux/Mac:
```bash
chmod +x install.sh
./install.sh
```

### 2. Instalação Manual

```bash
# Clone o repositório
git clone <repository-url>
cd Gestao-de-Riscos

# Crie e ative ambiente virtual
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Instale as dependências
pip install -r requirements.txt
pip install -r api/requirements.txt
```

### 2. Configuração do Ambiente

```bash
# Configure as variáveis de ambiente
cp .env.example .env
# Edite o arquivo .env com suas credenciais
```

### 3. Execução Local

```bash
# Execute o pipeline completo
python scripts/run_pipeline.py

# Ou execute etapas individuais
python scripts/run_pipeline.py --skip-api  # Apenas pipeline de dados
python scripts/run_pipeline.py --skip-processing  # Apenas ingestão

# Inicie a API
cd api
python -m uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

### 4. Execução com Docker

```bash
# Build da imagem
docker build -t risk-pipeline .

# Execução do container
docker run -p 8000:8000 risk-pipeline
```

### 5. Deploy na AWS

```bash
# Configure o Terraform
cd infra
terraform init
terraform plan
terraform apply
```

## 🧪 Testes

```bash
# Execute todos os testes
pytest tests/

# Execute testes específicos
pytest tests/test_etl.py
pytest tests/test_api.py

# Cobertura de testes
pytest --cov=. tests/
```

## 📊 Endpoints da API

### Swagger UI
Acesse `http://localhost:8000/docs` para documentação interativa da API.

### Endpoints Principais:
- `GET /risks/client/{client_id}` - Dados consolidados de um cliente
- `GET /risks/metrics` - Métricas agregadas de risco
- `GET /health` - Status da aplicação

## 🔄 Pipeline CI/CD

O projeto inclui um pipeline GitLab CI que:
1. Executa testes automatizados
2. Faz build da imagem Docker
3. Executa análise de segurança
4. Deploy automático em ambiente de staging

## 📈 Próximos Passos e Melhorias Futuras

### Curto Prazo:
- Implementação de monitoramento com Prometheus/Grafana
- Adição de cache Redis para melhor performance
- Implementação de autenticação JWT

### Médio Prazo:
- Integração com Apache Airflow para orquestração
- Implementação de Data Quality checks
- Adição de alertas automáticos

### Longo Prazo:
- Migração para arquitetura de microserviços
- Implementação de Data Virtualization com Denodo
- Integração com ferramentas de ML/AI

## 🤝 Contribuição

1. Fork o projeto
2. Crie uma branch para sua feature (`git checkout -b feature/AmazingFeature`)
3. Commit suas mudanças (`git commit -m 'Add some AmazingFeature'`)
4. Push para a branch (`git push origin feature/AmazingFeature`)
5. Abra um Pull Request

## 📄 Licença

Este projeto está sob a licença MIT. Veja o arquivo `LICENSE` para mais detalhes.

## 📞 Contato JOÃO PAULO PEREIRA ZANELA +55(67)991612002.

Para dúvidas ou sugestões, entre em contato através dos issues do GitHub https://github.com/jpzanalista.
