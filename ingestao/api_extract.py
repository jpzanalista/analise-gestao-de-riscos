#!/usr/bin/env python3
"""
Script de extração de dados de API externa para análise de riscos.
Consome APIs públicas para obter dados de mercado e indicadores econômicos.
"""

import requests
import pandas as pd
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import time
from pathlib import Path
import os

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class APIExtractor:
    """Classe para extração de dados de APIs externas relacionadas a riscos."""
    
    def __init__(self):
        """Inicializa o extrator de APIs."""
        self.output_dir = Path("data/raw/api")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'RiskDataPipeline/1.0'
        })
    
    def get_exchange_rates(self, base_currency: str = "USD", target_currencies: List[str] = None) -> pd.DataFrame:
        """
        Obtém taxas de câmbio da API pública.
        
        Args:
            base_currency: Moeda base
            target_currencies: Lista de moedas alvo
            
        Returns:
            DataFrame com taxas de câmbio
        """
        if target_currencies is None:
            target_currencies = ["BRL", "EUR", "GBP", "JPY", "CAD"]
        
        logger.info(f"Obtendo taxas de câmbio para {base_currency}...")
        
        try:
            # API gratuita de taxas de câmbio
            url = f"https://api.exchangerate-api.com/v4/latest/{base_currency}"
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            # Processa os dados
            rates_data = []
            for currency, rate in data['rates'].items():
                if currency in target_currencies:
                    rates_data.append({
                        'base_currency': base_currency,
                        'target_currency': currency,
                        'exchange_rate': rate,
                        'timestamp': datetime.fromtimestamp(data.get('time_last_updated_unix', datetime.now().timestamp())),
                        'extraction_date': datetime.now()
                    })
            
            df = pd.DataFrame(rates_data)
            logger.info(f"Taxas de câmbio obtidas para {len(df)} moedas")
            return df
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Erro ao obter taxas de câmbio: {e}")
            # Retorna dados simulados em caso de erro
            return self._simulate_exchange_rates(base_currency, target_currencies)
    
    def _simulate_exchange_rates(self, base_currency: str, target_currencies: List[str]) -> pd.DataFrame:
        """Simula dados de taxas de câmbio para desenvolvimento local."""
        import numpy as np
        
        np.random.seed(42)
        
        rates_data = []
        base_rates = {
            "BRL": 5.2,
            "EUR": 0.85,
            "GBP": 0.73,
            "JPY": 110.0,
            "CAD": 1.25
        }
        
        for currency in target_currencies:
            # Adiciona variação aleatória
            variation = np.random.uniform(-0.05, 0.05)
            rate = base_rates.get(currency, 1.0) * (1 + variation)
            
            rates_data.append({
                'base_currency': base_currency,
                'target_currency': currency,
                'exchange_rate': round(rate, 4),
                'timestamp': datetime.now(),
                'extraction_date': datetime.now()
            })
        
        df = pd.DataFrame(rates_data)
        logger.info(f"Dados simulados de taxas de câmbio gerados para {len(df)} moedas")
        return df
    
    def get_market_indicators(self) -> pd.DataFrame:
        """
        Obtém indicadores de mercado (simulado).
        
        Returns:
            DataFrame com indicadores de mercado
        """
        logger.info("Obtendo indicadores de mercado...")
        
        try:
            # Em produção, aqui seria uma API real de indicadores
            # Por exemplo: API do Banco Central, Yahoo Finance, etc.
            
            # Simula dados de indicadores
            indicators_data = {
                'indicator_name': [
                    'Selic', 'IPCA', 'IGP-M', 'CDI', 'Dólar', 'Ibovespa',
                    'Risco Brasil', 'Spread Bancário', 'Inadimplência'
                ],
                'current_value': [13.75, 0.47, 0.32, 13.65, 5.23, 125000, 150, 2.5, 3.2],
                'previous_value': [13.75, 0.45, 0.30, 13.65, 5.20, 124500, 148, 2.4, 3.1],
                'variation': [0.0, 0.02, 0.02, 0.0, 0.03, 500, 2, 0.1, 0.1],
                'variation_percent': [0.0, 4.44, 6.67, 0.0, 0.58, 0.40, 1.35, 4.17, 3.23],
                'date': [datetime.now()] * 9,
                'extraction_date': [datetime.now()] * 9
            }
            
            df = pd.DataFrame(indicators_data)
            logger.info(f"Indicadores de mercado obtidos: {len(df)} indicadores")
            return df
            
        except Exception as e:
            logger.error(f"Erro ao obter indicadores de mercado: {e}")
            return pd.DataFrame()
    
    def get_credit_risk_data(self) -> pd.DataFrame:
        """
        Obtém dados de risco de crédito (simulado).
        
        Returns:
            DataFrame com dados de risco de crédito
        """
        logger.info("Obtendo dados de risco de crédito...")
        
        import numpy as np
        
        np.random.seed(42)
        
        # Simula dados de risco de crédito por setor
        sectors = ['Varejo', 'Indústria', 'Serviços', 'Agropecuária', 'Construção']
        
        risk_data = []
        for sector in sectors:
            for _ in range(20):  # 20 empresas por setor
                risk_data.append({
                    'sector': sector,
                    'company_name': f"Empresa_{sector}_{np.random.randint(1000, 9999)}",
                    'credit_rating': np.random.choice(['AAA', 'AA', 'A', 'BBB', 'BB', 'B'], p=[0.1, 0.2, 0.3, 0.25, 0.1, 0.05]),
                    'default_probability': np.random.uniform(0.001, 0.15),
                    'credit_limit': np.random.uniform(100000, 5000000),
                    'current_exposure': np.random.uniform(0, 3000000),
                    'days_overdue': np.random.poisson(3),
                    'risk_score': np.random.uniform(100, 900),
                    'last_update': datetime.now() - timedelta(days=np.random.randint(0, 30)),
                    'extraction_date': datetime.now()
                })
        
        df = pd.DataFrame(risk_data)
        logger.info(f"Dados de risco de crédito obtidos: {len(df)} registros")
        return df
    
    def get_economic_news(self) -> pd.DataFrame:
        """
        Obtém notícias econômicas relevantes (simulado).
        
        Returns:
            DataFrame com notícias econômicas
        """
        logger.info("Obtendo notícias econômicas...")
        
        # Simula notícias econômicas
        news_data = [
            {
                'title': 'Banco Central mantém Selic em 13,75%',
                'summary': 'Comitê de Política Monetária mantém taxa básica de juros inalterada',
                'sentiment': 'Neutro',
                'impact_level': 'Alto',
                'source': 'Banco Central',
                'published_date': datetime.now() - timedelta(hours=2),
                'extraction_date': datetime.now()
            },
            {
                'title': 'IPCA registra inflação de 0,47% em novembro',
                'summary': 'Índice de Preços ao Consumidor Amplo fica abaixo das expectativas',
                'sentiment': 'Positivo',
                'impact_level': 'Médio',
                'source': 'IBGE',
                'published_date': datetime.now() - timedelta(hours=6),
                'extraction_date': datetime.now()
            },
            {
                'title': 'Dólar opera em alta frente ao real',
                'summary': 'Moeda americana registra valorização de 0,58%',
                'sentiment': 'Negativo',
                'impact_level': 'Médio',
                'source': 'Reuters',
                'published_date': datetime.now() - timedelta(hours=1),
                'extraction_date': datetime.now()
            }
        ]
        
        df = pd.DataFrame(news_data)
        logger.info(f"Notícias econômicas obtidas: {len(df)} notícias")
        return df
    
    def extract_all_market_data(self) -> Dict[str, pd.DataFrame]:
        """
        Extrai todos os dados de mercado disponíveis.
        
        Returns:
            Dicionário com todos os DataFrames extraídos
        """
        logger.info("Iniciando extração completa de dados de mercado...")
        
        results = {}
        
        try:
            # Taxas de câmbio
            exchange_rates = self.get_exchange_rates()
            results['exchange_rates'] = exchange_rates
            
            # Indicadores de mercado
            market_indicators = self.get_market_indicators()
            results['market_indicators'] = market_indicators
            
            # Dados de risco de crédito
            credit_risk = self.get_credit_risk_data()
            results['credit_risk'] = credit_risk
            
            # Notícias econômicas
            economic_news = self.get_economic_news()
            results['economic_news'] = economic_news
            
            # Salva todos os dados
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            for data_type, df in results.items():
                if not df.empty:
                    output_file = self.output_dir / f"{data_type}_{timestamp}.parquet"
                    df.to_parquet(output_file, index=False)
                    logger.info(f"Dados de {data_type} salvos em: {output_file}")
            
            # Salva métricas agregadas
            metrics = {
                'extraction_date': datetime.now().isoformat(),
                'total_exchange_rates': len(exchange_rates),
                'total_market_indicators': len(market_indicators),
                'total_credit_risk_records': len(credit_risk),
                'total_economic_news': len(economic_news),
                'avg_exchange_rate': exchange_rates['exchange_rate'].mean() if not exchange_rates.empty else 0,
                'avg_credit_risk_score': credit_risk['risk_score'].mean() if not credit_risk.empty else 0
            }
            
            metrics_file = self.output_dir / f"market_metrics_{timestamp}.json"
            with open(metrics_file, 'w') as f:
                json.dump(metrics, f, indent=2, default=str)
            
            logger.info(f"Métricas de mercado salvas em: {metrics_file}")
            
        except Exception as e:
            logger.error(f"Erro durante extração de dados de mercado: {e}")
            raise
        
        return results

def main():
    """Função principal para execução do script."""
    try:
        logger.info("Iniciando extração de dados de API externa...")
        
        # Inicializa o extrator
        extractor = APIExtractor()
        
        # Extrai todos os dados
        results = extractor.extract_all_market_data()
        
        # Log dos resultados
        for data_type, df in results.items():
            logger.info(f"Extraídos {len(df)} registros de {data_type}")
        
        logger.info("Extração de API externa concluída com sucesso!")
        
    except Exception as e:
        logger.error(f"Erro durante a extração de API externa: {e}")
        raise

if __name__ == "__main__":
    main()
