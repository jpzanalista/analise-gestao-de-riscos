#!/usr/bin/env python3
"""
Script de extração de logs para análise de riscos.
Processa logs de aplicação para identificar padrões de risco e anomalias.
"""

import pandas as pd
import json
import logging
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from pathlib import Path
import numpy as np

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class LogExtractor:
    """Classe para extração e análise de logs relacionados a riscos."""
    
    def __init__(self):
        """Inicializa o extrator de logs."""
        self.output_dir = Path("data/raw/logs")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Padrões de regex para diferentes tipos de logs
        self.log_patterns = {
            'transaction': r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) \[TRANSACTION\] Client:(\d+) Amount:(\d+\.?\d*) Status:(\w+)',
            'security': r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) \[SECURITY\] Event:(\w+) User:(\w+) IP:(\d+\.\d+\.\d+\.\d+)',
            'error': r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) \[ERROR\] Module:(\w+) Message:(.+)',
            'risk_alert': r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) \[RISK_ALERT\] Client:(\d+) Risk_Level:(\w+) Score:(\d+)'
        }
    
    def generate_sample_logs(self, num_entries: int = 1000) -> List[str]:
        """
        Gera logs de exemplo para desenvolvimento local.
        
        Args:
            num_entries: Número de entradas de log a serem geradas
            
        Returns:
            Lista de strings de log
        """
        logger.info(f"Gerando {num_entries} entradas de log de exemplo...")
        
        np.random.seed(42)
        logs = []
        
        # Tipos de eventos
        transaction_types = ['PAGAMENTO', 'COMPRA', 'TRANSFERENCIA', 'SAQUE']
        security_events = ['LOGIN', 'LOGOUT', 'FAILED_LOGIN', 'SUSPICIOUS_ACTIVITY']
        error_modules = ['PAYMENT_GATEWAY', 'RISK_ENGINE', 'AUTH_SERVICE', 'DATABASE']
        risk_levels = ['BAIXO', 'MEDIO', 'ALTO', 'CRITICO']
        
        base_time = datetime.now() - timedelta(days=7)
        
        for i in range(num_entries):
            timestamp = base_time + timedelta(
                seconds=np.random.randint(0, 7 * 24 * 3600)
            )
            
            # Escolhe tipo de log baseado em probabilidades
            log_type = np.random.choice(
                ['transaction', 'security', 'error', 'risk_alert'],
                p=[0.6, 0.2, 0.15, 0.05]
            )
            
            if log_type == 'transaction':
                client_id = np.random.randint(1, 1001)
                amount = round(np.random.uniform(10, 50000), 2)
                status = np.random.choice(['APROVADA', 'REJEITADA', 'PENDENTE'], p=[0.85, 0.1, 0.05])
                transaction_type = np.random.choice(transaction_types)
                
                log_entry = f"{timestamp.strftime('%Y-%m-%d %H:%M:%S')} [TRANSACTION] Client:{client_id} Type:{transaction_type} Amount:{amount} Status:{status}"
                
            elif log_type == 'security':
                event = np.random.choice(security_events)
                user = f"user_{np.random.randint(1000, 9999)}"
                ip = f"{np.random.randint(1, 255)}.{np.random.randint(1, 255)}.{np.random.randint(1, 255)}.{np.random.randint(1, 255)}"
                
                log_entry = f"{timestamp.strftime('%Y-%m-%d %H:%M:%S')} [SECURITY] Event:{event} User:{user} IP:{ip}"
                
            elif log_type == 'error':
                module = np.random.choice(error_modules)
                error_messages = [
                    "Connection timeout",
                    "Invalid credentials",
                    "Database connection failed",
                    "Risk score calculation error",
                    "Transaction validation failed"
                ]
                message = np.random.choice(error_messages)
                
                log_entry = f"{timestamp.strftime('%Y-%m-%d %H:%M:%S')} [ERROR] Module:{module} Message:{message}"
                
            elif log_type == 'risk_alert':
                client_id = np.random.randint(1, 1001)
                risk_level = np.random.choice(risk_levels)
                score = np.random.randint(100, 1000)
                
                log_entry = f"{timestamp.strftime('%Y-%m-%d %H:%M:%S')} [RISK_ALERT] Client:{client_id} Risk_Level:{risk_level} Score:{score}"
            
            logs.append(log_entry)
        
        # Ordena por timestamp
        logs.sort()
        logger.info(f"Logs de exemplo gerados: {len(logs)} entradas")
        return logs
    
    def parse_log_entry(self, log_entry: str) -> Optional[Dict]:
        """
        Faz o parse de uma entrada de log.
        
        Args:
            log_entry: String da entrada de log
            
        Returns:
            Dicionário com dados parseados ou None se não conseguir fazer parse
        """
        for log_type, pattern in self.log_patterns.items():
            match = re.match(pattern, log_entry)
            if match:
                groups = match.groups()
                
                if log_type == 'transaction':
                    return {
                        'timestamp': datetime.strptime(groups[0], '%Y-%m-%d %H:%M:%S'),
                        'log_type': log_type,
                        'client_id': int(groups[1]),
                        'amount': float(groups[2]),
                        'status': groups[3],
                        'raw_log': log_entry
                    }
                
                elif log_type == 'security':
                    return {
                        'timestamp': datetime.strptime(groups[0], '%Y-%m-%d %H:%M:%S'),
                        'log_type': log_type,
                        'event': groups[1],
                        'user': groups[2],
                        'ip_address': groups[3],
                        'raw_log': log_entry
                    }
                
                elif log_type == 'error':
                    return {
                        'timestamp': datetime.strptime(groups[0], '%Y-%m-%d %H:%M:%S'),
                        'log_type': log_type,
                        'module': groups[1],
                        'message': groups[2],
                        'raw_log': log_entry
                    }
                
                elif log_type == 'risk_alert':
                    return {
                        'timestamp': datetime.strptime(groups[0], '%Y-%m-%d %H:%M:%S'),
                        'log_type': log_type,
                        'client_id': int(groups[1]),
                        'risk_level': groups[2],
                        'risk_score': int(groups[3]),
                        'raw_log': log_entry
                    }
        
        return None
    
    def extract_transaction_logs(self, logs: List[str]) -> pd.DataFrame:
        """
        Extrai e processa logs de transações.
        
        Args:
            logs: Lista de entradas de log
            
        Returns:
            DataFrame com logs de transações processados
        """
        logger.info("Processando logs de transações...")
        
        transaction_logs = []
        
        for log_entry in logs:
            parsed = self.parse_log_entry(log_entry)
            if parsed and parsed['log_type'] == 'transaction':
                transaction_logs.append(parsed)
        
        if transaction_logs:
            df = pd.DataFrame(transaction_logs)
            
            # Adiciona métricas derivadas
            df['hour'] = df['timestamp'].dt.hour
            df['day_of_week'] = df['timestamp'].dt.day_name()
            df['is_high_value'] = df['amount'] > 10000
            df['is_weekend'] = df['timestamp'].dt.weekday >= 5
            
            logger.info(f"Logs de transação processados: {len(df)} registros")
            return df
        else:
            logger.warning("Nenhum log de transação encontrado")
            return pd.DataFrame()
    
    def extract_security_logs(self, logs: List[str]) -> pd.DataFrame:
        """
        Extrai e processa logs de segurança.
        
        Args:
            logs: Lista de entradas de log
            
        Returns:
            DataFrame com logs de segurança processados
        """
        logger.info("Processando logs de segurança...")
        
        security_logs = []
        
        for log_entry in logs:
            parsed = self.parse_log_entry(log_entry)
            if parsed and parsed['log_type'] == 'security':
                security_logs.append(parsed)
        
        if security_logs:
            df = pd.DataFrame(security_logs)
            
            # Adiciona métricas derivadas
            df['hour'] = df['timestamp'].dt.hour
            df['day_of_week'] = df['timestamp'].dt.day_name()
            df['is_suspicious'] = df['event'].isin(['FAILED_LOGIN', 'SUSPICIOUS_ACTIVITY'])
            
            logger.info(f"Logs de segurança processados: {len(df)} registros")
            return df
        else:
            logger.warning("Nenhum log de segurança encontrado")
            return pd.DataFrame()
    
    def extract_error_logs(self, logs: List[str]) -> pd.DataFrame:
        """
        Extrai e processa logs de erro.
        
        Args:
            logs: Lista de entradas de log
            
        Returns:
            DataFrame com logs de erro processados
        """
        logger.info("Processando logs de erro...")
        
        error_logs = []
        
        for log_entry in logs:
            parsed = self.parse_log_entry(log_entry)
            if parsed and parsed['log_type'] == 'error':
                error_logs.append(parsed)
        
        if error_logs:
            df = pd.DataFrame(error_logs)
            
            # Adiciona métricas derivadas
            df['hour'] = df['timestamp'].dt.hour
            df['day_of_week'] = df['timestamp'].dt.day_name()
            df['is_critical'] = df['module'].isin(['RISK_ENGINE', 'PAYMENT_GATEWAY'])
            
            logger.info(f"Logs de erro processados: {len(df)} registros")
            return df
        else:
            logger.warning("Nenhum log de erro encontrado")
            return pd.DataFrame()
    
    def extract_risk_alerts(self, logs: List[str]) -> pd.DataFrame:
        """
        Extrai e processa alertas de risco.
        
        Args:
            logs: Lista de entradas de log
            
        Returns:
            DataFrame com alertas de risco processados
        """
        logger.info("Processando alertas de risco...")
        
        risk_alerts = []
        
        for log_entry in logs:
            parsed = self.parse_log_entry(log_entry)
            if parsed and parsed['log_type'] == 'risk_alert':
                risk_alerts.append(parsed)
        
        if risk_alerts:
            df = pd.DataFrame(risk_alerts)
            
            # Adiciona métricas derivadas
            df['hour'] = df['timestamp'].dt.hour
            df['day_of_week'] = df['timestamp'].dt.day_name()
            df['is_high_risk'] = df['risk_level'].isin(['ALTO', 'CRITICO'])
            
            logger.info(f"Alertas de risco processados: {len(df)} registros")
            return df
        else:
            logger.warning("Nenhum alerta de risco encontrado")
            return pd.DataFrame()
    
    def calculate_log_metrics(self, logs: List[str]) -> Dict:
        """
        Calcula métricas agregadas dos logs.
        
        Args:
            logs: Lista de entradas de log
            
        Returns:
            Dicionário com métricas calculadas
        """
        logger.info("Calculando métricas dos logs...")
        
        # Processa diferentes tipos de logs
        transaction_df = self.extract_transaction_logs(logs)
        security_df = self.extract_security_logs(logs)
        error_df = self.extract_error_logs(logs)
        risk_df = self.extract_risk_alerts(logs)
        
        # Calcula métricas
        metrics = {
            'extraction_date': datetime.now().isoformat(),
            'total_log_entries': len(logs),
            'transaction_logs': len(transaction_df),
            'security_logs': len(security_df),
            'error_logs': len(error_df),
            'risk_alerts': len(risk_df),
        }
        
        # Métricas de transações
        if not transaction_df.empty:
            metrics.update({
                'total_transaction_value': transaction_df['amount'].sum(),
                'avg_transaction_value': transaction_df['amount'].mean(),
                'high_value_transactions': len(transaction_df[transaction_df['is_high_value']]),
                'rejected_transactions': len(transaction_df[transaction_df['status'] == 'REJEITADA']),
                'weekend_transactions': len(transaction_df[transaction_df['is_weekend']])
            })
        
        # Métricas de segurança
        if not security_df.empty:
            metrics.update({
                'suspicious_events': len(security_df[security_df['is_suspicious']]),
                'failed_logins': len(security_df[security_df['event'] == 'FAILED_LOGIN']),
                'unique_users': security_df['user'].nunique(),
                'unique_ips': security_df['ip_address'].nunique()
            })
        
        # Métricas de erro
        if not error_df.empty:
            metrics.update({
                'critical_errors': len(error_df[error_df['is_critical']]),
                'error_by_module': error_df['module'].value_counts().to_dict()
            })
        
        # Métricas de risco
        if not risk_df.empty:
            metrics.update({
                'high_risk_alerts': len(risk_df[risk_df['is_high_risk']]),
                'avg_risk_score': risk_df['risk_score'].mean(),
                'risk_by_level': risk_df['risk_level'].value_counts().to_dict()
            })
        
        return metrics
    
    def extract_all_logs(self, log_file_path: Optional[str] = None) -> Dict[str, pd.DataFrame]:
        """
        Extrai e processa todos os tipos de logs.
        
        Args:
            log_file_path: Caminho para arquivo de log (opcional)
            
        Returns:
            Dicionário com todos os DataFrames processados
        """
        logger.info("Iniciando extração completa de logs...")
        
        # Carrega logs (simula ou lê arquivo)
        if log_file_path and Path(log_file_path).exists():
            with open(log_file_path, 'r') as f:
                logs = f.readlines()
            logs = [log.strip() for log in logs if log.strip()]
        else:
            logs = self.generate_sample_logs()
        
        results = {}
        
        try:
            # Processa diferentes tipos de logs
            results['transaction_logs'] = self.extract_transaction_logs(logs)
            results['security_logs'] = self.extract_security_logs(logs)
            results['error_logs'] = self.extract_error_logs(logs)
            results['risk_alerts'] = self.extract_risk_alerts(logs)
            
            # Calcula métricas
            metrics = self.calculate_log_metrics(logs)
            results['metrics'] = metrics
            
            # Salva todos os dados
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            for data_type, df in results.items():
                if isinstance(df, pd.DataFrame) and not df.empty:
                    output_file = self.output_dir / f"{data_type}_{timestamp}.parquet"
                    df.to_parquet(output_file, index=False)
                    logger.info(f"Logs de {data_type} salvos em: {output_file}")
            
            # Salva métricas
            metrics_file = self.output_dir / f"log_metrics_{timestamp}.json"
            with open(metrics_file, 'w') as f:
                json.dump(metrics, f, indent=2, default=str)
            
            logger.info(f"Métricas de logs salvas em: {metrics_file}")
            
        except Exception as e:
            logger.error(f"Erro durante processamento de logs: {e}")
            raise
        
        return results

def main():
    """Função principal para execução do script."""
    try:
        logger.info("Iniciando extração de logs...")
        
        # Inicializa o extrator
        extractor = LogExtractor()
        
        # Extrai todos os logs
        results = extractor.extract_all_logs()
        
        # Log dos resultados
        for data_type, data in results.items():
            if isinstance(data, pd.DataFrame):
                logger.info(f"Extraídos {len(data)} registros de {data_type}")
            elif isinstance(data, dict):
                logger.info(f"Métricas calculadas para {data_type}")
        
        logger.info("Extração de logs concluída com sucesso!")
        
    except Exception as e:
        logger.error(f"Erro durante a extração de logs: {e}")
        raise

if __name__ == "__main__":
    main()
