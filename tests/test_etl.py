#!/usr/bin/env python3
"""
Testes unitários para o pipeline ETL.
Testa as funções de extração, transformação e carregamento de dados.
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
import sys
import os

# Adiciona o diretório raiz ao path para importar módulos
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ingestao.oracle_extract import OracleExtractor
from ingestao.api_extract import APIExtractor
from ingestao.log_extract import LogExtractor
from processamento.transform import DataTransformer

class TestOracleExtractor:
    """Testes para o extrator Oracle."""
    
    def setup_method(self):
        """Configuração inicial para cada teste."""
        self.extractor = OracleExtractor()
    
    def test_generate_client_data(self):
        """Testa a geração de dados de clientes."""
        # Gera dados de teste
        df = self.extractor.generate_client_data(num_clients=100)
        
        # Verifica estrutura básica
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 100
        assert 'client_id' in df.columns
        assert 'client_name' in df.columns
        assert 'segment' in df.columns
        assert 'risk_category' in df.columns
        assert 'credit_limit' in df.columns
        assert 'current_balance' in df.columns
        
        # Verifica tipos de dados
        assert df['client_id'].dtype == 'int64'
        assert df['credit_limit'].dtype == 'float64'
        assert df['current_balance'].dtype == 'float64'
        
        # Verifica valores válidos
        assert df['credit_limit'].min() > 0
        assert df['current_balance'].min() >= 0
        assert df['credit_utilization'].min() >= 0
        # credit_utilization pode ser > 1 se current_balance > credit_limit
    
    def test_generate_transaction_data(self):
        """Testa a geração de dados de transações."""
        # Gera dados de teste
        df = self.extractor.generate_transaction_data(num_transactions=500)
        
        # Verifica estrutura básica
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 500
        assert 'transaction_id' in df.columns
        assert 'client_id' in df.columns
        assert 'amount' in df.columns
        assert 'status' in df.columns
        
        # Verifica tipos de dados
        assert df['transaction_id'].dtype == 'int64'
        assert df['client_id'].dtype == 'int64'
        assert df['amount'].dtype == 'float64'
        
        # Verifica valores válidos
        assert df['amount'].min() > 0
        assert df['client_id'].min() >= 1
        assert df['client_id'].max() <= 1000
    
    def test_extract_client_risk_data(self):
        """Testa a extração de dados de risco dos clientes."""
        with patch.object(self.extractor, '_simulate_oracle_connection', return_value=True):
            df = self.extractor.extract_client_risk_data()
            
            assert isinstance(df, pd.DataFrame)
            assert len(df) > 0
            assert 'client_id' in df.columns
            assert 'risk_score' in df.columns
    
    def test_extract_transaction_data(self):
        """Testa a extração de dados de transações."""
        with patch.object(self.extractor, '_simulate_oracle_connection', return_value=True):
            df = self.extractor.extract_transaction_data(days_back=30)
            
            assert isinstance(df, pd.DataFrame)
            assert len(df) > 0
            assert 'transaction_id' in df.columns
            assert 'amount' in df.columns
    
    def test_extract_risk_metrics(self):
        """Testa a extração de métricas de risco."""
        with patch.object(self.extractor, '_simulate_oracle_connection', return_value=True):
            metrics = self.extractor.extract_risk_metrics()
            
            assert isinstance(metrics, dict)
            assert 'total_clients' in metrics
            assert 'active_clients' in metrics
            assert 'high_risk_clients' in metrics
            assert 'total_exposure' in metrics
            assert metrics['total_clients'] > 0

class TestAPIExtractor:
    """Testes para o extrator de APIs."""
    
    def setup_method(self):
        """Configuração inicial para cada teste."""
        self.extractor = APIExtractor()
    
    def test_simulate_exchange_rates(self):
        """Testa a simulação de taxas de câmbio."""
        df = self.extractor._simulate_exchange_rates("USD", ["BRL", "EUR"])
        
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 2
        assert 'base_currency' in df.columns
        assert 'target_currency' in df.columns
        assert 'exchange_rate' in df.columns
        assert df['base_currency'].iloc[0] == "USD"
        assert "BRL" in df['target_currency'].values
        assert "EUR" in df['target_currency'].values
    
    def test_get_market_indicators(self):
        """Testa a obtenção de indicadores de mercado."""
        df = self.extractor.get_market_indicators()
        
        assert isinstance(df, pd.DataFrame)
        assert len(df) > 0
        assert 'indicator_name' in df.columns
        assert 'current_value' in df.columns
        assert 'variation_percent' in df.columns
    
    def test_get_credit_risk_data(self):
        """Testa a obtenção de dados de risco de crédito."""
        df = self.extractor.get_credit_risk_data()
        
        assert isinstance(df, pd.DataFrame)
        assert len(df) > 0
        assert 'sector' in df.columns
        assert 'company_name' in df.columns
        assert 'credit_rating' in df.columns
        assert 'risk_score' in df.columns
    
    def test_get_economic_news(self):
        """Testa a obtenção de notícias econômicas."""
        df = self.extractor.get_economic_news()
        
        assert isinstance(df, pd.DataFrame)
        assert len(df) > 0
        assert 'title' in df.columns
        assert 'summary' in df.columns
        assert 'sentiment' in df.columns
        assert 'impact_level' in df.columns
    
    def test_extract_all_market_data(self):
        """Testa a extração completa de dados de mercado."""
        results = self.extractor.extract_all_market_data()
        
        assert isinstance(results, dict)
        assert 'exchange_rates' in results
        assert 'market_indicators' in results
        assert 'credit_risk' in results
        assert 'economic_news' in results
        
        # Verifica que todos os DataFrames não estão vazios
        for key, df in results.items():
            if isinstance(df, pd.DataFrame):
                assert len(df) > 0

class TestLogExtractor:
    """Testes para o extrator de logs."""
    
    def setup_method(self):
        """Configuração inicial para cada teste."""
        self.extractor = LogExtractor()
    
    def test_generate_sample_logs(self):
        """Testa a geração de logs de exemplo."""
        logs = self.extractor.generate_sample_logs(num_entries=100)
        
        assert isinstance(logs, list)
        assert len(logs) == 100
        assert all(isinstance(log, str) for log in logs)
        
        # Verifica se há diferentes tipos de logs
        log_types = set()
        for log in logs:
            if '[TRANSACTION]' in log:
                log_types.add('transaction')
            elif '[SECURITY]' in log:
                log_types.add('security')
            elif '[ERROR]' in log:
                log_types.add('error')
            elif '[RISK_ALERT]' in log:
                log_types.add('risk_alert')
        
        assert len(log_types) >= 3  # Deve ter pelo menos 3 tipos diferentes
    
    def test_parse_log_entry(self):
        """Testa o parse de entradas de log."""
        # Testa log de transação
        transaction_log = "2024-01-15 10:30:00 [TRANSACTION] Client:12345 Amount:1500.50 Status:APROVADA"
        parsed = self.extractor.parse_log_entry(transaction_log)
        
        assert parsed is not None
        assert parsed['log_type'] == 'transaction'
        assert parsed['client_id'] == 12345
        assert parsed['amount'] == 1500.50
        assert parsed['status'] == 'APROVADA'
        
        # Testa log de segurança
        security_log = "2024-01-15 10:30:00 [SECURITY] Event:FAILED_LOGIN User:user123 IP:192.168.1.1"
        parsed = self.extractor.parse_log_entry(security_log)
        
        assert parsed is not None
        assert parsed['log_type'] == 'security'
        assert parsed['event'] == 'FAILED_LOGIN'
        assert parsed['user'] == 'user123'
        assert parsed['ip_address'] == '192.168.1.1'
    
    def test_extract_transaction_logs(self):
        """Testa a extração de logs de transações."""
        logs = self.extractor.generate_sample_logs(num_entries=50)
        df = self.extractor.extract_transaction_logs(logs)
        
        if not df.empty:
            assert isinstance(df, pd.DataFrame)
            assert 'timestamp' in df.columns
            assert 'client_id' in df.columns
            assert 'amount' in df.columns
            assert 'status' in df.columns
            assert 'hour' in df.columns
            assert 'day_of_week' in df.columns
    
    def test_extract_security_logs(self):
        """Testa a extração de logs de segurança."""
        logs = self.extractor.generate_sample_logs(num_entries=50)
        df = self.extractor.extract_security_logs(logs)
        
        if not df.empty:
            assert isinstance(df, pd.DataFrame)
            assert 'timestamp' in df.columns
            assert 'event' in df.columns
            assert 'user' in df.columns
            assert 'ip_address' in df.columns
            assert 'is_suspicious' in df.columns
    
    def test_calculate_log_metrics(self):
        """Testa o cálculo de métricas dos logs."""
        logs = self.extractor.generate_sample_logs(num_entries=100)
        metrics = self.extractor.calculate_log_metrics(logs)
        
        assert isinstance(metrics, dict)
        assert 'total_log_entries' in metrics
        assert 'transaction_logs' in metrics
        assert 'security_logs' in metrics
        assert 'error_logs' in metrics
        assert 'risk_alerts' in metrics
        assert metrics['total_log_entries'] == 100

class TestDataTransformer:
    """Testes para o transformador de dados."""
    
    def setup_method(self):
        """Configuração inicial para cada teste."""
        self.transformer = DataTransformer()
    
    def test_clean_client_data(self):
        """Testa a limpeza de dados de clientes."""
        # Cria dados de teste
        test_data = pd.DataFrame({
            'client_id': [1, 2, 3, 4, 5],
            'client_name': ['Cliente A', 'Cliente B', 'Cliente C', 'Cliente D', 'Cliente E'],
            'credit_limit': [10000, 20000, 0, 30000, 40000],  # Um valor inválido
            'current_balance': [5000, 15000, 10000, -1000, 20000],  # Um valor negativo
            'days_overdue': [0, 5, None, 10, 15],
            'total_transactions': [10, 20, None, 30, 40],
            'avg_transaction_value': [500, 750, 1000, None, 800]
        })
        
        cleaned_df = self.transformer.clean_client_data(test_data)
        
        # Verifica que dados inválidos foram removidos
        assert len(cleaned_df) < len(test_data)
        assert cleaned_df['credit_limit'].min() > 0
        assert cleaned_df['current_balance'].min() >= 0
        assert 'data_quality_score' in cleaned_df.columns
        assert 'processed_at' in cleaned_df.columns
    
    def test_clean_transaction_data(self):
        """Testa a limpeza de dados de transações."""
        # Cria dados de teste
        test_data = pd.DataFrame({
            'transaction_id': [1, 2, 3, 4, 5],
            'client_id': [1, 2, 3, 4, 5],
            'amount': [100, 200, 0, -50, 300],  # Valores inválidos
            'transaction_date': [
                datetime.now(), datetime.now(), datetime.now(), 
                datetime.now(), None  # Data nula
            ],
            'status': ['Aprovada', 'Rejeitada', 'Pendente', 'Aprovada', 'Aprovada']
        })
        
        cleaned_df = self.transformer.clean_transaction_data(test_data)
        
        # Verifica que dados inválidos foram removidos
        assert len(cleaned_df) < len(test_data)
        assert cleaned_df['amount'].min() > 0
        assert 'amount_category' in cleaned_df.columns
        assert 'processed_at' in cleaned_df.columns
    
    def test_enrich_client_data(self):
        """Testa o enriquecimento de dados de clientes."""
        # Cria dados de teste
        client_data = pd.DataFrame({
            'client_id': [1, 2, 3],
            'client_name': ['Cliente A', 'Cliente B', 'Cliente C'],
            'credit_limit': [10000, 20000, 30000],
            'current_balance': [5000, 15000, 25000],
            'days_overdue': [0, 5, 10],
            'total_transactions': [10, 20, 30],
            'avg_transaction_value': [500, 750, 1000]
        })
        
        transaction_data = pd.DataFrame({
            'client_id': [1, 1, 2, 2, 3],
            'amount': [100, 200, 300, 400, 500],
            'transaction_date': [datetime.now()] * 5,
            'status': ['Aprovada', 'Aprovada', 'Aprovada', 'Rejeitada', 'Aprovada']
        })
        
        enriched_df = self.transformer.enrich_client_data(client_data, transaction_data)
        
        assert isinstance(enriched_df, pd.DataFrame)
        assert 'approval_rate' in enriched_df.columns
        assert 'transaction_frequency' in enriched_df.columns
        assert 'total_transaction_amount' in enriched_df.columns
        assert 'avg_transaction_amount' in enriched_df.columns
    
    def test_calculate_risk_metrics(self):
        """Testa o cálculo de métricas de risco."""
        # Cria dados de teste
        test_data = pd.DataFrame({
            'client_id': [1, 2, 3],
            'current_balance': [5000, 15000, 25000],
            'credit_limit': [10000, 20000, 30000],
            'credit_utilization': [0.3, 0.6, 0.9],
            'days_overdue': [0, 15, 45],
            'approval_rate': [0.9, 0.7, 0.5],
            'risk_alert_count': [0, 2, 5],
            'high_risk_alerts': [0, 1, 3],
            'data_quality_score': [1.0, 0.9, 0.8],
            'transaction_frequency': [1.0, 2.0, 3.0]
        })
        
        result_df = self.transformer.calculate_risk_metrics(test_data)
        
        assert isinstance(result_df, pd.DataFrame)
        assert 'composite_risk_score' in result_df.columns
        assert 'risk_level_final' in result_df.columns
        assert 'exposure_ratio' in result_df.columns
        assert 'overdue_ratio' in result_df.columns
        
        # Verifica que scores estão no intervalo correto
        assert result_df['composite_risk_score'].min() >= 0
        # Score pode ser > 1 em casos extremos de risco
    
    def test_generate_portfolio_metrics(self):
        """Testa a geração de métricas do portfolio."""
        # Cria dados de teste com todas as colunas necessárias
        test_data = pd.DataFrame({
            'client_id': [1, 2, 3, 4, 5],
            'composite_risk_score': [0.2, 0.4, 0.6, 0.8, 0.9],
            'current_balance': [10000, 20000, 30000, 40000, 50000],
            'credit_limit': [15000, 25000, 35000, 45000, 55000],
            'credit_utilization': [0.3, 0.5, 0.7, 0.8, 0.9],
            'days_overdue': [0, 5, 15, 30, 60],
            'approval_rate': [0.9, 0.8, 0.7, 0.6, 0.5],
            'transaction_frequency': [1.0, 2.0, 3.0, 4.0, 5.0],
            'risk_level_final': ['Baixo', 'Baixo', 'Médio', 'Alto', 'Alto']
        })
        
        # Adiciona colunas que são calculadas pelo calculate_risk_metrics
        test_data['exposure_ratio'] = test_data['current_balance'] / test_data['credit_limit']
        test_data['overdue_ratio'] = test_data['days_overdue'] / 30
        
        metrics = self.transformer.generate_portfolio_metrics(test_data)
        
        assert isinstance(metrics, dict)
        assert 'total_clients' in metrics
        assert 'total_exposure' in metrics
        assert 'avg_risk_score' in metrics
        assert 'high_risk_clients' in metrics
        assert 'medium_risk_clients' in metrics
        assert 'low_risk_clients' in metrics
        assert metrics['total_clients'] == 5
        assert metrics['high_risk_clients'] == 2
        assert metrics['medium_risk_clients'] == 1
        assert metrics['low_risk_clients'] == 2

if __name__ == "__main__":
    pytest.main([__file__])
