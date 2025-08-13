# =============================================================================
# SAÚDE360 FORECAST - RISK MODELS UNIT TESTS
# =============================================================================

import pytest
import numpy as np
import pandas as pd
from unittest.mock import Mock, patch
from datetime import datetime, timedelta
from enum import Enum

from src.ml.models.risk_models import (
    RiskLevel,
    RiskIndicators,
    RiskAssessment,
    RiskAnalyzer,
    RiskMonitor
)

class TestRiskLevel:
    """Testes para enum RiskLevel."""
    
    def test_risk_levels_exist(self):
        """Testar se todos os níveis de risco existem."""
        assert RiskLevel.LOW.value == "low"
        assert RiskLevel.MEDIUM.value == "medium"
        assert RiskLevel.HIGH.value == "high"
        assert RiskLevel.CRITICAL.value == "critical"
    
    def test_risk_level_ordering(self):
        """Testar ordenação dos níveis de risco."""
        levels = [RiskLevel.LOW, RiskLevel.MEDIUM, RiskLevel.HIGH, RiskLevel.CRITICAL]
        
        # Verificar que podemos comparar níveis
        assert RiskLevel.LOW < RiskLevel.MEDIUM
        assert RiskLevel.MEDIUM < RiskLevel.HIGH
        assert RiskLevel.HIGH < RiskLevel.CRITICAL

class TestRiskIndicators:
    """Testes para dataclass RiskIndicators."""
    
    def test_risk_indicators_creation(self):
        """Testar criação de RiskIndicators."""
        indicators = RiskIndicators(
            stock_level=100.0,
            consumption_rate=10.0,
            days_until_shortage=10.0,
            volatility=0.2,
            trend=-0.1,
            seasonality_factor=1.2,
            external_risk_factor=0.8
        )
        
        assert indicators.stock_level == 100.0
        assert indicators.consumption_rate == 10.0
        assert indicators.days_until_shortage == 10.0
        assert indicators.volatility == 0.2
        assert indicators.trend == -0.1
        assert indicators.seasonality_factor == 1.2
        assert indicators.external_risk_factor == 0.8
    
    def test_risk_indicators_defaults(self):
        """Testar valores padrão de RiskIndicators."""
        indicators = RiskIndicators(
            stock_level=100.0,
            consumption_rate=10.0,
            days_until_shortage=10.0
        )
        
        assert indicators.volatility == 0.0
        assert indicators.trend == 0.0
        assert indicators.seasonality_factor == 1.0
        assert indicators.external_risk_factor == 1.0

class TestRiskAssessment:
    """Testes para dataclass RiskAssessment."""
    
    def test_risk_assessment_creation(self):
        """Testar criação de RiskAssessment."""
        indicators = RiskIndicators(
            stock_level=50.0,
            consumption_rate=15.0,
            days_until_shortage=3.3
        )
        
        assessment = RiskAssessment(
            risk_level=RiskLevel.HIGH,
            risk_score=0.8,
            confidence=0.9,
            indicators=indicators,
            contributing_factors=["Alto consumo", "Estoque baixo"],
            recommendations=["Reabastecer urgentemente", "Monitorar consumo"]
        )
        
        assert assessment.risk_level == RiskLevel.HIGH
        assert assessment.risk_score == 0.8
        assert assessment.confidence == 0.9
        assert assessment.indicators == indicators
        assert len(assessment.contributing_factors) == 2
        assert len(assessment.recommendations) == 2
    
    def test_risk_assessment_defaults(self):
        """Testar valores padrão de RiskAssessment."""
        indicators = RiskIndicators(
            stock_level=100.0,
            consumption_rate=10.0,
            days_until_shortage=10.0
        )
        
        assessment = RiskAssessment(
            risk_level=RiskLevel.LOW,
            risk_score=0.2,
            confidence=0.8,
            indicators=indicators
        )
        
        assert assessment.contributing_factors == []
        assert assessment.recommendations == []

class TestRiskAnalyzer:
    """Testes para RiskAnalyzer."""
    
    @pytest.fixture
    def sample_data(self):
        """Dados de exemplo para testes."""
        np.random.seed(42)
        dates = pd.date_range(start='2023-01-01', periods=100, freq='D')
        
        # Simular dados de estoque e consumo
        stock_levels = np.random.uniform(50, 200, 100)
        consumption_rates = np.random.uniform(5, 25, 100)
        
        data = pd.DataFrame({
            'data': dates,
            'estoque': stock_levels,
            'consumo_diario': consumption_rates,
            'municipio': ['São Paulo'] * 100,
            'medicamento': ['Paracetamol'] * 100
        })
        
        return data
    
    def test_initialization_default(self):
        """Testar inicialização com configuração padrão."""
        analyzer = RiskAnalyzer()
        
        assert analyzer.lookback_days == 30
        assert analyzer.forecast_horizon == 7
        assert analyzer.confidence_threshold == 0.7
        assert not analyzer.is_fitted
        assert analyzer.scaler is None
    
    def test_initialization_custom(self):
        """Testar inicialização com configuração customizada."""
        analyzer = RiskAnalyzer(
            lookback_days=60,
            forecast_horizon=14,
            confidence_threshold=0.8
        )
        
        assert analyzer.lookback_days == 60
        assert analyzer.forecast_horizon == 14
        assert analyzer.confidence_threshold == 0.8
    
    def test_calculate_risk_indicators(self, sample_data):
        """Testar cálculo de indicadores de risco."""
        analyzer = RiskAnalyzer()
        
        # Usar últimos 30 dias
        recent_data = sample_data.tail(30)
        
        indicators = analyzer.calculate_risk_indicators(recent_data)
        
        assert isinstance(indicators, RiskIndicators)
        assert indicators.stock_level >= 0
        assert indicators.consumption_rate >= 0
        assert indicators.days_until_shortage >= 0
        assert 0 <= indicators.volatility <= 1
        assert -1 <= indicators.trend <= 1
        assert indicators.seasonality_factor > 0
        assert indicators.external_risk_factor > 0
    
    def test_calculate_risk_indicators_insufficient_data(self):
        """Testar cálculo com dados insuficientes."""
        analyzer = RiskAnalyzer()
        
        # Dados com apenas 2 registros
        small_data = pd.DataFrame({
            'data': pd.date_range('2023-01-01', periods=2),
            'estoque': [100, 90],
            'consumo_diario': [10, 12]
        })
        
        indicators = analyzer.calculate_risk_indicators(small_data)
        
        # Deve retornar indicadores básicos
        assert isinstance(indicators, RiskIndicators)
        assert indicators.volatility == 0.0  # Sem dados suficientes para volatilidade
        assert indicators.trend == 0.0       # Sem dados suficientes para tendência
    
    def test_fit(self, sample_data):
        """Testar treinamento do analisador."""
        analyzer = RiskAnalyzer()
        
        result = analyzer.fit(sample_data)
        
        assert result is analyzer
        assert analyzer.is_fitted
        assert analyzer.scaler is not None
        assert hasattr(analyzer, 'model')
    
    def test_analyze_risk_before_fit(self, sample_data):
        """Testar análise antes do treinamento."""
        analyzer = RiskAnalyzer()
        
        with pytest.raises(ValueError, match="Modelo deve ser treinado"):
            analyzer.analyze_risk(sample_data.tail(10))
    
    def test_analyze_risk_after_fit(self, sample_data):
        """Testar análise após treinamento."""
        analyzer = RiskAnalyzer()
        analyzer.fit(sample_data)
        
        # Analisar últimos 10 dias
        recent_data = sample_data.tail(10)
        assessment = analyzer.analyze_risk(recent_data)
        
        assert isinstance(assessment, RiskAssessment)
        assert isinstance(assessment.risk_level, RiskLevel)
        assert 0 <= assessment.risk_score <= 1
        assert 0 <= assessment.confidence <= 1
        assert isinstance(assessment.indicators, RiskIndicators)
        assert isinstance(assessment.contributing_factors, list)
        assert isinstance(assessment.recommendations, list)
    
    def test_rule_based_risk_analysis(self):
        """Testar análise baseada em regras."""
        analyzer = RiskAnalyzer()
        
        # Cenário de risco crítico
        critical_indicators = RiskIndicators(
            stock_level=10.0,
            consumption_rate=20.0,
            days_until_shortage=0.5,
            volatility=0.8,
            trend=-0.5
        )
        
        risk_level, score = analyzer._rule_based_risk_analysis(critical_indicators)
        
        assert risk_level == RiskLevel.CRITICAL
        assert score >= 0.8
        
        # Cenário de baixo risco
        low_indicators = RiskIndicators(
            stock_level=200.0,
            consumption_rate=5.0,
            days_until_shortage=40.0,
            volatility=0.1,
            trend=0.1
        )
        
        risk_level, score = analyzer._rule_based_risk_analysis(low_indicators)
        
        assert risk_level == RiskLevel.LOW
        assert score <= 0.3
    
    def test_estimate_days_until_shortage(self):
        """Testar estimativa de dias até desabastecimento."""
        analyzer = RiskAnalyzer()
        
        # Cenário normal
        days = analyzer._estimate_days_until_shortage(
            current_stock=100.0,
            consumption_rate=10.0,
            trend=0.0
        )
        assert days == 10.0
        
        # Cenário com tendência crescente de consumo
        days = analyzer._estimate_days_until_shortage(
            current_stock=100.0,
            consumption_rate=10.0,
            trend=0.2  # Consumo aumentando 20%
        )
        assert days < 10.0  # Menos dias devido ao aumento do consumo
        
        # Cenário com tendência decrescente de consumo
        days = analyzer._estimate_days_until_shortage(
            current_stock=100.0,
            consumption_rate=10.0,
            trend=-0.2  # Consumo diminuindo 20%
        )
        assert days > 10.0  # Mais dias devido à diminuição do consumo
    
    def test_calculate_confidence(self):
        """Testar cálculo de confiança."""
        analyzer = RiskAnalyzer()
        
        # Dados consistentes (alta confiança)
        consistent_data = pd.DataFrame({
            'estoque': [100, 95, 90, 85, 80],
            'consumo_diario': [5, 5, 5, 5, 5]
        })
        
        confidence_high = analyzer._calculate_confidence(consistent_data)
        
        # Dados inconsistentes (baixa confiança)
        inconsistent_data = pd.DataFrame({
            'estoque': [100, 50, 150, 20, 200],
            'consumo_diario': [5, 25, 2, 30, 1]
        })
        
        confidence_low = analyzer._calculate_confidence(inconsistent_data)
        
        assert 0 <= confidence_high <= 1
        assert 0 <= confidence_low <= 1
        assert confidence_high > confidence_low
    
    def test_identify_contributing_factors(self):
        """Testar identificação de fatores contribuintes."""
        analyzer = RiskAnalyzer()
        
        # Cenário com múltiplos fatores de risco
        indicators = RiskIndicators(
            stock_level=20.0,
            consumption_rate=25.0,
            days_until_shortage=0.8,
            volatility=0.7,
            trend=-0.4,
            seasonality_factor=1.5,
            external_risk_factor=0.6
        )
        
        factors = analyzer._identify_contributing_factors(indicators)
        
        assert isinstance(factors, list)
        assert len(factors) > 0
        assert any("estoque baixo" in factor.lower() for factor in factors)
        assert any("consumo alto" in factor.lower() for factor in factors)
    
    def test_generate_recommendations(self):
        """Testar geração de recomendações."""
        analyzer = RiskAnalyzer()
        
        # Cenário crítico
        assessment = RiskAssessment(
            risk_level=RiskLevel.CRITICAL,
            risk_score=0.9,
            confidence=0.8,
            indicators=RiskIndicators(
                stock_level=10.0,
                consumption_rate=20.0,
                days_until_shortage=0.5
            ),
            contributing_factors=["Estoque crítico", "Alto consumo"]
        )
        
        recommendations = analyzer._generate_recommendations(assessment)
        
        assert isinstance(recommendations, list)
        assert len(recommendations) > 0
        assert any("urgente" in rec.lower() for rec in recommendations)
    
    def test_batch_risk_analysis(self, sample_data):
        """Testar análise em lote."""
        analyzer = RiskAnalyzer()
        analyzer.fit(sample_data)
        
        # Criar dados para múltiplos itens
        batch_data = []
        for i, med in enumerate(['Paracetamol', 'Ibuprofeno', 'Amoxicilina']):
            item_data = sample_data.copy()
            item_data['medicamento'] = med
            item_data['estoque'] = item_data['estoque'] * (0.5 + i * 0.3)  # Diferentes níveis
            batch_data.append(item_data.tail(10))
        
        results = analyzer.batch_risk_analysis(batch_data)
        
        assert isinstance(results, list)
        assert len(results) == 3
        assert all(isinstance(assessment, RiskAssessment) for assessment in results)
    
    def test_get_model_info(self, sample_data):
        """Testar obtenção de informações do modelo."""
        analyzer = RiskAnalyzer()
        
        # Antes do fit
        info = analyzer.get_model_info()
        assert info['is_fitted'] is False
        assert info['feature_count'] is None
        
        # Após o fit
        analyzer.fit(sample_data)
        info = analyzer.get_model_info()
        
        assert info['is_fitted'] is True
        assert info['lookback_days'] == 30
        assert info['forecast_horizon'] == 7
        assert isinstance(info['feature_count'], int)
        assert info['feature_count'] > 0

class TestRiskMonitor:
    """Testes para RiskMonitor."""
    
    @pytest.fixture
    def sample_analyzer(self, sample_data):
        """Analisador treinado para testes."""
        analyzer = RiskAnalyzer()
        analyzer.fit(sample_data)
        return analyzer
    
    def test_initialization(self, sample_analyzer):
        """Testar inicialização do monitor."""
        monitor = RiskMonitor(
            risk_analyzer=sample_analyzer,
            alert_threshold=RiskLevel.HIGH,
            check_interval_hours=6
        )
        
        assert monitor.risk_analyzer == sample_analyzer
        assert monitor.alert_threshold == RiskLevel.HIGH
        assert monitor.check_interval_hours == 6
        assert monitor.alerts == []
        assert not monitor.is_monitoring
    
    def test_check_risk_single_item(self, sample_analyzer, sample_data):
        """Testar verificação de risco para item único."""
        monitor = RiskMonitor(sample_analyzer)
        
        recent_data = sample_data.tail(10)
        alert = monitor.check_risk(recent_data, item_id="test_item")
        
        if alert:  # Se houver alerta
            assert isinstance(alert, dict)
            assert 'item_id' in alert
            assert 'timestamp' in alert
            assert 'risk_assessment' in alert
            assert 'alert_level' in alert
            assert alert['item_id'] == "test_item"
    
    def test_check_risk_batch(self, sample_analyzer, sample_data):
        """Testar verificação de risco em lote."""
        monitor = RiskMonitor(sample_analyzer)
        
        # Criar dados para múltiplos itens
        batch_data = {
            'item_1': sample_data.tail(10),
            'item_2': sample_data.tail(15),
            'item_3': sample_data.tail(20)
        }
        
        alerts = monitor.check_risk_batch(batch_data)
        
        assert isinstance(alerts, list)
        # Pode haver 0 ou mais alertas dependendo dos dados
        assert all(isinstance(alert, dict) for alert in alerts)
        assert all('item_id' in alert for alert in alerts)
    
    def test_get_active_alerts(self, sample_analyzer):
        """Testar obtenção de alertas ativos."""
        monitor = RiskMonitor(sample_analyzer)
        
        # Adicionar alguns alertas simulados
        now = datetime.now()
        monitor.alerts = [
            {
                'item_id': 'item_1',
                'timestamp': now - timedelta(hours=1),
                'alert_level': RiskLevel.HIGH,
                'resolved': False
            },
            {
                'item_id': 'item_2',
                'timestamp': now - timedelta(hours=2),
                'alert_level': RiskLevel.CRITICAL,
                'resolved': True  # Resolvido
            },
            {
                'item_id': 'item_3',
                'timestamp': now - timedelta(hours=3),
                'alert_level': RiskLevel.MEDIUM,
                'resolved': False
            }
        ]
        
        active_alerts = monitor.get_active_alerts()
        
        assert len(active_alerts) == 2  # Apenas não resolvidos
        assert all(not alert['resolved'] for alert in active_alerts)
    
    def test_get_alerts_by_level(self, sample_analyzer):
        """Testar filtragem de alertas por nível."""
        monitor = RiskMonitor(sample_analyzer)
        
        # Adicionar alertas de diferentes níveis
        now = datetime.now()
        monitor.alerts = [
            {'alert_level': RiskLevel.HIGH, 'timestamp': now, 'resolved': False},
            {'alert_level': RiskLevel.CRITICAL, 'timestamp': now, 'resolved': False},
            {'alert_level': RiskLevel.MEDIUM, 'timestamp': now, 'resolved': False},
            {'alert_level': RiskLevel.HIGH, 'timestamp': now, 'resolved': True}
        ]
        
        high_alerts = monitor.get_alerts_by_level(RiskLevel.HIGH)
        critical_alerts = monitor.get_alerts_by_level(RiskLevel.CRITICAL)
        
        assert len(high_alerts) == 2  # Incluindo resolvidos
        assert len(critical_alerts) == 1
        assert all(alert['alert_level'] == RiskLevel.HIGH for alert in high_alerts)
    
    def test_resolve_alert(self, sample_analyzer):
        """Testar resolução de alerta."""
        monitor = RiskMonitor(sample_analyzer)
        
        # Adicionar alerta
        alert = {
            'item_id': 'test_item',
            'timestamp': datetime.now(),
            'alert_level': RiskLevel.HIGH,
            'resolved': False
        }
        monitor.alerts.append(alert)
        
        # Resolver alerta
        success = monitor.resolve_alert('test_item')
        
        assert success
        assert alert['resolved'] is True
        assert 'resolved_at' in alert
    
    def test_resolve_nonexistent_alert(self, sample_analyzer):
        """Testar resolução de alerta inexistente."""
        monitor = RiskMonitor(sample_analyzer)
        
        success = monitor.resolve_alert('nonexistent_item')
        
        assert not success
    
    def test_get_monitoring_stats(self, sample_analyzer):
        """Testar obtenção de estatísticas de monitoramento."""
        monitor = RiskMonitor(sample_analyzer)
        
        # Adicionar alguns alertas
        now = datetime.now()
        monitor.alerts = [
            {'alert_level': RiskLevel.HIGH, 'resolved': False, 'timestamp': now},
            {'alert_level': RiskLevel.CRITICAL, 'resolved': False, 'timestamp': now},
            {'alert_level': RiskLevel.MEDIUM, 'resolved': True, 'timestamp': now},
            {'alert_level': RiskLevel.HIGH, 'resolved': True, 'timestamp': now}
        ]
        
        stats = monitor.get_monitoring_stats()
        
        assert isinstance(stats, dict)
        assert stats['total_alerts'] == 4
        assert stats['active_alerts'] == 2
        assert stats['resolved_alerts'] == 2
        assert 'alerts_by_level' in stats
        assert stats['alerts_by_level']['high'] == 2
        assert stats['alerts_by_level']['critical'] == 1
        assert stats['alerts_by_level']['medium'] == 1

@pytest.mark.integration
class TestRiskModelsIntegration:
    """Testes de integração para modelos de risco."""
    
    def test_full_risk_analysis_pipeline(self):
        """Testar pipeline completo de análise de risco."""
        # Gerar dados sintéticos realistas
        np.random.seed(42)
        dates = pd.date_range(start='2023-01-01', periods=90, freq='D')
        
        # Simular cenário de risco crescente
        base_stock = 1000
        stock_trend = np.linspace(0, -500, 90)  # Estoque diminuindo
        stock_noise = np.random.randn(90) * 50
        stock_levels = base_stock + stock_trend + stock_noise
        stock_levels = np.maximum(stock_levels, 0)  # Não pode ser negativo
        
        base_consumption = 15
        consumption_trend = np.linspace(0, 10, 90)  # Consumo aumentando
        consumption_noise = np.random.randn(90) * 3
        consumption_rates = base_consumption + consumption_trend + consumption_noise
        consumption_rates = np.maximum(consumption_rates, 1)  # Mínimo 1
        
        data = pd.DataFrame({
            'data': dates,
            'estoque': stock_levels,
            'consumo_diario': consumption_rates,
            'municipio': ['São Paulo'] * 90,
            'medicamento': ['Paracetamol'] * 90
        })
        
        # Treinar analisador
        analyzer = RiskAnalyzer(lookback_days=30)
        analyzer.fit(data)
        
        # Analisar diferentes períodos
        early_period = data.iloc[20:30]  # Período inicial (baixo risco)
        late_period = data.iloc[-10:]    # Período final (alto risco)
        
        early_assessment = analyzer.analyze_risk(early_period)
        late_assessment = analyzer.analyze_risk(late_period)
        
        # Verificar que o risco aumentou ao longo do tempo
        assert late_assessment.risk_score > early_assessment.risk_score
        assert late_assessment.risk_level.value >= early_assessment.risk_level.value
        
        # Configurar monitor
        monitor = RiskMonitor(
            risk_analyzer=analyzer,
            alert_threshold=RiskLevel.MEDIUM
        )
        
        # Verificar risco no período final
        alert = monitor.check_risk(late_period, item_id="paracetamol_sp")
        
        # Deve haver alerta se o risco for alto
        if late_assessment.risk_level.value in ['medium', 'high', 'critical']:
            assert alert is not None
            assert alert['item_id'] == "paracetamol_sp"
    
    def test_risk_analysis_with_seasonal_patterns(self):
        """Testar análise de risco com padrões sazonais."""
        # Gerar dados com padrão sazonal
        np.random.seed(42)
        dates = pd.date_range(start='2023-01-01', periods=365, freq='D')
        
        # Padrão sazonal (maior consumo no inverno)
        seasonal_pattern = 1 + 0.3 * np.sin(2 * np.pi * np.arange(365) / 365 + np.pi)
        base_consumption = 20
        consumption_rates = base_consumption * seasonal_pattern + np.random.randn(365) * 2
        
        # Estoque constante
        stock_levels = np.full(365, 500) + np.random.randn(365) * 20
        
        data = pd.DataFrame({
            'data': dates,
            'estoque': stock_levels,
            'consumo_diario': consumption_rates,
            'municipio': ['Rio de Janeiro'] * 365,
            'medicamento': ['Ibuprofeno'] * 365
        })
        
        # Treinar analisador
        analyzer = RiskAnalyzer(lookback_days=60)
        analyzer.fit(data)
        
        # Analisar período de alto consumo (inverno)
        winter_period = data.iloc[150:180]  # Meio do ano
        winter_assessment = analyzer.analyze_risk(winter_period)
        
        # Analisar período de baixo consumo (verão)
        summer_period = data.iloc[300:330]  # Final do ano
        summer_assessment = analyzer.analyze_risk(summer_period)
        
        # Verificar que a sazonalidade foi capturada
        assert winter_assessment.indicators.seasonality_factor != 1.0
        assert summer_assessment.indicators.seasonality_factor != 1.0
        
        # O fator sazonal deve ser diferente entre inverno e verão
        assert abs(winter_assessment.indicators.seasonality_factor - 
                  summer_assessment.indicators.seasonality_factor) > 0.1
    
    def test_multi_item_risk_monitoring(self):
        """Testar monitoramento de múltiplos itens."""
        # Criar dados para múltiplos medicamentos com diferentes perfis de risco
        np.random.seed(42)
        dates = pd.date_range(start='2023-01-01', periods=60, freq='D')
        
        items_data = {}
        risk_profiles = {
            'Paracetamol': {'stock_factor': 1.0, 'consumption_factor': 1.0},  # Normal
            'Ibuprofeno': {'stock_factor': 0.3, 'consumption_factor': 1.5},   # Alto risco
            'Amoxicilina': {'stock_factor': 2.0, 'consumption_factor': 0.5}   # Baixo risco
        }
        
        for med, profile in risk_profiles.items():
            stock = 200 * profile['stock_factor'] + np.random.randn(60) * 20
            consumption = 15 * profile['consumption_factor'] + np.random.randn(60) * 3
            
            items_data[med] = pd.DataFrame({
                'data': dates,
                'estoque': np.maximum(stock, 0),
                'consumo_diario': np.maximum(consumption, 1),
                'municipio': ['São Paulo'] * 60,
                'medicamento': [med] * 60
            })
        
        # Treinar analisador com dados combinados
        all_data = pd.concat(items_data.values(), ignore_index=True)
        analyzer = RiskAnalyzer()
        analyzer.fit(all_data)
        
        # Configurar monitor
        monitor = RiskMonitor(
            risk_analyzer=analyzer,
            alert_threshold=RiskLevel.MEDIUM
        )
        
        # Verificar risco para cada item
        recent_data = {med: data.tail(10) for med, data in items_data.items()}
        alerts = monitor.check_risk_batch(recent_data)
        
        # Ibuprofeno deve ter maior probabilidade de alerta
        ibuprofeno_alerts = [a for a in alerts if a['item_id'] == 'Ibuprofeno']
        amoxicilina_alerts = [a for a in alerts if a['item_id'] == 'Amoxicilina']
        
        # Verificar que o sistema detectou diferentes níveis de risco
        if ibuprofeno_alerts:
            assert len(ibuprofeno_alerts) >= len(amoxicilina_alerts)

@pytest.mark.slow
class TestRiskModelsPerformance:
    """Testes de performance para modelos de risco."""
    
    def test_risk_analysis_performance(self, performance_monitor):
        """Testar performance da análise de risco."""
        # Gerar dados grandes
        np.random.seed(42)
        n_samples = 5000
        dates = pd.date_range(start='2023-01-01', periods=n_samples, freq='H')
        
        data = pd.DataFrame({
            'data': dates,
            'estoque': np.random.uniform(50, 500, n_samples),
            'consumo_diario': np.random.uniform(5, 50, n_samples),
            'municipio': np.random.choice(['SP', 'RJ', 'MG'], n_samples),
            'medicamento': np.random.choice(['Med1', 'Med2', 'Med3'], n_samples)
        })
        
        analyzer = RiskAnalyzer()
        
        # Testar tempo de treinamento
        performance_monitor.start()
        analyzer.fit(data)
        performance_monitor.stop()
        
        performance_monitor.assert_duration_under(15.0)  # Menos de 15 segundos
        
        # Testar tempo de análise
        performance_monitor.start()
        assessment = analyzer.analyze_risk(data.tail(100))
        performance_monitor.stop()
        
        performance_monitor.assert_duration_under(2.0)  # Menos de 2 segundos
        assert isinstance(assessment, RiskAssessment)
    
    def test_batch_analysis_performance(self, performance_monitor):
        """Testar performance da análise em lote."""
        # Preparar dados
        np.random.seed(42)
        analyzer = RiskAnalyzer()
        
        # Dados de treinamento pequenos
        train_data = pd.DataFrame({
            'data': pd.date_range('2023-01-01', periods=100),
            'estoque': np.random.uniform(100, 300, 100),
            'consumo_diario': np.random.uniform(10, 30, 100)
        })
        
        analyzer.fit(train_data)
        
        # Criar lote grande para análise
        batch_data = []
        for i in range(100):  # 100 itens
            item_data = pd.DataFrame({
                'data': pd.date_range('2023-06-01', periods=30),
                'estoque': np.random.uniform(50, 200, 30),
                'consumo_diario': np.random.uniform(5, 25, 30)
            })
            batch_data.append(item_data)
        
        # Testar análise em lote
        performance_monitor.start()
        results = analyzer.batch_risk_analysis(batch_data)
        performance_monitor.stop()
        
        performance_monitor.assert_duration_under(10.0)  # Menos de 10 segundos
        assert len(results) == 100
        assert all(isinstance(r, RiskAssessment) for r in results)