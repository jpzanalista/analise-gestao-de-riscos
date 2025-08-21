@echo off
REM Script de Deploy para Risk Data Pipeline & API (Windows)
REM Automatiza o processo de implantação em diferentes ambientes

setlocal enabledelayedexpansion

REM Configurações padrão
set ENVIRONMENT=local
set AWS_PROFILE=
set AWS_REGION=us-east-1
set SKIP_TESTS=false
set SKIP_BUILD=false
set SKIP_INFRA=false
set VERBOSE=false

REM Parse argumentos
:parse_args
if "%~1"=="" goto :main
if "%~1"=="-e" (
    set ENVIRONMENT=%~2
    shift
    shift
    goto :parse_args
)
if "%~1"=="--environment" (
    set ENVIRONMENT=%~2
    shift
    shift
    goto :parse_args
)
if "%~1"=="-p" (
    set AWS_PROFILE=%~2
    shift
    shift
    goto :parse_args
)
if "%~1"=="--profile" (
    set AWS_PROFILE=%~2
    shift
    shift
    goto :parse_args
)
if "%~1"=="-r" (
    set AWS_REGION=%~2
    shift
    shift
    goto :parse_args
)
if "%~1"=="--region" (
    set AWS_REGION=%~2
    shift
    shift
    goto :parse_args
)
if "%~1"=="-s" (
    set SKIP_TESTS=true
    shift
    goto :parse_args
)
if "%~1"=="--skip-tests" (
    set SKIP_TESTS=true
    shift
    goto :parse_args
)
if "%~1"=="-b" (
    set SKIP_BUILD=true
    shift
    goto :parse_args
)
if "%~1"=="--skip-build" (
    set SKIP_BUILD=true
    shift
    goto :parse_args
)
if "%~1"=="-i" (
    set SKIP_INFRA=true
    shift
    goto :parse_args
)
if "%~1"=="--skip-infra" (
    set SKIP_INFRA=true
    shift
    goto :parse_args
)
if "%~1"=="-v" (
    set VERBOSE=true
    shift
    goto :parse_args
)
if "%~1"=="--verbose" (
    set VERBOSE=true
    shift
    goto :parse_args
)
if "%~1"=="-h" (
    call :show_usage
    exit /b 0
)
if "%~1"=="--help" (
    call :show_usage
    exit /b 0
)
echo [ERRO] Opção desconhecida: %~1
call :show_usage
exit /b 1

:show_usage
echo Uso: %0 [OPÇÕES]
echo.
echo OPÇÕES:
echo   -e, --environment ENV    Ambiente de deploy (local, staging, production)
echo   -p, --profile PROFILE    Perfil AWS (opcional)
echo   -r, --region REGION      Região AWS (padrão: us-east-1)
echo   -s, --skip-tests         Pular execução de testes
echo   -b, --skip-build         Pular build do Docker
echo   -i, --skip-infra         Pular deploy da infraestrutura
echo   -v, --verbose            Modo verboso
echo   -h, --help               Mostrar esta ajuda
echo.
echo EXEMPLOS:
echo   %0 -e local                    # Deploy local
echo   %0 -e staging -p dev           # Deploy staging com perfil AWS
echo   %0 -e production -r us-west-2  # Deploy produção em região específica
echo.
exit /b 0

:log
echo [%date% %time%] %~1
exit /b 0

:error
echo [ERRO] %~1
exit /b 1

:success
echo [SUCESSO] %~1
exit /b 0

:warning
echo [AVISO] %~1
exit /b 0

:check_prerequisites
call :log "Verificando pré-requisitos..."

REM Verificar Python
python --version >nul 2>&1
if errorlevel 1 (
    call :error "Python não encontrado"
    exit /b 1
)

REM Verificar Docker (exceto para deploy local)
if not "%ENVIRONMENT%"=="local" (
    docker --version >nul 2>&1
    if errorlevel 1 (
        call :error "Docker não encontrado"
        exit /b 1
    )
)

REM Verificar Terraform (exceto para deploy local)
if not "%ENVIRONMENT%"=="local" (
    if "%SKIP_INFRA%"=="false" (
        terraform --version >nul 2>&1
        if errorlevel 1 (
            call :error "Terraform não encontrado"
            exit /b 1
        )
    )
)

REM Verificar AWS CLI (exceto para deploy local)
if not "%ENVIRONMENT%"=="local" (
    aws --version >nul 2>&1
    if errorlevel 1 (
        call :error "AWS CLI não encontrado"
        exit /b 1
    )
    
    REM Verificar credenciais AWS
    if not "%AWS_PROFILE%"=="" (
        aws sts get-caller-identity --profile "%AWS_PROFILE%" >nul 2>&1
        if errorlevel 1 (
            call :error "Credenciais AWS inválidas para o perfil: %AWS_PROFILE%"
            exit /b 1
        )
    ) else (
        aws sts get-caller-identity >nul 2>&1
        if errorlevel 1 (
            call :error "Credenciais AWS não configuradas"
            exit /b 1
        )
    )
)

call :success "Pré-requisitos verificados com sucesso"
exit /b 0

:run_tests
if "%SKIP_TESTS%"=="true" (
    call :warning "Testes pulados conforme solicitado"
    exit /b 0
)

call :log "Executando testes..."

REM Instalar dependências de teste
pip install -r requirements.txt

REM Executar testes unitários
call :log "Executando testes unitários..."
python -m pytest tests/test_etl.py -v --cov=ingestao --cov=processamento --cov-report=term-missing

REM Executar testes de API
call :log "Executando testes de API..."
python -m pytest tests/test_api.py -v --cov=api --cov-report=term-missing

call :success "Testes executados com sucesso"
exit /b 0

:build_docker
if "%SKIP_BUILD%"=="true" (
    call :warning "Build do Docker pulado conforme solicitado"
    exit /b 0
)

if "%ENVIRONMENT%"=="local" (
    call :log "Build do Docker não necessário para deploy local"
    exit /b 0
)

call :log "Construindo imagem Docker..."

REM Definir tag da imagem
for /f "tokens=2 delims==" %%a in ('wmic OS Get localdatetime /value') do set "dt=%%a"
set "YEAR=%dt:~2,2%"
set "MONTH=%dt:~4,2%"
set "DAY=%dt:~6,2%"
set "HOUR=%dt:~8,2%"
set "MINUTE=%dt:~10,2%"
set "SECOND=%dt:~12,2%"
set "IMAGE_TAG=risk-pipeline:%ENVIRONMENT%-%YEAR%%MONTH%%DAY%-%HOUR%%MINUTE%"

REM Build da imagem
docker build -t "%IMAGE_TAG%" .

call :success "Build do Docker concluído"
exit /b 0

:deploy_infrastructure
if "%SKIP_INFRA%"=="true" (
    call :warning "Deploy da infraestrutura pulado conforme solicitado"
    exit /b 0
)

if "%ENVIRONMENT%"=="local" (
    call :log "Deploy da infraestrutura não necessário para deploy local"
    exit /b 0
)

call :log "Deploy da infraestrutura AWS..."

cd infra

REM Inicializar Terraform
call :log "Inicializando Terraform..."
terraform init

REM Selecionar workspace
call :log "Selecionando workspace: %ENVIRONMENT%"
terraform workspace select "%ENVIRONMENT%" 2>nul || terraform workspace new "%ENVIRONMENT%"

REM Configurar variáveis
set TF_VAR_environment=%ENVIRONMENT%
set TF_VAR_aws_region=%AWS_REGION%

REM Se tiver perfil AWS, configurar
if not "%AWS_PROFILE%"=="" (
    set AWS_PROFILE=%AWS_PROFILE%
)

REM Plan do Terraform
call :log "Executando terraform plan..."
terraform plan -out="%ENVIRONMENT%.tfplan"

REM Apply do Terraform
call :log "Executando terraform apply..."
terraform apply "%ENVIRONMENT%.tfplan"

cd ..

call :success "Infraestrutura AWS deployada com sucesso"
exit /b 0

:deploy_application
call :log "Deploy da aplicação..."

if "%ENVIRONMENT%"=="local" (
    REM Deploy local
    call :log "Iniciando aplicação localmente..."
    
    REM Instalar dependências
    pip install -r requirements.txt
    pip install -r api/requirements.txt
    
    REM Executar pipeline de dados
    call :log "Executando pipeline de dados..."
    python scripts/run_pipeline.py --data-dir ./data --num-clients 100 --num-transactions 1000
    
    REM Iniciar API
    call :log "Iniciando API FastAPI..."
    cd api
    start "Risk Pipeline API" python -m uvicorn app:app --host 0.0.0.0 --port 8000 --reload
    cd ..
    
    call :success "Aplicação iniciada localmente"
    call :log "API disponível em: http://localhost:8000"
    call :log "Documentação: http://localhost:8000/docs"
    call :log "Para parar a aplicação, feche a janela do terminal"
    
    pause
    exit /b 0
) else (
    REM Deploy em ambiente cloud
    call :log "Deploy em ambiente cloud: %ENVIRONMENT%"
    
    REM Atualizar serviço ECS
    if not "%AWS_PROFILE%"=="" (
        aws ecs update-service --cluster "risk-pipeline-cluster" --service "risk-pipeline-service" --force-new-deployment --profile "%AWS_PROFILE%" --region "%AWS_REGION%"
    ) else (
        aws ecs update-service --cluster "risk-pipeline-cluster" --service "risk-pipeline-service" --force-new-deployment --region "%AWS_REGION%"
    )
    
    call :success "Aplicação deployada em %ENVIRONMENT%"
)

exit /b 0

:post_deploy_validation
call :log "Executando validações pós-deploy..."

if "%ENVIRONMENT%"=="local" (
    REM Validação local
    timeout /t 5 /nobreak >nul
    
    REM Testar health check
    curl -f http://localhost:8000/health >nul 2>&1
    if errorlevel 1 (
        call :error "Health check da API falhou"
        exit /b 1
    )
    call :success "Health check da API OK"
    
    REM Testar endpoint principal
    curl -f http://localhost:8000/risks/metrics >nul 2>&1
    if errorlevel 1 (
        call :error "Endpoint de métricas falhou"
        exit /b 1
    )
    call :success "Endpoint de métricas OK"
) else (
    REM Validação em ambiente cloud
    call :log "Aguardando serviço ECS estabilizar..."
    timeout /t 30 /nobreak >nul
    
    REM Obter URL do load balancer
    if not "%AWS_PROFILE%"=="" (
        for /f "tokens=*" %%i in ('aws elbv2 describe-load-balancers --profile "%AWS_PROFILE%" --region "%AWS_REGION%" --query "LoadBalancers[?contains(LoadBalancerName, `risk-pipeline`)].DNSName" --output text') do set SERVICE_URL=%%i
    ) else (
        for /f "tokens=*" %%i in ('aws elbv2 describe-load-balancers --region "%AWS_REGION%" --query "LoadBalancers[?contains(LoadBalancerName, `risk-pipeline`)].DNSName" --output text') do set SERVICE_URL=%%i
    )
    
    if not "%SERVICE_URL%"=="" (
        REM Testar health check
        curl -f "http://%SERVICE_URL%/health" >nul 2>&1
        if errorlevel 1 (
            call :error "Health check da API falhou"
            exit /b 1
        )
        call :success "Health check da API OK"
    )
)

call :success "Validações pós-deploy concluídas"
exit /b 0

:main
call :log "Iniciando deploy para ambiente: %ENVIRONMENT%"

REM Verificar pré-requisitos
call :check_prerequisites

REM Executar testes
call :run_tests

REM Build do Docker
call :build_docker

REM Deploy da infraestrutura
call :deploy_infrastructure

REM Deploy da aplicação
call :deploy_application

REM Validação pós-deploy
call :post_deploy_validation

call :success "Deploy concluído com sucesso para %ENVIRONMENT%!"

if "%ENVIRONMENT%"=="local" (
    echo.
    echo 🎉 Aplicação iniciada com sucesso!
    echo 📊 API: http://localhost:8000
    echo 📚 Docs: http://localhost:8000/docs
    echo 🔍 Health: http://localhost:8000/health
    echo.
    echo Para parar a aplicação, feche a janela do terminal
)

exit /b 0
