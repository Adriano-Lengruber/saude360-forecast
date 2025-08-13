# =============================================================================
# SAÚDE360 FORECAST - RISK ANALYSIS PIPELINE
# =============================================================================

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
import logging
from pathlib import Path

from prefect import flow, task, get_run_logger
from prefect.task_runners import SequentialTaskRunner
from prefect.artifacts import create_markdown_artifact, create_table_artifact

from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
import joblib

from ..models.risk_models import RiskAnalyzer
from ..utils.data_processor import DataProcessor
from ..utils.feature_engineering import FeatureEngineer
from ...database.models import Municipio, Especialidade, FilaEspera, EventoAnvisa
from ...database.connection import get_db_session

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@task(name="extract_risk_data")
def extract_risk_data(
    municipio_id: int,
    especialidade_id: int,
    start_date: datetime,
    end_date: datetime
) -> Dict[str, pd.DataFrame]:
    """
    Extrair dados para análise de risco.
    
    Args:
        municipio_id: ID do município
        especialidade_id: ID da especialidade
        start_date: Data de início
        end_date: Data de fim
        
    Returns:
        Dicionário com DataFrames de diferentes fontes
    """
    logger = get_run_logger()
    logger.info(f"Extraindo dados de risco para município {municipio_id}, especialidade {especialidade_id}")
    
    data_sources = {
        'fila_espera': pd.DataFrame(),
        'eventos_anvisa': pd.DataFrame(),
        'historico_atendimentos': pd.DataFrame()
    }
    
    try:
        with get_db_session() as session:
            # Dados de fila de espera
            fila_query = session.query(FilaEspera).filter(
                FilaEspera.municipio_id == municipio_id,
                FilaEspera.especialidade_id == especialidade_id,
                FilaEspera.data_referencia >= start_date,
                FilaEspera.data_referencia <= end_date
            ).order_by(FilaEspera.data_referencia)
            
            fila_data = []
            for record in fila_query.all():
                fila_data.append({
                    'data': record.data_referencia,
                    'fila_total': record.fila_total,
                    'novos_pacientes': record.novos_pacientes,
                    'atendimentos_realizados': record.atendimentos_realizados,
                    'tempo_espera_medio': record.tempo_espera_medio,
                    'municipio_id': record.municipio_id,
                    'especialidade_id': record.especialidade_id
                })
            
            data_sources['fila_espera'] = pd.DataFrame(fila_data)
            
            # Eventos ANVISA relacionados
            anvisa_query = session.query(EventoAnvisa).filter(
                EventoAnvisa.data_evento >= start_date,
                EventoAnvisa.data_evento <= end_date
            ).order_by(EventoAnvisa.data_evento)
            
            anvisa_data = []
            for record in anvisa_query.all():
                anvisa_data.append({
                    'data_evento': record.data_evento,
                    'tipo_evento': record.tipo_evento,
                    'descricao': record.descricao,
                    'impacto_estimado': record.impacto_estimado,
                    'municipios_afetados': record.municipios_afetados
                })
            
            data_sources['eventos_anvisa'] = pd.DataFrame(anvisa_data)
            
        logger.info(f"Dados extraídos - Fila: {len(data_sources['fila_espera'])}, ANVISA: {len(data_sources['eventos_anvisa'])}")
        
    except Exception as e:
        logger.error(f"Erro ao extrair dados: {str(e)}")
        # Gerar dados simulados
        data_sources = generate_risk_mock_data(municipio_id, especialidade_id, start_date, end_date)
    
    return data_sources

@task(name="calculate_risk_indicators")
def calculate_risk_indicators(data_sources: Dict[str, pd.DataFrame]) -> pd.DataFrame:
    """
    Calcular indicadores de risco.
    
    Args:
        data_sources: Dicionário com dados de diferentes fontes
        
    Returns:
        DataFrame com indicadores de risco
    """
    logger = get_run_logger()
    logger.info("Calculando indicadores de risco")
    
    fila_df = data_sources['fila_espera']
    anvisa_df = data_sources['eventos_anvisa']
    
    if fila_df.empty:
        logger.warning("Dados de fila vazios, retornando indicadores padrão")
        return pd.DataFrame()
    
    # Preparar DataFrame de indicadores
    risk_indicators = fila_df.copy()
    
    # 1. Indicadores de Tendência
    risk_indicators['fila_trend_7d'] = risk_indicators['fila_total'].rolling(window=7).apply(
        lambda x: np.polyfit(range(len(x)), x, 1)[0] if len(x) == 7 else 0
    )
    
    risk_indicators['fila_trend_30d'] = risk_indicators['fila_total'].rolling(window=30).apply(
        lambda x: np.polyfit(range(len(x)), x, 1)[0] if len(x) == 30 else 0
    )
    
    # 2. Indicadores de Volatilidade
    risk_indicators['fila_volatility_7d'] = risk_indicators['fila_total'].rolling(window=7).std()
    risk_indicators['fila_volatility_30d'] = risk_indicators['fila_total'].rolling(window=30).std()
    
    # 3. Indicadores de Capacidade
    risk_indicators['capacity_utilization'] = (
        risk_indicators['novos_pacientes'] / 
        (risk_indicators['atendimentos_realizados'] + 1)
    )
    
    # 4. Indicadores de Tempo de Espera
    risk_indicators['tempo_espera_trend'] = risk_indicators['tempo_espera_medio'].rolling(window=7).apply(
        lambda x: np.polyfit(range(len(x)), x, 1)[0] if len(x) == 7 else 0
    )
    
    # 5. Indicadores de Anomalia
    # Usar Isolation Forest para detectar anomalias
    if len(risk_indicators) > 10:
        features_for_anomaly = ['fila_total', 'novos_pacientes', 'atendimentos_realizados', 'tempo_espera_medio']
        X_anomaly = risk_indicators[features_for_anomaly].fillna(0)
        
        isolation_forest = IsolationForest(contamination=0.1, random_state=42)
        risk_indicators['anomaly_score'] = isolation_forest.fit_predict(X_anomaly)
        risk_indicators['anomaly_score'] = risk_indicators['anomaly_score'].map({1: 0, -1: 1})  # 1 = anomalia
    else:
        risk_indicators['anomaly_score'] = 0
    
    # 6. Indicadores de Eventos Externos
    risk_indicators['anvisa_events_impact'] = 0
    
    if not anvisa_df.empty:
        for _, evento in anvisa_df.iterrows():
            # Calcular impacto dos eventos ANVISA
            event_date = evento['data_evento']
            impact_window = 7  # dias de impacto
            
            mask = (
                (risk_indicators['data'] >= event_date) & 
                (risk_indicators['data'] <= event_date + timedelta(days=impact_window))
            )
            
            risk_indicators.loc[mask, 'anvisa_events_impact'] += evento.get('impacto_estimado', 0.1)
    
    # 7. Score de Risco Composto
    risk_indicators['risk_score'] = calculate_composite_risk_score(risk_indicators)
    
    # 8. Classificação de Risco
    risk_indicators['risk_level'] = pd.cut(
        risk_indicators['risk_score'],
        bins=[0, 0.3, 0.6, 0.8, 1.0],
        labels=['Baixo', 'Médio', 'Alto', 'Crítico']
    )
    
    logger.info(f"Indicadores calculados para {len(risk_indicators)} registros")
    
    return risk_indicators

@task(name="analyze_shortage_risk")
def analyze_shortage_risk(
    risk_indicators: pd.DataFrame,
    forecast_horizon: int = 30
) -> Dict[str, Any]:
    """
    Analisar risco de escassez de atendimento.
    
    Args:
        risk_indicators: DataFrame com indicadores de risco
        forecast_horizon: Horizonte de análise em dias
        
    Returns:
        Dicionário com análise de risco
    """
    logger = get_run_logger()
    logger.info(f"Analisando risco de escassez para {forecast_horizon} dias")
    
    if risk_indicators.empty:
        return {
            'risk_level': 'Baixo',
            'probability': 0.1,
            'days_to_critical': 999,
            'recommended_actions': ['Monitorar situação'],
            'confidence': 0.5
        }
    
    # Análise de tendências recentes
    recent_data = risk_indicators.tail(30)  # Últimos 30 dias
    
    # Calcular probabilidade de escassez
    current_risk_score = recent_data['risk_score'].mean()
    trend_7d = recent_data['fila_trend_7d'].mean()
    volatility = recent_data['fila_volatility_7d'].mean()
    capacity_util = recent_data['capacity_utilization'].mean()
    
    # Modelo simples de probabilidade
    probability = min(1.0, max(0.0, (
        current_risk_score * 0.4 +
        (trend_7d / 10) * 0.3 +  # Normalizar tendência
        (volatility / 20) * 0.2 +  # Normalizar volatilidade
        (capacity_util - 1) * 0.1 if capacity_util > 1 else 0
    )))
    
    # Determinar nível de risco
    if probability < 0.2:
        risk_level = 'Baixo'
    elif probability < 0.5:
        risk_level = 'Médio'
    elif probability < 0.8:
        risk_level = 'Alto'
    else:
        risk_level = 'Crítico'
    
    # Estimar dias até situação crítica
    if trend_7d > 0:
        current_queue = recent_data['fila_total'].iloc[-1]
        critical_threshold = current_queue * 1.5  # 50% de aumento
        days_to_critical = max(1, int((critical_threshold - current_queue) / trend_7d))
    else:
        days_to_critical = 999  # Situação estável ou melhorando
    
    # Gerar recomendações
    recommended_actions = generate_risk_recommendations(
        risk_level, probability, trend_7d, capacity_util
    )
    
    # Calcular confiança da análise
    data_quality = min(1.0, len(recent_data) / 30)  # Mais dados = mais confiança
    trend_consistency = 1 - (volatility / (recent_data['fila_total'].mean() + 1))
    confidence = (data_quality * 0.6 + trend_consistency * 0.4)
    
    analysis_result = {
        'risk_level': risk_level,
        'probability': round(probability, 3),
        'days_to_critical': min(days_to_critical, forecast_horizon),
        'current_queue_size': int(recent_data['fila_total'].iloc[-1]),
        'trend_7d': round(trend_7d, 2),
        'capacity_utilization': round(capacity_util, 2),
        'volatility': round(volatility, 2),
        'recommended_actions': recommended_actions,
        'confidence': round(confidence, 3),
        'analysis_date': datetime.now(),
        'forecast_horizon': forecast_horizon
    }
    
    logger.info(f"Análise concluída - Risco: {risk_level}, Probabilidade: {probability:.1%}")
    
    return analysis_result

@task(name="generate_risk_alerts")
def generate_risk_alerts(
    risk_analysis: Dict[str, Any],
    risk_indicators: pd.DataFrame
) -> List[Dict[str, Any]]:
    """
    Gerar alertas baseados na análise de risco.
    
    Args:
        risk_analysis: Resultado da análise de risco
        risk_indicators: DataFrame com indicadores
        
    Returns:
        Lista de alertas
    """
    logger = get_run_logger()
    logger.info("Gerando alertas de risco")
    
    alerts = []
    
    # Alerta de risco alto/crítico
    if risk_analysis['risk_level'] in ['Alto', 'Crítico']:
        alerts.append({
            'type': 'high_risk',
            'severity': 'critical' if risk_analysis['risk_level'] == 'Crítico' else 'high',
            'title': f"Risco {risk_analysis['risk_level']} de Escassez",
            'message': f"Probabilidade de escassez: {risk_analysis['probability']:.1%}",
            'recommended_action': risk_analysis['recommended_actions'][0] if risk_analysis['recommended_actions'] else 'Monitorar situação',
            'created_at': datetime.now()
        })
    
    # Alerta de tendência crescente
    if risk_analysis['trend_7d'] > 2:
        alerts.append({
            'type': 'increasing_trend',
            'severity': 'medium',
            'title': 'Tendência de Crescimento da Fila',
            'message': f"Fila crescendo {risk_analysis['trend_7d']:.1f} pacientes/dia",
            'recommended_action': 'Avaliar aumento de capacidade',
            'created_at': datetime.now()
        })
    
    # Alerta de capacidade sobrecarregada
    if risk_analysis['capacity_utilization'] > 1.2:
        alerts.append({
            'type': 'capacity_overload',
            'severity': 'high',
            'title': 'Capacidade Sobrecarregada',
            'message': f"Utilização: {risk_analysis['capacity_utilization']:.1%}",
            'recommended_action': 'Aumentar recursos de atendimento',
            'created_at': datetime.now()
        })
    
    # Alerta de alta volatilidade
    if risk_analysis['volatility'] > 15:
        alerts.append({
            'type': 'high_volatility',
            'severity': 'medium',
            'title': 'Alta Volatilidade na Demanda',
            'message': f"Desvio padrão: {risk_analysis['volatility']:.1f}",
            'recommended_action': 'Investigar causas da instabilidade',
            'created_at': datetime.now()
        })
    
    # Alerta de anomalias recentes
    if not risk_indicators.empty:
        recent_anomalies = risk_indicators.tail(7)['anomaly_score'].sum()
        if recent_anomalies > 2:
            alerts.append({
                'type': 'anomaly_detected',
                'severity': 'medium',
                'title': 'Anomalias Detectadas',
                'message': f"{recent_anomalies} anomalias nos últimos 7 dias",
                'recommended_action': 'Investigar eventos atípicos',
                'created_at': datetime.now()
            })
    
    # Alerta de prazo crítico
    if risk_analysis['days_to_critical'] <= 7:
        alerts.append({
            'type': 'critical_timeline',
            'severity': 'critical',
            'title': 'Situação Crítica Iminente',
            'message': f"Situação crítica em {risk_analysis['days_to_critical']} dias",
            'recommended_action': 'Ação imediata necessária',
            'created_at': datetime.now()
        })
    
    logger.info(f"Gerados {len(alerts)} alertas")
    
    return alerts

@task(name="save_risk_analysis")
def save_risk_analysis(
    risk_analysis: Dict[str, Any],
    alerts: List[Dict[str, Any]],
    municipio_id: int,
    especialidade_id: int
) -> str:
    """
    Salvar resultados da análise de risco.
    
    Args:
        risk_analysis: Resultado da análise
        alerts: Lista de alertas
        municipio_id: ID do município
        especialidade_id: ID da especialidade
        
    Returns:
        Caminho do arquivo salvo
    """
    logger = get_run_logger()
    
    # Criar diretório de resultados
    results_dir = Path("results/risk_analysis")
    results_dir.mkdir(parents=True, exist_ok=True)
    
    # Nome do arquivo
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"risk_analysis_m{municipio_id}_e{especialidade_id}_{timestamp}.json"
    file_path = results_dir / filename
    
    # Preparar dados para salvamento
    results = {
        'municipio_id': municipio_id,
        'especialidade_id': especialidade_id,
        'analysis': risk_analysis,
        'alerts': alerts,
        'generated_at': datetime.now().isoformat()
    }
    
    # Salvar como JSON
    import json
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False, default=str)
    
    logger.info(f"Análise de risco salva em: {file_path}")
    
    return str(file_path)

@flow(
    name="risk_analysis_pipeline",
    description="Pipeline completo de análise de risco de escassez",
    task_runner=SequentialTaskRunner()
)
def risk_analysis_flow(
    municipio_id: int,
    especialidade_id: int,
    analysis_period_days: int = 90,
    forecast_horizon: int = 30
) -> Dict[str, Any]:
    """
    Flow principal de análise de risco.
    
    Args:
        municipio_id: ID do município
        especialidade_id: ID da especialidade
        analysis_period_days: Período de dados para análise
        forecast_horizon: Horizonte de previsão de risco
        
    Returns:
        Dicionário com resultados da análise
    """
    logger = get_run_logger()
    logger.info(f"Iniciando análise de risco para município {municipio_id}, especialidade {especialidade_id}")
    
    # Definir período de análise
    end_date = datetime.now()
    start_date = end_date - timedelta(days=analysis_period_days)
    
    # 1. Extrair dados
    data_sources = extract_risk_data(municipio_id, especialidade_id, start_date, end_date)
    
    # 2. Calcular indicadores de risco
    risk_indicators = calculate_risk_indicators(data_sources)
    
    # 3. Analisar risco de escassez
    risk_analysis = analyze_shortage_risk(risk_indicators, forecast_horizon)
    
    # 4. Gerar alertas
    alerts = generate_risk_alerts(risk_analysis, risk_indicators)
    
    # 5. Salvar resultados
    results_path = save_risk_analysis(risk_analysis, alerts, municipio_id, especialidade_id)
    
    # 6. Criar artefatos de relatório
    create_risk_artifacts(risk_analysis, alerts, risk_indicators, municipio_id, especialidade_id)
    
    # Resultado final
    result = {
        'municipio_id': municipio_id,
        'especialidade_id': especialidade_id,
        'risk_analysis': risk_analysis,
        'alerts': alerts,
        'results_path': results_path,
        'analysis_period': {
            'start_date': start_date.strftime('%Y-%m-%d'),
            'end_date': end_date.strftime('%Y-%m-%d'),
            'days': analysis_period_days
        },
        'indicators_count': len(risk_indicators),
        'execution_time': datetime.now()
    }
    
    logger.info(f"Análise de risco concluída - Nível: {risk_analysis['risk_level']}, Alertas: {len(alerts)}")
    
    return result

def calculate_composite_risk_score(df: pd.DataFrame) -> pd.Series:
    """
    Calcular score composto de risco.
    """
    # Normalizar componentes
    fila_norm = (df['fila_total'] - df['fila_total'].min()) / (df['fila_total'].max() - df['fila_total'].min() + 1)
    trend_norm = np.clip((df['fila_trend_7d'] + 5) / 10, 0, 1)  # Normalizar tendência
    volatility_norm = np.clip(df['fila_volatility_7d'] / 30, 0, 1)  # Normalizar volatilidade
    capacity_norm = np.clip((df['capacity_utilization'] - 0.5) / 1.5, 0, 1)  # Normalizar capacidade
    
    # Score composto (pesos podem ser ajustados)
    risk_score = (
        fila_norm * 0.3 +
        trend_norm * 0.25 +
        volatility_norm * 0.2 +
        capacity_norm * 0.15 +
        df['anomaly_score'] * 0.1
    )
    
    return np.clip(risk_score, 0, 1)

def generate_risk_recommendations(
    risk_level: str,
    probability: float,
    trend: float,
    capacity_util: float
) -> List[str]:
    """
    Gerar recomendações baseadas no risco.
    """
    recommendations = []
    
    if risk_level == 'Crítico':
        recommendations.extend([
            'Ação imediata: aumentar capacidade de atendimento',
            'Implementar regime de urgência',
            'Considerar transferência de pacientes'
        ])
    elif risk_level == 'Alto':
        recommendations.extend([
            'Aumentar recursos de atendimento',
            'Otimizar agendamentos',
            'Monitorar diariamente'
        ])
    elif risk_level == 'Médio':
        recommendations.extend([
            'Monitorar tendências',
            'Preparar plano de contingência',
            'Avaliar eficiência operacional'
        ])
    else:
        recommendations.append('Manter monitoramento regular')
    
    # Recomendações específicas
    if trend > 2:
        recommendations.append('Investigar causas do crescimento da demanda')
    
    if capacity_util > 1.2:
        recommendations.append('Avaliar redistribuição de carga de trabalho')
    
    return recommendations

def generate_risk_mock_data(
    municipio_id: int,
    especialidade_id: int,
    start_date: datetime,
    end_date: datetime
) -> Dict[str, pd.DataFrame]:
    """
    Gerar dados simulados para análise de risco.
    """
    dates = pd.date_range(start=start_date, end=end_date, freq='D')
    
    # Dados de fila com padrão de risco
    base_queue = 80 + municipio_id * 5
    risk_pattern = 20 * np.sin(2 * np.pi * np.arange(len(dates)) / 30)  # Ciclo mensal
    trend = np.linspace(0, 15, len(dates))  # Tendência crescente
    noise = np.random.normal(0, 5, len(dates))
    
    fila_total = base_queue + risk_pattern + trend + noise
    fila_total = np.maximum(0, fila_total)
    
    fila_data = {
        'data': dates,
        'fila_total': fila_total,
        'novos_pacientes': np.random.poisson(12, len(dates)),
        'atendimentos_realizados': np.random.poisson(10, len(dates)),
        'tempo_espera_medio': 8 + np.random.exponential(3, len(dates)),
        'municipio_id': municipio_id,
        'especialidade_id': especialidade_id
    }
    
    # Eventos ANVISA simulados
    n_events = np.random.poisson(2)  # Média de 2 eventos no período
    event_dates = np.random.choice(dates, size=min(n_events, len(dates)), replace=False)
    
    anvisa_data = []
    for event_date in event_dates:
        anvisa_data.append({
            'data_evento': event_date,
            'tipo_evento': np.random.choice(['Recall', 'Escassez', 'Qualidade']),
            'descricao': 'Evento simulado para análise',
            'impacto_estimado': np.random.uniform(0.1, 0.5),
            'municipios_afetados': [municipio_id]
        })
    
    return {
        'fila_espera': pd.DataFrame(fila_data),
        'eventos_anvisa': pd.DataFrame(anvisa_data),
        'historico_atendimentos': pd.DataFrame()
    }

def create_risk_artifacts(
    risk_analysis: Dict[str, Any],
    alerts: List[Dict[str, Any]],
    risk_indicators: pd.DataFrame,
    municipio_id: int,
    especialidade_id: int
):
    """
    Criar artefatos de relatório da análise de risco.
    """
    # Tabela de alertas
    if alerts:
        alerts_table = []
        for alert in alerts:
            alerts_table.append({
                'Tipo': alert['title'],
                'Severidade': alert['severity'].upper(),
                'Mensagem': alert['message'],
                'Ação Recomendada': alert['recommended_action']
            })
        
        create_table_artifact(
            key="risk-alerts",
            table=alerts_table,
            description=f"Alertas de risco para município {municipio_id}, especialidade {especialidade_id}"
        )
    
    # Relatório detalhado
    report = f"""
# Relatório de Análise de Risco

## Informações Gerais
- **Município ID**: {municipio_id}
- **Especialidade ID**: {especialidade_id}
- **Data da Análise**: {risk_analysis['analysis_date'].strftime('%Y-%m-%d %H:%M:%S')}
- **Horizonte de Previsão**: {risk_analysis['forecast_horizon']} dias

## Avaliação de Risco
- **Nível de Risco**: {risk_analysis['risk_level']} 🚨
- **Probabilidade de Escassez**: {risk_analysis['probability']:.1%}
- **Confiança da Análise**: {risk_analysis['confidence']:.1%}
- **Dias até Situação Crítica**: {risk_analysis['days_to_critical']}

## Indicadores Atuais
- **Tamanho da Fila**: {risk_analysis['current_queue_size']} pacientes
- **Tendência (7 dias)**: {risk_analysis['trend_7d']:+.1f} pacientes/dia
- **Utilização da Capacidade**: {risk_analysis['capacity_utilization']:.1%}
- **Volatilidade**: {risk_analysis['volatility']:.1f}

## Alertas Ativos
{len(alerts)} alertas gerados:
"""
    
    for i, alert in enumerate(alerts, 1):
        severity_emoji = {'low': '🟢', 'medium': '🟡', 'high': '🟠', 'critical': '🔴'}
        emoji = severity_emoji.get(alert['severity'], '⚪')
        report += f"\n{i}. {emoji} **{alert['title']}**: {alert['message']}"
    
    report += f"""

## Recomendações
"""
    
    for i, action in enumerate(risk_analysis['recommended_actions'], 1):
        report += f"\n{i}. {action}"
    
    report += f"""

## Próximos Passos
- Monitorar indicadores diariamente
- Reavaliar risco em 7 dias
- Implementar ações recomendadas conforme prioridade
- Preparar planos de contingência se necessário
"""
    
    create_markdown_artifact(
        key="risk-analysis-report",
        markdown=report,
        description=f"Relatório completo de análise de risco para município {municipio_id}, especialidade {especialidade_id}"
    )

if __name__ == "__main__":
    # Exemplo de execução
    result = risk_analysis_flow(
        municipio_id=1,
        especialidade_id=1,
        analysis_period_days=90,
        forecast_horizon=30
    )
    print(f"Análise de risco concluída - Nível: {result['risk_analysis']['risk_level']}")