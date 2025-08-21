# Databricks notebook source
# MAGIC %md
# MAGIC # Risk Data Pipeline - Processamento com Spark
# MAGIC 
# MAGIC Este notebook implementa o processamento de dados de risco usando Apache Spark no Databricks.
# MAGIC 
# MAGIC ## Objetivos:
# MAGIC - Consolida dados de múltiplas fontes (Oracle, APIs, Logs)
# MAGIC - Aplica transformações e enriquecimentos
# MAGIC - Calcula métricas de risco agregadas
# MAGIC - Gera insights para análise de riscos
# MAGIC 
# MAGIC ## Fluxo de Processamento:
# MAGIC 1. **Ingestão**: Carrega dados brutos do S3
# MAGIC 2. **Transformação**: Aplica lógica de negócio e limpeza
# MAGIC 3. **Enriquecimento**: Adiciona métricas calculadas
# MAGIC 4. **Agregação**: Gera resumos e insights
# MAGIC 5. **Saída**: Salva dados processados no S3 e MongoDB

# COMMAND ----------

# MAGIC %md
# MAGIC ## Configuração Inicial

# COMMAND ----------

# Configurações do Spark
spark.conf.set("spark.sql.adaptive.enabled", "true")
spark.conf.set("spark.sql.adaptive.coalescePartitions.enabled", "true")
spark.conf.set("spark.sql.adaptive.skewJoin.enabled", "true")

# Configurações de performance
spark.conf.set("spark.sql.parquet.compression", "snappy")
spark.conf.set("spark.sql.parquet.mergeSchema", "false")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Parâmetros do Job

# COMMAND ----------

# Parâmetros que podem ser passados via Databricks Jobs
dbutils.widgets.text("execution_date", "", "Data de Execução (YYYY-MM-DD)")
dbutils.widgets.text("s3_bucket", "", "Bucket S3")
dbutils.widgets.text("mongodb_uri", "", "URI MongoDB")

# Obtém os valores dos widgets
execution_date = dbutils.widgets.get("execution_date")
s3_bucket = dbutils.widgets.get("s3_bucket")
mongodb_uri = dbutils.widgets.get("mongodb_uri")

# Se não fornecidos, usa valores padrão
if not execution_date:
    execution_date = "2024-01-15"
if not s3_bucket:
    s3_bucket = "risk-pipeline-data-dev"

print(f"Data de execução: {execution_date}")
print(f"Bucket S3: {s3_bucket}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Ingestão de Dados

# COMMAND ----------

# MAGIC %md
# MAGIC ### 1.1 Carregamento de Dados Oracle

# COMMAND ----------

# Carrega dados de clientes do Oracle
client_data_path = f"s3a://{s3_bucket}/raw/oracle/client_risk_data_*.parquet"
client_df = spark.read.parquet(client_data_path)

print(f"Dados de clientes carregados: {client_df.count()} registros")
client_df.printSchema()

# COMMAND ----------

# Carrega dados de transações do Oracle
transaction_data_path = f"s3a://{s3_bucket}/raw/oracle/transaction_data_*.parquet"
transaction_df = spark.read.parquet(transaction_data_path)

print(f"Dados de transações carregados: {transaction_df.count()} registros")
transaction_df.printSchema()

# COMMAND ----------

# MAGIC %md
# MAGIC ### 1.2 Carregamento de Dados de API

# COMMAND ----------

# Carrega dados de mercado
market_data_path = f"s3a://{s3_bucket}/raw/api/market_indicators_*.parquet"
market_df = spark.read.parquet(market_data_path)

print(f"Dados de mercado carregados: {market_df.count()} registros")

# COMMAND ----------

# Carrega dados de risco de crédito
credit_risk_path = f"s3a://{s3_bucket}/raw/api/credit_risk_*.parquet"
credit_risk_df = spark.read.parquet(credit_risk_path)

print(f"Dados de risco de crédito carregados: {credit_risk_df.count()} registros")

# COMMAND ----------

# MAGIC %md
# MAGIC ### 1.3 Carregamento de Logs

# COMMAND ----------

# Carrega logs de transações
transaction_logs_path = f"s3a://{s3_bucket}/raw/logs/transaction_logs_*.parquet"
transaction_logs_df = spark.read.parquet(transaction_logs_path)

print(f"Logs de transações carregados: {transaction_logs_df.count()} registros")

# COMMAND ----------

# Carrega alertas de risco
risk_alerts_path = f"s3a://{s3_bucket}/raw/logs/risk_alerts_*.parquet"
risk_alerts_df = spark.read.parquet(risk_alerts_path)

print(f"Alertas de risco carregados: {risk_alerts_df.count()} registros")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Transformação e Limpeza de Dados

# COMMAND ----------

# MAGIC %md
# MAGIC ### 2.1 Limpeza de Dados de Clientes

# COMMAND ----------

from pyspark.sql.functions import col, when, isnan, isnull, current_timestamp, lit

# Limpeza de dados de clientes
client_clean_df = client_df.filter(
    col("client_id").isNotNull() &
    col("client_name").isNotNull() &
    (col("credit_limit") > 0) &
    (col("current_balance") >= 0)
).withColumn("data_quality_score", 
    when(col("days_overdue").isNull(), 0.8)
    .when(col("total_transactions").isNull(), 0.9)
    .otherwise(1.0)
).withColumn("processed_at", current_timestamp())

print(f"Clientes após limpeza: {client_clean_df.count()} registros")

# COMMAND ----------

# MAGIC %md
# MAGIC ### 2.2 Limpeza de Dados de Transações

# COMMAND ----------

# Limpeza de dados de transações
transaction_clean_df = transaction_df.filter(
    col("transaction_id").isNotNull() &
    col("client_id").isNotNull() &
    (col("amount") > 0) &
    col("transaction_date").isNotNull()
).withColumn("amount_category",
    when(col("amount") < 1000, "Baixo")
    .when(col("amount") < 10000, "Médio")
    .otherwise("Alto")
).withColumn("processed_at", current_timestamp())

print(f"Transações após limpeza: {transaction_clean_df.count()} registros")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Enriquecimento de Dados

# COMMAND ----------

# MAGIC %md
# MAGIC ### 3.1 Enriquecimento de Clientes com Dados de Transações

# COMMAND ----------

from pyspark.sql.functions import sum, avg, count, max, min

# Agrega dados de transações por cliente
client_transaction_summary = transaction_clean_df.groupBy("client_id").agg(
    sum("amount").alias("total_transaction_amount"),
    avg("amount").alias("avg_transaction_amount"),
    count("*").alias("transaction_count"),
    max("transaction_date").alias("last_transaction_date"),
    sum(when(col("status") == "Aprovada", 1).otherwise(0)).alias("approved_transactions"),
    sum(when(col("status") == "Rejeitada", 1).otherwise(0)).alias("rejected_transactions")
)

# COMMAND ----------

# Enriquece dados de clientes com resumo de transações
client_enriched_df = client_clean_df.join(
    client_transaction_summary, 
    "client_id", 
    "left"
).withColumn("approval_rate", 
    when(col("transaction_count") > 0, 
         col("approved_transactions") / col("transaction_count"))
    .otherwise(0.0)
).withColumn("transaction_frequency",
    when(col("transaction_count") > 0, 
         col("transaction_count") / 30)  # Assumindo 30 dias
    .otherwise(0.0)
)

print(f"Clientes enriquecidos: {client_enriched_df.count()} registros")

# COMMAND ----------

# MAGIC %md
# MAGIC ### 3.2 Enriquecimento com Dados de Mercado

# COMMAND ----------

# Cria uma view temporária com dados de mercado
market_df.createOrReplaceTempView("market_indicators")

# Enriquece com indicadores de mercado (simulação de join)
client_market_enriched_df = client_enriched_df.withColumn(
    "market_risk_factor",
    when(col("risk_category") == "Alto", 1.5)
    .when(col("risk_category") == "Médio", 1.2)
    .otherwise(1.0)
).withColumn("economic_environment", lit("Estável"))  # Em produção, viria dos dados de mercado

# COMMAND ----------

# MAGIC %md
# MAGIC ### 3.3 Enriquecimento com Dados de Logs

# COMMAND ----------

# Agrega alertas de risco por cliente
client_risk_alerts = risk_alerts_df.groupBy("client_id").agg(
    count("*").alias("risk_alert_count"),
    avg("risk_score").alias("avg_risk_score"),
    max("risk_score").alias("max_risk_score"),
    sum(when(col("is_high_risk"), 1).otherwise(0)).alias("high_risk_alerts")
)

# Enriquece com dados de alertas
client_final_enriched_df = client_market_enriched_df.join(
    client_risk_alerts,
    "client_id",
    "left"
).na.fill(0, ["risk_alert_count", "high_risk_alerts"])

print(f"Clientes com dados de logs: {client_final_enriched_df.count()} registros")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. Cálculo de Métricas de Risco

# COMMAND ----------

# MAGIC %md
# MAGIC ### 4.1 Score de Risco Composto

# COMMAND ----------

from pyspark.sql.functions import expr

# Calcula score de risco composto
risk_scored_df = client_final_enriched_df.withColumn(
    "composite_risk_score",
    expr("""
        (credit_utilization * 0.25) +
        (days_overdue / 30.0 * 0.20) +
        ((1 - approval_rate) * 0.15) +
        (risk_alert_count * 0.10) +
        (high_risk_alerts * 0.15) +
        ((1 - data_quality_score) * 0.10) +
        (transaction_frequency * 0.05)
    """)
).withColumn("risk_level_final",
    when(col("composite_risk_score") < 0.3, "Baixo")
    .when(col("composite_risk_score") < 0.6, "Médio")
    .otherwise("Alto")
)

# COMMAND ----------

# MAGIC %md
# MAGIC ### 4.2 Métricas de Portfolio

# COMMAND ----------

# Calcula métricas agregadas do portfolio
portfolio_metrics = risk_scored_df.agg(
    count("*").alias("total_clients"),
    sum("current_balance").alias("total_exposure"),
    avg("composite_risk_score").alias("avg_risk_score"),
    sum(when(col("risk_level_final") == "Alto", 1).otherwise(0)).alias("high_risk_clients"),
    sum(when(col("risk_level_final") == "Médio", 1).otherwise(0)).alias("medium_risk_clients"),
    sum(when(col("risk_level_final") == "Baixo", 1).otherwise(0)).alias("low_risk_clients"),
    avg("credit_utilization").alias("avg_credit_utilization"),
    sum(when(col("days_overdue") > 0, 1).otherwise(0)).alias("overdue_clients")
).withColumn("execution_date", lit(execution_date))

print("Métricas do Portfolio:")
portfolio_metrics.show()

# COMMAND ----------

# MAGIC %md
# MAGIC ## 5. Geração de Insights

# COMMAND ----------

# MAGIC %md
# MAGIC ### 5.1 Análise por Segmento

# COMMAND ----------

# Análise de risco por segmento
segment_analysis = risk_scored_df.groupBy("segment").agg(
    count("*").alias("client_count"),
    avg("composite_risk_score").alias("avg_risk_score"),
    sum("current_balance").alias("total_exposure"),
    sum(when(col("risk_level_final") == "Alto", 1).otherwise(0)).alias("high_risk_count"),
    avg("credit_utilization").alias("avg_credit_utilization")
).withColumn("high_risk_percentage", 
    col("high_risk_count") / col("client_count") * 100
)

print("Análise por Segmento:")
segment_analysis.show()

# COMMAND ----------

# MAGIC %md
# MAGIC ### 5.2 Top Clientes de Risco

# COMMAND ----------

# Top 20 clientes com maior risco
top_risk_clients = risk_scored_df.filter(
    col("risk_level_final") == "Alto"
).select(
    "client_id", "client_name", "segment", "composite_risk_score",
    "current_balance", "credit_utilization", "days_overdue", "risk_alert_count"
).orderBy(col("composite_risk_score").desc()).limit(20)

print("Top 20 Clientes de Alto Risco:")
top_risk_clients.show()

# COMMAND ----------

# MAGIC %md
# MAGIC ## 6. Persistência de Dados

# COMMAND ----------

# MAGIC %md
# MAGIC ### 6.1 Salva Dados Processados no S3

# COMMAND ----------

# Salva dados de clientes processados
client_processed_path = f"s3a://{s3_bucket}/processed/clients/{execution_date}"
risk_scored_df.write.mode("overwrite").parquet(client_processed_path)
print(f"Dados de clientes processados salvos em: {client_processed_path}")

# COMMAND ----------

# Salva métricas do portfolio
portfolio_metrics_path = f"s3a://{s3_bucket}/processed/metrics/{execution_date}"
portfolio_metrics.write.mode("overwrite").parquet(portfolio_metrics_path)
print(f"Métricas do portfolio salvas em: {portfolio_metrics_path}")

# COMMAND ----------

# Salva análise por segmento
segment_analysis_path = f"s3a://{s3_bucket}/processed/insights/{execution_date}"
segment_analysis.write.mode("overwrite").parquet(segment_analysis_path)
print(f"Análise por segmento salva em: {segment_analysis_path}")

# COMMAND ----------

# MAGIC %md
# MAGIC ### 6.2 Prepara Dados para MongoDB

# COMMAND ----------

# Prepara dados para API (formato JSON)
api_data = risk_scored_df.select(
    "client_id", "client_name", "segment", "risk_level_final",
    "composite_risk_score", "current_balance", "credit_limit",
    "credit_utilization", "days_overdue", "approval_rate",
    "risk_alert_count", "high_risk_alerts", "processed_at"
).withColumn("last_updated", current_timestamp())

# Salva em formato JSON para facilitar carga no MongoDB
api_data_path = f"s3a://{s3_bucket}/api/clients/{execution_date}"
api_data.write.mode("overwrite").json(api_data_path)
print(f"Dados para API salvos em: {api_data_path}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 7. Validação e Qualidade dos Dados

# COMMAND ----------

# MAGIC %md
# MAGIC ### 7.1 Validações de Qualidade

# COMMAND ----------

# Validações de qualidade dos dados
validation_results = []

# Verifica se há clientes duplicados
duplicate_clients = risk_scored_df.groupBy("client_id").count().filter(col("count") > 1)
validation_results.append(("clientes_duplicados", duplicate_clients.count()))

# Verifica se há scores de risco válidos
invalid_scores = risk_scored_df.filter(
    col("composite_risk_score").isNull() | 
    (col("composite_risk_score") < 0) | 
    (col("composite_risk_score") > 1)
)
validation_results.append(("scores_invalidos", invalid_scores.count()))

# Verifica se há saldos negativos
negative_balances = risk_scored_df.filter(col("current_balance") < 0)
validation_results.append(("saldos_negativos", negative_balances.count()))

print("Resultados da Validação:")
for check, count in validation_results:
    print(f"{check}: {count}")

# COMMAND ----------

# MAGIC %md
# MAGIC ### 7.2 Relatório de Processamento

# COMMAND ----------

# Gera relatório final
processing_report = {
    "execution_date": execution_date,
    "total_clients_processed": risk_scored_df.count(),
    "high_risk_clients": risk_scored_df.filter(col("risk_level_final") == "Alto").count(),
    "medium_risk_clients": risk_scored_df.filter(col("risk_level_final") == "Médio").count(),
    "low_risk_clients": risk_scored_df.filter(col("risk_level_final") == "Baixo").count(),
    "total_exposure": portfolio_metrics.first()["total_exposure"],
    "avg_risk_score": portfolio_metrics.first()["avg_risk_score"],
    "data_quality_issues": sum(count for _, count in validation_results)
}

print("Relatório de Processamento:")
for key, value in processing_report.items():
    print(f"{key}: {value}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 8. Configuração para Databricks Jobs

# MAGIC Para executar este notebook como um job no Databricks, configure os seguintes parâmetros:
# MAGIC 
# MAGIC ```json
# MAGIC {
# MAGIC   "execution_date": "{{ds}}",
# MAGIC   "s3_bucket": "risk-pipeline-data-prod",
# MAGIC   "mongodb_uri": "mongodb+srv://user:pass@cluster.mongodb.net/risk_db"
# MAGIC }
# MAGIC ```
# MAGIC 
# MAGIC ### Configurações Recomendadas:
# MAGIC - **Cluster**: Standard_DS3_v2 ou superior
# MAGIC - **Workers**: 2-4 workers para processamento eficiente
# MAGIC - **Schedule**: Diário às 02:00 UTC
# MAGIC - **Timeout**: 2 horas
# MAGIC - **Retry Policy**: 3 tentativas com delay exponencial

# COMMAND ----------

# MAGIC %md
# MAGIC ## 9. Monitoramento e Alertas

# MAGIC Implemente monitoramento para:
# MAGIC - Falhas no processamento
# MAGIC - Qualidade dos dados abaixo do esperado
# MAGIC - Tempo de execução excessivo
# MAGIC - Aumento significativo no número de clientes de alto risco

# COMMAND ----------

# Exemplo de alerta para qualidade de dados
if processing_report["data_quality_issues"] > 0:
    print("⚠️ ALERTA: Problemas de qualidade de dados detectados!")
    
if processing_report["high_risk_clients"] > processing_report["total_clients_processed"] * 0.3:
    print("⚠️ ALERTA: Percentual alto de clientes de risco!")

print("✅ Processamento concluído com sucesso!")
