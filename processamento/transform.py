#!/usr/bin/env python3
"""
Script de transformação de dados para análise de riscos.
Versão Python pura como alternativa ao Spark/Databricks.
"""

import pandas as pd
import numpy as np
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from pathlib import Path
import glob

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class DataTransformer:
    """Classe para transformação e processamento de dados de risco."""
    
    def __init__(self, data_dir: str = "data"):
        """
        Inicializa o transformador de dados.
        
        Args:
            data_dir: Diretório base dos dados
        """
        self.data_dir = Path(data_dir)
        self.output_dir = self.data_dir / "processed"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
    def load_latest_data(self, data_type: str, source: str) -> pd.DataFrame:
        """
        Carrega os dados mais recentes de um tipo específico.
        
        Args:
            data_type: Tipo de dados (client_risk_data, transaction_data, etc.)
            source: Fonte dos dados (oracle, api, logs)
            
        Returns:
            DataFrame com os dados carregados
        """
        pattern = str(self.data_dir / "raw" / source / f"{data_type}_*.parquet")
        files = glob.glob(pattern)
        
        if not files:
            logger.warning(f"Nenhum arquivo encontrado para {data_type} em {source}")
            return pd.DataFrame()
        
        # Pega o arquivo mais recente
        latest_file = max(files, key=lambda x: Path(x).stat().st_mtime)
        logger.info(f"Carregando dados de: {latest_file}")
        
        df = pd.read_parquet(latest_file)
        logger.info(f"Dados carregados: {len(df)} registros")
        return df
    
    def clean_client_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpa e valida dados de clientes.
        
        Args:
            df: DataFrame com dados de clientes
            
        Returns:
            DataFrame limpo
        """
        logger.info("Iniciando limpeza de dados de clientes...")
        
        initial_count = len(df)
        
        # Remove registros com dados essenciais faltando
        df_clean = df.dropna(subset=['client_id', 'client_name', 'credit_limit'])
        
        # Remove registros com valores inválidos
        df_clean = df_clean[
            (df_clean['credit_limit'] > 0) &
            (df_clean['current_balance'] >= 0) &
            (df_clean['client_id'] > 0)
        ]
        
        # Preenche valores faltantes
        df_clean['days_overdue'] = df_clean['days_overdue'].fillna(0)
        df_clean['total_transactions'] = df_clean['total_transactions'].fillna(0)
        df_clean['avg_transaction_value'] = df_clean['avg_transaction_value'].fillna(0)
        
        # Calcula score de qualidade dos dados
        df_clean['data_quality_score'] = 1.0
        df_clean.loc[df_clean['days_overdue'].isna(), 'data_quality_score'] = 0.8
        df_clean.loc[df_clean['total_transactions'].isna(), 'data_quality_score'] = 0.9
        
        # Adiciona timestamp de processamento
        df_clean['processed_at'] = datetime.now()
        
        final_count = len(df_clean)
        logger.info(f"Limpeza concluída: {initial_count} -> {final_count} registros")
        
        return df_clean
    
    def clean_transaction_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpa e valida dados de transações.
        
        Args:
            df: DataFrame com dados de transações
            
        Returns:
            DataFrame limpo
        """
        logger.info("Iniciando limpeza de dados de transações...")
        
        initial_count = len(df)
        
        # Remove registros com dados essenciais faltando
        df_clean = df.dropna(subset=['transaction_id', 'client_id', 'amount', 'transaction_date'])
        
        # Remove registros com valores inválidos
        df_clean = df_clean[
            (df_clean['amount'] > 0) &
            (df_clean['client_id'] > 0)
        ]
        
        # Categoriza valores de transação
        df_clean['amount_category'] = pd.cut(
            df_clean['amount'],
            bins=[0, 1000, 10000, float('inf')],
            labels=['Baixo', 'Médio', 'Alto'],
            include_lowest=True
        )
        
        # Adiciona timestamp de processamento
        df_clean['processed_at'] = datetime.now()
        
        final_count = len(df_clean)
        logger.info(f"Limpeza concluída: {initial_count} -> {final_count} registros")
        
        return df_clean
    
    def enrich_client_data(self, client_df: pd.DataFrame, transaction_df: pd.DataFrame) -> pd.DataFrame:
        """
        Enriquece dados de clientes com informações de transações.
        
        Args:
            client_df: DataFrame de clientes
            transaction_df: DataFrame de transações
            
        Returns:
            DataFrame enriquecido
        """
        logger.info("Enriquecendo dados de clientes...")
        
        # Agrega dados de transações por cliente
        transaction_summary = transaction_df.groupby('client_id').agg({
            'amount': ['sum', 'mean', 'count'],
            'transaction_date': 'max',
            'status': lambda x: (x == 'Aprovada').sum()
        }).reset_index()
        
        # Flatten das colunas
        transaction_summary.columns = [
            'client_id', 'total_transaction_amount', 'avg_transaction_amount',
            'transaction_count', 'last_transaction_date', 'approved_transactions'
        ]
        
        # Calcula taxa de aprovação
        transaction_summary['approval_rate'] = (
            transaction_summary['approved_transactions'] / transaction_summary['transaction_count']
        ).fillna(0)
        
        # Calcula frequência de transações (assumindo 30 dias)
        transaction_summary['transaction_frequency'] = (
            transaction_summary['transaction_count'] / 30
        ).fillna(0)
        
        # Faz o join com dados de clientes
        enriched_df = client_df.merge(
            transaction_summary,
            on='client_id',
            how='left'
        )
        
        # Preenche valores faltantes
        enriched_df['total_transaction_amount'] = enriched_df['total_transaction_amount'].fillna(0)
        enriched_df['avg_transaction_amount'] = enriched_df['avg_transaction_amount'].fillna(0)
        enriched_df['transaction_count'] = enriched_df['transaction_count'].fillna(0)
        enriched_df['approval_rate'] = enriched_df['approval_rate'].fillna(0)
        enriched_df['transaction_frequency'] = enriched_df['transaction_frequency'].fillna(0)
        
        logger.info(f"Enriquecimento concluído: {len(enriched_df)} clientes")
        return enriched_df
    
    def calculate_risk_metrics(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calcula métricas de risco para cada cliente.
        
        Args:
            df: DataFrame com dados de clientes enriquecidos
            
        Returns:
            DataFrame com métricas de risco calculadas
        """
        logger.info("Calculando métricas de risco...")
        
        # Calcula score de risco composto
        df['composite_risk_score'] = (
            df['credit_utilization'] * 0.25 +
            (df['days_overdue'] / 30.0) * 0.20 +
            ((1 - df['approval_rate']) * 0.15) +
            (df['risk_alert_count'].fillna(0) * 0.10) +
            (df['high_risk_alerts'].fillna(0) * 0.15) +
            ((1 - df['data_quality_score']) * 0.10) +
            (df['transaction_frequency'] * 0.05)
        )
        
        # Categoriza nível de risco
        df['risk_level_final'] = pd.cut(
            df['composite_risk_score'],
            bins=[0, 0.3, 0.6, 1.0],
            labels=['Baixo', 'Médio', 'Alto'],
            include_lowest=True
        )
        
        # Calcula métricas adicionais
        df['exposure_ratio'] = df['current_balance'] / df['credit_limit']
        df['overdue_ratio'] = df['days_overdue'] / 30.0
        
        logger.info("Métricas de risco calculadas")
        return df
    
    def generate_portfolio_metrics(self, df: pd.DataFrame) -> Dict:
        """
        Gera métricas agregadas do portfolio.
        
        Args:
            df: DataFrame com dados de clientes processados
            
        Returns:
            Dicionário com métricas do portfolio
        """
        logger.info("Gerando métricas do portfolio...")
        
        metrics = {
            'execution_date': datetime.now().isoformat(),
            'total_clients': len(df),
            'total_exposure': df['current_balance'].sum(),
            'avg_risk_score': df['composite_risk_score'].mean(),
            'high_risk_clients': len(df[df['risk_level_final'] == 'Alto']),
            'medium_risk_clients': len(df[df['risk_level_final'] == 'Médio']),
            'low_risk_clients': len(df[df['risk_level_final'] == 'Baixo']),
            'avg_credit_utilization': df['credit_utilization'].mean(),
            'overdue_clients': len(df[df['days_overdue'] > 0]),
            'high_exposure_clients': len(df[df['exposure_ratio'] > 0.8]),
            'avg_transaction_frequency': df['transaction_frequency'].mean(),
            'avg_approval_rate': df['approval_rate'].mean()
        }
        
        # Calcula percentuais
        total_clients = metrics['total_clients']
        metrics['high_risk_percentage'] = (metrics['high_risk_clients'] / total_clients) * 100
        metrics['medium_risk_percentage'] = (metrics['medium_risk_clients'] / total_clients) * 100
        metrics['low_risk_percentage'] = (metrics['low_risk_clients'] / total_clients) * 100
        
        logger.info("Métricas do portfolio geradas")
        return metrics
    
    def generate_segment_analysis(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Gera análise de risco por segmento.
        
        Args:
            df: DataFrame com dados de clientes processados
            
        Returns:
            DataFrame com análise por segmento
        """
        logger.info("Gerando análise por segmento...")
        
        segment_analysis = df.groupby('segment').agg({
            'client_id': 'count',
            'composite_risk_score': 'mean',
            'current_balance': 'sum',
            'credit_utilization': 'mean',
            'approval_rate': 'mean',
            'transaction_frequency': 'mean'
        }).reset_index()
        
        segment_analysis.columns = [
            'segment', 'client_count', 'avg_risk_score', 'total_exposure',
            'avg_credit_utilization', 'avg_approval_rate', 'avg_transaction_frequency'
        ]
        
        # Calcula clientes de alto risco por segmento
        high_risk_by_segment = df[df['risk_level_final'] == 'Alto'].groupby('segment').size()
        segment_analysis['high_risk_count'] = segment_analysis['segment'].map(high_risk_by_segment).fillna(0)
        segment_analysis['high_risk_percentage'] = (
            segment_analysis['high_risk_count'] / segment_analysis['client_count'] * 100
        )
        
        logger.info("Análise por segmento gerada")
        return segment_analysis
    
    def save_processed_data(self, df: pd.DataFrame, filename: str) -> None:
        """
        Salva dados processados.
        
        Args:
            df: DataFrame a ser salvo
            filename: Nome do arquivo
        """
        output_file = self.output_dir / filename
        df.to_parquet(output_file, index=False)
        logger.info(f"Dados salvos em: {output_file}")
    
    def save_metrics(self, metrics: Dict, filename: str) -> None:
        """
        Salva métricas em formato JSON.
        
        Args:
            metrics: Dicionário com métricas
            filename: Nome do arquivo
        """
        output_file = self.output_dir / filename
        with open(output_file, 'w') as f:
            json.dump(metrics, f, indent=2, default=str)
        logger.info(f"Métricas salvas em: {output_file}")
    
    def process_all_data(self) -> Dict:
        """
        Processa todos os dados disponíveis.
        
        Returns:
            Dicionário com resultados do processamento
        """
        logger.info("Iniciando processamento completo dos dados...")
        
        try:
            # Carrega dados
            client_data = self.load_latest_data('client_risk_data', 'oracle')
            transaction_data = self.load_latest_data('transaction_data', 'oracle')
            market_data = self.load_latest_data('market_indicators', 'api')
            credit_risk_data = self.load_latest_data('credit_risk', 'api')
            transaction_logs = self.load_latest_data('transaction_logs', 'logs')
            risk_alerts = self.load_latest_data('risk_alerts', 'logs')
            
            if client_data.empty:
                raise ValueError("Dados de clientes não encontrados")
            
            # Limpa dados
            client_clean = self.clean_client_data(client_data)
            transaction_clean = self.clean_transaction_data(transaction_data)
            
            # Enriquece dados
            client_enriched = self.enrich_client_data(client_clean, transaction_clean)
            
            # Enriquece com dados de logs (se disponíveis)
            if not risk_alerts.empty:
                risk_alerts_summary = risk_alerts.groupby('client_id').agg({
                    'risk_score': ['mean', 'max'],
                    'is_high_risk': 'sum'
                }).reset_index()
                risk_alerts_summary.columns = [
                    'client_id', 'avg_risk_score_logs', 'max_risk_score_logs', 'high_risk_alerts'
                ]
                client_enriched = client_enriched.merge(risk_alerts_summary, on='client_id', how='left')
                client_enriched['high_risk_alerts'] = client_enriched['high_risk_alerts'].fillna(0)
                client_enriched['risk_alert_count'] = client_enriched['high_risk_alerts']
            
            # Calcula métricas de risco
            client_processed = self.calculate_risk_metrics(client_enriched)
            
            # Gera análises
            portfolio_metrics = self.generate_portfolio_metrics(client_processed)
            segment_analysis = self.generate_segment_analysis(client_processed)
            
            # Salva dados processados
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            self.save_processed_data(client_processed, f"clients_processed_{timestamp}.parquet")
            self.save_processed_data(segment_analysis, f"segment_analysis_{timestamp}.parquet")
            self.save_metrics(portfolio_metrics, f"portfolio_metrics_{timestamp}.json")
            
            # Prepara dados para API
            api_data = client_processed[[
                'client_id', 'client_name', 'segment', 'risk_level_final',
                'composite_risk_score', 'current_balance', 'credit_limit',
                'credit_utilization', 'days_overdue', 'approval_rate',
                'risk_alert_count', 'high_risk_alerts', 'processed_at'
            ]].copy()
            api_data['last_updated'] = datetime.now()
            
            self.save_processed_data(api_data, f"api_clients_{timestamp}.parquet")
            
            # Relatório final
            processing_report = {
                'status': 'success',
                'execution_date': datetime.now().isoformat(),
                'total_clients_processed': len(client_processed),
                'high_risk_clients': len(client_processed[client_processed['risk_level_final'] == 'Alto']),
                'medium_risk_clients': len(client_processed[client_processed['risk_level_final'] == 'Médio']),
                'low_risk_clients': len(client_processed[client_processed['risk_level_final'] == 'Baixo']),
                'total_exposure': portfolio_metrics['total_exposure'],
                'avg_risk_score': portfolio_metrics['avg_risk_score'],
                'files_generated': [
                    f"clients_processed_{timestamp}.parquet",
                    f"segment_analysis_{timestamp}.parquet",
                    f"portfolio_metrics_{timestamp}.json",
                    f"api_clients_{timestamp}.parquet"
                ]
            }
            
            logger.info("Processamento concluído com sucesso!")
            return processing_report
            
        except Exception as e:
            logger.error(f"Erro durante o processamento: {e}")
            raise

def main():
    """Função principal para execução do script."""
    try:
        logger.info("Iniciando transformação de dados...")
        
        # Inicializa o transformador
        transformer = DataTransformer()
        
        # Processa todos os dados
        report = transformer.process_all_data()
        
        # Exibe relatório
        print("\n=== Relatório de Processamento ===")
        for key, value in report.items():
            print(f"{key}: {value}")
        
        logger.info("Transformação de dados concluída com sucesso!")
        
    except Exception as e:
        logger.error(f"Erro durante a transformação: {e}")
        raise

if __name__ == "__main__":
    main()
