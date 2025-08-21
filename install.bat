@echo off
echo ========================================
echo    Instalacao do Risk Data Pipeline
echo ========================================
echo.

echo [1/4] Verificando Python...
python --version
if errorlevel 1 (
    echo ERRO: Python nao encontrado. Instale Python 3.9+ primeiro.
    pause
    exit /b 1
)

echo.
echo [2/4] Criando ambiente virtual...
python -m venv venv
if errorlevel 1 (
    echo ERRO: Falha ao criar ambiente virtual.
    pause
    exit /b 1
)

echo.
echo [3/4] Ativando ambiente virtual...
call venv\Scripts\activate.bat

echo.
echo [4/4] Instalando dependencias...
pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 (
    echo ERRO: Falha ao instalar dependencias.
    pause
    exit /b 1
)

pip install -r api/requirements.txt
if errorlevel 1 (
    echo ERRO: Falha ao instalar dependencias da API.
    pause
    exit /b 1
)

echo.
echo ========================================
echo    Instalacao concluida com sucesso!
echo ========================================
echo.
echo Para executar o projeto:
echo 1. Ative o ambiente virtual: venv\Scripts\activate.bat
echo 2. Execute o pipeline: python scripts/run_pipeline.py
echo 3. Inicie a API: cd api && python -m uvicorn app:app --reload
echo.
pause
