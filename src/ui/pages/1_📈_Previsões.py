# =============================================================================
# SAÚDE360 FORECAST - FORECASTING PAGE
# =============================================================================

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, date, timedelta
import requests
from typing import Dict, Any, Optional

st.set_page_config(page_title="Previsões", page_icon="📈", layout="wide")

# API Client
API_BASE_URL = "http://localhost:8000"

def get_forecast_data(municipio_id: int, especialidade_id: int, horizonte: str, periodos: int):
    """Buscar dados de previsão da API."""
    try:
        payload = {
            "municipio_id": municipio_id,
            "especialidade_id": especialidade_id,
            "horizonte": horizonte,
            "periodos": periodos,
            "modelo": "ensemble",
            "incluir_intervalos": True
        }
        response = requests.post(f"{API_BASE_URL}/forecast/generate", json=payload)
        return response.json() if response.status_code == 200 else None
    except:
        return None

def main():
    st.title("📈 Previsões de Demanda")
    st.markdown("Gere previsões de demanda para filas de especialidades médicas")
    st.markdown("---")
    
    # Sidebar para configurações
    with st.sidebar:
        st.header("⚙️ Configurações da Previsão")
        
        # Seleção de município (mock)
        municipio = st.selectbox(
            "Município",
            options=["São Paulo", "Rio de Janeiro", "Belo Horizonte", "Salvador"],
            index=0
        )
        municipio_id = 1  # Mock ID
        
        # Seleção de especialidade (mock)
        especialidade = st.selectbox(
            "Especialidade",
            options=["Cardiologia", "Ortopedia", "Neurologia", "Pediatria"],
            index=0
        )
        especialidade_id = 1  # Mock ID
        
        # Horizonte de previsão
        horizonte = st.selectbox(
            "Horizonte",
            options=["weekly", "monthly"],
            format_func=lambda x: "Semanal" if x == "weekly" else "Mensal"
        )
        
        # Número de períodos
        max_periodos = 52 if horizonte == "weekly" else 24
        periodos = st.slider(
            "Períodos a prever",
            min_value=1,
            max_value=max_periodos,
            value=12 if horizonte == "weekly" else 6
        )
        
        # Modelo de previsão
        modelo = st.selectbox(
            "Modelo",
            options=["ensemble", "arima", "prophet", "lstm"],
            format_func=lambda x: {
                "ensemble": "Ensemble (Recomendado)",
                "arima": "ARIMA",
                "prophet": "Prophet",
                "lstm": "LSTM"
            }[x]
        )
        
        # Botão para gerar previsão
        if st.button("🔮 Gerar Previsão", type="primary"):
            st.session_state.generate_forecast = True
    
    # Conteúdo principal
    if st.session_state.get('generate_forecast', False):
        with st.spinner("Gerando previsão..."):
            # Simular dados de previsão
            forecast_data = generate_mock_forecast(horizonte, periodos)
            
            if forecast_data:
                render_forecast_results(forecast_data, horizonte, modelo)
            else:
                st.error("Erro ao gerar previsão. Tente novamente.")
    else:
        # Página inicial
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.info("""
            ### 🎯 Como usar:
            
            1. **Selecione** o município e especialidade desejados
            2. **Configure** o horizonte e número de períodos
            3. **Escolha** o modelo de previsão
            4. **Clique** em "Gerar Previsão"
            
            Os resultados incluirão:
            - Gráfico de previsão com intervalos de confiança
            - Métricas de qualidade do modelo
            - Componentes da previsão (tendência, sazonalidade)
            - Recomendações baseadas nos resultados
            """)

def generate_mock_forecast(horizonte: str, periodos: int):
    """Gerar dados simulados de previsão."""
    import numpy as np
    
    # Data base
    if horizonte == "weekly":
        dates = pd.date_range(start=date.today(), periods=periodos, freq='W')
        base_value = 85
    else:
        dates = pd.date_range(start=date.today(), periods=periodos, freq='M')
        base_value = 350
    
    # Gerar valores com tendência e sazonalidade
    trend = np.linspace(0, periodos * 0.5, periodos)
    seasonal = 10 * np.sin(2 * np.pi * np.arange(periodos) / 12)
    noise = np.random.normal(0, 5, periodos)
    
    forecast_values = base_value + trend + seasonal + noise
    lower_bound = forecast_values - 15
    upper_bound = forecast_values + 15
    
    return {
        "dates": dates,
        "forecast": forecast_values,
        "lower": lower_bound,
        "upper": upper_bound,
        "metrics": {
            "mae": 8.5,
            "mape": 12.3,
            "rmse": 11.2,
            "r2": 0.85
        }
    }

def render_forecast_results(data: Dict[str, Any], horizonte: str, modelo: str):
    """Renderizar resultados da previsão."""
    
    st.success(f"✅ Previsão gerada com sucesso usando modelo {modelo.upper()}!")
    
    # Métricas de qualidade
    st.subheader("📊 Métricas de Qualidade")
    col1, col2, col3, col4 = st.columns(4)
    
    metrics = data["metrics"]
    with col1:
        st.metric("MAE", f"{metrics['mae']:.1f}")
    with col2:
        st.metric("MAPE", f"{metrics['mape']:.1f}%")
    with col3:
        st.metric("RMSE", f"{metrics['rmse']:.1f}")
    with col4:
        st.metric("R²", f"{metrics['r2']:.3f}")
    
    st.markdown("---")
    
    # Gráfico principal de previsão
    st.subheader("🔮 Previsão com Intervalos de Confiança")
    
    fig = go.Figure()
    
    # Linha de previsão
    fig.add_trace(go.Scatter(
        x=data["dates"],
        y=data["forecast"],
        mode='lines+markers',
        name='Previsão',
        line=dict(color='blue', width=3)
    ))
    
    # Intervalo de confiança
    fig.add_trace(go.Scatter(
        x=data["dates"],
        y=data["upper"],
        mode='lines',
        name='Limite Superior',
        line=dict(color='lightblue', dash='dash'),
        showlegend=False
    ))
    
    fig.add_trace(go.Scatter(
        x=data["dates"],
        y=data["lower"],
        mode='lines',
        name='Intervalo de Confiança (95%)',
        line=dict(color='lightblue', dash='dash'),
        fill='tonexty',
        fillcolor='rgba(173, 216, 230, 0.3)'
    ))
    
    fig.update_layout(
        title=f"Previsão de Demanda - {horizonte.title()}",
        xaxis_title="Data",
        yaxis_title="Número de Pacientes na Fila",
        hovermode='x unified',
        height=500
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Tabela de resultados
    st.subheader("📋 Detalhes da Previsão")
    
    df_results = pd.DataFrame({
        "Data": data["dates"].strftime("%Y-%m-%d"),
        "Previsão": data["forecast"].round(0).astype(int),
        "Limite Inferior": data["lower"].round(0).astype(int),
        "Limite Superior": data["upper"].round(0).astype(int)
    })
    
    st.dataframe(df_results, use_container_width=True)
    
    # Recomendações
    st.subheader("💡 Recomendações")
    
    avg_forecast = data["forecast"].mean()
    trend = "crescente" if data["forecast"][-1] > data["forecast"][0] else "decrescente"
    
    recommendations = [
        f"📈 A demanda média prevista é de **{avg_forecast:.0f} pacientes**",
        f"📊 A tendência geral é **{trend}**",
        "⚠️ Monitore os períodos com previsão acima do limite superior",
        "📅 Considere ajustar a capacidade de atendimento nos picos previstos"
    ]
    
    for rec in recommendations:
        st.markdown(f"- {rec}")
    
    # Botão para download
    st.markdown("---")
    col1, col2, col3 = st.columns([1, 1, 1])
    with col2:
        csv = df_results.to_csv(index=False)
        st.download_button(
            label="📥 Baixar Previsão (CSV)",
            data=csv,
            file_name=f"previsao_{horizonte}_{date.today()}.csv",
            mime="text/csv"
        )

if __name__ == "__main__":
    main()