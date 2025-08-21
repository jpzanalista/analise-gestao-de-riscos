-- =====================================================
-- CONSULTAS SQL COMPLEXAS PARA ANÁLISE DE RISCOS
-- =====================================================

-- 1. ANÁLISE DE CONCENTRAÇÃO DE RISCO POR SEGMENTO
-- Identifica segmentos com alta concentração de risco
WITH segment_risk_analysis AS (
    SELECT 
        c.segment,
        COUNT(*) as total_clients,
        SUM(c.current_balance) as total_exposure,
        AVG(c.credit_utilization) as avg_credit_utilization,
        COUNT(CASE WHEN c.risk_category = 'Alto' THEN 1 END) as high_risk_clients,
        COUNT(CASE WHEN c.days_overdue > 30 THEN 1 END) as overdue_clients,
        SUM(CASE WHEN c.risk_category = 'Alto' THEN c.current_balance ELSE 0 END) as high_risk_exposure
    FROM clients c
    WHERE c.status = 'Ativo'
    GROUP BY c.segment
),
risk_concentration AS (
    SELECT 
        segment,
        total_clients,
        total_exposure,
        high_risk_clients,
        high_risk_exposure,
        ROUND((high_risk_clients / total_clients) * 100, 2) as high_risk_percentage,
        ROUND((high_risk_exposure / total_exposure) * 100, 2) as high_risk_exposure_percentage,
        CASE 
            WHEN (high_risk_clients / total_clients) > 0.3 THEN 'ALTO'
            WHEN (high_risk_clients / total_clients) > 0.15 THEN 'MÉDIO'
            ELSE 'BAIXO'
        END as concentration_level
    FROM segment_risk_analysis
)
SELECT * FROM risk_concentration
ORDER BY high_risk_percentage DESC;

-- 2. ANÁLISE DE COMPORTAMENTO DE TRANSAÇÕES POR CLIENTE
-- Identifica padrões suspeitos de transações
WITH client_transaction_patterns AS (
    SELECT 
        t.client_id,
        c.client_name,
        c.segment,
        COUNT(*) as total_transactions,
        SUM(t.amount) as total_amount,
        AVG(t.amount) as avg_amount,
        MAX(t.amount) as max_amount,
        COUNT(CASE WHEN t.amount > 10000 THEN 1 END) as high_value_transactions,
        COUNT(CASE WHEN t.status = 'Rejeitada' THEN 1 END) as rejected_transactions,
        COUNT(CASE WHEN t.risk_flag = 1 THEN 1 END) as risk_transactions,
        ROUND(
            COUNT(CASE WHEN t.status = 'Rejeitada' THEN 1 END) / COUNT(*) * 100, 2
        ) as rejection_rate,
        ROUND(
            COUNT(CASE WHEN t.risk_flag = 1 THEN 1 END) / COUNT(*) * 100, 2
        ) as risk_transaction_rate
    FROM transactions t
    JOIN clients c ON t.client_id = c.client_id
    WHERE t.transaction_date >= SYSDATE - 90  -- Últimos 90 dias
    GROUP BY t.client_id, c.client_name, c.segment
),
suspicious_patterns AS (
    SELECT 
        *,
        CASE 
            WHEN rejection_rate > 20 THEN 'ALTA_REJEIÇÃO'
            WHEN risk_transaction_rate > 15 THEN 'ALTO_RISCO'
            WHEN high_value_transactions > 10 THEN 'MUITAS_TRANSACOES_ALTAS'
            WHEN avg_amount > 5000 AND total_transactions > 50 THEN 'VOLUME_SUSPEITO'
            ELSE 'NORMAL'
        END as pattern_type
    FROM client_transaction_patterns
    WHERE rejection_rate > 20 
       OR risk_transaction_rate > 15 
       OR high_value_transactions > 10
       OR (avg_amount > 5000 AND total_transactions > 50)
)
SELECT * FROM suspicious_patterns
ORDER BY pattern_type, risk_transaction_rate DESC;

-- 3. ANÁLISE DE CORRELAÇÃO ENTRE INDICADORES DE RISCO
-- Calcula correlações entre diferentes métricas de risco
WITH risk_metrics AS (
    SELECT 
        client_id,
        credit_utilization,
        days_overdue,
        (1 - approval_rate) as rejection_rate,
        risk_score,
        CASE 
            WHEN credit_utilization > 0.8 THEN 1 ELSE 0 
        END as high_utilization_flag,
        CASE 
            WHEN days_overdue > 30 THEN 1 ELSE 0 
        END as overdue_flag,
        CASE 
            WHEN (1 - approval_rate) > 0.2 THEN 1 ELSE 0 
        END as high_rejection_flag
    FROM clients
    WHERE status = 'Ativo'
),
correlation_analysis AS (
    SELECT 
        COUNT(*) as total_clients,
        AVG(credit_utilization) as avg_credit_utilization,
        AVG(days_overdue) as avg_days_overdue,
        AVG(rejection_rate) as avg_rejection_rate,
        AVG(risk_score) as avg_risk_score,
        
        -- Correlação entre utilização de crédito e dias em atraso
        CORR(credit_utilization, days_overdue) as corr_utilization_overdue,
        
        -- Correlação entre utilização de crédito e taxa de rejeição
        CORR(credit_utilization, rejection_rate) as corr_utilization_rejection,
        
        -- Correlação entre dias em atraso e taxa de rejeição
        CORR(days_overdue, rejection_rate) as corr_overdue_rejection,
        
        -- Clientes com múltiplos indicadores de risco
        COUNT(CASE WHEN high_utilization_flag + overdue_flag + high_rejection_flag >= 2 THEN 1 END) as multi_risk_clients,
        
        -- Percentual de clientes com múltiplos riscos
        ROUND(
            COUNT(CASE WHEN high_utilization_flag + overdue_flag + high_rejection_flag >= 2 THEN 1 END) / COUNT(*) * 100, 2
        ) as multi_risk_percentage
    FROM risk_metrics
)
SELECT * FROM correlation_analysis;

-- 4. ANÁLISE TEMPORAL DE EVOLUÇÃO DE RISCO
-- Monitora a evolução do risco ao longo do tempo
WITH monthly_risk_evolution AS (
    SELECT 
        TO_CHAR(t.transaction_date, 'YYYY-MM') as month,
        c.segment,
        COUNT(DISTINCT c.client_id) as active_clients,
        AVG(c.credit_utilization) as avg_credit_utilization,
        AVG(c.days_overdue) as avg_days_overdue,
        COUNT(CASE WHEN c.risk_category = 'Alto' THEN 1 END) as high_risk_clients,
        COUNT(CASE WHEN c.days_overdue > 30 THEN 1 END) as overdue_clients,
        SUM(c.current_balance) as total_exposure,
        ROUND(
            COUNT(CASE WHEN c.risk_category = 'Alto' THEN 1 END) / COUNT(*) * 100, 2
        ) as high_risk_percentage
    FROM clients c
    JOIN transactions t ON c.client_id = t.client_id
    WHERE t.transaction_date >= SYSDATE - 365  -- Último ano
    GROUP BY TO_CHAR(t.transaction_date, 'YYYY-MM'), c.segment
),
risk_trends AS (
    SELECT 
        month,
        segment,
        active_clients,
        avg_credit_utilization,
        avg_days_overdue,
        high_risk_clients,
        overdue_clients,
        total_exposure,
        high_risk_percentage,
        
        -- Variação percentual em relação ao mês anterior
        LAG(high_risk_percentage) OVER (
            PARTITION BY segment ORDER BY month
        ) as prev_high_risk_percentage,
        
        ROUND(
            (high_risk_percentage - LAG(high_risk_percentage) OVER (
                PARTITION BY segment ORDER BY month
            )) / LAG(high_risk_percentage) OVER (
                PARTITION BY segment ORDER BY month
            ) * 100, 2
        ) as high_risk_change_percentage
    FROM monthly_risk_evolution
)
SELECT 
    month,
    segment,
    active_clients,
    avg_credit_utilization,
    avg_days_overdue,
    high_risk_clients,
    overdue_clients,
    total_exposure,
    high_risk_percentage,
    high_risk_change_percentage,
    CASE 
        WHEN high_risk_change_percentage > 10 THEN 'CRESCIMENTO_ALTO'
        WHEN high_risk_change_percentage > 5 THEN 'CRESCIMENTO_MÉDIO'
        WHEN high_risk_change_percentage < -10 THEN 'REDUÇÃO_ALTA'
        WHEN high_risk_change_percentage < -5 THEN 'REDUÇÃO_MÉDIA'
        ELSE 'ESTÁVEL'
    END as trend_direction
FROM risk_trends
ORDER BY segment, month;

-- 5. ANÁLISE DE GEOGRAFIA DE RISCO
-- Identifica concentrações geográficas de risco (se houver dados de localização)
WITH geographic_risk AS (
    SELECT 
        c.region,
        c.city,
        COUNT(*) as total_clients,
        SUM(c.current_balance) as total_exposure,
        COUNT(CASE WHEN c.risk_category = 'Alto' THEN 1 END) as high_risk_clients,
        COUNT(CASE WHEN c.days_overdue > 30 THEN 1 END) as overdue_clients,
        AVG(c.credit_utilization) as avg_credit_utilization,
        AVG(c.risk_score) as avg_risk_score,
        ROUND(
            COUNT(CASE WHEN c.risk_category = 'Alto' THEN 1 END) / COUNT(*) * 100, 2
        ) as high_risk_percentage,
        ROUND(
            COUNT(CASE WHEN c.days_overdue > 30 THEN 1 END) / COUNT(*) * 100, 2
        ) as overdue_percentage
    FROM clients c
    WHERE c.status = 'Ativo'
    GROUP BY c.region, c.city
),
geographic_concentration AS (
    SELECT 
        region,
        city,
        total_clients,
        total_exposure,
        high_risk_clients,
        overdue_clients,
        avg_credit_utilization,
        avg_risk_score,
        high_risk_percentage,
        overdue_percentage,
        CASE 
            WHEN high_risk_percentage > 25 THEN 'ALTA_CONCENTRAÇÃO_RISCO'
            WHEN high_risk_percentage > 15 THEN 'MÉDIA_CONCENTRAÇÃO_RISCO'
            ELSE 'BAIXA_CONCENTRAÇÃO_RISCO'
        END as risk_concentration_level,
        CASE 
            WHEN overdue_percentage > 20 THEN 'ALTA_INADIMPLÊNCIA'
            WHEN overdue_percentage > 10 THEN 'MÉDIA_INADIMPLÊNCIA'
            ELSE 'BAIXA_INADIMPLÊNCIA'
        END as default_concentration_level
    FROM geographic_risk
    WHERE total_clients >= 10  -- Mínimo de clientes para análise
)
SELECT * FROM geographic_concentration
ORDER BY high_risk_percentage DESC, total_exposure DESC;

-- 6. ANÁLISE DE SAZONALIDADE DE RISCO
-- Identifica padrões sazonais no comportamento de risco
WITH seasonal_analysis AS (
    SELECT 
        EXTRACT(MONTH FROM t.transaction_date) as month,
        EXTRACT(YEAR FROM t.transaction_date) as year,
        TO_CHAR(t.transaction_date, 'MONTH') as month_name,
        COUNT(DISTINCT t.client_id) as active_clients,
        COUNT(*) as total_transactions,
        SUM(t.amount) as total_amount,
        COUNT(CASE WHEN t.status = 'Rejeitada' THEN 1 END) as rejected_transactions,
        COUNT(CASE WHEN t.risk_flag = 1 THEN 1 END) as risk_transactions,
        AVG(t.amount) as avg_transaction_amount,
        ROUND(
            COUNT(CASE WHEN t.status = 'Rejeitada' THEN 1 END) / COUNT(*) * 100, 2
        ) as rejection_rate,
        ROUND(
            COUNT(CASE WHEN t.risk_flag = 1 THEN 1 END) / COUNT(*) * 100, 2
        ) as risk_transaction_rate
    FROM transactions t
    WHERE t.transaction_date >= SYSDATE - 730  -- Últimos 2 anos
    GROUP BY EXTRACT(MONTH FROM t.transaction_date), EXTRACT(YEAR FROM t.transaction_date), TO_CHAR(t.transaction_date, 'MONTH')
),
seasonal_patterns AS (
    SELECT 
        month,
        month_name,
        AVG(active_clients) as avg_active_clients,
        AVG(total_transactions) as avg_total_transactions,
        AVG(total_amount) as avg_total_amount,
        AVG(rejection_rate) as avg_rejection_rate,
        AVG(risk_transaction_rate) as avg_risk_transaction_rate,
        AVG(avg_transaction_amount) as avg_transaction_amount,
        
        -- Identifica meses com maior risco
        CASE 
            WHEN AVG(rejection_rate) > 15 THEN 'ALTO_RISCO'
            WHEN AVG(rejection_rate) > 10 THEN 'MÉDIO_RISCO'
            ELSE 'BAIXO_RISCO'
        END as seasonal_risk_level,
        
        -- Identifica sazonalidade
        CASE 
            WHEN month IN (12, 1, 2) THEN 'VERÃO'
            WHEN month IN (3, 4, 5) THEN 'OUTONO'
            WHEN month IN (6, 7, 8) THEN 'INVERNO'
            ELSE 'PRIMAVERA'
        END as season
    FROM seasonal_analysis
    GROUP BY month, month_name
)
SELECT * FROM seasonal_patterns
ORDER BY month;

-- 7. ANÁLISE DE IMPACTO DE MUDANÇAS DE POLÍTICA
-- Avalia o impacto de mudanças de política de crédito (exemplo hipotético)
WITH policy_change_impact AS (
    SELECT 
        c.client_id,
        c.client_name,
        c.segment,
        c.credit_limit,
        c.current_balance,
        c.credit_utilization,
        c.days_overdue,
        c.risk_category,
        c.risk_score,
        
        -- Simula nova política de limite de crédito
        CASE 
            WHEN c.credit_utilization > 0.8 THEN c.credit_limit * 0.8
            WHEN c.days_overdue > 30 THEN c.credit_limit * 0.9
            WHEN c.risk_category = 'Alto' THEN c.credit_limit * 0.7
            ELSE c.credit_limit
        END as new_credit_limit,
        
        -- Calcula impacto da nova política
        c.credit_limit - CASE 
            WHEN c.credit_utilization > 0.8 THEN c.credit_limit * 0.8
            WHEN c.days_overdue > 30 THEN c.credit_limit * 0.9
            WHEN c.risk_category = 'Alto' THEN c.credit_limit * 0.7
            ELSE c.credit_limit
        END as credit_limit_reduction,
        
        -- Calcula nova utilização
        ROUND(
            c.current_balance / CASE 
                WHEN c.credit_utilization > 0.8 THEN c.credit_limit * 0.8
                WHEN c.days_overdue > 30 THEN c.credit_limit * 0.9
                WHEN c.risk_category = 'Alto' THEN c.credit_limit * 0.7
                ELSE c.credit_limit
            END * 100, 2
        ) as new_credit_utilization
    FROM clients c
    WHERE c.status = 'Ativo'
),
policy_summary AS (
    SELECT 
        COUNT(*) as total_clients,
        COUNT(CASE WHEN credit_limit_reduction > 0 THEN 1 END) as affected_clients,
        SUM(credit_limit_reduction) as total_credit_reduction,
        AVG(credit_limit_reduction) as avg_credit_reduction,
        COUNT(CASE WHEN new_credit_utilization > 100 THEN 1 END) as over_limit_clients,
        ROUND(
            COUNT(CASE WHEN credit_limit_reduction > 0 THEN 1 END) / COUNT(*) * 100, 2
        ) as affected_percentage,
        ROUND(
            COUNT(CASE WHEN new_credit_utilization > 100 THEN 1 END) / COUNT(*) * 100, 2
        ) as over_limit_percentage
    FROM policy_change_impact
)
SELECT * FROM policy_summary;

-- 8. ANÁLISE DE PREDIÇÃO DE INADIMPLÊNCIA
-- Modelo simples de predição baseado em indicadores históricos
WITH default_prediction AS (
    SELECT 
        c.client_id,
        c.client_name,
        c.segment,
        c.credit_utilization,
        c.days_overdue,
        c.risk_score,
        c.current_balance,
        c.credit_limit,
        
        -- Score de predição de inadimplência (0-100)
        ROUND(
            (c.credit_utilization * 30) +
            (CASE WHEN c.days_overdue > 0 THEN (c.days_overdue / 30) * 25 ELSE 0 END) +
            (c.risk_score * 25) +
            (CASE WHEN c.current_balance > c.credit_limit * 0.9 THEN 20 ELSE 0 END), 2
        ) as default_probability_score,
        
        -- Categorização de risco de inadimplência
        CASE 
            WHEN (c.credit_utilization * 30) +
                 (CASE WHEN c.days_overdue > 0 THEN (c.days_overdue / 30) * 25 ELSE 0 END) +
                 (c.risk_score * 25) +
                 (CASE WHEN c.current_balance > c.credit_limit * 0.9 THEN 20 ELSE 0 END) > 70 THEN 'ALTO_RISCO_INADIMPLÊNCIA'
            WHEN (c.credit_utilization * 30) +
                 (CASE WHEN c.days_overdue > 0 THEN (c.days_overdue / 30) * 25 ELSE 0 END) +
                 (c.risk_score * 25) +
                 (CASE WHEN c.current_balance > c.credit_limit * 0.9 THEN 20 ELSE 0 END) > 50 THEN 'MÉDIO_RISCO_INADIMPLÊNCIA'
            ELSE 'BAIXO_RISCO_INADIMPLÊNCIA'
        END as default_risk_category
    FROM clients c
    WHERE c.status = 'Ativo'
),
default_summary AS (
    SELECT 
        default_risk_category,
        COUNT(*) as client_count,
        SUM(current_balance) as total_exposure,
        AVG(default_probability_score) as avg_default_score,
        ROUND(COUNT(*) / SUM(COUNT(*)) OVER() * 100, 2) as percentage
    FROM default_prediction
    GROUP BY default_risk_category
)
SELECT * FROM default_summary
ORDER BY avg_default_score DESC;
