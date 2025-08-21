#!/usr/bin/env python3
"""
API REST para análise de riscos.
Fornece endpoints para consulta de dados de clientes e métricas de risco.
"""

from fastapi import FastAPI, HTTPException, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn
import logging
from datetime import datetime
from typing import List, Optional, Dict, Any
import os

from .models import ClientRisk, RiskMetrics, ClientResponse, MetricsResponse
from .database import get_database, MongoDB

# Configuração de logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Criação da aplicação FastAPI
app = FastAPI(
    title="Risk Analysis API",
    description="API para análise de riscos de clientes",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configuração de CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Em produção, especifique os domínios permitidos
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Instância do banco de dados
db: Optional[MongoDB] = None

@app.on_event("startup")
async def startup_event():
    """Inicializa a conexão com o banco de dados na inicialização."""
    global db
    try:
        db = await get_database()
        logger.info("Conexão com MongoDB estabelecida")
    except Exception as e:
        logger.error(f"Erro ao conectar com MongoDB: {e}")
        raise

@app.on_event("shutdown")
async def shutdown_event():
    """Fecha a conexão com o banco de dados no encerramento."""
    if db:
        await db.close()
        logger.info("Conexão com MongoDB fechada")

@app.get("/", response_model=Dict[str, str])
async def root():
    """Endpoint raiz da API."""
    return {
        "message": "Risk Analysis API",
        "version": "1.0.0",
        "status": "running",
        "timestamp": datetime.now().isoformat()
    }

@app.get("/health", response_model=Dict[str, Any])
async def health_check():
    """Endpoint de verificação de saúde da aplicação."""
    try:
        # Verifica conexão com MongoDB
        if db:
            await db.ping()
            db_status = "connected"
        else:
            db_status = "disconnected"
        
        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "database": db_status,
            "version": "1.0.0"
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail="Service unhealthy")

@app.get("/risks/client/{client_id}", response_model=ClientResponse)
async def get_client_risk(
    client_id: int,
    include_metrics: bool = Query(False, description="Incluir métricas detalhadas")
):
    """
    Obtém dados de risco de um cliente específico.
    
    Args:
        client_id: ID do cliente
        include_metrics: Se deve incluir métricas detalhadas
        
    Returns:
        Dados do cliente com informações de risco
    """
    try:
        if not db:
            raise HTTPException(status_code=503, detail="Database not available")
        
        # Busca cliente no MongoDB
        client_data = await db.get_client(client_id)
        
        if not client_data:
            raise HTTPException(
                status_code=404, 
                detail=f"Cliente com ID {client_id} não encontrado"
            )
        
        # Converte para modelo Pydantic
        client_risk = ClientRisk(**client_data)
        
        # Prepara resposta
        response = ClientResponse(
            client=client_risk,
            retrieved_at=datetime.now(),
            source="mongodb"
        )
        
        # Adiciona métricas se solicitado
        if include_metrics:
            metrics = await db.get_client_metrics(client_id)
            if metrics:
                response.metrics = RiskMetrics(**metrics)
        
        logger.info(f"Dados do cliente {client_id} recuperados com sucesso")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao buscar cliente {client_id}: {e}")
        raise HTTPException(status_code=500, detail="Erro interno do servidor")

@app.get("/risks/clients", response_model=List[ClientResponse])
async def get_clients_risk(
    segment: Optional[str] = Query(None, description="Filtrar por segmento (PJ/PF)"),
    risk_level: Optional[str] = Query(None, description="Filtrar por nível de risco (Baixo/Médio/Alto)"),
    limit: int = Query(100, ge=1, le=1000, description="Número máximo de resultados"),
    offset: int = Query(0, ge=0, description="Número de registros para pular")
):
    """
    Lista clientes com dados de risco, com opções de filtro.
    
    Args:
        segment: Filtro por segmento
        risk_level: Filtro por nível de risco
        limit: Limite de resultados
        offset: Offset para paginação
        
    Returns:
        Lista de clientes com dados de risco
    """
    try:
        if not db:
            raise HTTPException(status_code=503, detail="Database not available")
        
        # Constrói filtros
        filters = {}
        if segment:
            filters["segment"] = segment
        if risk_level:
            filters["risk_level_final"] = risk_level
        
        # Busca clientes no MongoDB
        clients_data = await db.get_clients(filters, limit, offset)
        
        # Converte para modelos Pydantic
        responses = []
        for client_data in clients_data:
            client_risk = ClientRisk(**client_data)
            response = ClientResponse(
                client=client_risk,
                retrieved_at=datetime.now(),
                source="mongodb"
            )
            responses.append(response)
        
        logger.info(f"{len(responses)} clientes recuperados com filtros: {filters}")
        return responses
        
    except Exception as e:
        logger.error(f"Erro ao buscar clientes: {e}")
        raise HTTPException(status_code=500, detail="Erro interno do servidor")

@app.get("/risks/metrics", response_model=MetricsResponse)
async def get_risk_metrics(
    segment: Optional[str] = Query(None, description="Filtrar por segmento"),
    date_from: Optional[str] = Query(None, description="Data inicial (YYYY-MM-DD)"),
    date_to: Optional[str] = Query(None, description="Data final (YYYY-MM-DD)")
):
    """
    Obtém métricas agregadas de risco.
    
    Args:
        segment: Filtro por segmento
        date_from: Data inicial para filtro
        date_to: Data final para filtro
        
    Returns:
        Métricas agregadas de risco
    """
    try:
        if not db:
            raise HTTPException(status_code=503, detail="Database not available")
        
        # Constrói filtros de data
        date_filters = {}
        if date_from:
            try:
                date_filters["date_from"] = datetime.fromisoformat(date_from)
            except ValueError:
                raise HTTPException(status_code=400, detail="Formato de data inválido")
        
        if date_to:
            try:
                date_filters["date_to"] = datetime.fromisoformat(date_to)
            except ValueError:
                raise HTTPException(status_code=400, detail="Formato de data inválido")
        
        # Busca métricas no MongoDB
        metrics_data = await db.get_risk_metrics(segment, date_filters)
        
        if not metrics_data:
            raise HTTPException(status_code=404, detail="Métricas não encontradas")
        
        # Converte para modelo Pydantic
        metrics = RiskMetrics(**metrics_data)
        
        response = MetricsResponse(
            metrics=metrics,
            segment=segment,
            date_range={
                "from": date_from,
                "to": date_to
            },
            retrieved_at=datetime.now()
        )
        
        logger.info(f"Métricas recuperadas para segmento: {segment}")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao buscar métricas: {e}")
        raise HTTPException(status_code=500, detail="Erro interno do servidor")

@app.get("/risks/segments", response_model=Dict[str, Any])
async def get_segment_analysis():
    """
    Obtém análise de risco por segmento.
    
    Returns:
        Análise detalhada por segmento
    """
    try:
        if not db:
            raise HTTPException(status_code=503, detail="Database not available")
        
        # Busca análise por segmento
        segment_data = await db.get_segment_analysis()
        
        if not segment_data:
            raise HTTPException(status_code=404, detail="Análise por segmento não encontrada")
        
        response = {
            "segments": segment_data,
            "retrieved_at": datetime.now().isoformat(),
            "total_segments": len(segment_data)
        }
        
        logger.info("Análise por segmento recuperada")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao buscar análise por segmento: {e}")
        raise HTTPException(status_code=500, detail="Erro interno do servidor")

@app.get("/risks/alerts", response_model=List[Dict[str, Any]])
async def get_risk_alerts(
    risk_level: Optional[str] = Query(None, description="Filtrar por nível de risco"),
    limit: int = Query(50, ge=1, le=200, description="Número máximo de alertas")
):
    """
    Obtém alertas de risco recentes.
    
    Args:
        risk_level: Filtro por nível de risco
        limit: Limite de resultados
        
    Returns:
        Lista de alertas de risco
    """
    try:
        if not db:
            raise HTTPException(status_code=503, detail="Database not available")
        
        # Busca alertas no MongoDB
        alerts = await db.get_risk_alerts(risk_level, limit)
        
        response = []
        for alert in alerts:
            response.append({
                "client_id": alert.get("client_id"),
                "client_name": alert.get("client_name"),
                "risk_level": alert.get("risk_level_final"),
                "risk_score": alert.get("composite_risk_score"),
                "alert_type": "high_risk" if alert.get("composite_risk_score", 0) > 0.6 else "medium_risk",
                "created_at": alert.get("processed_at"),
                "details": {
                    "credit_utilization": alert.get("credit_utilization"),
                    "days_overdue": alert.get("days_overdue"),
                    "approval_rate": alert.get("approval_rate")
                }
            })
        
        logger.info(f"{len(response)} alertas de risco recuperados")
        return response
        
    except Exception as e:
        logger.error(f"Erro ao buscar alertas: {e}")
        raise HTTPException(status_code=500, detail="Erro interno do servidor")

@app.get("/risks/search", response_model=List[ClientResponse])
async def search_clients(
    query: str = Query(..., description="Termo de busca (nome do cliente)"),
    limit: int = Query(20, ge=1, le=100, description="Número máximo de resultados")
):
    """
    Busca clientes por nome.
    
    Args:
        query: Termo de busca
        limit: Limite de resultados
        
    Returns:
        Lista de clientes que correspondem à busca
    """
    try:
        if not db:
            raise HTTPException(status_code=503, detail="Database not available")
        
        # Busca clientes no MongoDB
        clients_data = await db.search_clients(query, limit)
        
        # Converte para modelos Pydantic
        responses = []
        for client_data in clients_data:
            client_risk = ClientRisk(**client_data)
            response = ClientResponse(
                client=client_risk,
                retrieved_at=datetime.now(),
                source="mongodb"
            )
            responses.append(response)
        
        logger.info(f"Busca por '{query}' retornou {len(responses)} resultados")
        return responses
        
    except Exception as e:
        logger.error(f"Erro na busca por '{query}': {e}")
        raise HTTPException(status_code=500, detail="Erro interno do servidor")

@app.exception_handler(404)
async def not_found_handler(request, exc):
    """Handler para erros 404."""
    return JSONResponse(
        status_code=404,
        content={
            "error": "Not Found",
            "message": "O recurso solicitado não foi encontrado",
            "timestamp": datetime.now().isoformat()
        }
    )

@app.exception_handler(500)
async def internal_error_handler(request, exc):
    """Handler para erros 500."""
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal Server Error",
            "message": "Erro interno do servidor",
            "timestamp": datetime.now().isoformat()
        }
    )

if __name__ == "__main__":
    # Configurações do servidor
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    reload = os.getenv("RELOAD", "true").lower() == "true"
    
    logger.info(f"Iniciando servidor na porta {port}")
    uvicorn.run(
        "app:app",
        host=host,
        port=port,
        reload=reload,
        log_level="info"
    )
