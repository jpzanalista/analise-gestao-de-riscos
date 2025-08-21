"""
Módulo de conexão e operações com MongoDB.
Gerencia a conexão e operações de banco de dados para a API de riscos.
"""

import motor.motor_asyncio
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime
import os
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError

logger = logging.getLogger(__name__)

class MongoDB:
    """Classe para gerenciar conexão e operações com MongoDB."""
    
    def __init__(self, connection_string: str, database_name: str = "risk_analysis"):
        """
        Inicializa a conexão com MongoDB.
        
        Args:
            connection_string: String de conexão MongoDB
            database_name: Nome do banco de dados
        """
        self.connection_string = connection_string
        self.database_name = database_name
        self.client = None
        self.db = None
        
    async def connect(self):
        """Estabelece conexão com MongoDB."""
        try:
            self.client = motor.motor_asyncio.AsyncIOMotorClient(
                self.connection_string,
                serverSelectionTimeoutMS=5000,
                connectTimeoutMS=5000
            )
            self.db = self.client[self.database_name]
            
            # Testa a conexão
            await self.client.admin.command('ping')
            logger.info("Conexão com MongoDB estabelecida com sucesso")
            
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            logger.error(f"Erro ao conectar com MongoDB: {e}")
            raise
    
    async def close(self):
        """Fecha a conexão com MongoDB."""
        if self.client:
            self.client.close()
            logger.info("Conexão com MongoDB fechada")
    
    async def ping(self):
        """Testa a conectividade com MongoDB."""
        try:
            await self.client.admin.command('ping')
            return True
        except Exception as e:
            logger.error(f"Erro no ping do MongoDB: {e}")
            return False
    
    async def get_client(self, client_id: int) -> Optional[Dict[str, Any]]:
        """
        Busca dados de um cliente específico.
        
        Args:
            client_id: ID do cliente
            
        Returns:
            Dados do cliente ou None se não encontrado
        """
        try:
            collection = self.db.clients
            client_data = await collection.find_one({"client_id": client_id})
            
            if client_data:
                # Remove o _id do MongoDB
                client_data.pop("_id", None)
                return client_data
            
            return None
            
        except Exception as e:
            logger.error(f"Erro ao buscar cliente {client_id}: {e}")
            raise
    
    async def get_clients(
        self, 
        filters: Dict[str, Any] = None, 
        limit: int = 100, 
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """
        Busca clientes com filtros opcionais.
        
        Args:
            filters: Filtros para aplicar na busca
            limit: Limite de resultados
            offset: Offset para paginação
            
        Returns:
            Lista de clientes
        """
        try:
            collection = self.db.clients
            
            # Constrói query
            query = {}
            if filters:
                query.update(filters)
            
            # Executa busca
            cursor = collection.find(query).skip(offset).limit(limit)
            clients = await cursor.to_list(length=limit)
            
            # Remove _id de cada documento
            for client in clients:
                client.pop("_id", None)
            
            return clients
            
        except Exception as e:
            logger.error(f"Erro ao buscar clientes: {e}")
            raise
    
    async def get_client_metrics(self, client_id: int) -> Optional[Dict[str, Any]]:
        """
        Busca métricas detalhadas de um cliente.
        
        Args:
            client_id: ID do cliente
            
        Returns:
            Métricas do cliente ou None se não encontrado
        """
        try:
            collection = self.db.client_metrics
            metrics = await collection.find_one({"client_id": client_id})
            
            if metrics:
                metrics.pop("_id", None)
                return metrics
            
            return None
            
        except Exception as e:
            logger.error(f"Erro ao buscar métricas do cliente {client_id}: {e}")
            raise
    
    async def get_risk_metrics(
        self, 
        segment: Optional[str] = None, 
        date_filters: Dict[str, datetime] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Busca métricas agregadas de risco.
        
        Args:
            segment: Filtro por segmento
            date_filters: Filtros de data
            
        Returns:
            Métricas agregadas ou None se não encontradas
        """
        try:
            collection = self.db.portfolio_metrics
            
            # Constrói query
            query = {}
            if segment:
                query["segment"] = segment
            
            if date_filters:
                if "date_from" in date_filters:
                    query["execution_date"] = {"$gte": date_filters["date_from"]}
                if "date_to" in date_filters:
                    if "execution_date" in query:
                        query["execution_date"]["$lte"] = date_filters["date_to"]
                    else:
                        query["execution_date"] = {"$lte": date_filters["date_to"]}
            
            # Busca a métrica mais recente
            metrics = await collection.find_one(
                query,
                sort=[("execution_date", -1)]
            )
            
            if metrics:
                metrics.pop("_id", None)
                return metrics
            
            return None
            
        except Exception as e:
            logger.error(f"Erro ao buscar métricas de risco: {e}")
            raise
    
    async def get_segment_analysis(self) -> List[Dict[str, Any]]:
        """
        Busca análise de risco por segmento.
        
        Returns:
            Lista com análise por segmento
        """
        try:
            collection = self.db.segment_analysis
            
            # Busca a análise mais recente
            cursor = collection.find().sort("execution_date", -1).limit(1)
            analysis = await cursor.to_list(length=1)
            
            if analysis:
                # Remove _id e retorna os dados
                analysis[0].pop("_id", None)
                return analysis[0].get("segments", [])
            
            return []
            
        except Exception as e:
            logger.error(f"Erro ao buscar análise por segmento: {e}")
            raise
    
    async def get_risk_alerts(
        self, 
        risk_level: Optional[str] = None, 
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Busca alertas de risco recentes.
        
        Args:
            risk_level: Filtro por nível de risco
            limit: Limite de resultados
            
        Returns:
            Lista de alertas de risco
        """
        try:
            collection = self.db.clients
            
            # Constrói query para clientes de alto risco
            query = {"composite_risk_score": {"$gt": 0.6}}
            
            if risk_level:
                query["risk_level_final"] = risk_level
            
            # Busca clientes com alto risco
            cursor = collection.find(query).sort("composite_risk_score", -1).limit(limit)
            alerts = await cursor.to_list(length=limit)
            
            # Remove _id de cada documento
            for alert in alerts:
                alert.pop("_id", None)
            
            return alerts
            
        except Exception as e:
            logger.error(f"Erro ao buscar alertas de risco: {e}")
            raise
    
    async def search_clients(self, query: str, limit: int = 20) -> List[Dict[str, Any]]:
        """
        Busca clientes por nome.
        
        Args:
            query: Termo de busca
            limit: Limite de resultados
            
        Returns:
            Lista de clientes que correspondem à busca
        """
        try:
            collection = self.db.clients
            
            # Busca por nome do cliente (case insensitive)
            search_query = {
                "client_name": {
                    "$regex": query,
                    "$options": "i"
                }
            }
            
            cursor = collection.find(search_query).limit(limit)
            clients = await cursor.to_list(length=limit)
            
            # Remove _id de cada documento
            for client in clients:
                client.pop("_id", None)
            
            return clients
            
        except Exception as e:
            logger.error(f"Erro na busca por '{query}': {e}")
            raise
    
    async def insert_client(self, client_data: Dict[str, Any]) -> bool:
        """
        Insere ou atualiza dados de um cliente.
        
        Args:
            client_data: Dados do cliente
            
        Returns:
            True se bem-sucedido, False caso contrário
        """
        try:
            collection = self.db.clients
            
            # Usa upsert para inserir ou atualizar
            result = await collection.update_one(
                {"client_id": client_data["client_id"]},
                {"$set": client_data},
                upsert=True
            )
            
            logger.info(f"Cliente {client_data['client_id']} inserido/atualizado")
            return True
            
        except Exception as e:
            logger.error(f"Erro ao inserir cliente: {e}")
            return False
    
    async def insert_metrics(self, metrics_data: Dict[str, Any]) -> bool:
        """
        Insere métricas do portfolio.
        
        Args:
            metrics_data: Dados das métricas
            
        Returns:
            True se bem-sucedido, False caso contrário
        """
        try:
            collection = self.db.portfolio_metrics
            
            # Adiciona timestamp se não existir
            if "execution_date" not in metrics_data:
                metrics_data["execution_date"] = datetime.now()
            
            result = await collection.insert_one(metrics_data)
            
            logger.info("Métricas do portfolio inseridas")
            return True
            
        except Exception as e:
            logger.error(f"Erro ao inserir métricas: {e}")
            return False
    
    async def insert_segment_analysis(self, analysis_data: Dict[str, Any]) -> bool:
        """
        Insere análise por segmento.
        
        Args:
            analysis_data: Dados da análise
            
        Returns:
            True se bem-sucedido, False caso contrário
        """
        try:
            collection = self.db.segment_analysis
            
            # Adiciona timestamp se não existir
            if "execution_date" not in analysis_data:
                analysis_data["execution_date"] = datetime.now()
            
            result = await collection.insert_one(analysis_data)
            
            logger.info("Análise por segmento inserida")
            return True
            
        except Exception as e:
            logger.error(f"Erro ao inserir análise por segmento: {e}")
            return False

# Variável global para instância do banco
_database: Optional[MongoDB] = None

async def get_database() -> MongoDB:
    """
    Obtém instância do banco de dados (singleton).
    
    Returns:
        Instância do MongoDB
    """
    global _database
    
    if _database is None:
        # Obtém configurações do ambiente
        mongodb_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
        database_name = os.getenv("MONGODB_DATABASE", "risk_analysis")
        
        # Cria nova instância
        _database = MongoDB(mongodb_uri, database_name)
        await _database.connect()
    
    return _database

async def close_database():
    """Fecha a conexão com o banco de dados."""
    global _database
    
    if _database:
        await _database.close()
        _database = None
