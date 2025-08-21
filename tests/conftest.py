"""
Configuração global para testes.
Define fixtures e configurações compartilhadas entre todos os testes.
"""

import pytest
import asyncio
import tempfile
import os
from pathlib import Path
from unittest.mock import Mock, patch

# Configuração para testes assíncronos
@pytest.fixture(scope="session")
def event_loop():
    """Cria um event loop para testes assíncronos."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture
def temp_data_dir():
    """Cria um diretório temporário para dados de teste."""
    with tempfile.TemporaryDirectory() as temp_dir:
        # Cria estrutura de diretórios
        data_dir = Path(temp_dir) / "data"
        (data_dir / "raw" / "oracle").mkdir(parents=True, exist_ok=True)
        (data_dir / "raw" / "api").mkdir(parents=True, exist_ok=True)
        (data_dir / "raw" / "logs").mkdir(parents=True, exist_ok=True)
        (data_dir / "processed").mkdir(parents=True, exist_ok=True)
        
        yield data_dir

@pytest.fixture
def mock_mongodb():
    """Mock do MongoDB para testes."""
    mock_db = Mock()
    mock_db.get_client = Mock()
    mock_db.get_clients = Mock()
    mock_db.get_risk_metrics = Mock()
    mock_db.get_segment_analysis = Mock()
    mock_db.get_risk_alerts = Mock()
    mock_db.search_clients = Mock()
    mock_db.ping = Mock(return_value=True)
    return mock_db

@pytest.fixture
def sample_client_data():
    """Dados de exemplo de cliente para testes."""
    return {
        "client_id": 12345,
        "client_name": "Empresa ABC Ltda",
        "segment": "PJ",
        "risk_category": "Médio",
        "credit_limit": 500000.00,
        "current_balance": 150000.00,
        "days_overdue": 5,
        "total_transactions": 50,
        "avg_transaction_value": 3000.00,
        "last_transaction_date": "2024-01-15T10:30:00",
        "registration_date": "2020-01-15T10:30:00",
        "status": "Ativo"
    }

@pytest.fixture
def sample_transaction_data():
    """Dados de exemplo de transação para testes."""
    return {
        "transaction_id": 98765,
        "client_id": 12345,
        "transaction_date": "2024-01-15T10:30:00",
        "transaction_type": "Compra",
        "amount": 1500.00,
        "status": "Aprovada",
        "merchant_category": "Varejo",
        "risk_flag": False,
        "created_at": "2024-01-15T10:30:00",
        "updated_at": "2024-01-15T10:30:00"
    }

@pytest.fixture
def sample_log_entry():
    """Exemplo de entrada de log para testes."""
    return "2024-01-15 10:30:00 [TRANSACTION] Client:12345 Amount:1500.50 Status:APROVADA"

@pytest.fixture
def mock_aws_credentials():
    """Mock das credenciais AWS para testes."""
    with patch.dict(os.environ, {
        'AWS_ACCESS_KEY_ID': 'test-access-key',
        'AWS_SECRET_ACCESS_KEY': 'test-secret-key',
        'AWS_DEFAULT_REGION': 'us-east-1'
    }):
        yield

@pytest.fixture
def mock_mongodb_connection():
    """Mock da conexão MongoDB para testes."""
    with patch('motor.motor_asyncio.AsyncIOMotorClient') as mock_client:
        mock_client.return_value.admin.command.return_value = True
        yield mock_client
