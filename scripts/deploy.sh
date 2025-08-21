#!/bin/bash

# Script de Deploy para Risk Data Pipeline & API
# Automatiza o processo de implantação em diferentes ambientes

set -e  # Para o script em caso de erro

# Cores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Função para logging
log() {
    echo -e "${BLUE}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1"
}

error() {
    echo -e "${RED}[ERRO]${NC} $1"
}

success() {
    echo -e "${GREEN}[SUCESSO]${NC} $1"
}

warning() {
    echo -e "${YELLOW}[AVISO]${NC} $1"
}

# Função para mostrar uso
show_usage() {
    echo "Uso: $0 [OPÇÕES]"
    echo ""
    echo "OPÇÕES:"
    echo "  -e, --environment ENV    Ambiente de deploy (local, staging, production)"
    echo "  -p, --profile PROFILE    Perfil AWS (opcional)"
    echo "  -r, --region REGION      Região AWS (padrão: us-east-1)"
    echo "  -s, --skip-tests         Pular execução de testes"
    echo "  -b, --skip-build         Pular build do Docker"
    echo "  -i, --skip-infra         Pular deploy da infraestrutura"
    echo "  -v, --verbose            Modo verboso"
    echo "  -h, --help               Mostrar esta ajuda"
    echo ""
    echo "EXEMPLOS:"
    echo "  $0 -e local                    # Deploy local"
    echo "  $0 -e staging -p dev           # Deploy staging com perfil AWS"
    echo "  $0 -e production -r us-west-2  # Deploy produção em região específica"
    echo ""
}

# Variáveis padrão
ENVIRONMENT="local"
AWS_PROFILE=""
AWS_REGION="us-east-1"
SKIP_TESTS=false
SKIP_BUILD=false
SKIP_INFRA=false
VERBOSE=false

# Parse argumentos
while [[ $# -gt 0 ]]; do
    case $1 in
        -e|--environment)
            ENVIRONMENT="$2"
            shift 2
            ;;
        -p|--profile)
            AWS_PROFILE="$2"
            shift 2
            ;;
        -r|--region)
            AWS_REGION="$2"
            shift 2
            ;;
        -s|--skip-tests)
            SKIP_TESTS=true
            shift
            ;;
        -b|--skip-build)
            SKIP_BUILD=true
            shift
            ;;
        -i|--skip-infra)
            SKIP_INFRA=true
            shift
            ;;
        -v|--verbose)
            VERBOSE=true
            shift
            ;;
        -h|--help)
            show_usage
            exit 0
            ;;
        *)
            error "Opção desconhecida: $1"
            show_usage
            exit 1
            ;;
    esac
done

# Validação do ambiente
if [[ ! "$ENVIRONMENT" =~ ^(local|staging|production)$ ]]; then
    error "Ambiente inválido: $ENVIRONMENT. Use: local, staging, ou production"
    exit 1
fi

# Configuração de logging
if [ "$VERBOSE" = true ]; then
    set -x
fi

# Função para verificar pré-requisitos
check_prerequisites() {
    log "Verificando pré-requisitos..."
    
    # Verificar Python
    if ! command -v python3 &> /dev/null; then
        error "Python 3 não encontrado"
        exit 1
    fi
    
    # Verificar Docker (exceto para deploy local)
    if [ "$ENVIRONMENT" != "local" ]; then
        if ! command -v docker &> /dev/null; then
            error "Docker não encontrado"
            exit 1
        fi
    fi
    
    # Verificar Terraform (exceto para deploy local)
    if [ "$ENVIRONMENT" != "local" ] && [ "$SKIP_INFRA" = false ]; then
        if ! command -v terraform &> /dev/null; then
            error "Terraform não encontrado"
            exit 1
        fi
    fi
    
    # Verificar AWS CLI (exceto para deploy local)
    if [ "$ENVIRONMENT" != "local" ]; then
        if ! command -v aws &> /dev/null; then
            error "AWS CLI não encontrado"
            exit 1
        fi
        
        # Verificar credenciais AWS
        if [ -n "$AWS_PROFILE" ]; then
            if ! aws sts get-caller-identity --profile "$AWS_PROFILE" &> /dev/null; then
                error "Credenciais AWS inválidas para o perfil: $AWS_PROFILE"
                exit 1
            fi
        else
            if ! aws sts get-caller-identity &> /dev/null; then
                error "Credenciais AWS não configuradas"
                exit 1
            fi
        fi
    fi
    
    success "Pré-requisitos verificados com sucesso"
}

# Função para executar testes
run_tests() {
    if [ "$SKIP_TESTS" = true ]; then
        warning "Testes pulados conforme solicitado"
        return
    fi
    
    log "Executando testes..."
    
    # Instalar dependências de teste
    pip install -r requirements.txt
    
    # Executar testes unitários
    log "Executando testes unitários..."
    python -m pytest tests/test_etl.py -v --cov=ingestao --cov=processamento --cov-report=term-missing
    
    # Executar testes de API
    log "Executando testes de API..."
    python -m pytest tests/test_api.py -v --cov=api --cov-report=term-missing
    
    success "Testes executados com sucesso"
}

# Função para build do Docker
build_docker() {
    if [ "$SKIP_BUILD" = true ]; then
        warning "Build do Docker pulado conforme solicitado"
        return
    fi
    
    if [ "$ENVIRONMENT" = "local" ]; then
        log "Build do Docker não necessário para deploy local"
        return
    fi
    
    log "Construindo imagem Docker..."
    
    # Definir tag da imagem
    IMAGE_TAG="risk-pipeline:${ENVIRONMENT}-$(date +%Y%m%d-%H%M%S)"
    
    # Build da imagem
    docker build -t "$IMAGE_TAG" .
    
    # Tag para ECR se necessário
    if [ "$ENVIRONMENT" != "local" ]; then
        # Obter URL do ECR
        if [ -n "$AWS_PROFILE" ]; then
            ECR_URL=$(aws ecr describe-repositories --repository-names risk-pipeline --profile "$AWS_PROFILE" --region "$AWS_REGION" --query 'repositories[0].repositoryUri' --output text 2>/dev/null || echo "")
        else
            ECR_URL=$(aws ecr describe-repositories --repository-names risk-pipeline --region "$AWS_REGION" --query 'repositories[0].repositoryUri' --output text 2>/dev/null || echo "")
        fi
        
        if [ -n "$ECR_URL" ]; then
            log "Tagging imagem para ECR: $ECR_URL"
            docker tag "$IMAGE_TAG" "$ECR_URL:latest"
            docker tag "$IMAGE_TAG" "$ECR_URL:${ENVIRONMENT}"
            
            # Login no ECR
            if [ -n "$AWS_PROFILE" ]; then
                aws ecr get-login-password --profile "$AWS_PROFILE" --region "$AWS_REGION" | docker login --username AWS --password-stdin "$ECR_URL"
            else
                aws ecr get-login-password --region "$AWS_REGION" | docker login --username AWS --password-stdin "$ECR_URL"
            fi
            
            # Push para ECR
            log "Fazendo push para ECR..."
            docker push "$ECR_URL:latest"
            docker push "$ECR_URL:${ENVIRONMENT}"
        fi
    fi
    
    success "Build do Docker concluído"
}

# Função para deploy da infraestrutura
deploy_infrastructure() {
    if [ "$SKIP_INFRA" = true ]; then
        warning "Deploy da infraestrutura pulado conforme solicitado"
        return
    fi
    
    if [ "$ENVIRONMENT" = "local" ]; then
        log "Deploy da infraestrutura não necessário para deploy local"
        return
    fi
    
    log "Deploy da infraestrutura AWS..."
    
    cd infra
    
    # Inicializar Terraform
    log "Inicializando Terraform..."
    terraform init
    
    # Selecionar workspace
    log "Selecionando workspace: $ENVIRONMENT"
    terraform workspace select "$ENVIRONMENT" || terraform workspace new "$ENVIRONMENT"
    
    # Configurar variáveis
    export TF_VAR_environment="$ENVIRONMENT"
    export TF_VAR_aws_region="$AWS_REGION"
    
    # Se tiver perfil AWS, configurar
    if [ -n "$AWS_PROFILE" ]; then
        export AWS_PROFILE="$AWS_PROFILE"
    fi
    
    # Plan do Terraform
    log "Executando terraform plan..."
    terraform plan -out="${ENVIRONMENT}.tfplan"
    
    # Apply do Terraform
    log "Executando terraform apply..."
    terraform apply "${ENVIRONMENT}.tfplan"
    
    cd ..
    
    success "Infraestrutura AWS deployada com sucesso"
}

# Função para deploy da aplicação
deploy_application() {
    log "Deploy da aplicação..."
    
    if [ "$ENVIRONMENT" = "local" ]; then
        # Deploy local
        log "Iniciando aplicação localmente..."
        
        # Instalar dependências
        pip install -r requirements.txt
        pip install -r api/requirements.txt
        
        # Executar pipeline de dados
        log "Executando pipeline de dados..."
        python scripts/run_pipeline.py --data-dir ./data --num-clients 100 --num-transactions 1000
        
        # Iniciar API
        log "Iniciando API FastAPI..."
        cd api
        python -m uvicorn app:app --host 0.0.0.0 --port 8000 --reload &
        API_PID=$!
        cd ..
        
        success "Aplicação iniciada localmente"
        log "API disponível em: http://localhost:8000"
        log "Documentação: http://localhost:8000/docs"
        log "Para parar a aplicação, pressione Ctrl+C"
        
        # Aguardar interrupção
        trap "kill $API_PID; exit" INT
        wait $API_PID
        
    else
        # Deploy em ambiente cloud
        log "Deploy em ambiente cloud: $ENVIRONMENT"
        
        # Atualizar serviço ECS
        if [ -n "$AWS_PROFILE" ]; then
            aws ecs update-service \
                --cluster "risk-pipeline-cluster" \
                --service "risk-pipeline-service" \
                --force-new-deployment \
                --profile "$AWS_PROFILE" \
                --region "$AWS_REGION"
        else
            aws ecs update-service \
                --cluster "risk-pipeline-cluster" \
                --service "risk-pipeline-service" \
                --force-new-deployment \
                --region "$AWS_REGION"
        fi
        
        success "Aplicação deployada em $ENVIRONMENT"
    fi
}

# Função para validação pós-deploy
post_deploy_validation() {
    log "Executando validações pós-deploy..."
    
    if [ "$ENVIRONMENT" = "local" ]; then
        # Validação local
        sleep 5  # Aguardar API inicializar
        
        # Testar health check
        if curl -f http://localhost:8000/health &> /dev/null; then
            success "Health check da API OK"
        else
            error "Health check da API falhou"
            return 1
        fi
        
        # Testar endpoint principal
        if curl -f http://localhost:8000/risks/metrics &> /dev/null; then
            success "Endpoint de métricas OK"
        else
            error "Endpoint de métricas falhou"
            return 1
        fi
        
    else
        # Validação em ambiente cloud
        log "Aguardando serviço ECS estabilizar..."
        sleep 30
        
        # Obter URL do load balancer
        if [ -n "$AWS_PROFILE" ]; then
            SERVICE_URL=$(aws elbv2 describe-load-balancers --profile "$AWS_PROFILE" --region "$AWS_REGION" --query 'LoadBalancers[?contains(LoadBalancerName, `risk-pipeline`)].DNSName' --output text)
        else
            SERVICE_URL=$(aws elbv2 describe-load-balancers --region "$AWS_REGION" --query 'LoadBalancers[?contains(LoadBalancerName, `risk-pipeline`)].DNSName' --output text)
        fi
        
        if [ -n "$SERVICE_URL" ]; then
            # Testar health check
            if curl -f "http://$SERVICE_URL/health" &> /dev/null; then
                success "Health check da API OK"
            else
                error "Health check da API falhou"
                return 1
            fi
        fi
    fi
    
    success "Validações pós-deploy concluídas"
}

# Função principal
main() {
    log "Iniciando deploy para ambiente: $ENVIRONMENT"
    
    # Verificar pré-requisitos
    check_prerequisites
    
    # Executar testes
    run_tests
    
    # Build do Docker
    build_docker
    
    # Deploy da infraestrutura
    deploy_infrastructure
    
    # Deploy da aplicação
    deploy_application
    
    # Validação pós-deploy
    post_deploy_validation
    
    success "Deploy concluído com sucesso para $ENVIRONMENT!"
    
    if [ "$ENVIRONMENT" = "local" ]; then
        echo ""
        echo "🎉 Aplicação iniciada com sucesso!"
        echo "📊 API: http://localhost:8000"
        echo "📚 Docs: http://localhost:8000/docs"
        echo "🔍 Health: http://localhost:8000/health"
        echo ""
        echo "Para parar a aplicação, pressione Ctrl+C"
    fi
}

# Executar função principal
main "$@"
