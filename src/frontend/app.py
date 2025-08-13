"""Aplicação principal do Streamlit para Saúde360 Forecast.

Dashboard interativo para visualização de previsões de filas do SUS
e análise de risco de desabastecimento de medicamentos.
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import requests
from datetime import datetime, timedelta
import logging
from typing import Dict, List, Optional

# Configuração da página
st.set_page_config(
    page_title="Saúde360 Forecast",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Configuração de logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configurações da API
API_BASE_URL = "http://localhost:8000"

# CSS customizado
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .alert-high {
        background-color: #ffebee;
        border-left: 4px solid #f44336;
        padding: 1rem;
        border-radius: 0.5rem;
    }
    .alert-medium {
        background-color: #fff3e0;
        border-left: 4px solid #ff9800;
        padding: 1rem;
        border-radius: 0.5rem;
    }
    .alert-low {
        background-color: #e8f5e8;
        border-left: 4px solid #4caf50;
        padding: 1rem;
        border-radius: 0.5rem;
    }
</style>
""", unsafe_allow_html=True)


class APIClient:
    """Cliente para comunicação com a API FastAPI."""
    
    def __init__(self, base_url: str):
        self.base_url = base_url
    
    def get_queue_forecast(self, municipio_id: str, especialidade_id: str, semanas: int = 12) -> Optional[Dict]:
        """Obtém previsão de fila."""
        try:
            response = requests.post(
                f"{self.base_url}/api/v1/forecast/predict",
                json={
                    "municipio_id": municipio_id,
                    "especialidade_id": especialidade_id,
                    "horizonte_semanas": semanas
                },
                timeout=30
            )
            if response.status_code == 200:
                return response.json()
            else:
                st.error(f"Erro na API: {response.status_code}")
                return None
        except requests.exceptions.RequestException as e:
            logger.error(f"Erro na requisição: {e}")
            return self._get_mock_queue_data(municipio_id, especialidade_id, semanas)
    
    def get_shortage_risk(self, medicamento_id: str) -> Optional[Dict]:
        """Obtém análise de risco de desabastecimento."""
        try:
            response = requests.post(
                f"{self.base_url}/api/v1/shortage/analyze",
                json={"medicamento_id": medicamento_id},
                timeout=30
            )
            if response.status_code == 200:
                return response.json()
            else:
                st.error(f"Erro na API: {response.status_code}")
                return None
        except requests.exceptions.RequestException as e:
            logger.error(f"Erro na requisição: {e}")
            return self._get_mock_shortage_data(medicamento_id)
    
    def get_municipalities(self) -> List[Dict]:
        """Obtém lista de municípios."""
        try:
            response = requests.get(f"{self.base_url}/api/v1/forecast/municipalities")
            if response.status_code == 200:
                return response.json()["municipios"]
        except:
            pass
        
        # Dados mock
        return [
            {"id": "SC_FLORIANOPOLIS", "nome": "Florianópolis", "populacao": 508826},
            {"id": "SC_JOINVILLE", "nome": "Joinville", "populacao": 597658},
            {"id": "SC_BLUMENAU", "nome": "Blumenau", "populacao": 361855},
            {"id": "SC_CHAPECO", "nome": "Chapecó", "populacao": 224013}
        ]
    
    def get_specialties(self) -> List[Dict]:
        """Obtém lista de especialidades."""
        try:
            response = requests.get(f"{self.base_url}/api/v1/forecast/specialties")
            if response.status_code == 200:
                return response.json()["especialidades"]
        except:
            pass
        
        # Dados mock
        return [
            {"id": "CARDIOLOGIA", "nome": "Cardiologia", "demanda_media": 150},
            {"id": "ORTOPEDIA", "nome": "Ortopedia", "demanda_media": 120},
            {"id": "NEUROLOGIA", "nome": "Neurologia", "demanda_media": 80},
            {"id": "ONCOLOGIA", "nome": "Oncologia", "demanda_media": 60}
        ]
    
    def get_medications(self) -> List[Dict]:
        """Obtém lista de medicamentos."""
        try:
            response = requests.get(f"{self.base_url}/api/v1/shortage/medications")
            if response.status_code == 200:
                return response.json()["medicamentos"]
        except:
            pass
        
        # Dados mock
        return [
            {"id": "PARACETAMOL_500MG", "nome": "Paracetamol 500mg", "categoria": "Analgésico"},
            {"id": "IBUPROFENO_600MG", "nome": "Ibuprofeno 600mg", "categoria": "Anti-inflamatório"},
            {"id": "AMOXICILINA_500MG", "nome": "Amoxicilina 500mg", "categoria": "Antibiótico"},
            {"id": "LOSARTANA_50MG", "nome": "Losartana 50mg", "categoria": "Anti-hipertensivo"},
            {"id": "METFORMINA_850MG", "nome": "Metformina 850mg", "categoria": "Antidiabético"}
        ]
    
    def _get_mock_queue_data(self, municipio_id: str, especialidade_id: str, semanas: int) -> Dict:
        """Dados mock para desenvolvimento."""
        dates = pd.date_range(start=datetime.now(), periods=semanas, freq='W')
        
        # Simular previsão com tendência
        base_wait = 35 + np.random.normal(0, 5)
        trend = np.random.uniform(-0.5, 0.5)
        predictions = []
        
        for i, date in enumerate(dates):
            wait_time = max(10, base_wait + trend * i + np.random.normal(0, 3))
            confidence_lower = max(5, wait_time - 8)
            confidence_upper = wait_time + 8
            
            predictions.append({
                "data": date.strftime("%Y-%m-%d"),
                "tempo_espera_dias": round(wait_time, 1),
                "intervalo_confianca_inferior": round(confidence_lower, 1),
                "intervalo_confianca_superior": round(confidence_upper, 1)
            })
        
        return {
            "municipio_id": municipio_id,
            "especialidade_id": especialidade_id,
            "previsoes": predictions,
            "metricas": {
                "mae": 3.2,
                "mape": 8.5,
                "r2": 0.78
            },
            "tempo_atual": round(base_wait, 1)
        }
    
    def _get_mock_shortage_data(self, medicamento_id: str) -> Dict:
        """Dados mock para desabastecimento."""
        risk_level = np.random.beta(2, 5)
        
        return {
            "medicamento_id": medicamento_id,
            "risco_desabastecimento": round(risk_level, 3),
            "nivel_risco": "ALTO" if risk_level > 0.7 else "MEDIO" if risk_level > 0.3 else "BAIXO",
            "estoque_dias": max(1, int(30 * (1 - risk_level))),
            "fatores_risco": [
                "Fornecedor único",
                "Sazonalidade alta",
                "Demanda crescente"
            ][:int(risk_level * 3) + 1],
            "recomendacoes": [
                "Diversificar fornecedores",
                "Aumentar estoque de segurança",
                "Monitorar demanda"
            ]
        }


# Inicializar cliente da API
api_client = APIClient(API_BASE_URL)


def main():
    """Função principal da aplicação."""
    
    # Header principal
    st.markdown('<h1 class="main-header">🏥 Saúde360 Forecast</h1>', unsafe_allow_html=True)
    st.markdown("**Sistema de Previsão Inteligente para o SUS de Santa Catarina**")
    
    # Sidebar para navegação
    st.sidebar.title("📊 Navegação")
    page = st.sidebar.selectbox(
        "Selecione a página:",
        ["Dashboard Geral", "Previsão de Filas", "Risco de Desabastecimento", "Simulações What-If"]
    )
    
    # Roteamento de páginas
    if page == "Dashboard Geral":
        show_dashboard()
    elif page == "Previsão de Filas":
        show_queue_forecast()
    elif page == "Risco de Desabastecimento":
        show_shortage_analysis()
    elif page == "Simulações What-If":
        show_simulations()


def show_dashboard():
    """Exibe dashboard geral com visão consolidada."""
    st.header("📈 Dashboard Geral")
    
    # Métricas principais
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            label="Tempo Médio de Espera",
            value="42.3 dias",
            delta="-2.1 dias",
            delta_color="inverse"
        )
    
    with col2:
        st.metric(
            label="Municípios Monitorados",
            value="295",
            delta="+5"
        )
    
    with col3:
        st.metric(
            label="Especialidades Ativas",
            value="23",
            delta="0"
        )
    
    with col4:
        st.metric(
            label="Alertas de Risco",
            value="12",
            delta="-3",
            delta_color="inverse"
        )
    
    st.divider()
    
    # Gráficos principais
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🕒 Evolução dos Tempos de Espera")
        
        # Dados simulados para o gráfico
        dates = pd.date_range(start='2023-01-01', end='2024-01-01', freq='M')
        wait_times = 45 + np.cumsum(np.random.normal(0, 2, len(dates)))
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=dates,
            y=wait_times,
            mode='lines+markers',
            name='Tempo Médio',
            line=dict(color='#1f77b4', width=3)
        ))
        
        fig.update_layout(
            title="Tempo Médio de Espera (SC)",
            xaxis_title="Período",
            yaxis_title="Dias",
            height=400
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("⚠️ Alertas por Especialidade")
        
        # Dados simulados
        specialties = ['Cardiologia', 'Ortopedia', 'Neurologia', 'Oncologia', 'Dermatologia']
        alerts = np.random.randint(0, 8, len(specialties))
        
        fig = px.bar(
            x=alerts,
            y=specialties,
            orientation='h',
            color=alerts,
            color_continuous_scale='Reds',
            title="Número de Alertas por Especialidade"
        )
        
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    # Mapa de calor dos municípios
    st.subheader("🗺️ Situação por Região")
    
    # Dados simulados para mapa
    municipalities = api_client.get_municipalities()
    
    map_data = []
    for mun in municipalities:
        map_data.append({
            'Município': mun['nome'],
            'População': mun['populacao'],
            'Tempo Médio (dias)': np.random.uniform(25, 60),
            'Status': np.random.choice(['Bom', 'Atenção', 'Crítico'], p=[0.5, 0.3, 0.2])
        })
    
    df_map = pd.DataFrame(map_data)
    
    # Gráfico de dispersão
    fig = px.scatter(
        df_map,
        x='População',
        y='Tempo Médio (dias)',
        size='População',
        color='Status',
        hover_name='Município',
        color_discrete_map={'Bom': 'green', 'Atenção': 'orange', 'Crítico': 'red'},
        title="Relação População vs Tempo de Espera"
    )
    
    st.plotly_chart(fig, use_container_width=True)


def show_queue_forecast():
    """Exibe página de previsão de filas."""
    st.header("🕒 Previsão de Filas do SUS")
    
    # Controles de filtro
    col1, col2, col3 = st.columns(3)
    
    with col1:
        municipalities = api_client.get_municipalities()
        selected_mun = st.selectbox(
            "Município:",
            options=[m['id'] for m in municipalities],
            format_func=lambda x: next(m['nome'] for m in municipalities if m['id'] == x)
        )
    
    with col2:
        specialties = api_client.get_specialties()
        selected_spec = st.selectbox(
            "Especialidade:",
            options=[s['id'] for s in specialties],
            format_func=lambda x: next(s['nome'] for s in specialties if s['id'] == x)
        )
    
    with col3:
        weeks_ahead = st.slider("Semanas para previsão:", 4, 52, 12)
    
    # Botão para gerar previsão
    if st.button("🔮 Gerar Previsão", type="primary"):
        with st.spinner("Gerando previsão..."):
            forecast_data = api_client.get_queue_forecast(selected_mun, selected_spec, weeks_ahead)
            
            if forecast_data:
                # Exibir métricas atuais
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.metric(
                        "Tempo Atual",
                        f"{forecast_data['tempo_atual']} dias"
                    )
                
                with col2:
                    avg_forecast = np.mean([p['tempo_espera_dias'] for p in forecast_data['previsoes']])
                    delta = avg_forecast - forecast_data['tempo_atual']
                    st.metric(
                        "Previsão Média",
                        f"{avg_forecast:.1f} dias",
                        f"{delta:+.1f} dias",
                        delta_color="inverse"
                    )
                
                with col3:
                    st.metric(
                        "Acurácia do Modelo",
                        f"{forecast_data['metricas']['r2']:.1%}"
                    )
                
                # Gráfico de previsão
                st.subheader("📊 Previsão de Tempo de Espera")
                
                df_forecast = pd.DataFrame(forecast_data['previsoes'])
                df_forecast['data'] = pd.to_datetime(df_forecast['data'])
                
                fig = go.Figure()
                
                # Linha principal de previsão
                fig.add_trace(go.Scatter(
                    x=df_forecast['data'],
                    y=df_forecast['tempo_espera_dias'],
                    mode='lines+markers',
                    name='Previsão',
                    line=dict(color='#1f77b4', width=3)
                ))
                
                # Intervalo de confiança
                fig.add_trace(go.Scatter(
                    x=df_forecast['data'],
                    y=df_forecast['intervalo_confianca_superior'],
                    fill=None,
                    mode='lines',
                    line_color='rgba(0,0,0,0)',
                    showlegend=False
                ))
                
                fig.add_trace(go.Scatter(
                    x=df_forecast['data'],
                    y=df_forecast['intervalo_confianca_inferior'],
                    fill='tonexty',
                    mode='lines',
                    line_color='rgba(0,0,0,0)',
                    name='Intervalo de Confiança',
                    fillcolor='rgba(31, 119, 180, 0.2)'
                ))
                
                fig.update_layout(
                    title=f"Previsão de Tempo de Espera - {selected_spec} em {selected_mun}",
                    xaxis_title="Data",
                    yaxis_title="Tempo de Espera (dias)",
                    height=500
                )
                
                st.plotly_chart(fig, use_container_width=True)
                
                # Tabela de dados
                st.subheader("📋 Dados Detalhados")
                st.dataframe(
                    df_forecast[['data', 'tempo_espera_dias', 'intervalo_confianca_inferior', 'intervalo_confianca_superior']],
                    use_container_width=True
                )


def show_shortage_analysis():
    """Exibe página de análise de desabastecimento."""
    st.header("💊 Análise de Risco de Desabastecimento")
    
    # Seleção de medicamento
    medications = api_client.get_medications()
    selected_med = st.selectbox(
        "Medicamento:",
        options=[m['id'] for m in medications],
        format_func=lambda x: next(f"{m['nome']} ({m['categoria']})" for m in medications if m['id'] == x)
    )
    
    # Botão para análise
    if st.button("🔍 Analisar Risco", type="primary"):
        with st.spinner("Analisando risco de desabastecimento..."):
            risk_data = api_client.get_shortage_risk(selected_med)
            
            if risk_data:
                # Métricas de risco
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    risk_color = "red" if risk_data['nivel_risco'] == "ALTO" else "orange" if risk_data['nivel_risco'] == "MEDIO" else "green"
                    st.markdown(f"<div class='alert-{risk_data['nivel_risco'].lower()}'><h3>Nível de Risco: {risk_data['nivel_risco']}</h3></div>", unsafe_allow_html=True)
                
                with col2:
                    st.metric(
                        "Probabilidade de Risco",
                        f"{risk_data['risco_desabastecimento']:.1%}"
                    )
                
                with col3:
                    st.metric(
                        "Estoque Estimado",
                        f"{risk_data['estoque_dias']} dias"
                    )
                
                # Gráfico de gauge para risco
                st.subheader("🎯 Indicador de Risco")
                
                fig = go.Figure(go.Indicator(
                    mode="gauge+number+delta",
                    value=risk_data['risco_desabastecimento'] * 100,
                    domain={'x': [0, 1], 'y': [0, 1]},
                    title={'text': "Risco de Desabastecimento (%)"},
                    delta={'reference': 30},
                    gauge={
                        'axis': {'range': [None, 100]},
                        'bar': {'color': "darkblue"},
                        'steps': [
                            {'range': [0, 30], 'color': "lightgreen"},
                            {'range': [30, 70], 'color': "yellow"},
                            {'range': [70, 100], 'color': "red"}
                        ],
                        'threshold': {
                            'line': {'color': "red", 'width': 4},
                            'thickness': 0.75,
                            'value': 70
                        }
                    }
                ))
                
                fig.update_layout(height=400)
                st.plotly_chart(fig, use_container_width=True)
                
                # Fatores de risco e recomendações
                col1, col2 = st.columns(2)
                
                with col1:
                    st.subheader("⚠️ Fatores de Risco")
                    for factor in risk_data['fatores_risco']:
                        st.write(f"• {factor}")
                
                with col2:
                    st.subheader("💡 Recomendações")
                    for rec in risk_data['recomendacoes']:
                        st.write(f"• {rec}")


def show_simulations():
    """Exibe página de simulações what-if."""
    st.header("🎮 Simulações What-If")
    
    st.info("💡 **Funcionalidade em desenvolvimento**: Esta seção permitirá simular diferentes cenários e avaliar o impacto de mudanças no sistema.")
    
    # Preview da funcionalidade
    st.subheader("🔮 Cenários Disponíveis")
    
    scenarios = [
        {
            "nome": "Aumento de Capacidade",
            "descricao": "Simula o impacto do aumento da capacidade de atendimento",
            "parametros": ["Novos profissionais", "Horário estendido", "Novos equipamentos"]
        },
        {
            "nome": "Melhoria de Processos",
            "descricao": "Avalia melhorias na eficiência dos processos",
            "parametros": ["Digitalização", "Protocolos otimizados", "Treinamento"]
        },
        {
            "nome": "Gestão de Demanda",
            "descricao": "Analisa estratégias de gestão da demanda",
            "parametros": ["Campanhas preventivas", "Telemedicina", "Triagem inteligente"]
        }
    ]
    
    for scenario in scenarios:
        with st.expander(f"📊 {scenario['nome']}"):
            st.write(scenario['descricao'])
            st.write("**Parâmetros ajustáveis:**")
            for param in scenario['parametros']:
                st.write(f"• {param}")
            
            if st.button(f"Simular {scenario['nome']}", key=scenario['nome']):
                st.info("🚧 Simulação será implementada na próxima versão")


if __name__ == "__main__":
    main()