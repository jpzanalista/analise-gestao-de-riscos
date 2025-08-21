"""
Modelos Pydantic para a API de análise de riscos.
Define a estrutura dos dados de entrada e saída da API.
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

class RiskLevel(str, Enum):
    """Enum para níveis de risco."""
    BAIXO = "Baixo"
    MEDIO = "Médio"
    ALTO = "Alto"

class Segment(str, Enum):
    """Enum para segmentos de clientes."""
    PJ = "PJ"
    PF = "PF"

class ClientRisk(BaseModel):
    """Modelo para dados de risco de um cliente."""
    
    client_id: int = Field(..., description="ID único do cliente")
    client_name: str = Field(..., description="Nome do cliente")
    segment: Segment = Field(..., description="Segmento do cliente (PJ/PF)")
    risk_level_final: RiskLevel = Field(..., description="Nível de risco final")
    composite_risk_score: float = Field(..., ge=0, le=1, description="Score de risco composto (0-1)")
    
    # Dados financeiros
    current_balance: float = Field(..., description="Saldo atual")
    credit_limit: float = Field(..., description="Limite de crédito")
    credit_utilization: float = Field(..., ge=0, le=1, description="Utilização do crédito (0-1)")
    days_overdue: int = Field(..., ge=0, description="Dias em atraso")
    
    # Métricas de transações
    approval_rate: float = Field(..., ge=0, le=1, description="Taxa de aprovação de transações")
    transaction_frequency: float = Field(..., ge=0, description="Frequência de transações")
    total_transaction_amount: Optional[float] = Field(None, description="Valor total de transações")
    avg_transaction_amount: Optional[float] = Field(None, description="Valor médio de transações")
    
    # Alertas e métricas de risco
    risk_alert_count: int = Field(..., ge=0, description="Número de alertas de risco")
    high_risk_alerts: int = Field(..., ge=0, description="Número de alertas de alto risco")
    
    # Timestamps
    processed_at: datetime = Field(..., description="Data/hora do processamento")
    last_updated: Optional[datetime] = Field(None, description="Última atualização")
    
    @validator('composite_risk_score')
    def validate_risk_score(cls, v):
        """Valida o score de risco."""
        if not 0 <= v <= 1:
            raise ValueError('Score de risco deve estar entre 0 e 1')
        return v
    
    @validator('credit_utilization')
    def validate_credit_utilization(cls, v):
        """Valida a utilização de crédito."""
        if not 0 <= v <= 1:
            raise ValueError('Utilização de crédito deve estar entre 0 e 1')
        return v
    
    @validator('approval_rate')
    def validate_approval_rate(cls, v):
        """Valida a taxa de aprovação."""
        if not 0 <= v <= 1:
            raise ValueError('Taxa de aprovação deve estar entre 0 e 1')
        return v
    
    class Config:
        """Configurações do modelo."""
        schema_extra = {
            "example": {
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
        }

class RiskMetrics(BaseModel):
    """Modelo para métricas agregadas de risco."""
    
    total_clients: int = Field(..., description="Total de clientes")
    total_exposure: float = Field(..., description="Exposição total")
    avg_risk_score: float = Field(..., ge=0, le=1, description="Score de risco médio")
    
    # Distribuição por nível de risco
    high_risk_clients: int = Field(..., ge=0, description="Clientes de alto risco")
    medium_risk_clients: int = Field(..., ge=0, description="Clientes de médio risco")
    low_risk_clients: int = Field(..., ge=0, description="Clientes de baixo risco")
    
    # Percentuais
    high_risk_percentage: float = Field(..., ge=0, le=100, description="Percentual de alto risco")
    medium_risk_percentage: float = Field(..., ge=0, le=100, description="Percentual de médio risco")
    low_risk_percentage: float = Field(..., ge=0, le=100, description="Percentual de baixo risco")
    
    # Métricas adicionais
    avg_credit_utilization: float = Field(..., ge=0, le=1, description="Utilização média de crédito")
    overdue_clients: int = Field(..., ge=0, description="Clientes em atraso")
    high_exposure_clients: int = Field(..., ge=0, description="Clientes com alta exposição")
    avg_transaction_frequency: float = Field(..., ge=0, description="Frequência média de transações")
    avg_approval_rate: float = Field(..., ge=0, le=1, description="Taxa média de aprovação")
    
    # Timestamps
    execution_date: datetime = Field(..., description="Data de execução")
    
    @validator('high_risk_percentage', 'medium_risk_percentage', 'low_risk_percentage')
    def validate_percentages(cls, v):
        """Valida percentuais."""
        if not 0 <= v <= 100:
            raise ValueError('Percentual deve estar entre 0 e 100')
        return v
    
    class Config:
        """Configurações do modelo."""
        schema_extra = {
            "example": {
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
        }

class ClientResponse(BaseModel):
    """Modelo para resposta de dados de cliente."""
    
    client: ClientRisk = Field(..., description="Dados do cliente")
    retrieved_at: datetime = Field(..., description="Data/hora da recuperação")
    source: str = Field(..., description="Fonte dos dados")
    metrics: Optional[RiskMetrics] = Field(None, description="Métricas detalhadas (opcional)")
    
    class Config:
        """Configurações do modelo."""
        schema_extra = {
            "example": {
                "client": {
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
                "retrieved_at": "2024-01-15T10:35:00",
                "source": "mongodb",
                "metrics": None
            }
        }

class MetricsResponse(BaseModel):
    """Modelo para resposta de métricas."""
    
    metrics: RiskMetrics = Field(..., description="Métricas de risco")
    segment: Optional[str] = Field(None, description="Segmento filtrado")
    date_range: Optional[Dict[str, Optional[str]]] = Field(None, description="Intervalo de datas")
    retrieved_at: datetime = Field(..., description="Data/hora da recuperação")
    
    class Config:
        """Configurações do modelo."""
        schema_extra = {
            "example": {
                "metrics": {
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
                },
                "segment": "PJ",
                "date_range": {
                    "from": "2024-01-01",
                    "to": "2024-01-15"
                },
                "retrieved_at": "2024-01-15T10:35:00"
            }
        }

class RiskAlert(BaseModel):
    """Modelo para alertas de risco."""
    
    client_id: int = Field(..., description="ID do cliente")
    client_name: str = Field(..., description="Nome do cliente")
    risk_level: RiskLevel = Field(..., description="Nível de risco")
    risk_score: float = Field(..., ge=0, le=1, description="Score de risco")
    alert_type: str = Field(..., description="Tipo de alerta")
    created_at: datetime = Field(..., description="Data de criação do alerta")
    details: Dict[str, Any] = Field(..., description="Detalhes do alerta")
    
    class Config:
        """Configurações do modelo."""
        schema_extra = {
            "example": {
                "client_id": 12345,
                "client_name": "Empresa ABC Ltda",
                "risk_level": "Alto",
                "risk_score": 0.75,
                "alert_type": "high_risk",
                "created_at": "2024-01-15T10:30:00",
                "details": {
                    "credit_utilization": 0.85,
                    "days_overdue": 15,
                    "approval_rate": 0.60
                }
            }
        }

class SegmentAnalysis(BaseModel):
    """Modelo para análise por segmento."""
    
    segment: Segment = Field(..., description="Segmento")
    client_count: int = Field(..., ge=0, description="Número de clientes")
    avg_risk_score: float = Field(..., ge=0, le=1, description="Score de risco médio")
    total_exposure: float = Field(..., description="Exposição total")
    avg_credit_utilization: float = Field(..., ge=0, le=1, description="Utilização média de crédito")
    avg_approval_rate: float = Field(..., ge=0, le=1, description="Taxa média de aprovação")
    avg_transaction_frequency: float = Field(..., ge=0, description="Frequência média de transações")
    high_risk_count: int = Field(..., ge=0, description="Número de clientes de alto risco")
    high_risk_percentage: float = Field(..., ge=0, le=100, description="Percentual de alto risco")
    
    class Config:
        """Configurações do modelo."""
        schema_extra = {
            "example": {
                "segment": "PJ",
                "client_count": 700,
                "avg_risk_score": 0.40,
                "total_exposure": 35000000.00,
                "avg_credit_utilization": 0.50,
                "avg_approval_rate": 0.85,
                "avg_transaction_frequency": 3.5,
                "high_risk_count": 100,
                "high_risk_percentage": 14.3
            }
        }

class ErrorResponse(BaseModel):
    """Modelo para respostas de erro."""
    
    error: str = Field(..., description="Tipo de erro")
    message: str = Field(..., description="Mensagem de erro")
    timestamp: datetime = Field(..., description="Timestamp do erro")
    details: Optional[Dict[str, Any]] = Field(None, description="Detalhes adicionais")
    
    class Config:
        """Configurações do modelo."""
        schema_extra = {
            "example": {
                "error": "Not Found",
                "message": "Cliente não encontrado",
                "timestamp": "2024-01-15T10:35:00",
                "details": {
                    "client_id": 99999
                }
            }
        }

class HealthResponse(BaseModel):
    """Modelo para resposta de health check."""
    
    status: str = Field(..., description="Status da aplicação")
    timestamp: datetime = Field(..., description="Timestamp da verificação")
    database: str = Field(..., description="Status da conexão com banco de dados")
    version: str = Field(..., description="Versão da aplicação")
    
    class Config:
        """Configurações do modelo."""
        schema_extra = {
            "example": {
                "status": "healthy",
                "timestamp": "2024-01-15T10:35:00",
                "database": "connected",
                "version": "1.0.0"
            }
        }
