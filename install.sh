#!/bin/bash

echo "========================================"
echo "   Instalação do Risk Data Pipeline"
echo "========================================"
echo

echo "[1/4] Verificando Python..."
if ! command -v python3 &> /dev/null; then
    echo "ERRO: Python 3 não encontrado. Instale Python 3.9+ primeiro."
    exit 1
fi

python3 --version

echo
echo "[2/4] Criando ambiente virtual..."
python3 -m venv venv
if [ $? -ne 0 ]; then
    echo "ERRO: Falha ao criar ambiente virtual."
    exit 1
fi

echo
echo "[3/4] Ativando ambiente virtual..."
source venv/bin/activate

echo
echo "[4/4] Instalando dependências..."
pip install --upgrade pip
pip install -r requirements.txt
if [ $? -ne 0 ]; then
    echo "ERRO: Falha ao instalar dependências."
    exit 1
fi

pip install -r api/requirements.txt
if [ $? -ne 0 ]; then
    echo "ERRO: Falha ao instalar dependências da API."
    exit 1
fi

echo
echo "========================================"
echo "   Instalação concluída com sucesso!"
echo "========================================"
echo
echo "Para executar o projeto:"
echo "1. Ative o ambiente virtual: source venv/bin/activate"
echo "2. Execute o pipeline: python scripts/run_pipeline.py"
echo "3. Inicie a API: cd api && python -m uvicorn app:app --reload"
echo
