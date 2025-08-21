# Arquitetura do Sistema - Risk Data Pipeline & API

## Visão Geral

Este documento descreve a arquitetura detalhada do sistema **Risk Data Pipeline & API**, uma solução completa para coleta, processamento e disponibilização de dados de risco através de uma API RESTful.

## Arquitetura de Alto Nível

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Fontes de     │    │   Ingestão de   │    │  Processamento  │
│     Dados       │    │     Dados       │    │   (Spark/ETL)   │
│                 │    │                 │    │                 │
│ • Oracle DB     │───▶│ • Oracle Extract│───▶│ • Data Cleaning │
│ • APIs Externas │    │ • API Extract   │    │ • Enrichment    │
│ • Logs App      │    │ • Log Extract   │    │ • Risk Scoring  │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                                       │
                                                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Armazenamento │    │   API FastAPI   │    │   Frontend/     │
│   (S3/MongoDB)  │◀───│   (RESTful)     │◀───│   Consumidores  │
│                 │    │                 │    │                 │
│ • S3 (Data Lake)│    │ • Client Risk   │    │ • Dashboards    │
│ • MongoDB Atlas │    │ • Metrics       │    │ • Applications  │
│ • Parquet Files │    │ • Alerts        │    │ • Reports       │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## Componentes da Arquitetura

### 1. Camada de Ingestão

#### 1.1 Oracle Extractor (`ingestao/oracle_extract.py`)
- **Propósito**: Simula extração de dados de clientes e transações de um banco Oracle
- **Funcionalidades**:
  - Geração de dados sintéticos de clientes (PF/PJ)
  - Simulação de transações financeiras
  - Cálculo de métricas de risco básicas
  - Exportação em formato Parquet

#### 1.2 API Extractor (`ingestao/api_extract.py`)
- **Propósito**: Coleta dados de mercado de APIs externas
- **Fontes**:
  - Taxas de câmbio (simuladas)
  - Indicadores de mercado
  - Dados de risco de crédito
  - Notícias econômicas

#### 1.3 Log Extractor (`ingestao/log_extract.py`)
- **Propósito**: Processa logs de aplicação para identificar padrões e anomalias
- **Tipos de Log**:
  - Transações
  - Segurança
  - Erros
  - Alertas de risco

### 2. Camada de Processamento

#### 2.1 Spark/Databricks (`processamento/databricks_notebook.py`)
- **Tecnologia**: Apache Spark (PySpark)
- **Funcionalidades**:
  - Limpeza e validação de dados
  - Enriquecimento com dados de mercado
  - Cálculo de scores de risco compostos
  - Agregações por segmento
  - Geração de alertas

#### 2.2 Python ETL (`processamento/transform.py`)
- **Alternativa**: Processamento em Python puro
- **Vantagens**: Mais simples para desenvolvimento e teste
- **Funcionalidades**: Mesmas do Spark, mas com Pandas

### 3. Camada de Armazenamento

#### 3.1 AWS S3 (Data Lake)
- **Propósito**: Armazenamento de dados brutos e processados
- **Estrutura**:
  ```
  s3://risk-pipeline-data/
  ├── raw/
  │   ├── oracle/
  │   ├── api/
  │   └── logs/
  ├── processed/
  │   ├── clients/
  │   ├── transactions/
  │   └── metrics/
  └── archive/
  ```

#### 3.2 MongoDB Atlas (NoSQL)
- **Propósito**: Armazenamento para consultas rápidas da API
- **Coleções**:
  - `clients`: Dados de clientes com scores de risco
  - `metrics`: Métricas agregadas
  - `alerts`: Alertas de risco
  - `segments`: Análises por segmento

### 4. Camada de API

#### 4.1 FastAPI (`api/app.py`)
- **Framework**: FastAPI (Python)
- **Funcionalidades**:
  - Documentação automática (Swagger UI)
  - Validação de dados com Pydantic
  - Autenticação (preparado para implementação)
  - Rate limiting
  - Health checks

#### 4.2 Endpoints Principais
- `GET /health`: Status da aplicação
- `GET /risks/client/{client_id}`: Dados de risco de um cliente
- `GET /risks/metrics`: Métricas agregadas
- `GET /risks/segments`: Análise por segmentos
- `GET /risks/alerts`: Alertas de risco
- `GET /risks/search`: Busca de clientes

### 5. Camada de Infraestrutura

#### 5.1 AWS (Terraform)
- **VPC**: Rede isolada com subnets públicas e privadas
- **S3**: Bucket para dados
- **ECR**: Repositório de imagens Docker
- **ECS Fargate**: Execução de containers
- **CloudWatch**: Monitoramento e logs
- **IAM**: Controle de acesso

#### 5.2 Docker
- **Containerização**: Aplicação empacotada em Docker
- **Multi-stage build**: Otimização de tamanho
- **Health checks**: Verificação de saúde
- **Non-root user**: Segurança

## Fluxo de Dados

### 1. Ingestão
1. **Oracle**: Dados de clientes e transações são extraídos
2. **APIs**: Dados de mercado são coletados
3. **Logs**: Logs de aplicação são processados
4. **Armazenamento**: Dados brutos salvos no S3

### 2. Processamento
1. **Spark Job**: Executa notebook do Databricks
2. **Limpeza**: Remove dados inválidos
3. **Enriquecimento**: Adiciona dados de mercado e logs
4. **Scoring**: Calcula scores de risco
5. **Agregação**: Gera métricas por segmento

### 3. Carregamento
1. **S3**: Dados processados salvos como Parquet
2. **MongoDB**: Dados carregados para consultas rápidas
3. **API**: Dados disponibilizados via REST

### 4. Consumo
1. **Dashboards**: Visualização de métricas
2. **Aplicações**: Integração via API
3. **Relatórios**: Geração automática

## Tecnologias Utilizadas

### Backend
- **Python 3.9+**: Linguagem principal
- **FastAPI**: Framework web
- **Pydantic**: Validação de dados
- **Motor**: Driver MongoDB assíncrono

### Processamento
- **Apache Spark**: Processamento distribuído
- **Pandas**: Manipulação de dados
- **PyArrow**: Formato Parquet

### Infraestrutura
- **AWS**: Cloud provider
- **Terraform**: Infrastructure as Code
- **Docker**: Containerização
- **ECS Fargate**: Orquestração

### Armazenamento
- **AWS S3**: Data Lake
- **MongoDB Atlas**: NoSQL
- **Parquet**: Formato de dados

### CI/CD
- **GitLab CI**: Pipeline de integração
- **Pytest**: Testes automatizados
- **Coverage**: Cobertura de código

## Considerações de Segurança

### 1. Autenticação e Autorização
- **API Keys**: Para acesso à API
- **IAM Roles**: Para recursos AWS
- **MongoDB**: Autenticação com usuário/senha

### 2. Criptografia
- **TLS/SSL**: Comunicação criptografada
- **S3**: Criptografia em repouso
- **MongoDB**: Criptografia de dados

### 3. Rede
- **VPC**: Rede isolada
- **Security Groups**: Controle de tráfego
- **NACLs**: Filtros de rede

### 4. Dados
- **PII**: Dados pessoais mascarados
- **Logs**: Logs de auditoria
- **Backup**: Estratégia de backup

## Monitoramento e Observabilidade

### 1. Logs
- **CloudWatch**: Centralização de logs
- **Structured Logging**: Logs estruturados
- **Log Levels**: Diferentes níveis de log

### 2. Métricas
- **CloudWatch Metrics**: Métricas AWS
- **Custom Metrics**: Métricas de negócio
- **Dashboards**: Visualização

### 3. Alertas
- **CloudWatch Alarms**: Alertas automáticos
- **SNS**: Notificações
- **Escalação**: Processo de escalação

## Escalabilidade

### 1. Horizontal
- **ECS**: Auto-scaling baseado em CPU/memória
- **MongoDB**: Sharding para grandes volumes
- **S3**: Escalabilidade automática

### 2. Vertical
- **Fargate**: Ajuste de recursos
- **MongoDB**: Upgrade de instância
- **API**: Cache e otimizações

### 3. Performance
- **CDN**: Distribuição de conteúdo
- **Cache**: Redis (futuro)
- **Connection Pooling**: Pool de conexões

## Resiliência

### 1. Alta Disponibilidade
- **Multi-AZ**: Disponibilidade em múltiplas zonas
- **Load Balancer**: Distribuição de carga
- **Health Checks**: Verificação de saúde

### 2. Disaster Recovery
- **Backup**: Backup automático
- **Cross-Region**: Replicação entre regiões
- **RTO/RPO**: Objetivos de recuperação

### 3. Fault Tolerance
- **Retry Logic**: Lógica de retry
- **Circuit Breaker**: Padrão circuit breaker
- **Graceful Degradation**: Degradação graciosa

## Custos

### 1. AWS
- **S3**: $0.023/GB/mês
- **ECS Fargate**: $0.04048/vCPU/hora
- **MongoDB Atlas**: $0.25/vCPU/hora

### 2. Otimizações
- **Reserved Instances**: Desconto para uso contínuo
- **S3 Lifecycle**: Arquivo de dados antigos
- **Auto-scaling**: Escala baseada em demanda

## Roadmap

### Fase 1 (Atual)
- ✅ Pipeline básico funcionando
- ✅ API RESTful
- ✅ Infraestrutura AWS
- ✅ Testes automatizados

### Fase 2 (Próximos 3 meses)
- 🔄 Autenticação JWT
- 🔄 Cache Redis
- 🔄 Monitoramento avançado
- 🔄 CI/CD completo

### Fase 3 (Próximos 6 meses)
- 📋 Machine Learning para scoring
- 📋 Real-time processing
- 📋 Multi-tenant
- 📋 API GraphQL

### Fase 4 (Próximos 12 meses)
- 📋 Microservices
- 📋 Event-driven architecture
- 📋 Advanced analytics
- 📋 Mobile app

## Conclusão

Esta arquitetura fornece uma base sólida e escalável para o processamento de dados de risco, combinando tecnologias modernas com boas práticas de engenharia de software. O sistema é projetado para crescer com as necessidades do negócio, mantendo a flexibilidade e a manutenibilidade.
