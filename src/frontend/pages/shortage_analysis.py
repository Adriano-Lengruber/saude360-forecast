"""Página específica para análise de risco de desabastecimento.

Esta página contém funcionalidades avançadas para análise
e previsão de riscos de desabastecimento de medicamentos.
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta
import requests
from typing import Dict, List, Optional

# Configuração da página
st.set_page_config(
    page_title="Análise de Desabastecimento - Saúde360",
    page_icon="💊",
    layout="wide"
)


class ShortageAnalysisPage:
    """Classe para gerenciar a página de análise de desabastecimento."""
    
    def __init__(self, api_client):
        self.api_client = api_client
        self.risk_thresholds = {
            'BAIXO': 0.3,
            'MEDIO': 0.7,
            'ALTO': 1.0
        }
    
    def render(self):
        """Renderiza a página completa."""
        st.title("💊 Análise de Risco de Desabastecimento")
        st.markdown("Sistema de monitoramento e previsão de riscos de desabastecimento de medicamentos")
        
        # Sidebar com filtros
        self._render_sidebar()
        
        # Conteúdo principal
        tab1, tab2, tab3, tab4 = st.tabs(["🎯 Análise Individual", "📊 Dashboard de Riscos", "📈 Tendências", "🚨 Alertas"])
        
        with tab1:
            self._render_individual_analysis()
        
        with tab2:
            self._render_risk_dashboard()
        
        with tab3:
            self._render_trend_analysis()
        
        with tab4:
            self._render_alerts_management()
    
    def _render_sidebar(self):
        """Renderiza sidebar com controles."""
        st.sidebar.header("🎛️ Controles")
        
        # Filtros de medicamentos
        st.sidebar.subheader("💊 Medicamentos")
        
        medications = self.api_client.get_medications()
        
        # Filtro por categoria
        categories = list(set([m['categoria'] for m in medications]))
        self.selected_categories = st.sidebar.multiselect(
            "Categorias:",
            options=categories,
            default=categories[:2] if len(categories) >= 2 else categories
        )
        
        # Filtrar medicamentos por categoria
        filtered_medications = [
            m for m in medications 
            if m['categoria'] in self.selected_categories
        ] if self.selected_categories else medications
        
        self.selected_medications = st.sidebar.multiselect(
            "Medicamentos específicos:",
            options=[m['id'] for m in filtered_medications],
            default=[filtered_medications[0]['id']] if filtered_medications else [],
            format_func=lambda x: next(m['nome'] for m in medications if m['id'] == x)
        )
        
        # Parâmetros de análise
        st.sidebar.subheader("⚙️ Parâmetros")
        
        self.risk_threshold = st.sidebar.slider(
            "Limite de risco (%):",
            min_value=10,
            max_value=90,
            value=50,
            step=5,
            help="Threshold para classificar medicamentos como alto risco"
        )
        
        self.analysis_period = st.sidebar.selectbox(
            "Período de análise:",
            options=["7 dias", "30 dias", "90 dias", "1 ano"],
            index=1
        )
        
        self.include_seasonal = st.sidebar.checkbox(
            "Incluir análise sazonal",
            value=True,
            help="Considerar padrões sazonais na análise"
        )
        
        # Opções de visualização
        st.sidebar.subheader("📊 Visualização")
        
        self.show_confidence_bands = st.sidebar.checkbox(
            "Mostrar bandas de confiança",
            value=True
        )
        
        self.group_by_category = st.sidebar.checkbox(
            "Agrupar por categoria",
            value=False
        )
    
    def _render_individual_analysis(self):
        """Renderiza seção de análise individual."""
        st.header("🎯 Análise Individual de Medicamento")
        
        if not self.selected_medications:
            st.warning("⚠️ Selecione pelo menos um medicamento na barra lateral.")
            return
        
        # Seleção de medicamento específico
        selected_med = st.selectbox(
            "Medicamento para análise detalhada:",
            options=self.selected_medications,
            format_func=lambda x: next(
                f"{m['nome']} ({m['categoria']})" 
                for m in self.api_client.get_medications() 
                if m['id'] == x
            )
        )
        
        # Botão para análise
        if st.button("🔍 Analisar Risco Detalhado", type="primary"):
            self._generate_detailed_analysis(selected_med)
    
    def _generate_detailed_analysis(self, medicamento_id: str):
        """Gera análise detalhada para medicamento específico."""
        with st.spinner("Analisando risco de desabastecimento..."):
            # Obter dados da API
            risk_data = self.api_client.get_shortage_risk(medicamento_id)
            
            if not risk_data:
                st.error("❌ Erro ao obter dados de risco")
                return
            
            # Métricas principais
            self._render_risk_metrics(risk_data)
            
            # Indicador de risco (gauge)
            self._render_risk_gauge(risk_data)
            
            # Análise de fatores
            self._render_risk_factors_analysis(risk_data)
            
            # Histórico e tendências
            self._render_historical_trends(medicamento_id)
            
            # Recomendações
            self._render_recommendations(risk_data)
    
    def _render_risk_metrics(self, risk_data: Dict):
        """Renderiza métricas de risco."""
        st.subheader("📊 Métricas de Risco")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            risk_level = risk_data['nivel_risco']
            risk_color = "🔴" if risk_level == "ALTO" else "🟡" if risk_level == "MEDIO" else "🟢"
            st.metric(
                "Nível de Risco",
                f"{risk_color} {risk_level}",
                help="Classificação do nível de risco"
            )
        
        with col2:
            risk_prob = risk_data['risco_desabastecimento']
            st.metric(
                "Probabilidade",
                f"{risk_prob:.1%}",
                help="Probabilidade de desabastecimento"
            )
        
        with col3:
            stock_days = risk_data['estoque_dias']
            stock_status = "⚠️" if stock_days < 15 else "✅"
            st.metric(
                "Estoque Estimado",
                f"{stock_status} {stock_days} dias",
                help="Dias de estoque restante estimado"
            )
        
        with col4:
            # Simular criticidade baseada nos fatores
            criticality = len(risk_data['fatores_risco']) / 3  # Normalizar para 0-1
            crit_emoji = "🚨" if criticality > 0.7 else "⚠️" if criticality > 0.4 else "ℹ️"
            st.metric(
                "Criticidade",
                f"{crit_emoji} {criticality:.1%}",
                help="Nível de criticidade baseado nos fatores de risco"
            )
    
    def _render_risk_gauge(self, risk_data: Dict):
        """Renderiza indicador de risco em formato gauge."""
        st.subheader("🎯 Indicador de Risco")
        
        risk_value = risk_data['risco_desabastecimento'] * 100
        
        fig = go.Figure(go.Indicator(
            mode="gauge+number+delta",
            value=risk_value,
            domain={'x': [0, 1], 'y': [0, 1]},
            title={'text': "Risco de Desabastecimento (%)"},
            delta={'reference': self.risk_threshold, 'position': "top"},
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
                    'value': self.risk_threshold
                }
            }
        ))
        
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    def _render_risk_factors_analysis(self, risk_data: Dict):
        """Renderiza análise de fatores de risco."""
        st.subheader("🔍 Análise de Fatores de Risco")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**⚠️ Fatores de Risco Identificados:**")
            
            if risk_data['fatores_risco']:
                for i, factor in enumerate(risk_data['fatores_risco'], 1):
                    # Simular peso do fator
                    weight = np.random.uniform(0.1, 0.9)
                    impact_color = "🔴" if weight > 0.7 else "🟡" if weight > 0.4 else "🟢"
                    st.write(f"{i}. {impact_color} {factor} (Impacto: {weight:.1%})")
            else:
                st.success("✅ Nenhum fator de risco crítico identificado")
        
        with col2:
            st.write("**📊 Distribuição de Impacto:**")
            
            # Simular dados de impacto dos fatores
            if risk_data['fatores_risco']:
                factor_impacts = {
                    factor: np.random.uniform(0.1, 0.9) 
                    for factor in risk_data['fatores_risco']
                }
                
                fig = px.pie(
                    values=list(factor_impacts.values()),
                    names=list(factor_impacts.keys()),
                    title="Contribuição dos Fatores de Risco"
                )
                
                fig.update_layout(height=300)
                st.plotly_chart(fig, use_container_width=True)
    
    def _render_historical_trends(self, medicamento_id: str):
        """Renderiza tendências históricas."""
        st.subheader("📈 Tendências Históricas")
        
        # Simular dados históricos
        dates = pd.date_range(start='2023-01-01', end='2024-01-01', freq='W')
        
        # Simular risco ao longo do tempo
        base_risk = 0.3
        risk_history = []
        
        for i, date in enumerate(dates):
            # Adicionar tendência e sazonalidade
            trend = 0.001 * i  # Tendência leve de crescimento
            seasonal = 0.1 * np.sin(2 * np.pi * i / 52)  # Sazonalidade anual
            noise = np.random.normal(0, 0.05)
            
            risk = max(0, min(1, base_risk + trend + seasonal + noise))
            risk_history.append(risk)
        
        df_history = pd.DataFrame({
            'Data': dates,
            'Risco': risk_history,
            'Estoque_Dias': [max(5, int(30 * (1 - r) + np.random.normal(0, 3))) for r in risk_history]
        })
        
        # Gráfico de linha dupla
        fig = make_subplots(
            rows=2, cols=1,
            subplot_titles=['Evolução do Risco', 'Estoque Estimado (dias)'],
            vertical_spacing=0.1
        )
        
        # Risco
        fig.add_trace(
            go.Scatter(
                x=df_history['Data'],
                y=df_history['Risco'],
                mode='lines',
                name='Risco',
                line=dict(color='red', width=2)
            ),
            row=1, col=1
        )
        
        # Linha de threshold
        fig.add_hline(
            y=self.risk_threshold/100,
            line_dash="dash",
            line_color="orange",
            annotation_text=f"Threshold: {self.risk_threshold}%",
            row=1, col=1
        )
        
        # Estoque
        fig.add_trace(
            go.Scatter(
                x=df_history['Data'],
                y=df_history['Estoque_Dias'],
                mode='lines',
                name='Estoque',
                line=dict(color='blue', width=2)
            ),
            row=2, col=1
        )
        
        # Linha de estoque crítico
        fig.add_hline(
            y=15,
            line_dash="dash",
            line_color="red",
            annotation_text="Estoque Crítico: 15 dias",
            row=2, col=1
        )
        
        fig.update_layout(height=600, title_text="Histórico de Risco e Estoque")
        st.plotly_chart(fig, use_container_width=True)
        
        # Estatísticas do período
        col1, col2, col3 = st.columns(3)
        
        with col1:
            avg_risk = np.mean(risk_history)
            st.metric("Risco Médio", f"{avg_risk:.1%}")
        
        with col2:
            risk_volatility = np.std(risk_history)
            st.metric("Volatilidade", f"{risk_volatility:.1%}")
        
        with col3:
            high_risk_days = sum(1 for r in risk_history if r > self.risk_threshold/100)
            st.metric("Dias Alto Risco", f"{high_risk_days}/{len(risk_history)}")
    
    def _render_recommendations(self, risk_data: Dict):
        """Renderiza recomendações."""
        st.subheader("💡 Recomendações")
        
        # Recomendações da API
        if risk_data['recomendacoes']:
            st.write("**🎯 Recomendações Específicas:**")
            for i, rec in enumerate(risk_data['recomendacoes'], 1):
                st.write(f"{i}. {rec}")
        
        # Recomendações adicionais baseadas no nível de risco
        risk_level = risk_data['nivel_risco']
        
        st.write("**📋 Plano de Ação Sugerido:**")
        
        if risk_level == "ALTO":
            action_plan = [
                "🚨 **Ação Imediata**: Contatar fornecedores alternativos",
                "📞 **Comunicação**: Notificar equipes de compras e gestão",
                "📦 **Estoque**: Considerar compra de emergência",
                "⏰ **Monitoramento**: Acompanhar diariamente",
                "🔄 **Contingência**: Ativar plano de contingência"
            ]
        elif risk_level == "MEDIO":
            action_plan = [
                "⚠️ **Monitoramento**: Acompanhar semanalmente",
                "📋 **Revisão**: Revisar contratos de fornecimento",
                "📈 **Análise**: Avaliar tendências de demanda",
                "🤝 **Fornecedores**: Manter contato regular"
            ]
        else:
            action_plan = [
                "✅ **Status**: Situação controlada",
                "📊 **Monitoramento**: Acompanhar mensalmente",
                "🔍 **Prevenção**: Manter vigilância preventiva"
            ]
        
        for action in action_plan:
            st.markdown(action)
    
    def _render_risk_dashboard(self):
        """Renderiza dashboard consolidado de riscos."""
        st.header("📊 Dashboard de Riscos")
        
        # Simular dados para dashboard
        medications = self.api_client.get_medications()
        
        # Filtrar por categorias selecionadas
        if self.selected_categories:
            medications = [m for m in medications if m['categoria'] in self.selected_categories]
        
        dashboard_data = []
        for med in medications:
            risk_level = np.random.beta(2, 5)  # Distribuição beta para risco
            stock_days = max(1, int(30 * (1 - risk_level) + np.random.normal(0, 5)))
            
            dashboard_data.append({
                'Medicamento': med['nome'],
                'Categoria': med['categoria'],
                'Risco': risk_level,
                'Estoque_Dias': stock_days,
                'Status': 'ALTO' if risk_level > 0.7 else 'MEDIO' if risk_level > 0.3 else 'BAIXO'
            })
        
        df_dashboard = pd.DataFrame(dashboard_data)
        
        # Métricas gerais
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            high_risk_count = len(df_dashboard[df_dashboard['Status'] == 'ALTO'])
            st.metric("Alto Risco", high_risk_count, delta_color="inverse")
        
        with col2:
            medium_risk_count = len(df_dashboard[df_dashboard['Status'] == 'MEDIO'])
            st.metric("Médio Risco", medium_risk_count)
        
        with col3:
            low_risk_count = len(df_dashboard[df_dashboard['Status'] == 'BAIXO'])
            st.metric("Baixo Risco", low_risk_count, delta_color="normal")
        
        with col4:
            avg_stock = df_dashboard['Estoque_Dias'].mean()
            st.metric("Estoque Médio", f"{avg_stock:.0f} dias")
        
        # Gráficos do dashboard
        col1, col2 = st.columns(2)
        
        with col1:
            # Distribuição por status
            status_counts = df_dashboard['Status'].value_counts()
            fig = px.pie(
                values=status_counts.values,
                names=status_counts.index,
                title="Distribuição por Nível de Risco",
                color_discrete_map={'ALTO': 'red', 'MEDIO': 'orange', 'BAIXO': 'green'}
            )
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Risco por categoria
            if self.group_by_category:
                category_risk = df_dashboard.groupby('Categoria')['Risco'].mean().reset_index()
                fig = px.bar(
                    category_risk,
                    x='Categoria',
                    y='Risco',
                    title="Risco Médio por Categoria",
                    color='Risco',
                    color_continuous_scale='Reds'
                )
            else:
                fig = px.scatter(
                    df_dashboard,
                    x='Estoque_Dias',
                    y='Risco',
                    color='Status',
                    size='Risco',
                    hover_name='Medicamento',
                    title="Relação Estoque vs Risco",
                    color_discrete_map={'ALTO': 'red', 'MEDIO': 'orange', 'BAIXO': 'green'}
                )
            
            st.plotly_chart(fig, use_container_width=True)
        
        # Tabela detalhada
        st.subheader("📋 Detalhamento por Medicamento")
        
        # Filtros para a tabela
        col1, col2 = st.columns(2)
        with col1:
            status_filter = st.multiselect(
                "Filtrar por status:",
                options=['ALTO', 'MEDIO', 'BAIXO'],
                default=['ALTO', 'MEDIO', 'BAIXO']
            )
        
        with col2:
            min_stock = st.number_input(
                "Estoque mínimo (dias):",
                min_value=0,
                max_value=100,
                value=0
            )
        
        # Aplicar filtros
        filtered_df = df_dashboard[
            (df_dashboard['Status'].isin(status_filter)) &
            (df_dashboard['Estoque_Dias'] >= min_stock)
        ]
        
        # Formatar tabela
        display_df = filtered_df.copy()
        display_df['Risco'] = display_df['Risco'].apply(lambda x: f"{x:.1%}")
        display_df = display_df.sort_values('Risco', ascending=False)
        
        st.dataframe(
            display_df,
            use_container_width=True,
            column_config={
                "Status": st.column_config.TextColumn(
                    "Status",
                    help="Nível de risco"
                ),
                "Risco": st.column_config.TextColumn(
                    "Risco (%)",
                    help="Probabilidade de desabastecimento"
                ),
                "Estoque_Dias": st.column_config.NumberColumn(
                    "Estoque (dias)",
                    help="Dias de estoque estimado"
                )
            }
        )
    
    def _render_trend_analysis(self):
        """Renderiza análise de tendências."""
        st.header("📈 Análise de Tendências")
        
        st.info("💡 **Funcionalidade em desenvolvimento**: Análise avançada de tendências sazonais e padrões de risco.")
        
        # Preview da funcionalidade
        st.subheader("🔮 Previsões Disponíveis")
        
        trend_types = [
            {
                "nome": "Sazonalidade",
                "descricao": "Identifica padrões sazonais de risco",
                "metricas": ["Picos sazonais", "Variação mensal", "Tendência anual"]
            },
            {
                "nome": "Correlações",
                "descricao": "Analisa correlações entre medicamentos",
                "metricas": ["Correlação de risco", "Grupos de risco", "Efeito cascata"]
            },
            {
                "nome": "Previsão Avançada",
                "descricao": "Modelos preditivos de longo prazo",
                "metricas": ["Risco futuro", "Cenários", "Intervalos de confiança"]
            }
        ]
        
        for trend in trend_types:
            with st.expander(f"📊 {trend['nome']}"):
                st.write(trend['descricao'])
                st.write("**Métricas disponíveis:**")
                for metric in trend['metricas']:
                    st.write(f"• {metric}")
    
    def _render_alerts_management(self):
        """Renderiza gerenciamento de alertas."""
        st.header("🚨 Gerenciamento de Alertas")
        
        # Configuração de alertas
        st.subheader("⚙️ Configuração de Alertas")
        
        col1, col2 = st.columns(2)
        
        with col1:
            alert_threshold = st.slider(
                "Threshold para alerta (%):",
                min_value=10,
                max_value=90,
                value=70,
                step=5
            )
            
            notification_methods = st.multiselect(
                "Métodos de notificação:",
                options=["Email", "SMS", "Push", "Slack"],
                default=["Email"]
            )
        
        with col2:
            alert_frequency = st.selectbox(
                "Frequência de verificação:",
                options=["Tempo real", "Hourly", "Diário", "Semanal"],
                index=2
            )
            
            auto_escalation = st.checkbox(
                "Escalação automática",
                value=True,
                help="Escalar alertas não resolvidos automaticamente"
            )
        
        # Alertas ativos
        st.subheader("🔔 Alertas Ativos")
        
        # Simular alertas ativos
        active_alerts = [
            {
                "ID": "ALT001",
                "Medicamento": "Paracetamol 500mg",
                "Risco": 0.85,
                "Criado": datetime.now() - timedelta(hours=2),
                "Status": "Ativo",
                "Prioridade": "Alta"
            },
            {
                "ID": "ALT002",
                "Medicamento": "Ibuprofeno 600mg",
                "Risco": 0.72,
                "Criado": datetime.now() - timedelta(hours=6),
                "Status": "Em análise",
                "Prioridade": "Média"
            },
            {
                "ID": "ALT003",
                "Medicamento": "Amoxicilina 500mg",
                "Risco": 0.68,
                "Criado": datetime.now() - timedelta(days=1),
                "Status": "Resolvido",
                "Prioridade": "Baixa"
            }
        ]
        
        df_alerts = pd.DataFrame(active_alerts)
        df_alerts['Risco'] = df_alerts['Risco'].apply(lambda x: f"{x:.1%}")
        df_alerts['Criado'] = df_alerts['Criado'].dt.strftime("%d/%m/%Y %H:%M")
        
        # Filtros para alertas
        col1, col2, col3 = st.columns(3)
        
        with col1:
            status_filter = st.multiselect(
                "Status:",
                options=df_alerts['Status'].unique(),
                default=df_alerts['Status'].unique()
            )
        
        with col2:
            priority_filter = st.multiselect(
                "Prioridade:",
                options=df_alerts['Prioridade'].unique(),
                default=df_alerts['Prioridade'].unique()
            )
        
        with col3:
            days_back = st.number_input(
                "Últimos N dias:",
                min_value=1,
                max_value=30,
                value=7
            )
        
        # Aplicar filtros
        filtered_alerts = df_alerts[
            (df_alerts['Status'].isin(status_filter)) &
            (df_alerts['Prioridade'].isin(priority_filter))
        ]
        
        # Exibir alertas
        st.dataframe(
            filtered_alerts,
            use_container_width=True,
            column_config={
                "Status": st.column_config.TextColumn(
                    "Status",
                    help="Status atual do alerta"
                ),
                "Prioridade": st.column_config.TextColumn(
                    "Prioridade",
                    help="Nível de prioridade"
                )
            }
        )
        
        # Ações em lote
        st.subheader("⚡ Ações em Lote")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("✅ Marcar como Resolvido"):
                st.success("Alertas selecionados marcados como resolvidos")
        
        with col2:
            if st.button("📧 Enviar Notificação"):
                st.info("Notificações enviadas para os responsáveis")
        
        with col3:
            if st.button("🔄 Atualizar Status"):
                st.info("Status dos alertas atualizados")


# Função principal para executar a página
def main():
    """Função principal da página."""
    # Importar cliente da API (seria importado do módulo principal)
    from ..app import api_client
    
    # Criar e renderizar página
    page = ShortageAnalysisPage(api_client)
    page.render()


if __name__ == "__main__":
    main()