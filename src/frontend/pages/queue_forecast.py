"""Página específica para previsão de filas do SUS.

Esta página contém funcionalidades avançadas para análise
e previsão de tempos de espera no sistema de saúde.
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
    page_title="Previsão de Filas - Saúde360",
    page_icon="🕒",
    layout="wide"
)


class QueueForecastPage:
    """Classe para gerenciar a página de previsão de filas."""
    
    def __init__(self, api_client):
        self.api_client = api_client
    
    def render(self):
        """Renderiza a página completa."""
        st.title("🕒 Previsão de Filas do SUS")
        st.markdown("Análise preditiva de tempos de espera para especialidades médicas")
        
        # Sidebar com filtros
        self._render_sidebar()
        
        # Conteúdo principal
        tab1, tab2, tab3, tab4 = st.tabs(["📊 Previsão Individual", "📈 Análise Comparativa", "🎯 Metas e KPIs", "📋 Relatórios"])
        
        with tab1:
            self._render_individual_forecast()
        
        with tab2:
            self._render_comparative_analysis()
        
        with tab3:
            self._render_kpis_and_targets()
        
        with tab4:
            self._render_reports()
    
    def _render_sidebar(self):
        """Renderiza sidebar com controles."""
        st.sidebar.header("🎛️ Controles")
        
        # Filtros de localização
        st.sidebar.subheader("📍 Localização")
        
        municipalities = self.api_client.get_municipalities()
        self.selected_municipalities = st.sidebar.multiselect(
            "Municípios:",
            options=[m['id'] for m in municipalities],
            default=[municipalities[0]['id']],
            format_func=lambda x: next(m['nome'] for m in municipalities if m['id'] == x)
        )
        
        specialties = self.api_client.get_specialties()
        self.selected_specialties = st.sidebar.multiselect(
            "Especialidades:",
            options=[s['id'] for s in specialties],
            default=[specialties[0]['id']],
            format_func=lambda x: next(s['nome'] for s in specialties if s['id'] == x)
        )
        
        # Parâmetros de previsão
        st.sidebar.subheader("⚙️ Parâmetros")
        
        self.forecast_horizon = st.sidebar.slider(
            "Horizonte de previsão (semanas):",
            min_value=4,
            max_value=52,
            value=12,
            step=2
        )
        
        self.confidence_level = st.sidebar.selectbox(
            "Nível de confiança:",
            options=[0.80, 0.90, 0.95],
            index=1,
            format_func=lambda x: f"{x:.0%}"
        )
        
        # Opções de visualização
        st.sidebar.subheader("📊 Visualização")
        
        self.show_confidence_interval = st.sidebar.checkbox(
            "Mostrar intervalo de confiança",
            value=True
        )
        
        self.show_historical_data = st.sidebar.checkbox(
            "Incluir dados históricos",
            value=True
        )
        
        self.chart_type = st.sidebar.selectbox(
            "Tipo de gráfico:",
            options=["Linha", "Área", "Barras"],
            index=0
        )
    
    def _render_individual_forecast(self):
        """Renderiza seção de previsão individual."""
        st.header("📊 Previsão Individual")
        
        if not self.selected_municipalities or not self.selected_specialties:
            st.warning("⚠️ Selecione pelo menos um município e uma especialidade na barra lateral.")
            return
        
        # Seleção específica para previsão individual
        col1, col2 = st.columns(2)
        
        with col1:
            selected_mun = st.selectbox(
                "Município para análise:",
                options=self.selected_municipalities,
                format_func=lambda x: next(m['nome'] for m in self.api_client.get_municipalities() if m['id'] == x)
            )
        
        with col2:
            selected_spec = st.selectbox(
                "Especialidade para análise:",
                options=self.selected_specialties,
                format_func=lambda x: next(s['nome'] for s in self.api_client.get_specialties() if s['id'] == x)
            )
        
        # Botão para gerar previsão
        if st.button("🔮 Gerar Previsão Detalhada", type="primary"):
            self._generate_detailed_forecast(selected_mun, selected_spec)
    
    def _generate_detailed_forecast(self, municipio_id: str, especialidade_id: str):
        """Gera previsão detalhada para município e especialidade específicos."""
        with st.spinner("Gerando previsão detalhada..."):
            # Obter dados da API
            forecast_data = self.api_client.get_queue_forecast(
                municipio_id, especialidade_id, self.forecast_horizon
            )
            
            if not forecast_data:
                st.error("❌ Erro ao obter dados de previsão")
                return
            
            # Métricas principais
            self._render_forecast_metrics(forecast_data)
            
            # Gráfico principal
            self._render_forecast_chart(forecast_data, municipio_id, especialidade_id)
            
            # Análise de tendências
            self._render_trend_analysis(forecast_data)
            
            # Alertas e recomendações
            self._render_alerts_and_recommendations(forecast_data)
    
    def _render_forecast_metrics(self, forecast_data: Dict):
        """Renderiza métricas da previsão."""
        st.subheader("📊 Métricas da Previsão")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                "Tempo Atual",
                f"{forecast_data['tempo_atual']:.1f} dias",
                help="Tempo médio de espera atual"
            )
        
        with col2:
            predictions = [p['tempo_espera_dias'] for p in forecast_data['previsoes']]
            avg_forecast = np.mean(predictions)
            delta = avg_forecast - forecast_data['tempo_atual']
            
            st.metric(
                "Previsão Média",
                f"{avg_forecast:.1f} dias",
                f"{delta:+.1f} dias",
                delta_color="inverse",
                help="Tempo médio previsto para o período"
            )
        
        with col3:
            max_wait = max(predictions)
            st.metric(
                "Pico Previsto",
                f"{max_wait:.1f} dias",
                help="Maior tempo de espera previsto"
            )
        
        with col4:
            st.metric(
                "Acurácia do Modelo",
                f"{forecast_data['metricas']['r2']:.1%}",
                help="Coeficiente de determinação (R²)"
            )
    
    def _render_forecast_chart(self, forecast_data: Dict, municipio_id: str, especialidade_id: str):
        """Renderiza gráfico de previsão."""
        st.subheader("📈 Gráfico de Previsão")
        
        # Preparar dados
        df_forecast = pd.DataFrame(forecast_data['previsoes'])
        df_forecast['data'] = pd.to_datetime(df_forecast['data'])
        
        # Criar gráfico baseado no tipo selecionado
        fig = go.Figure()
        
        if self.chart_type == "Linha":
            fig.add_trace(go.Scatter(
                x=df_forecast['data'],
                y=df_forecast['tempo_espera_dias'],
                mode='lines+markers',
                name='Previsão',
                line=dict(color='#1f77b4', width=3),
                marker=dict(size=6)
            ))
        
        elif self.chart_type == "Área":
            fig.add_trace(go.Scatter(
                x=df_forecast['data'],
                y=df_forecast['tempo_espera_dias'],
                fill='tozeroy',
                name='Previsão',
                line=dict(color='#1f77b4'),
                fillcolor='rgba(31, 119, 180, 0.3)'
            ))
        
        elif self.chart_type == "Barras":
            fig.add_trace(go.Bar(
                x=df_forecast['data'],
                y=df_forecast['tempo_espera_dias'],
                name='Previsão',
                marker_color='#1f77b4'
            ))
        
        # Adicionar intervalo de confiança se solicitado
        if self.show_confidence_interval:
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
                name=f'IC {self.confidence_level:.0%}',
                fillcolor='rgba(31, 119, 180, 0.2)'
            ))
        
        # Adicionar linha de meta (exemplo: 30 dias)
        fig.add_hline(
            y=30,
            line_dash="dash",
            line_color="red",
            annotation_text="Meta: 30 dias"
        )
        
        fig.update_layout(
            title=f"Previsão de Tempo de Espera - {especialidade_id} em {municipio_id}",
            xaxis_title="Data",
            yaxis_title="Tempo de Espera (dias)",
            height=500,
            hovermode='x unified'
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    def _render_trend_analysis(self, forecast_data: Dict):
        """Renderiza análise de tendências."""
        st.subheader("📊 Análise de Tendências")
        
        predictions = [p['tempo_espera_dias'] for p in forecast_data['previsoes']]
        
        # Calcular tendência
        x = np.arange(len(predictions))
        slope, intercept = np.polyfit(x, predictions, 1)
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            trend_direction = "📈 Crescente" if slope > 0.1 else "📉 Decrescente" if slope < -0.1 else "➡️ Estável"
            st.metric("Tendência", trend_direction)
        
        with col2:
            volatility = np.std(predictions)
            st.metric("Volatilidade", f"{volatility:.1f} dias")
        
        with col3:
            seasonal_component = self._calculate_seasonality(predictions)
            st.metric("Componente Sazonal", f"{seasonal_component:.1%}")
        
        # Gráfico de decomposição
        if len(predictions) >= 8:  # Mínimo para decomposição
            fig = make_subplots(
                rows=3, cols=1,
                subplot_titles=['Série Original', 'Tendência', 'Sazonalidade'],
                vertical_spacing=0.1
            )
            
            dates = pd.to_datetime([p['data'] for p in forecast_data['previsoes']])
            
            # Série original
            fig.add_trace(
                go.Scatter(x=dates, y=predictions, name='Original'),
                row=1, col=1
            )
            
            # Tendência
            trend_line = slope * x + intercept
            fig.add_trace(
                go.Scatter(x=dates, y=trend_line, name='Tendência'),
                row=2, col=1
            )
            
            # Sazonalidade (simulada)
            seasonal = predictions - trend_line
            fig.add_trace(
                go.Scatter(x=dates, y=seasonal, name='Sazonalidade'),
                row=3, col=1
            )
            
            fig.update_layout(height=600, title_text="Decomposição da Série Temporal")
            st.plotly_chart(fig, use_container_width=True)
    
    def _render_alerts_and_recommendations(self, forecast_data: Dict):
        """Renderiza alertas e recomendações."""
        st.subheader("⚠️ Alertas e Recomendações")
        
        predictions = [p['tempo_espera_dias'] for p in forecast_data['previsoes']]
        max_wait = max(predictions)
        avg_wait = np.mean(predictions)
        
        # Gerar alertas baseados nas previsões
        alerts = []
        recommendations = []
        
        if max_wait > 60:
            alerts.append({
                "tipo": "CRÍTICO",
                "mensagem": f"Pico de espera previsto: {max_wait:.1f} dias",
                "cor": "red"
            })
            recommendations.append("Considerar aumento emergencial da capacidade")
        
        if avg_wait > 45:
            alerts.append({
                "tipo": "ALTO",
                "mensagem": f"Tempo médio acima da meta: {avg_wait:.1f} dias",
                "cor": "orange"
            })
            recommendations.append("Revisar processos de agendamento")
        
        if len([p for p in predictions if p > 30]) > len(predictions) * 0.5:
            alerts.append({
                "tipo": "MÉDIO",
                "mensagem": "Mais de 50% das previsões acima de 30 dias",
                "cor": "yellow"
            })
            recommendations.append("Implementar triagem mais eficiente")
        
        # Exibir alertas
        if alerts:
            for alert in alerts:
                if alert["tipo"] == "CRÍTICO":
                    st.error(f"🚨 {alert['mensagem']}")
                elif alert["tipo"] == "ALTO":
                    st.warning(f"⚠️ {alert['mensagem']}")
                else:
                    st.info(f"ℹ️ {alert['mensagem']}")
        else:
            st.success("✅ Nenhum alerta identificado")
        
        # Exibir recomendações
        if recommendations:
            st.write("**💡 Recomendações:**")
            for rec in recommendations:
                st.write(f"• {rec}")
    
    def _render_comparative_analysis(self):
        """Renderiza análise comparativa."""
        st.header("📈 Análise Comparativa")
        
        if len(self.selected_municipalities) < 2 and len(self.selected_specialties) < 2:
            st.info("💡 Selecione múltiplos municípios ou especialidades para comparação")
            return
        
        # Comparação entre municípios
        if len(self.selected_municipalities) > 1:
            st.subheader("🏙️ Comparação entre Municípios")
            self._render_municipality_comparison()
        
        # Comparação entre especialidades
        if len(self.selected_specialties) > 1:
            st.subheader("🏥 Comparação entre Especialidades")
            self._render_specialty_comparison()
    
    def _render_municipality_comparison(self):
        """Renderiza comparação entre municípios."""
        # Dados simulados para comparação
        comparison_data = []
        
        for mun_id in self.selected_municipalities:
            mun_name = next(m['nome'] for m in self.api_client.get_municipalities() if m['id'] == mun_id)
            
            # Simular dados
            avg_wait = np.random.uniform(25, 55)
            trend = np.random.uniform(-2, 2)
            
            comparison_data.append({
                'Município': mun_name,
                'Tempo Médio (dias)': avg_wait,
                'Tendência (dias/mês)': trend,
                'Status': 'Crítico' if avg_wait > 45 else 'Atenção' if avg_wait > 35 else 'Bom'
            })
        
        df_comparison = pd.DataFrame(comparison_data)
        
        # Gráfico de barras
        fig = px.bar(
            df_comparison,
            x='Município',
            y='Tempo Médio (dias)',
            color='Status',
            color_discrete_map={'Bom': 'green', 'Atenção': 'orange', 'Crítico': 'red'},
            title="Comparação de Tempos de Espera por Município"
        )
        
        st.plotly_chart(fig, use_container_width=True)
        
        # Tabela detalhada
        st.dataframe(df_comparison, use_container_width=True)
    
    def _render_specialty_comparison(self):
        """Renderiza comparação entre especialidades."""
        # Dados simulados para comparação
        comparison_data = []
        
        for spec_id in self.selected_specialties:
            spec_name = next(s['nome'] for s in self.api_client.get_specialties() if s['id'] == spec_id)
            
            # Simular dados
            avg_wait = np.random.uniform(20, 60)
            demand = np.random.randint(50, 200)
            
            comparison_data.append({
                'Especialidade': spec_name,
                'Tempo Médio (dias)': avg_wait,
                'Demanda Mensal': demand,
                'Eficiência': demand / avg_wait
            })
        
        df_comparison = pd.DataFrame(comparison_data)
        
        # Gráfico de dispersão
        fig = px.scatter(
            df_comparison,
            x='Demanda Mensal',
            y='Tempo Médio (dias)',
            size='Eficiência',
            hover_name='Especialidade',
            title="Relação Demanda vs Tempo de Espera por Especialidade"
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    def _render_kpis_and_targets(self):
        """Renderiza KPIs e metas."""
        st.header("🎯 Metas e Indicadores")
        
        # Definir metas
        targets = {
            'Tempo Médio': {'valor': 30, 'unidade': 'dias', 'atual': 42.3},
            'Taxa de Atendimento': {'valor': 85, 'unidade': '%', 'atual': 78.5},
            'Satisfação do Paciente': {'valor': 4.0, 'unidade': '/5', 'atual': 3.7},
            'Eficiência Operacional': {'valor': 90, 'unidade': '%', 'atual': 82.1}
        }
        
        # Exibir KPIs
        cols = st.columns(len(targets))
        
        for i, (kpi, data) in enumerate(targets.items()):
            with cols[i]:
                delta = data['atual'] - data['valor']
                delta_color = "inverse" if kpi == "Tempo Médio" else "normal"
                
                st.metric(
                    kpi,
                    f"{data['atual']:.1f} {data['unidade']}",
                    f"{delta:+.1f} {data['unidade']}",
                    delta_color=delta_color
                )
        
        # Gráfico de progresso das metas
        st.subheader("📊 Progresso das Metas")
        
        progress_data = []
        for kpi, data in targets.items():
            if kpi == "Tempo Médio":
                progress = max(0, min(100, (data['valor'] / data['atual']) * 100))
            else:
                progress = max(0, min(100, (data['atual'] / data['valor']) * 100))
            
            progress_data.append({
                'KPI': kpi,
                'Progresso': progress,
                'Meta': data['valor'],
                'Atual': data['atual']
            })
        
        df_progress = pd.DataFrame(progress_data)
        
        fig = px.bar(
            df_progress,
            x='KPI',
            y='Progresso',
            color='Progresso',
            color_continuous_scale='RdYlGn',
            title="Progresso em Relação às Metas (%)"
        )
        
        fig.add_hline(y=100, line_dash="dash", line_color="green", annotation_text="Meta: 100%")
        fig.update_layout(height=400)
        
        st.plotly_chart(fig, use_container_width=True)
    
    def _render_reports(self):
        """Renderiza seção de relatórios."""
        st.header("📋 Relatórios")
        
        # Opções de relatório
        report_type = st.selectbox(
            "Tipo de relatório:",
            ["Resumo Executivo", "Análise Detalhada", "Comparativo Mensal", "Projeções Anuais"]
        )
        
        # Período do relatório
        col1, col2 = st.columns(2)
        with col1:
            start_date = st.date_input("Data inicial:", datetime.now() - timedelta(days=30))
        with col2:
            end_date = st.date_input("Data final:", datetime.now())
        
        # Gerar relatório
        if st.button("📄 Gerar Relatório", type="primary"):
            with st.spinner("Gerando relatório..."):
                self._generate_report(report_type, start_date, end_date)
    
    def _generate_report(self, report_type: str, start_date, end_date):
        """Gera relatório baseado nos parâmetros."""
        st.subheader(f"📊 {report_type}")
        st.write(f"**Período:** {start_date} a {end_date}")
        
        # Conteúdo do relatório (simulado)
        if report_type == "Resumo Executivo":
            st.markdown("""
            ### 📈 Principais Indicadores
            
            - **Tempo médio de espera:** 42.3 dias (-2.1 vs mês anterior)
            - **Municípios com maior demanda:** Florianópolis, Joinville, Blumenau
            - **Especialidades críticas:** Cardiologia, Ortopedia
            - **Projeção próximo mês:** Redução de 5% no tempo médio
            
            ### 🎯 Recomendações
            
            1. Aumentar capacidade em Cardiologia
            2. Implementar triagem digital
            3. Otimizar agendamentos em Joinville
            """)
        
        elif report_type == "Análise Detalhada":
            # Dados simulados para análise detalhada
            detailed_data = pd.DataFrame({
                'Município': ['Florianópolis', 'Joinville', 'Blumenau', 'Chapecó'],
                'Especialidade': ['Cardiologia', 'Ortopedia', 'Neurologia', 'Oncologia'],
                'Tempo Médio (dias)': [45.2, 38.7, 52.1, 29.8],
                'Variação (%)': [-5.2, +2.1, +8.3, -1.5],
                'Pacientes Atendidos': [1250, 980, 750, 420]
            })
            
            st.dataframe(detailed_data, use_container_width=True)
            
            # Gráfico detalhado
            fig = px.scatter(
                detailed_data,
                x='Pacientes Atendidos',
                y='Tempo Médio (dias)',
                color='Variação (%)',
                size='Pacientes Atendidos',
                hover_name='Município',
                title="Análise Detalhada por Município"
            )
            
            st.plotly_chart(fig, use_container_width=True)
        
        # Botão para download (simulado)
        st.download_button(
            label="📥 Baixar Relatório (PDF)",
            data="Relatório simulado - funcionalidade em desenvolvimento",
            file_name=f"relatorio_{report_type.lower().replace(' ', '_')}_{start_date}_{end_date}.pdf",
            mime="application/pdf"
        )
    
    def _calculate_seasonality(self, data: List[float]) -> float:
        """Calcula componente sazonal simples."""
        if len(data) < 4:
            return 0.0
        
        # Cálculo simplificado de sazonalidade
        mean_val = np.mean(data)
        seasonal_var = np.var(data) / (mean_val ** 2) if mean_val > 0 else 0
        
        return min(seasonal_var, 1.0)  # Limitar a 100%


# Função principal para executar a página
def main():
    """Função principal da página."""
    # Importar cliente da API (seria importado do módulo principal)
    from ..app import api_client
    
    # Criar e renderizar página
    page = QueueForecastPage(api_client)
    page.render()


if __name__ == "__main__":
    main()