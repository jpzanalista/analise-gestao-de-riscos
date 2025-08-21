#!/usr/bin/env python3
"""
Testes de integração para a API de análise de riscos.
Testa os endpoints da API e a integração com MongoDB.
"""

import pytest
import asyncio
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch, AsyncMock
import sys
import os
import json
from datetime import datetime

# Adiciona o diretório raiz ao path para importar módulos
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.app import app
from api.database import MongoDB

class TestAPIIntegration:
    """Testes de integração para a API."""
    
    def setup_method(self):
        """Configuração inicial para cada teste."""
        self.client = TestClient(app)
        
        # Mock do banco de dados
        self.mock_db = Mock()
        self.mock_db.get_client = AsyncMock()
        self.mock_db.get_clients = AsyncMock()
        self.mock_db.get_risk_metrics = AsyncMock()
        self.mock_db.get_segment_analysis = AsyncMock()
        self.mock_db.get_risk_alerts = AsyncMock()
        self.mock_db.search_clients = AsyncMock()
        self.mock_db.ping = AsyncMock(return_value=True)
    
    def test_root_endpoint(self):
        """Testa o endpoint raiz da API."""
        response = self.client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Risk Analysis API"
        assert data["version"] == "1.0.0"
        assert data["status"] == "running"
        assert "timestamp" in data
    
    def test_health_check(self):
        """Testa o endpoint de health check."""
        with patch('api.app.db', self.mock_db):
            response = self.client.get("/health")
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "healthy"
            assert data["database"] == "connected"
            assert data["version"] == "1.0.0"
            assert "timestamp" in data
    
    def test_get_client_risk_success(self):
        """Testa a obtenção de dados de risco de um cliente com sucesso."""
        # Mock dos dados do cliente
        mock_client_data = {
            "client_id": 12345,
            "client_name": "Empresa ABC Ltda",
            "segment": "PJ",
            "risk_level_final": "Médio",
            "composite_risk_score": 0.45,
            "current_balance": 150000.00,
            "credit_limit": 500000.00,
            "credit_utilization": 0.30,
            "days_overdue": 5,
            "approval_rate": 0.85,
            "transaction_frequency": 2.5,
            "total_transaction_amount": 750000.00,
            "avg_transaction_amount": 15000.00,
            "risk_alert_count": 2,
            "high_risk_alerts": 1,
            "processed_at": "2024-01-15T10:30:00",
            "last_updated": "2024-01-15T10:30:00"
        }
        
        self.mock_db.get_client.return_value = mock_client_data
        
        with patch('api.app.db', self.mock_db):
            response = self.client.get("/risks/client/12345")
            
            assert response.status_code == 200
            data = response.json()
            assert data["client"]["client_id"] == 12345
            assert data["client"]["client_name"] == "Empresa ABC Ltda"
            assert data["client"]["segment"] == "PJ"
            assert data["client"]["risk_level_final"] == "Médio"
            assert data["source"] == "mongodb"
            assert "retrieved_at" in data
    
    def test_get_client_risk_not_found(self):
        """Testa a obtenção de dados de risco de um cliente inexistente."""
        self.mock_db.get_client.return_value = None
        
        with patch('api.app.db', self.mock_db):
            response = self.client.get("/risks/client/99999")
            
            assert response.status_code == 404
            data = response.json()
            assert "Cliente com ID 99999 não encontrado" in data["detail"]
    
    def test_get_clients_risk_with_filters(self):
        """Testa a listagem de clientes com filtros."""
        # Mock dos dados dos clientes
        mock_clients_data = [
            {
                "client_id": 12345,
                "client_name": "Empresa ABC Ltda",
                "segment": "PJ",
                "risk_level_final": "Médio",
                "composite_risk_score": 0.45,
                "current_balance": 150000.00,
                "credit_limit": 500000.00,
                "credit_utilization": 0.30,
                "days_overdue": 5,
                "approval_rate": 0.85,
                "transaction_frequency": 2.5,
                "total_transaction_amount": 750000.00,
                "avg_transaction_amount": 15000.00,
                "risk_alert_count": 2,
                "high_risk_alerts": 1,
                "processed_at": "2024-01-15T10:30:00",
                "last_updated": "2024-01-15T10:30:00"
            },
            {
                "client_id": 12346,
                "client_name": "Empresa XYZ Ltda",
                "segment": "PJ",
                "risk_level_final": "Alto",
                "composite_risk_score": 0.75,
                "current_balance": 300000.00,
                "credit_limit": 400000.00,
                "credit_utilization": 0.75,
                "days_overdue": 15,
                "approval_rate": 0.70,
                "transaction_frequency": 1.5,
                "total_transaction_amount": 450000.00,
                "avg_transaction_amount": 20000.00,
                "risk_alert_count": 5,
                "high_risk_alerts": 3,
                "processed_at": "2024-01-15T10:30:00",
                "last_updated": "2024-01-15T10:30:00"
            }
        ]
        
        self.mock_db.get_clients.return_value = mock_clients_data
        
        with patch('api.app.db', self.mock_db):
            response = self.client.get("/risks/clients?segment=PJ&risk_level=Alto&limit=10")
            
            assert response.status_code == 200
            data = response.json()
            assert len(data) == 2
            assert data[0]["client"]["segment"] == "PJ"
            assert data[1]["client"]["risk_level_final"] == "Alto"
    
    def test_get_risk_metrics(self):
        """Testa a obtenção de métricas de risco."""
        # Mock das métricas
        mock_metrics_data = {
            "total_clients": 1000,
            "total_exposure": 50000000.00,
            "avg_risk_score": 0.35,
            "high_risk_clients": 150,
            "medium_risk_clients": 300,
            "low_risk_clients": 550,
            "high_risk_percentage": 15.0,
            "medium_risk_percentage": 30.0,
            "low_risk_percentage": 55.0,
            "avg_credit_utilization": 0.45,
            "overdue_clients": 75,
            "high_exposure_clients": 120,
            "avg_transaction_frequency": 3.2,
            "avg_approval_rate": 0.88,
            "execution_date": "2024-01-15T10:30:00"
        }
        
        self.mock_db.get_risk_metrics.return_value = mock_metrics_data
        
        with patch('api.app.db', self.mock_db):
            response = self.client.get("/risks/metrics?segment=PJ")
            
            assert response.status_code == 200
            data = response.json()
            assert data["metrics"]["total_clients"] == 1000
            assert data["metrics"]["total_exposure"] == 50000000.00
            assert data["segment"] == "PJ"
            assert "retrieved_at" in data
    
    def test_get_risk_metrics_not_found(self):
        """Testa a obtenção de métricas quando não encontradas."""
        self.mock_db.get_risk_metrics.return_value = None
        
        with patch('api.app.db', self.mock_db):
            response = self.client.get("/risks/metrics")
            
            assert response.status_code == 404
            data = response.json()
            assert "Métricas não encontradas" in data["detail"]
    
    def test_get_segment_analysis(self):
        """Testa a obtenção de análise por segmento."""
        # Mock da análise por segmento
        mock_segment_data = [
            {
                "segment": "PJ",
                "client_count": 700,
                "avg_risk_score": 0.40,
                "total_exposure": 35000000.00,
                "avg_credit_utilization": 0.50,
                "avg_approval_rate": 0.85,
                "avg_transaction_frequency": 3.5,
                "high_risk_count": 100,
                "high_risk_percentage": 14.3
            },
            {
                "segment": "PF",
                "client_count": 300,
                "avg_risk_score": 0.25,
                "total_exposure": 15000000.00,
                "avg_credit_utilization": 0.35,
                "avg_approval_rate": 0.90,
                "avg_transaction_frequency": 2.8,
                "high_risk_count": 50,
                "high_risk_percentage": 16.7
            }
        ]
        
        self.mock_db.get_segment_analysis.return_value = mock_segment_data
        
        with patch('api.app.db', self.mock_db):
            response = self.client.get("/risks/segments")
            
            assert response.status_code == 200
            data = response.json()
            assert len(data["segments"]) == 2
            assert data["total_segments"] == 2
            assert data["segments"][0]["segment"] == "PJ"
            assert data["segments"][1]["segment"] == "PF"
    
    def test_get_risk_alerts(self):
        """Testa a obtenção de alertas de risco."""
        # Mock dos alertas
        mock_alerts_data = [
            {
                "client_id": 12345,
                "client_name": "Empresa ABC Ltda",
                "risk_level_final": "Alto",
                "composite_risk_score": 0.75,
                "processed_at": "2024-01-15T10:30:00",
                "credit_utilization": 0.85,
                "days_overdue": 15,
                "approval_rate": 0.60
            },
            {
                "client_id": 12346,
                "client_name": "Empresa XYZ Ltda",
                "risk_level_final": "Alto",
                "composite_risk_score": 0.80,
                "processed_at": "2024-01-15T10:30:00",
                "credit_utilization": 0.90,
                "days_overdue": 30,
                "approval_rate": 0.50
            }
        ]
        
        self.mock_db.get_risk_alerts.return_value = mock_alerts_data
        
        with patch('api.app.db', self.mock_db):
            response = self.client.get("/risks/alerts?risk_level=Alto&limit=10")
            
            assert response.status_code == 200
            data = response.json()
            assert len(data) == 2
            assert data[0]["client_id"] == 12345
            assert data[0]["risk_level"] == "Alto"
            assert data[0]["alert_type"] == "high_risk"
            assert "details" in data[0]
    
    def test_search_clients(self):
        """Testa a busca de clientes por nome."""
        # Mock dos resultados da busca
        mock_search_data = [
            {
                "client_id": 12345,
                "client_name": "Empresa ABC Ltda",
                "segment": "PJ",
                "risk_level_final": "Médio",
                "composite_risk_score": 0.45,
                "current_balance": 150000.00,
                "credit_limit": 500000.00,
                "credit_utilization": 0.30,
                "days_overdue": 5,
                "approval_rate": 0.85,
                "transaction_frequency": 2.5,
                "total_transaction_amount": 750000.00,
                "avg_transaction_amount": 15000.00,
                "risk_alert_count": 2,
                "high_risk_alerts": 1,
                "processed_at": "2024-01-15T10:30:00",
                "last_updated": "2024-01-15T10:30:00"
            }
        ]
        
        self.mock_db.search_clients.return_value = mock_search_data
        
        with patch('api.app.db', self.mock_db):
            response = self.client.get("/risks/search?query=ABC&limit=5")
            
            assert response.status_code == 200
            data = response.json()
            assert len(data) == 1
            assert data[0]["client"]["client_name"] == "Empresa ABC Ltda"
    
    def test_invalid_date_format(self):
        """Testa o tratamento de formato de data inválido."""
        with patch('api.app.db', self.mock_db):
            response = self.client.get("/risks/metrics?date_from=invalid-date")
            
            assert response.status_code == 400
            data = response.json()
            assert "Formato de data inválido" in data["detail"]
    
    def test_database_not_available(self):
        """Testa o comportamento quando o banco não está disponível."""
        with patch('api.app.db', None):
            response = self.client.get("/risks/client/12345")
            
            assert response.status_code == 503
            data = response.json()
            assert "Database not available" in data["detail"]
    
    def test_health_check_database_error(self):
        """Testa o health check quando há erro no banco."""
        self.mock_db.ping.return_value = False
        
        with patch('api.app.db', self.mock_db):
            response = self.client.get("/health")
            
            assert response.status_code == 503
            data = response.json()
            assert "Service unhealthy" in data["detail"]

class TestAPIModels:
    """Testes para os modelos Pydantic da API."""
    
    def test_client_risk_model_validation(self):
        """Testa a validação do modelo ClientRisk."""
        from api.models import ClientRisk, Segment, RiskLevel
        
        # Dados válidos
        valid_data = {
            "client_id": 12345,
            "client_name": "Empresa ABC Ltda",
            "segment": "PJ",
            "risk_level_final": "Médio",
            "composite_risk_score": 0.45,
            "current_balance": 150000.00,
            "credit_limit": 500000.00,
            "credit_utilization": 0.30,
            "days_overdue": 5,
            "approval_rate": 0.85,
            "transaction_frequency": 2.5,
            "total_transaction_amount": 750000.00,
            "avg_transaction_amount": 15000.00,
            "risk_alert_count": 2,
            "high_risk_alerts": 1,
            "processed_at": "2024-01-15T10:30:00",
            "last_updated": "2024-01-15T10:30:00"
        }
        
        client_risk = ClientRisk(**valid_data)
        assert client_risk.client_id == 12345
        assert client_risk.segment == Segment.PJ
        assert client_risk.risk_level_final == RiskLevel.MEDIO
        assert client_risk.composite_risk_score == 0.45
    
    def test_client_risk_model_invalid_score(self):
        """Testa a validação de score de risco inválido."""
        from api.models import ClientRisk
        from pydantic import ValidationError
        
        invalid_data = {
            "client_id": 12345,
            "client_name": "Empresa ABC Ltda",
            "segment": "PJ",
            "risk_level_final": "Médio",
            "composite_risk_score": 1.5,  # Score inválido (> 1)
            "current_balance": 150000.00,
            "credit_limit": 500000.00,
            "credit_utilization": 0.30,
            "days_overdue": 5,
            "approval_rate": 0.85,
            "transaction_frequency": 2.5,
            "total_transaction_amount": 750000.00,
            "avg_transaction_amount": 15000.00,
            "risk_alert_count": 2,
            "high_risk_alerts": 1,
            "processed_at": "2024-01-15T10:30:00",
            "last_updated": "2024-01-15T10:30:00"
        }
        
        with pytest.raises(ValidationError):
            ClientRisk(**invalid_data)
    
    def test_risk_metrics_model_validation(self):
        """Testa a validação do modelo RiskMetrics."""
        from api.models import RiskMetrics
        
        valid_data = {
            "total_clients": 1000,
            "total_exposure": 50000000.00,
            "avg_risk_score": 0.35,
            "high_risk_clients": 150,
            "medium_risk_clients": 300,
            "low_risk_clients": 550,
            "high_risk_percentage": 15.0,
            "medium_risk_percentage": 30.0,
            "low_risk_percentage": 55.0,
            "avg_credit_utilization": 0.45,
            "overdue_clients": 75,
            "high_exposure_clients": 120,
            "avg_transaction_frequency": 3.2,
            "avg_approval_rate": 0.88,
            "execution_date": "2024-01-15T10:30:00"
        }
        
        metrics = RiskMetrics(**valid_data)
        assert metrics.total_clients == 1000
        assert metrics.total_exposure == 50000000.00
        assert metrics.high_risk_percentage == 15.0

class TestDatabaseOperations:
    """Testes para operações do banco de dados."""
    
    @pytest.mark.asyncio
    async def test_mongodb_connection(self):
        """Testa a conexão com MongoDB."""
        # Mock da conexão MongoDB
        with patch('motor.motor_asyncio.AsyncIOMotorClient') as mock_client:
            mock_client.return_value.admin.command.return_value = True
            
            db = MongoDB("mongodb://localhost:27017", "test_db")
            await db.connect()
            
            assert db.client is not None
            assert db.db is not None
    
    @pytest.mark.asyncio
    async def test_mongodb_ping(self):
        """Testa o ping do MongoDB."""
        with patch('motor.motor_asyncio.AsyncIOMotorClient') as mock_client:
            mock_client.return_value.admin.command.return_value = True
            
            db = MongoDB("mongodb://localhost:27017", "test_db")
            await db.connect()
            
            result = await db.ping()
            assert result is True
    
    @pytest.mark.asyncio
    async def test_get_client(self):
        """Testa a busca de cliente no MongoDB."""
        with patch('motor.motor_asyncio.AsyncIOMotorClient') as mock_client:
            mock_collection = Mock()
            mock_collection.find_one.return_value = {
                "_id": "mock_id",
                "client_id": 12345,
                "client_name": "Empresa ABC Ltda"
            }
            
            mock_client.return_value.__getitem__.return_value.__getitem__.return_value = mock_collection
            
            db = MongoDB("mongodb://localhost:27017", "test_db")
            await db.connect()
            
            result = await db.get_client(12345)
            
            assert result is not None
            assert result["client_id"] == 12345
            assert "_id" not in result  # _id deve ser removido

if __name__ == "__main__":
    pytest.main([__file__])
