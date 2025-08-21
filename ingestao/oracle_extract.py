#!/usr/bin/env python3
"""
Script de extração de dados Oracle para análise de riscos.
Simula a extração de dados de clientes e transações de um banco Oracle.
"""

import pandas as pd
import numpy as np
try:
    import oracledb as cx_Oracle
except ImportError:
    # Fallback para cx_Oracle se oracledb não estiver disponível
    try:
        import cx_Oracle
    except ImportError:
        # Se nenhum dos dois estiver disponível, usamos uma simulação
        cx_Oracle = None
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import os
from pathlib import Path

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class OracleExtractor:
    """Classe para extração de dados Oracle relacionados a riscos."""
    
    def __init__(self, connection_string: Optional[str] = None):
        """
        Inicializa o extrator Oracle.
        
        Args:
            connection_string: String de conexão Oracle (opcional para simulação)
        """
        self.connection_string = connection_string
        self.output_dir = Path("data/raw/oracle")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.oracle_available = cx_Oracle is not None
        if not self.oracle_available:
            logger.warning("Oracle driver não disponível. Usando simulação de dados.")
        
    def _simulate_oracle_connection(self) -> bool:
        """Simula conexão com Oracle para desenvolvimento local."""
        try:
            # Em produção, aqui seria a conexão real
            # connection = cx_Oracle.connect(self.connection_string)
            logger.info("Conexão Oracle simulada com sucesso")
            return True
        except Exception as e:
            logger.error(f"Erro na conexão Oracle: {e}")
            return False
    
    def generate_client_data(self, num_clients: int = 1000) -> pd.DataFrame:
        """
        Gera dados simulados de clientes para análise de riscos.
        
        Args:
            num_clients: Número de clientes a serem gerados
            
        Returns:
            DataFrame com dados dos clientes
        """
        logger.info(f"Gerando dados para {num_clients} clientes...")
        
        # Dados simulados de clientes
        np.random.seed(42)  # Para reprodutibilidade
        
        client_data = {
            'client_id': range(1, num_clients + 1),
            'client_name': [f'Cliente_{i:04d}' for i in range(1, num_clients + 1)],
            'segment': np.random.choice(['PJ', 'PF'], num_clients, p=[0.7, 0.3]),
            'risk_category': np.random.choice(['Baixo', 'Médio', 'Alto'], num_clients, p=[0.5, 0.3, 0.2]),
            'credit_limit': np.random.uniform(10000, 1000000, num_clients),
            'current_balance': np.random.uniform(0, 500000, num_clients),
            'days_overdue': np.random.poisson(5, num_clients),
            'total_transactions': np.random.poisson(50, num_clients),
            'avg_transaction_value': np.random.uniform(100, 10000, num_clients),
            'last_transaction_date': [
                datetime.now() - timedelta(days=np.random.randint(0, 365))
                for _ in range(num_clients)
            ],
            'registration_date': [
                datetime.now() - timedelta(days=np.random.randint(365, 3650))
                for _ in range(num_clients)
            ],
            'status': np.random.choice(['Ativo', 'Inativo', 'Bloqueado'], num_clients, p=[0.8, 0.15, 0.05])
        }
        
        df = pd.DataFrame(client_data)
        
        # Calcula métricas de risco
        df['credit_utilization'] = df['current_balance'] / df['credit_limit']
        df['risk_score'] = (
            df['credit_utilization'] * 0.3 +
            (df['days_overdue'] / 30) * 0.4 +
            (1 - df['total_transactions'] / 100) * 0.3
        )
        
        logger.info(f"Dados de {len(df)} clientes gerados com sucesso")
        return df
    
    def generate_transaction_data(self, num_transactions: int = 10000) -> pd.DataFrame:
        """
        Gera dados simulados de transações.
        
        Args:
            num_transactions: Número de transações a serem geradas
            
        Returns:
            DataFrame com dados das transações
        """
        logger.info(f"Gerando dados para {num_transactions} transações...")
        
        np.random.seed(42)
        
        # Gera clientes para referência
        client_ids = list(range(1, 1001))
        
        transaction_data = {
            'transaction_id': range(1, num_transactions + 1),
            'client_id': np.random.choice(client_ids, num_transactions),
            'transaction_date': [
                datetime.now() - timedelta(days=np.random.randint(0, 365))
                for _ in range(num_transactions)
            ],
            'transaction_type': np.random.choice(
                ['Pagamento', 'Compra', 'Transferência', 'Saque'], 
                num_transactions, 
                p=[0.4, 0.3, 0.2, 0.1]
            ),
            'amount': np.random.uniform(10, 50000, num_transactions),
            'status': np.random.choice(['Aprovada', 'Rejeitada', 'Pendente'], num_transactions, p=[0.85, 0.1, 0.05]),
            'merchant_category': np.random.choice([
                'Alimentação', 'Transporte', 'Varejo', 'Serviços', 'Educação', 'Saúde'
            ], num_transactions),
            'risk_flag': np.random.choice([True, False], num_transactions, p=[0.1, 0.9])
        }
        
        df = pd.DataFrame(transaction_data)
        
        # Adiciona timestamps
        df['created_at'] = datetime.now()
        df['updated_at'] = datetime.now()
        
        logger.info(f"Dados de {len(df)} transações gerados com sucesso")
        return df
    
    def extract_client_risk_data(self) -> pd.DataFrame:
        """
        Extrai dados de risco dos clientes do Oracle.
        
        Returns:
            DataFrame com dados de risco dos clientes
        """
        logger.info("Iniciando extração de dados de risco dos clientes...")
        
        if not self._simulate_oracle_connection():
            raise ConnectionError("Não foi possível conectar ao Oracle")
        
        # Em produção, aqui seria a query real:
        # query = """
        #     SELECT 
        #         c.client_id,
        #         c.client_name,
        #         c.segment,
        #         c.credit_limit,
        #         c.current_balance,
        #         c.days_overdue,
        #         COUNT(t.transaction_id) as total_transactions,
        #         AVG(t.amount) as avg_transaction_value,
        #         MAX(t.transaction_date) as last_transaction_date,
        #         c.registration_date,
        #         c.status
        #     FROM clients c
        #     LEFT JOIN transactions t ON c.client_id = t.client_id
        #     WHERE c.status = 'Ativo'
        #     GROUP BY c.client_id, c.client_name, c.segment, c.credit_limit,
        #              c.current_balance, c.days_overdue, c.registration_date, c.status
        # """
        
        # Para simulação, gera dados fictícios
        df = self.generate_client_data()
        
        # Salva os dados extraídos
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = self.output_dir / f"client_risk_data_{timestamp}.parquet"
        df.to_parquet(output_file, index=False)
        
        logger.info(f"Dados de risco dos clientes salvos em: {output_file}")
        return df
    
    def extract_transaction_data(self, days_back: int = 30) -> pd.DataFrame:
        """
        Extrai dados de transações do Oracle.
        
        Args:
            days_back: Número de dias para trás para extrair dados
            
        Returns:
            DataFrame com dados das transações
        """
        logger.info(f"Iniciando extração de dados de transações dos últimos {days_back} dias...")
        
        if not self._simulate_oracle_connection():
            raise ConnectionError("Não foi possível conectar ao Oracle")
        
        # Em produção, aqui seria a query real:
        # query = """
        #     SELECT 
        #         t.transaction_id,
        #         t.client_id,
        #         t.transaction_date,
        #         t.transaction_type,
        #         t.amount,
        #         t.status,
        #         t.merchant_category,
        #         t.risk_flag,
        #         t.created_at,
        #         t.updated_at
        #     FROM transactions t
        #     WHERE t.transaction_date >= SYSDATE - :days_back
        #     ORDER BY t.transaction_date DESC
        # """
        
        # Para simulação, gera dados fictícios
        df = self.generate_transaction_data()
        
        # Filtra por data (simulação)
        cutoff_date = datetime.now() - timedelta(days=days_back)
        df = df[df['transaction_date'] >= cutoff_date]
        
        # Salva os dados extraídos
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = self.output_dir / f"transaction_data_{timestamp}.parquet"
        df.to_parquet(output_file, index=False)
        
        logger.info(f"Dados de transações salvos em: {output_file}")
        return df
    
    def extract_risk_metrics(self) -> Dict:
        """
        Extrai métricas agregadas de risco.
        
        Returns:
            Dicionário com métricas de risco
        """
        logger.info("Extraindo métricas agregadas de risco...")
        
        # Extrai dados de clientes e transações
        client_df = self.extract_client_risk_data()
        transaction_df = self.extract_transaction_data()
        
        # Calcula métricas agregadas
        metrics = {
            'extraction_date': datetime.now().isoformat(),
            'total_clients': len(client_df),
            'active_clients': len(client_df[client_df['status'] == 'Ativo']),
            'high_risk_clients': len(client_df[client_df['risk_category'] == 'Alto']),
            'total_exposure': client_df['current_balance'].sum(),
            'avg_credit_utilization': client_df['credit_utilization'].mean(),
            'avg_risk_score': client_df['risk_score'].mean(),
            'total_transactions': len(transaction_df),
            'avg_transaction_value': transaction_df['amount'].mean(),
            'risk_transactions': len(transaction_df[transaction_df['risk_flag'] == True]),
            'overdue_clients': len(client_df[client_df['days_overdue'] > 0])
        }
        
        # Salva métricas
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = self.output_dir / f"risk_metrics_{timestamp}.json"
        
        with open(output_file, 'w') as f:
            json.dump(metrics, f, indent=2, default=str)
        
        logger.info(f"Métricas de risco salvas em: {output_file}")
        return metrics
    
    def extract_all_data(self, num_clients: int = 1000, num_transactions: int = 10000, days_back: int = 30) -> Dict:
        """
        Extrai todos os dados Oracle de uma vez.
        
        Args:
            num_clients: Número de clientes para gerar
            num_transactions: Número de transações para gerar
            days_back: Dias para trás para dados históricos
            
        Returns:
            Dicionário com todos os dados extraídos
        """
        logger.info("Iniciando extração completa de dados Oracle...")
        
        try:
            # Extrai dados de clientes
            client_data = self.generate_client_data(num_clients)
            
            # Extrai dados de transações
            transaction_data = self.generate_transaction_data(num_transactions)
            
            # Extrai métricas agregadas
            metrics = self.extract_risk_metrics()
            
            # Salva dados consolidados
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # Salva dados de clientes
            client_file = self.output_dir / f"clients_{timestamp}.parquet"
            client_data.to_parquet(client_file, index=False)
            
            # Salva dados de transações
            transaction_file = self.output_dir / f"transactions_{timestamp}.parquet"
            transaction_data.to_parquet(transaction_file, index=False)
            
            # Salva métricas
            metrics_file = self.output_dir / f"metrics_{timestamp}.json"
            with open(metrics_file, 'w') as f:
                json.dump(metrics, f, indent=2, default=str)
            
            result = {
                'num_clients': len(client_data),
                'num_transactions': len(transaction_data),
                'client_file': str(client_file),
                'transaction_file': str(transaction_file),
                'metrics_file': str(metrics_file),
                'metrics': metrics
            }
            
            logger.info("Extração completa de dados Oracle concluída com sucesso")
            return result
            
        except Exception as e:
            logger.error(f"Erro na extração completa: {e}")
            raise

def main():
    """Função principal para execução do script."""
    try:
        logger.info("Iniciando extração de dados Oracle...")
        
        # Inicializa o extrator
        extractor = OracleExtractor()
        
        # Extrai dados de clientes
        client_data = extractor.extract_client_risk_data()
        logger.info(f"Extraídos dados de {len(client_data)} clientes")
        
        # Extrai dados de transações
        transaction_data = extractor.extract_transaction_data()
        logger.info(f"Extraídos dados de {len(transaction_data)} transações")
        
        # Extrai métricas agregadas
        metrics = extractor.extract_risk_metrics()
        logger.info("Métricas de risco extraídas com sucesso")
        
        logger.info("Extração Oracle concluída com sucesso!")
        
    except Exception as e:
        logger.error(f"Erro durante a extração Oracle: {e}")
        raise

if __name__ == "__main__":
    main()
