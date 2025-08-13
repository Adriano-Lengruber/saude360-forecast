# =============================================================================
# SAÚDE360 FORECAST - RISK ANALYSIS PAGE
# =============================================================================

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, date, timedelta
import requests
import numpy as np

st.set_page_config(page_title="Análise de Risco", page_icon="⚠️", layout="wide")

# API Client
API_BASE_URL = "http://localhost:8000"

def main():
    st.title("⚠️ Análise de Risco de Desabastecimento")
    st.markdown("Monitore e analise riscos de desabastecimento de medicamentos")
    st.markdown("---")
    
    # Sidebar para filtros
    with st.sidebar:
        st.header("🔍 Filtros")
        
        # Seleção de município
        municipio = st.selectbox(
            "Município",
            options=["São Paulo", "Rio de Janeiro", "Belo Horizonte", "Salvador"],
            index=0
        )
        
        # Período de análise
        col1, col2 = st.columns(2)
        with col1:
            data_inicio = st.date_input(
                "Data Início",
                value=date.today() - timedelta(days=30)
            )
        with col2:
            data_fim = st.date_input(
                "Data Fim",
                value=date.today() + timedelta(days=30)
            )
        
        # Nível de risco mínimo
        nivel_risco = st.selectbox(
            "Nível Mínimo de Risco",
            options=["BAIXO", "MEDIO", "ALTO", "CRITICO"],
            index=1
        )
        
        # Categoria de medicamento
        categoria = st.multiselect(
            "Categoria de Medicamento",
            options=["ANTIBIOTICO", "ANALGESICO", "ANTI_INFLAMATORIO", "CARDIOVASCULAR"],
            default=["ANTIBIOTICO", "ANALGESICO"]
        )
        
        if st.button("🔍 Analisar Riscos", type="primary"):
            st.session_state.analyze_risks = True
    
    # Conteúdo principal
    if st.session_state.get('analyze_risks', False):
        render_risk_analysis(municipio, data_inicio, data_fim, nivel_risco, categoria)
    else:
        render_risk_overview()

def render_risk_overview():
    """Renderizar visão geral dos riscos."""
    
    # Resumo de alertas
    st.subheader("🚨 Resumo de Alertas Atuais")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "Risco Crítico",
            value="3",
            delta="+1",
            delta_color="inverse"
        )
    
    with col2:
        st.metric(
            "Risco Alto",
            value="8",
            delta="-2",
            delta_color="normal"
        )
    
    with col3:
        st.metric(
            "Risco Médio",
            value="15",
            delta="+3",
            delta_color="inverse"
        )
    
    with col4:
        st.metric(
            "Total Monitorados",
            value="156",
            delta="+5"
        )
    
    st.markdown("---")
    
    # Alertas críticos
    st.subheader("🔴 Alertas Críticos")
    
    critical_alerts = pd.DataFrame({
        "Medicamento": ["Dipirona 500mg", "Amoxicilina 500mg", "Insulina NPH"],
        "Município": ["São Paulo", "Rio de Janeiro", "Belo Horizonte"],
        "Estoque (dias)": [2, 3, 1],
        "Probabilidade (%)": [95, 88, 98],
        "Ação Requerida": ["Compra Urgente", "Redistribuição", "Compra Emergencial"]
    })
    
    # Colorir por urgência
    def color_urgency(val):
        if val <= 2:
            return 'background-color: #ffcdd2; color: #d32f2f; font-weight: bold'
        elif val <= 5:
            return 'background-color: #fff3e0; color: #f57c00'
        else:
            return 'background-color: #e8f5e8; color: #388e3c'
    
    styled_df = critical_alerts.style.applymap(
        color_urgency, 
        subset=['Estoque (dias)']
    )
    
    st.dataframe(styled_df, use_container_width=True)
    
    st.markdown("---")
    
    # Gráficos de overview
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📊 Distribuição de Riscos")
        risk_dist = pd.DataFrame({
            "Nível": ["Crítico", "Alto", "Médio", "Baixo"],
            "Quantidade": [3, 8, 15, 130],
            "Cor": ["#f44336", "#ff9800", "#ffeb3b", "#4caf50"]
        })
        
        fig = px.pie(
            risk_dist, 
            values='Quantidade', 
            names='Nível',
            color='Nível',
            color_discrete_map={
                "Crítico": "#f44336",
                "Alto": "#ff9800", 
                "Médio": "#ffeb3b",
                "Baixo": "#4caf50"
            }
        )
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("📈 Evolução dos Riscos")
        dates = pd.date_range(start=date.today()-timedelta(days=30), end=date.today(), freq='D')
        risk_evolution = pd.DataFrame({
            'Data': dates,
            'Crítico': np.random.poisson(2, len(dates)),
            'Alto': np.random.poisson(6, len(dates)),
            'Médio': np.random.poisson(12, len(dates))
        })
        
        fig = px.line(
            risk_evolution, 
            x='Data', 
            y=['Crítico', 'Alto', 'Médio'],
            title="Evolução dos Níveis de Risco"
        )
        st.plotly_chart(fig, use_container_width=True)

def render_risk_analysis(municipio, data_inicio, data_fim, nivel_risco, categoria):
    """Renderizar análise detalhada de riscos."""
    
    with st.spinner("Analisando riscos..."):
        # Simular dados de análise
        risk_data = generate_mock_risk_data(municipio, data_inicio, data_fim, nivel_risco)
    
    st.success(f"✅ Análise concluída para {municipio} no período de {data_inicio} a {data_fim}")
    
    # Resumo da análise
    st.subheader("📊 Resumo da Análise")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Medicamentos Analisados", len(risk_data))
    with col2:
        high_risk = len([r for r in risk_data if r['risco'] in ['ALTO', 'CRITICO']])
        st.metric("Alto Risco", high_risk)
    with col3:
        avg_prob = np.mean([r['probabilidade'] for r in risk_data])
        st.metric("Probabilidade Média", f"{avg_prob:.1f}%")
    with col4:
        avg_estoque = np.mean([r['estoque_dias'] for r in risk_data])
        st.metric("Estoque Médio", f"{avg_estoque:.0f} dias")
    
    st.markdown("---")
    
    # Tabela detalhada
    st.subheader("📋 Análise Detalhada")
    
    df_risk = pd.DataFrame(risk_data)
    
    # Filtrar por nível de risco
    if nivel_risco != "BAIXO":
        risk_levels = ["CRITICO", "ALTO", "MEDIO", "BAIXO"]
        min_index = risk_levels.index(nivel_risco)
        df_risk = df_risk[df_risk['risco'].isin(risk_levels[:min_index+1])]
    
    # Colorir tabela por risco
    def color_risk_level(val):
        colors = {
            "CRITICO": "background-color: #ffcdd2; color: #d32f2f; font-weight: bold",
            "ALTO": "background-color: #fff3e0; color: #f57c00; font-weight: bold",
            "MEDIO": "background-color: #fff9c4; color: #f9a825",
            "BAIXO": "background-color: #e8f5e8; color: #388e3c"
        }
        return colors.get(val, "")
    
    styled_risk_df = df_risk.style.applymap(
        color_risk_level,
        subset=['risco']
    )
    
    st.dataframe(styled_risk_df, use_container_width=True)
    
    # Gráficos de análise
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🎯 Risco vs Estoque")
        fig = px.scatter(
            df_risk,
            x='estoque_dias',
            y='probabilidade',
            color='risco',
            size='demanda_prevista',
            hover_data=['medicamento'],
            title="Relação entre Estoque e Probabilidade de Risco"
        )
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("📊 Distribuição por Categoria")
        categoria_counts = df_risk['categoria'].value_counts()
        fig = px.bar(
            x=categoria_counts.index,
            y=categoria_counts.values,
            title="Medicamentos por Categoria"
        )
        st.plotly_chart(fig, use_container_width=True)
    
    # Recomendações
    st.markdown("---")
    st.subheader("💡 Recomendações")
    
    critical_meds = df_risk[df_risk['risco'] == 'CRITICO']
    high_risk_meds = df_risk[df_risk['risco'] == 'ALTO']
    
    if len(critical_meds) > 0:
        st.error(f"🚨 **AÇÃO IMEDIATA NECESSÁRIA**: {len(critical_meds)} medicamentos em risco crítico")
        for _, med in critical_meds.iterrows():
            st.markdown(f"- **{med['medicamento']}**: {med['acoes_recomendadas']}")
    
    if len(high_risk_meds) > 0:
        st.warning(f"⚠️ **MONITORAMENTO INTENSIVO**: {len(high_risk_meds)} medicamentos em alto risco")
        for _, med in high_risk_meds.head(3).iterrows():
            st.markdown(f"- **{med['medicamento']}**: {med['acoes_recomendadas']}")
    
    # Download dos resultados
    st.markdown("---")
    col1, col2, col3 = st.columns([1, 1, 1])
    with col2:
        csv = df_risk.to_csv(index=False)
        st.download_button(
            label="📥 Baixar Análise (CSV)",
            data=csv,
            file_name=f"analise_risco_{municipio}_{date.today()}.csv",
            mime="text/csv"
        )

def generate_mock_risk_data(municipio, data_inicio, data_fim, nivel_risco):
    """Gerar dados simulados de análise de risco."""
    
    medicamentos = [
        "Dipirona 500mg", "Paracetamol 750mg", "Ibuprofeno 600mg", 
        "Amoxicilina 500mg", "Azitromicina 500mg", "Omeprazol 20mg",
        "Losartana 50mg", "Metformina 850mg", "Sinvastatina 20mg",
        "Insulina NPH", "Captopril 25mg", "Hidroclorotiazida 25mg"
    ]
    
    categorias = ["ANALGESICO", "ANALGESICO", "ANTI_INFLAMATORIO", 
                 "ANTIBIOTICO", "ANTIBIOTICO", "GASTROPROTETOR",
                 "CARDIOVASCULAR", "ANTIDIABETICO", "CARDIOVASCULAR",
                 "ANTIDIABETICO", "CARDIOVASCULAR", "DIURETICO"]
    
    risk_data = []
    
    for i, med in enumerate(medicamentos):
        # Gerar dados aleatórios mas realistas
        estoque_dias = np.random.randint(1, 45)
        probabilidade = max(5, min(95, 100 - estoque_dias * 2 + np.random.normal(0, 10)))
        
        if probabilidade >= 80:
            risco = "CRITICO"
            acoes = "Compra emergencial + redistribuição imediata"
        elif probabilidade >= 60:
            risco = "ALTO"
            acoes = "Aumentar pedido de compra + monitoramento diário"
        elif probabilidade >= 30:
            risco = "MEDIO"
            acoes = "Monitoramento semanal + planejamento de compra"
        else:
            risco = "BAIXO"
            acoes = "Monitoramento mensal"
        
        risk_data.append({
            "medicamento": med,
            "categoria": categorias[i],
            "risco": risco,
            "probabilidade": round(probabilidade, 1),
            "estoque_dias": estoque_dias,
            "demanda_prevista": np.random.randint(50, 500),
            "eventos_anvisa": np.random.randint(0, 3),
            "acoes_recomendadas": acoes
        })
    
    return risk_data

if __name__ == "__main__":
    main()