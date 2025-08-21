#!/usr/bin/env python3
"""
Script principal para executar o pipeline completo de dados de risco.
Orquestra a execução de todos os módulos: ingestão, processamento e carregamento.
"""

import argparse
import logging
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any

# Adiciona o diretório raiz ao path para importações
sys.path.append(str(Path(__file__).parent.parent))

from ingestao.oracle_extract import OracleExtractor
from ingestao.api_extract import APIExtractor
from ingestao.log_extract import LogExtractor
from processamento.transform import DataTransformer

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('pipeline.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class RiskDataPipeline:
    """
    Pipeline principal para processamento de dados de risco.
    Orquestra a execução de todos os módulos do sistema.
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Inicializa o pipeline com configurações.
        
        Args:
            config: Dicionário com configurações do pipeline
        """
        self.config = config or self._get_default_config()
        self.data_dir = Path(self.config.get('data_dir', 'data'))
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # Inicializa os extratores
        self.oracle_extractor = OracleExtractor()
        self.api_extractor = APIExtractor()
        self.log_extractor = LogExtractor()
        self.transformer = DataTransformer()
        
        logger.info("Pipeline inicializado com sucesso")
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Retorna configuração padrão do pipeline."""
        return {
            'data_dir': 'data',
            'num_clients': 1000,
            'num_transactions': 10000,
            'days_back': 30,
            'enable_oracle': True,
            'enable_api': True,
            'enable_logs': True,
            'enable_processing': True,
            'save_format': 'parquet'
        }
    
    def run_ingestion(self) -> Dict[str, Any]:
        """
        Executa a etapa de ingestão de dados.
        
        Returns:
            Dicionário com resultados da ingestão
        """
        logger.info("Iniciando etapa de ingestão de dados...")
        results = {}
        
        try:
            # 1. Extração de dados Oracle
            if self.config.get('enable_oracle', True):
                logger.info("Extraindo dados do Oracle...")
                oracle_results = self.oracle_extractor.extract_all_data(
                    num_clients=self.config.get('num_clients', 1000),
                    num_transactions=self.config.get('num_transactions', 10000),
                    days_back=self.config.get('days_back', 30)
                )
                results['oracle'] = oracle_results
                logger.info(f"Extraídos {oracle_results['num_clients']} clientes e {oracle_results['num_transactions']} transações do Oracle")
            
            # 2. Extração de dados de API
            if self.config.get('enable_api', True):
                logger.info("Extraindo dados de APIs externas...")
                api_results = self.api_extractor.extract_all_market_data()
                results['api'] = api_results
                logger.info(f"Extraídos dados de {len(api_results)} fontes de API")
            
            # 3. Extração de logs
            if self.config.get('enable_logs', True):
                logger.info("Extraindo dados de logs...")
                log_results = self.log_extractor.extract_all_logs()
                results['logs'] = log_results
                logger.info(f"Processados {log_results.get('total_log_entries', 0)} entradas de log")
            
            logger.info("Etapa de ingestão concluída com sucesso")
            return results
            
        except Exception as e:
            logger.error(f"Erro na etapa de ingestão: {str(e)}")
            raise
    
    def run_processing(self) -> Dict[str, Any]:
        """
        Executa a etapa de processamento de dados.
        
        Returns:
            Dicionário com resultados do processamento
        """
        logger.info("Iniciando etapa de processamento de dados...")
        
        try:
            if self.config.get('enable_processing', True):
                # Processa todos os dados
                processing_results = self.transformer.process_all_data()
                
                logger.info("Etapa de processamento concluída com sucesso")
                logger.info(f"Métricas geradas: {len(processing_results.get('portfolio_metrics', {}))}")
                logger.info(f"Segmentos analisados: {len(processing_results.get('segment_analysis', []))}")
                
                return processing_results
            else:
                logger.info("Processamento desabilitado na configuração")
                return {}
                
        except Exception as e:
            logger.error(f"Erro na etapa de processamento: {str(e)}")
            raise
    
    def run_validation(self) -> Dict[str, Any]:
        """
        Executa validações nos dados processados.
        
        Returns:
            Dicionário com resultados das validações
        """
        logger.info("Executando validações de qualidade dos dados...")
        
        validation_results = {
            'data_quality': {},
            'business_rules': {},
            'completeness': {}
        }
        
        try:
            # Validações básicas de qualidade
            processed_dir = self.data_dir / "processed"
            if processed_dir.exists():
                files = list(processed_dir.glob("*.parquet"))
                validation_results['data_quality']['files_count'] = len(files)
                validation_results['data_quality']['files_size'] = sum(f.stat().st_size for f in files)
            
            logger.info("Validações concluídas com sucesso")
            return validation_results
            
        except Exception as e:
            logger.error(f"Erro nas validações: {str(e)}")
            return validation_results
    
    def generate_report(self, ingestion_results: Dict, processing_results: Dict, validation_results: Dict) -> str:
        """
        Gera relatório de execução do pipeline.
        
        Args:
            ingestion_results: Resultados da ingestão
            processing_results: Resultados do processamento
            validation_results: Resultados das validações
            
        Returns:
            Caminho do arquivo de relatório gerado
        """
        logger.info("Gerando relatório de execução...")
        
        report_path = self.data_dir / f"pipeline_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write("=" * 60 + "\n")
            f.write("RELATÓRIO DE EXECUÇÃO DO PIPELINE DE DADOS DE RISCO\n")
            f.write("=" * 60 + "\n")
            f.write(f"Data/Hora: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Versão: 1.0.0\n\n")
            
            # Resumo da ingestão
            f.write("ETAPA DE INGESTÃO:\n")
            f.write("-" * 30 + "\n")
            for source, results in ingestion_results.items():
                f.write(f"{source.upper()}:\n")
                for key, value in results.items():
                    f.write(f"  {key}: {value}\n")
                f.write("\n")
            
            # Resumo do processamento
            f.write("ETAPA DE PROCESSAMENTO:\n")
            f.write("-" * 30 + "\n")
            if processing_results:
                f.write(f"Métricas de portfólio: {len(processing_results.get('portfolio_metrics', {}))}\n")
                f.write(f"Análises de segmento: {len(processing_results.get('segment_analysis', []))}\n")
                f.write(f"Alertas de risco: {len(processing_results.get('risk_alerts', []))}\n")
            f.write("\n")
            
            # Resumo das validações
            f.write("VALIDAÇÕES:\n")
            f.write("-" * 30 + "\n")
            for category, results in validation_results.items():
                f.write(f"{category.upper()}:\n")
                for key, value in results.items():
                    f.write(f"  {key}: {value}\n")
            f.write("\n")
            
            f.write("=" * 60 + "\n")
            f.write("PIPELINE CONCLUÍDO COM SUCESSO\n")
            f.write("=" * 60 + "\n")
        
        logger.info(f"Relatório gerado: {report_path}")
        return str(report_path)
    
    def run(self) -> Dict[str, Any]:
        """
        Executa o pipeline completo.
        
        Returns:
            Dicionário com resultados de todas as etapas
        """
        start_time = datetime.now()
        logger.info(f"Iniciando execução do pipeline às {start_time}")
        
        try:
            # 1. Ingestão
            ingestion_results = self.run_ingestion()
            
            # 2. Processamento
            processing_results = self.run_processing()
            
            # 3. Validação
            validation_results = self.run_validation()
            
            # 4. Relatório
            report_path = self.generate_report(ingestion_results, processing_results, validation_results)
            
            end_time = datetime.now()
            duration = end_time - start_time
            
            logger.info(f"Pipeline concluído com sucesso em {duration}")
            
            return {
                'status': 'success',
                'start_time': start_time,
                'end_time': end_time,
                'duration': duration,
                'ingestion_results': ingestion_results,
                'processing_results': processing_results,
                'validation_results': validation_results,
                'report_path': report_path
            }
            
        except Exception as e:
            end_time = datetime.now()
            duration = end_time - start_time
            
            logger.error(f"Pipeline falhou após {duration}: {str(e)}")
            
            return {
                'status': 'error',
                'start_time': start_time,
                'end_time': end_time,
                'duration': duration,
                'error': str(e)
            }

def main():
    """Função principal para execução via linha de comando."""
    parser = argparse.ArgumentParser(description='Pipeline de Dados de Risco')
    parser.add_argument('--config', type=str, help='Arquivo de configuração JSON')
    parser.add_argument('--data-dir', type=str, default='data', help='Diretório de dados')
    parser.add_argument('--num-clients', type=int, default=1000, help='Número de clientes para simular')
    parser.add_argument('--num-transactions', type=int, default=10000, help='Número de transações para simular')
    parser.add_argument('--days-back', type=int, default=30, help='Dias para trás para dados históricos')
    parser.add_argument('--skip-oracle', action='store_true', help='Pular extração Oracle')
    parser.add_argument('--skip-api', action='store_true', help='Pular extração API')
    parser.add_argument('--skip-logs', action='store_true', help='Pular extração logs')
    parser.add_argument('--skip-processing', action='store_true', help='Pular processamento')
    parser.add_argument('--verbose', '-v', action='store_true', help='Log detalhado')
    
    args = parser.parse_args()
    
    # Configuração do pipeline
    config = {
        'data_dir': args.data_dir,
        'num_clients': args.num_clients,
        'num_transactions': args.num_transactions,
        'days_back': args.days_back,
        'enable_oracle': not args.skip_oracle,
        'enable_api': not args.skip_api,
        'enable_logs': not args.skip_logs,
        'enable_processing': not args.skip_processing
    }
    
    # Configuração de logging
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Execução do pipeline
    pipeline = RiskDataPipeline(config)
    results = pipeline.run()
    
    # Exibição dos resultados
    if results['status'] == 'success':
        print(f"\n✅ Pipeline executado com sucesso!")
        print(f"⏱️  Duração: {results['duration']}")
        print(f"📊 Relatório: {results['report_path']}")
        sys.exit(0)
    else:
        print(f"\n❌ Pipeline falhou!")
        print(f"⏱️  Duração: {results['duration']}")
        print(f"🚨 Erro: {results['error']}")
        sys.exit(1)

if __name__ == "__main__":
    main()
