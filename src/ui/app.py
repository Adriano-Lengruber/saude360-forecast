# =============================================================================
# SAÚDE360 FORECAST - STREAMLIT MAIN APP
# =============================================================================

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, date, timedelta
import requests
from typing import Dict, Any, Optional
import json

# Configuração da página
st.set_page_config(
    page_title="Saúde360 Forecast",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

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
</style>
""", unsafe_allow_html=True)

# Configuração da API
API_BASE_URL = "http://localhost:8000"

class APIClient:
    """Cliente para comunicação com a API."""
    
    def __init__(self, base_url: str):
        self.base_url = base_url
    
    def get_health(self) -> Dict[str, Any]:
        """Verificar saúde da API."""
        try:
            response = requests.get(f"{self.base_url}/health")
            return response.json() if response.status_code == 200 else {"status": "error"}
        except:
            return {"status": "offline"}
    
    def get_municipios(self) -> list:
        """Buscar lista de municípios."""
        try:
            response = requests.get(f"{self.base_url}/municipios")
            return response.json() if response.status_code == 200 else []
        except:
            return []
    
    def get_especialidades(self) -> list:
        """Buscar lista de especialidades."""
        try:
            response = requests.get(f"{self.base_url}/especialidades")
            return response.json() if response.status_code == 200 else []
        except:
            return []
    
    def get_dashboard_data(self, municipio_id: Optional[int] = None) -> Dict[str, Any]:
        """Buscar dados do dashboard."""
        try:
            params = {"municipio_id": municipio_id} if municipio_id else {}
            response = requests.get(f"{self.base_url}/analytics/dashboard", params=params)
            return response.json() if response.status_code == 200 else {}
        except:
            return {}

# Inicializar cliente da API
api_client = APIClient(API_BASE_URL)

def main():
    """Função principal da aplicação."""
    
    # Header principal
    st.markdown('<h1 class="main-header">🏥 Saúde360 Forecast</h1>', unsafe_allow_html=True)
    st.markdown("---")
    
    # Sidebar
    with st.sidebar:
        st.header("⚙️ Configurações")
        
        # Verificar status da API
        api_status = api_client.get_health()
        if api_status.get("status") == "healthy":
            st.success("✅ API Online")
        else:
            st.error("❌ API Offline")
            st.warning("Usando dados simulados")
        
        st.markdown("---")
        
        # Filtros
        st.subheader("🔍 Filtros")
        
        # Seleção de município
        municipios = api_client.get_municipios()
        if municipios:
            municipio_options = {"Todos": None}
            municipio_options.update({m["nome"]: m["id"] for m in municipios})
            selected_municipio = st.selectbox(
                "Município",
                options=list(municipio_options.keys()),
                index=0
            )
            municipio_id = municipio_options[selected_municipio]
        else:
            st.info("Carregando municípios...")
            municipio_id = None
        
        # Período de análise
        periodo = st.selectbox(
            "Período",
            options=["7d", "30d", "90d", "1y"],
            index=1,
            format_func=lambda x: {
                "7d": "Últimos 7 dias",
                "30d": "Últimos 30 dias", 
                "90d": "Últimos 90 dias",
                "1y": "Último ano"
            }[x]
        )
    
    # Conteúdo principal
    dashboard_data = api_client.get_dashboard_data(municipio_id)
    
    if dashboard_data:
        render_dashboard(dashboard_data)
    else:
        render_mock_dashboard()

def render_dashboard(data: Dict[str, Any]):
    """Renderizar dashboard com dados reais."""
    
    resumo = data.get("resumo", {})
    
    # KPIs principais
    st.subheader("📊 Indicadores Principais")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "Total de Consultas",
            value=resumo.get("total_consultas", 0),
            delta="+5.2%"
        )
    
    with col2:
        st.metric(
            "Fila Atual",
            value=resumo.get("fila_atual", 0),
            delta="-2.1%"
        )
    
    with col3:
        st.metric(
            "Tempo Espera Médio",
            value=f"{resumo.get('tempo_espera_medio', 0):.1f} dias",
            delta="-1.5 dias"
        )
    
    with col4:
        st.metric(
            "Taxa de Ocupação",
            value=f"{resumo.get('taxa_ocupacao', 0)*100:.1f}%",
            delta="+3.2%"
        )
    
    st.markdown("---")
    
    # Alertas
    alertas = data.get("alertas", [])
    if alertas:
        st.subheader("🚨 Alertas")
        for alerta in alertas:
            if alerta.get("severidade") == "alta":
                st.markdown(f'<div class="alert-high">⚠️ {alerta.get("mensagem", "")}</div>', unsafe_allow_html=True)
            else:
                st.markdown(f'<div class="alert-medium">⚡ {alerta.get("mensagem", "")}</div>', unsafe_allow_html=True)
        st.markdown("---")
    
    # Gráficos
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📈 Evolução da Fila")
        # Mock data para gráfico
        dates = pd.date_range(start=date.today()-timedelta(days=30), end=date.today(), freq='D')
        fila_data = pd.DataFrame({
            'Data': dates,
            'Fila': [85 + i*2 + (i%7)*5 for i in range(len(dates))]
        })
        fig = px.line(fila_data, x='Data', y='Fila', title="Evolução Diária da Fila")
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("🎯 Distribuição por Especialidade")
        # Mock data para gráfico
        esp_data = pd.DataFrame({
            'Especialidade': ['Cardiologia', 'Ortopedia', 'Neurologia', 'Pediatria'],
            'Fila': [45, 32, 28, 15]
        })
        fig = px.pie(esp_data, values='Fila', names='Especialidade', title="Fila por Especialidade")
        st.plotly_chart(fig, use_container_width=True)

def render_mock_dashboard():
    """Renderizar dashboard com dados simulados."""
    
    st.info("📡 Exibindo dados simulados - API não disponível")
    
    # KPIs simulados
    st.subheader("📊 Indicadores Principais")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total de Consultas", value="1,250", delta="+5.2%")
    
    with col2:
        st.metric("Fila Atual", value="85", delta="-2.1%")
    
    with col3:
        st.metric("Tempo Espera Médio", value="12.5 dias", delta="-1.5 dias")
    
    with col4:
        st.metric("Taxa de Ocupação", value="78.0%", delta="+3.2%")
    
    st.markdown("---")
    
    # Alerta simulado
    st.subheader("🚨 Alertas")
    st.markdown('<div class="alert-medium">⚡ Fila acima da média histórica para Cardiologia</div>', unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Gráficos simulados
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📈 Evolução da Fila")
        dates = pd.date_range(start=date.today()-timedelta(days=30), end=date.today(), freq='D')
        fila_data = pd.DataFrame({
            'Data': dates,
            'Fila': [85 + i*2 + (i%7)*5 for i in range(len(dates))]
        })
        fig = px.line(fila_data, x='Data', y='Fila', title="Evolução Diária da Fila")
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("🎯 Distribuição por Especialidade")
        esp_data = pd.DataFrame({
            'Especialidade': ['Cardiologia', 'Ortopedia', 'Neurologia', 'Pediatria'],
            'Fila': [45, 32, 28, 15]
        })
        fig = px.pie(esp_data, values='Fila', names='Especialidade', title="Fila por Especialidade")
        st.plotly_chart(fig, use_container_width=True)
    
    # Seção de previsões
    st.markdown("---")
    st.subheader("🔮 Previsões")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📅 Previsão Semanal")
        future_dates = pd.date_range(start=date.today()+timedelta(days=1), periods=7, freq='D')
        forecast_data = pd.DataFrame({
            'Data': future_dates,
            'Previsão': [90, 88, 92, 95, 89, 85, 87],
            'Limite_Inferior': [85, 83, 87, 90, 84, 80, 82],
            'Limite_Superior': [95, 93, 97, 100, 94, 90, 92]
        })
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=forecast_data['Data'], y=forecast_data['Previsão'],
            mode='lines+markers', name='Previsão',
            line=dict(color='blue')
        ))
        fig.add_trace(go.Scatter(
            x=forecast_data['Data'], y=forecast_data['Limite_Superior'],
            mode='lines', name='Limite Superior',
            line=dict(color='lightblue', dash='dash')
        ))
        fig.add_trace(go.Scatter(
            x=forecast_data['Data'], y=forecast_data['Limite_Inferior'],
            mode='lines', name='Limite Inferior',
            line=dict(color='lightblue', dash='dash'),
            fill='tonexty'
        ))
        fig.update_layout(title="Previsão da Fila - Próximos 7 dias")
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("⚠️ Análise de Risco")
        risk_data = pd.DataFrame({
            'Medicamento': ['Dipirona 500mg', 'Paracetamol 750mg', 'Ibuprofeno 600mg', 'Amoxicilina 500mg'],
            'Risco': ['Alto', 'Médio', 'Baixo', 'Médio'],
            'Estoque_Dias': [5, 12, 25, 8]
        })
        
        # Colorir por nível de risco
        def color_risk(val):
            if val == 'Alto':
                return 'background-color: #ffcdd2'
            elif val == 'Médio':
                return 'background-color: #fff3e0'
            else:
                return 'background-color: #e8f5e8'
        
        styled_df = risk_data.style.applymap(color_risk, subset=['Risco'])
        st.dataframe(styled_df, use_container_width=True)

if __name__ == "__main__":
    main()