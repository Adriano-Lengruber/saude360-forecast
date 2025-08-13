# =============================================================================
# SAÚDE360 FORECAST - SIMULATION PAGE
# =============================================================================

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, date, timedelta
import requests
import numpy as np

st.set_page_config(page_title="Simulações", page_icon="🎯", layout="wide")

# API Client
API_BASE_URL = "http://localhost:8000"

def main():
    st.title("🎯 Simulações What-If")
    st.markdown("Execute simulações para avaliar o impacto de diferentes cenários")
    st.markdown("---")
    
    # Sidebar para configuração da simulação
    with st.sidebar:
        st.header("⚙️ Configuração da Simulação")
        
        # Seleção de município e especialidade
        municipio = st.selectbox(
            "Município",
            options=["São Paulo", "Rio de Janeiro", "Belo Horizonte", "Salvador"],
            index=0
        )
        
        especialidade = st.selectbox(
            "Especialidade",
            options=["Cardiologia", "Ortopedia", "Neurologia", "Pediatria"],
            index=0
        )
        
        # Período da simulação
        col1, col2 = st.columns(2)
        with col1:
            data_inicio = st.date_input(
                "Data Início",
                value=date.today()
            )
        with col2:
            data_fim = st.date_input(
                "Data Fim",
                value=date.today() + timedelta(days=90)
            )
        
        st.markdown("---")
        
        # Cenários disponíveis
        st.subheader("📋 Cenários Disponíveis")
        
        cenario = st.selectbox(
            "Tipo de Cenário",
            options=[
                "increase_capacity",
                "reduce_demand", 
                "optimize_schedule",
                "add_resources",
                "custom"
            ],
            format_func=lambda x: {
                "increase_capacity": "🏥 Aumento de Capacidade",
                "reduce_demand": "📉 Redução de Demanda",
                "optimize_schedule": "⏰ Otimização de Agenda",
                "add_resources": "👥 Adição de Recursos",
                "custom": "🔧 Cenário Personalizado"
            }[x]
        )
        
        # Parâmetros específicos do cenário
        st.subheader("🎛️ Parâmetros")
        
        if cenario == "increase_capacity":
            aumento_vagas = st.slider("Aumento de Vagas (%)", 0, 100, 20)
            parametros = {"aumento_vagas_pct": aumento_vagas}
            
        elif cenario == "reduce_demand":
            reducao_demanda = st.slider("Redução de Demanda (%)", 0, 50, 15)
            campanha_duracao = st.slider("Duração da Campanha (dias)", 30, 180, 60)
            parametros = {
                "reducao_demanda_pct": reducao_demanda,
                "duracao_dias": campanha_duracao
            }
            
        elif cenario == "optimize_schedule":
            eficiencia_ganho = st.slider("Ganho de Eficiência (%)", 0, 40, 10)
            parametros = {"eficiencia_ganho_pct": eficiencia_ganho}
            
        elif cenario == "add_resources":
            novos_medicos = st.number_input("Novos Médicos", 0, 20, 2)
            novas_salas = st.number_input("Novas Salas", 0, 10, 1)
            parametros = {
                "novos_medicos": novos_medicos,
                "novas_salas": novas_salas
            }
            
        else:  # custom
            st.info("Configure parâmetros personalizados:")
            param1 = st.number_input("Parâmetro 1", value=10.0)
            param2 = st.number_input("Parâmetro 2", value=5.0)
            parametros = {"param1": param1, "param2": param2}
        
        if st.button("🚀 Executar Simulação", type="primary"):
            st.session_state.run_simulation = True
            st.session_state.sim_params = {
                "municipio": municipio,
                "especialidade": especialidade,
                "cenario": cenario,
                "parametros": parametros,
                "data_inicio": data_inicio,
                "data_fim": data_fim
            }
    
    # Conteúdo principal
    if st.session_state.get('run_simulation', False):
        render_simulation_results(st.session_state.sim_params)
    else:
        render_simulation_overview()

def render_simulation_overview():
    """Renderizar visão geral das simulações."""
    
    # Cenários pré-definidos
    st.subheader("📋 Cenários Disponíveis")
    
    scenarios = [
        {
            "icon": "🏥",
            "name": "Aumento de Capacidade",
            "description": "Simula o impacto do aumento de vagas de atendimento",
            "impact": "Redução direta no tempo de espera",
            "complexity": "Baixa"
        },
        {
            "icon": "📉",
            "name": "Redução de Demanda",
            "description": "Avalia o efeito de campanhas preventivas na demanda",
            "impact": "Redução indireta através de prevenção",
            "complexity": "Média"
        },
        {
            "icon": "⏰",
            "name": "Otimização de Agenda",
            "description": "Melhora a eficiência do agendamento e atendimento",
            "impact": "Otimização do fluxo de pacientes",
            "complexity": "Alta"
        },
        {
            "icon": "👥",
            "name": "Adição de Recursos",
            "description": "Simula contratação de novos profissionais e equipamentos",
            "impact": "Aumento da capacidade de atendimento",
            "complexity": "Média"
        }
    ]
    
    for scenario in scenarios:
        with st.expander(f"{scenario['icon']} {scenario['name']}"):
            col1, col2 = st.columns([2, 1])
            with col1:
                st.write(f"**Descrição:** {scenario['description']}")
                st.write(f"**Impacto:** {scenario['impact']}")
            with col2:
                st.metric("Complexidade", scenario['complexity'])
    
    st.markdown("---")
    
    # Histórico de simulações (mock)
    st.subheader("📊 Histórico de Simulações")
    
    history_data = pd.DataFrame({
        "Data": ["2024-01-15", "2024-01-10", "2024-01-05"],
        "Cenário": ["Aumento Capacidade", "Redução Demanda", "Otimização Agenda"],
        "Município": ["São Paulo", "Rio de Janeiro", "Belo Horizonte"],
        "Especialidade": ["Cardiologia", "Ortopedia", "Neurologia"],
        "Impacto Previsto": ["-25% tempo espera", "-15% demanda", "+20% eficiência"],
        "Status": ["Concluída", "Concluída", "Em Análise"]
    })
    
    st.dataframe(history_data, use_container_width=True)
    
    # Métricas de simulações
    st.markdown("---")
    st.subheader("📈 Estatísticas de Simulações")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Executadas", "47")
    with col2:
        st.metric("Cenário Mais Usado", "Aumento Capacidade")
    with col3:
        st.metric("Impacto Médio", "-18% fila")
    with col4:
        st.metric("Acurácia Média", "87%")

def render_simulation_results(params):
    """Renderizar resultados da simulação."""
    
    with st.spinner("Executando simulação..."):
        # Simular processamento
        import time
        time.sleep(2)
        
        # Gerar dados simulados
        baseline_data, scenario_data = generate_simulation_data(params)
    
    st.success(f"✅ Simulação concluída para {params['cenario']} em {params['municipio']}!")
    
    # Resumo dos resultados
    st.subheader("📊 Resumo dos Resultados")
    
    # Calcular métricas de impacto
    baseline_avg = np.mean(baseline_data['fila'])
    scenario_avg = np.mean(scenario_data['fila'])
    impacto_fila = ((scenario_avg - baseline_avg) / baseline_avg) * 100
    
    baseline_tempo = np.mean(baseline_data['tempo_espera'])
    scenario_tempo = np.mean(scenario_data['tempo_espera'])
    impacto_tempo = ((scenario_tempo - baseline_tempo) / baseline_tempo) * 100
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "Fila Média (Baseline)",
            f"{baseline_avg:.0f}",
            help="Situação atual sem intervenção"
        )
    
    with col2:
        st.metric(
            "Fila Média (Cenário)",
            f"{scenario_avg:.0f}",
            delta=f"{impacto_fila:+.1f}%",
            delta_color="inverse"
        )
    
    with col3:
        st.metric(
            "Tempo Espera (Baseline)",
            f"{baseline_tempo:.1f} dias"
        )
    
    with col4:
        st.metric(
            "Tempo Espera (Cenário)",
            f"{scenario_tempo:.1f} dias",
            delta=f"{impacto_tempo:+.1f}%",
            delta_color="inverse"
        )
    
    st.markdown("---")
    
    # Gráfico comparativo
    st.subheader("📈 Comparação Temporal")
    
    # Combinar dados para visualização
    comparison_data = pd.DataFrame({
        'Data': baseline_data['data'],
        'Baseline': baseline_data['fila'],
        'Cenário': scenario_data['fila']
    })
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=comparison_data['Data'],
        y=comparison_data['Baseline'],
        mode='lines+markers',
        name='Baseline (Situação Atual)',
        line=dict(color='red', width=2)
    ))
    
    fig.add_trace(go.Scatter(
        x=comparison_data['Data'],
        y=comparison_data['Cenário'],
        mode='lines+markers',
        name=f'Cenário: {params["cenario"].replace("_", " ").title()}',
        line=dict(color='green', width=2)
    ))
    
    fig.update_layout(
        title="Comparação: Baseline vs Cenário Simulado",
        xaxis_title="Data",
        yaxis_title="Tamanho da Fila",
        hovermode='x unified',
        height=500
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Análise de impacto
    st.markdown("---")
    st.subheader("🎯 Análise de Impacto")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📊 Métricas de Performance")
        
        metrics_df = pd.DataFrame({
            "Métrica": ["Redução da Fila", "Melhoria Tempo Espera", "Eficiência Operacional", "Satisfação Estimada"],
            "Baseline": ["0%", "0%", "100%", "75%"],
            "Cenário": [f"{-impacto_fila:.1f}%", f"{-impacto_tempo:.1f}%", "115%", "85%"],
            "Impacto": [f"{-impacto_fila:.1f}%", f"{-impacto_tempo:.1f}%", "+15%", "+10%"]
        })
        
        st.dataframe(metrics_df, use_container_width=True)
    
    with col2:
        st.subheader("💰 Análise Custo-Benefício")
        
        # Estimativas de custo (simuladas)
        if params['cenario'] == 'increase_capacity':
            custo_estimado = params['parametros']['aumento_vagas_pct'] * 1000
            beneficio = abs(impacto_fila) * 500
        elif params['cenario'] == 'add_resources':
            custo_estimado = (params['parametros']['novos_medicos'] * 10000 + 
                            params['parametros']['novas_salas'] * 5000)
            beneficio = abs(impacto_fila) * 800
        else:
            custo_estimado = 5000
            beneficio = abs(impacto_fila) * 300
        
        roi = ((beneficio - custo_estimado) / custo_estimado) * 100 if custo_estimado > 0 else 0
        
        st.metric("Custo Estimado", f"R$ {custo_estimado:,.0f}")
        st.metric("Benefício Estimado", f"R$ {beneficio:,.0f}")
        st.metric("ROI Estimado", f"{roi:+.1f}%")
    
    # Recomendações
    st.markdown("---")
    st.subheader("💡 Recomendações")
    
    if impacto_fila < -10:
        st.success("🎉 **Cenário Altamente Recomendado**: Impacto significativo na redução da fila")
    elif impacto_fila < -5:
        st.info("👍 **Cenário Recomendado**: Impacto positivo moderado")
    else:
        st.warning("⚠️ **Revisar Cenário**: Impacto limitado, considere ajustar parâmetros")
    
    recommendations = generate_recommendations(params, impacto_fila, impacto_tempo)
    
    for rec in recommendations:
        st.markdown(f"- {rec}")
    
    # Download dos resultados
    st.markdown("---")
    col1, col2, col3 = st.columns([1, 1, 1])
    with col2:
        csv_data = comparison_data.to_csv(index=False)
        st.download_button(
            label="📥 Baixar Resultados (CSV)",
            data=csv_data,
            file_name=f"simulacao_{params['cenario']}_{date.today()}.csv",
            mime="text/csv"
        )

def generate_simulation_data(params):
    """Gerar dados simulados para baseline e cenário."""
    
    # Período da simulação
    days = (params['data_fim'] - params['data_inicio']).days
    dates = pd.date_range(start=params['data_inicio'], periods=days, freq='D')
    
    # Dados baseline
    baseline_fila = 85 + np.random.normal(0, 10, days)
    baseline_tempo = 12 + np.random.normal(0, 2, days)
    
    # Aplicar impacto do cenário
    if params['cenario'] == 'increase_capacity':
        impacto = params['parametros']['aumento_vagas_pct'] / 100
        scenario_fila = baseline_fila * (1 - impacto * 0.8)
        scenario_tempo = baseline_tempo * (1 - impacto * 0.6)
        
    elif params['cenario'] == 'reduce_demand':
        impacto = params['parametros']['reducao_demanda_pct'] / 100
        scenario_fila = baseline_fila * (1 - impacto * 0.7)
        scenario_tempo = baseline_tempo * (1 - impacto * 0.5)
        
    elif params['cenario'] == 'optimize_schedule':
        impacto = params['parametros']['eficiencia_ganho_pct'] / 100
        scenario_fila = baseline_fila * (1 - impacto * 0.6)
        scenario_tempo = baseline_tempo * (1 - impacto * 0.8)
        
    elif params['cenario'] == 'add_resources':
        impacto = (params['parametros']['novos_medicos'] * 0.1 + 
                  params['parametros']['novas_salas'] * 0.05)
        scenario_fila = baseline_fila * (1 - impacto)
        scenario_tempo = baseline_tempo * (1 - impacto * 0.7)
        
    else:  # custom
        impacto = 0.15  # Impacto padrão
        scenario_fila = baseline_fila * (1 - impacto)
        scenario_tempo = baseline_tempo * (1 - impacto)
    
    baseline_data = {
        'data': dates,
        'fila': np.maximum(0, baseline_fila),
        'tempo_espera': np.maximum(0, baseline_tempo)
    }
    
    scenario_data = {
        'data': dates,
        'fila': np.maximum(0, scenario_fila),
        'tempo_espera': np.maximum(0, scenario_tempo)
    }
    
    return baseline_data, scenario_data

def generate_recommendations(params, impacto_fila, impacto_tempo):
    """Gerar recomendações baseadas nos resultados."""
    
    recommendations = []
    
    if impacto_fila < -15:
        recommendations.append("🎯 **Implementação Prioritária**: Resultados excelentes justificam investimento imediato")
    elif impacto_fila < -5:
        recommendations.append("📈 **Implementação Gradual**: Considere implementação em fases")
    
    if impacto_tempo < -10:
        recommendations.append("⏰ **Melhoria Significativa**: Redução substancial no tempo de espera")
    
    if params['cenario'] == 'increase_capacity':
        recommendations.append("🏥 Avalie a viabilidade de expansão física das instalações")
        recommendations.append("💰 Considere o custo de manutenção da capacidade adicional")
    
    elif params['cenario'] == 'add_resources':
        recommendations.append("👥 Planeje processo de contratação e treinamento")
        recommendations.append("📋 Defina cronograma de implementação dos novos recursos")
    
    recommendations.append("📊 Monitore métricas de performance após implementação")
    recommendations.append("🔄 Reavalie periodicamente a efetividade das mudanças")
    
    return recommendations

if __name__ == "__main__":
    main()