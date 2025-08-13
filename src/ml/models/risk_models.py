# =============================================================================
# SAÚDE360 FORECAST - RISK ANALYSIS MODELS
# =============================================================================

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple, Any, Union
from datetime import datetime, timedelta
import logging
from dataclasses import dataclass
from enum import Enum

from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import classification_report, roc_auc_score
from sklearn.model_selection import train_test_split

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RiskLevel(Enum):
    """Níveis de risco de escassez."""
    BAIXO = "baixo"
    MEDIO = "medio"
    ALTO = "alto"
    CRITICO = "critico"

@dataclass
class RiskIndicators:
    """Indicadores de risco calculados."""
    stock_days: float  # Dias de estoque restante
    demand_trend: float  # Tendência da demanda (-1 a 1)
    supply_volatility: float  # Volatilidade do fornecimento
    seasonal_factor: float  # Fator sazonal
    external_events: int  # Número de eventos externos
    lead_time_variance: float  # Variância do lead time
    supplier_reliability: float  # Confiabilidade do fornecedor (0-1)
    
@dataclass
class RiskAssessment:
    """Resultado da avaliação de risco."""
    risk_level: RiskLevel
    risk_score: float  # Score de 0-1
    probability: float  # Probabilidade de escassez
    days_until_shortage: Optional[int]  # Dias estimados até escassez
    confidence: float  # Confiança na predição (0-1)
    contributing_factors: Dict[str, float]  # Fatores que contribuem para o risco
    recommendations: List[str]  # Recomendações de ação

class RiskAnalyzer(BaseEstimator, ClassifierMixin):
    """
    Analisador de risco de escassez de medicamentos.
    
    Combina múltiplas técnicas:
    - Análise de séries temporais
    - Detecção de anomalias
    - Classificação de risco
    - Análise de padrões sazonais
    """
    
    def __init__(
        self,
        risk_threshold_days: int = 30,
        anomaly_contamination: float = 0.1,
        seasonal_periods: int = 7,
        min_stock_safety_factor: float = 1.5
    ):
        """
        Inicializar analisador de risco.
        
        Args:
            risk_threshold_days: Dias de estoque considerados como risco
            anomaly_contamination: Proporção de anomalias esperadas
            seasonal_periods: Períodos para análise sazonal
            min_stock_safety_factor: Fator de segurança para estoque mínimo
        """
        self.risk_threshold_days = risk_threshold_days
        self.anomaly_contamination = anomaly_contamination
        self.seasonal_periods = seasonal_periods
        self.min_stock_safety_factor = min_stock_safety_factor
        
        # Modelos internos
        self.risk_classifier = None
        self.anomaly_detector = None
        self.scaler = None
        self.label_encoder = None
        
        # Estado do modelo
        self.is_fitted = False
        self.feature_names = None
        
        # Inicializar modelos
        self._initialize_models()
    
    def _initialize_models(self):
        """
        Inicializar modelos internos.
        """
        # Classificador de risco
        self.risk_classifier = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            random_state=42,
            class_weight='balanced'
        )
        
        # Detector de anomalias
        self.anomaly_detector = IsolationForest(
            contamination=self.anomaly_contamination,
            random_state=42
        )
        
        # Normalizador
        self.scaler = StandardScaler()
        
        # Codificador de labels
        self.label_encoder = LabelEncoder()
    
    def calculate_risk_indicators(
        self,
        stock_data: pd.DataFrame,
        demand_data: pd.DataFrame,
        supply_data: Optional[pd.DataFrame] = None,
        external_events: Optional[pd.DataFrame] = None
    ) -> RiskIndicators:
        """
        Calcular indicadores de risco baseado nos dados históricos.
        
        Args:
            stock_data: Dados de estoque (colunas: data, quantidade)
            demand_data: Dados de demanda (colunas: data, quantidade)
            supply_data: Dados de fornecimento (opcional)
            external_events: Eventos externos (opcional)
            
        Returns:
            RiskIndicators calculados
        """
        logger.info("Calculando indicadores de risco")
        
        # Calcular dias de estoque restante
        current_stock = stock_data['quantidade'].iloc[-1] if len(stock_data) > 0 else 0
        avg_daily_demand = demand_data['quantidade'].tail(30).mean() if len(demand_data) > 0 else 1
        stock_days = current_stock / max(avg_daily_demand, 1)
        
        # Calcular tendência da demanda
        if len(demand_data) >= 14:
            recent_demand = demand_data['quantidade'].tail(7).mean()
            previous_demand = demand_data['quantidade'].tail(14).head(7).mean()
            demand_trend = (recent_demand - previous_demand) / max(previous_demand, 1)
            demand_trend = np.clip(demand_trend, -1, 1)
        else:
            demand_trend = 0.0
        
        # Calcular volatilidade do fornecimento
        if supply_data is not None and len(supply_data) > 0:
            supply_volatility = supply_data['quantidade'].std() / max(supply_data['quantidade'].mean(), 1)
        else:
            supply_volatility = 0.5  # Valor padrão
        
        # Calcular fator sazonal
        seasonal_factor = self._calculate_seasonal_factor(demand_data)
        
        # Contar eventos externos recentes
        external_events_count = 0
        if external_events is not None:
            recent_date = datetime.now() - timedelta(days=30)
            if 'data' in external_events.columns:
                external_events_count = len(
                    external_events[external_events['data'] >= recent_date]
                )
        
        # Calcular variância do lead time (simulado)
        lead_time_variance = np.random.uniform(0.1, 0.5)  # Placeholder
        
        # Calcular confiabilidade do fornecedor (simulado)
        supplier_reliability = np.random.uniform(0.7, 0.95)  # Placeholder
        
        return RiskIndicators(
            stock_days=stock_days,
            demand_trend=demand_trend,
            supply_volatility=supply_volatility,
            seasonal_factor=seasonal_factor,
            external_events=external_events_count,
            lead_time_variance=lead_time_variance,
            supplier_reliability=supplier_reliability
        )
    
    def _calculate_seasonal_factor(self, demand_data: pd.DataFrame) -> float:
        """
        Calcular fator sazonal da demanda.
        
        Args:
            demand_data: Dados de demanda
            
        Returns:
            Fator sazonal (-1 a 1)
        """
        if len(demand_data) < self.seasonal_periods * 2:
            return 0.0
        
        # Calcular média móvel sazonal
        demand_data = demand_data.copy()
        demand_data['rolling_mean'] = demand_data['quantidade'].rolling(
            window=self.seasonal_periods
        ).mean()
        
        # Calcular desvio da média sazonal
        recent_avg = demand_data['quantidade'].tail(self.seasonal_periods).mean()
        seasonal_avg = demand_data['rolling_mean'].dropna().mean()
        
        if seasonal_avg > 0:
            seasonal_factor = (recent_avg - seasonal_avg) / seasonal_avg
            return np.clip(seasonal_factor, -1, 1)
        
        return 0.0
    
    def fit(
        self,
        historical_data: pd.DataFrame,
        risk_labels: Optional[pd.Series] = None
    ):
        """
        Treinar o modelo de análise de risco.
        
        Args:
            historical_data: Dados históricos com features de risco
            risk_labels: Labels de risco (opcional, será gerado se não fornecido)
            
        Returns:
            self
        """
        logger.info("Treinando modelo de análise de risco")
        
        # Preparar features
        features = self._prepare_features(historical_data)
        self.feature_names = features.columns.tolist()
        
        # Gerar labels se não fornecidos
        if risk_labels is None:
            risk_labels = self._generate_risk_labels(features)
        
        # Normalizar features
        features_scaled = self.scaler.fit_transform(features)
        
        # Codificar labels
        risk_labels_encoded = self.label_encoder.fit_transform(risk_labels)
        
        # Treinar classificador de risco
        self.risk_classifier.fit(features_scaled, risk_labels_encoded)
        
        # Treinar detector de anomalias
        self.anomaly_detector.fit(features_scaled)
        
        self.is_fitted = True
        logger.info("Modelo de análise de risco treinado com sucesso")
        
        return self
    
    def _prepare_features(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        Preparar features para o modelo.
        
        Args:
            data: Dados brutos
            
        Returns:
            DataFrame com features preparadas
        """
        features = pd.DataFrame()
        
        # Features básicas (assumindo colunas específicas)
        if 'stock_days' in data.columns:
            features['stock_days'] = data['stock_days']
        if 'demand_trend' in data.columns:
            features['demand_trend'] = data['demand_trend']
        if 'supply_volatility' in data.columns:
            features['supply_volatility'] = data['supply_volatility']
        if 'seasonal_factor' in data.columns:
            features['seasonal_factor'] = data['seasonal_factor']
        if 'external_events' in data.columns:
            features['external_events'] = data['external_events']
        
        # Features derivadas
        if 'stock_days' in features.columns:
            features['stock_risk'] = (features['stock_days'] < self.risk_threshold_days).astype(int)
            features['stock_critical'] = (features['stock_days'] < self.risk_threshold_days / 2).astype(int)
        
        if 'demand_trend' in features.columns:
            features['demand_increasing'] = (features['demand_trend'] > 0.1).astype(int)
            features['demand_stable'] = (abs(features['demand_trend']) <= 0.1).astype(int)
        
        # Preencher valores faltantes
        features = features.fillna(0)
        
        return features
    
    def _generate_risk_labels(self, features: pd.DataFrame) -> pd.Series:
        """
        Gerar labels de risco baseado nas features.
        
        Args:
            features: Features preparadas
            
        Returns:
            Series com labels de risco
        """
        labels = []
        
        for _, row in features.iterrows():
            stock_days = row.get('stock_days', 30)
            demand_trend = row.get('demand_trend', 0)
            external_events = row.get('external_events', 0)
            
            # Lógica de classificação de risco
            if stock_days < 7 or (stock_days < 15 and demand_trend > 0.3):
                risk_level = RiskLevel.CRITICO.value
            elif stock_days < 15 or (stock_days < 30 and demand_trend > 0.2):
                risk_level = RiskLevel.ALTO.value
            elif stock_days < 30 or external_events > 2:
                risk_level = RiskLevel.MEDIO.value
            else:
                risk_level = RiskLevel.BAIXO.value
            
            labels.append(risk_level)
        
        return pd.Series(labels)
    
    def analyze_risk(
        self,
        indicators: RiskIndicators,
        municipality_id: Optional[str] = None,
        medication_id: Optional[str] = None
    ) -> RiskAssessment:
        """
        Analisar risco de escassez baseado nos indicadores.
        
        Args:
            indicators: Indicadores de risco calculados
            municipality_id: ID do município (opcional)
            medication_id: ID do medicamento (opcional)
            
        Returns:
            RiskAssessment com resultado da análise
        """
        if not self.is_fitted:
            # Se modelo não treinado, usar análise baseada em regras
            return self._rule_based_risk_analysis(indicators)
        
        # Preparar features para predição
        features_dict = {
            'stock_days': indicators.stock_days,
            'demand_trend': indicators.demand_trend,
            'supply_volatility': indicators.supply_volatility,
            'seasonal_factor': indicators.seasonal_factor,
            'external_events': indicators.external_events
        }
        
        features_df = pd.DataFrame([features_dict])
        features_prepared = self._prepare_features(features_df)
        
        # Normalizar features
        features_scaled = self.scaler.transform(features_prepared)
        
        # Predição de risco
        risk_proba = self.risk_classifier.predict_proba(features_scaled)[0]
        risk_class_idx = np.argmax(risk_proba)
        risk_class = self.label_encoder.inverse_transform([risk_class_idx])[0]
        
        # Detectar anomalias
        anomaly_score = self.anomaly_detector.decision_function(features_scaled)[0]
        is_anomaly = self.anomaly_detector.predict(features_scaled)[0] == -1
        
        # Calcular score de risco final
        base_risk_score = risk_proba[risk_class_idx]
        anomaly_adjustment = 0.2 if is_anomaly else 0
        final_risk_score = min(base_risk_score + anomaly_adjustment, 1.0)
        
        # Estimar dias até escassez
        days_until_shortage = self._estimate_days_until_shortage(indicators)
        
        # Calcular confiança
        confidence = self._calculate_confidence(risk_proba, anomaly_score)
        
        # Identificar fatores contribuintes
        contributing_factors = self._identify_contributing_factors(indicators)
        
        # Gerar recomendações
        recommendations = self._generate_recommendations(indicators, risk_class)
        
        return RiskAssessment(
            risk_level=RiskLevel(risk_class),
            risk_score=final_risk_score,
            probability=final_risk_score,
            days_until_shortage=days_until_shortage,
            confidence=confidence,
            contributing_factors=contributing_factors,
            recommendations=recommendations
        )
    
    def _rule_based_risk_analysis(self, indicators: RiskIndicators) -> RiskAssessment:
        """
        Análise de risco baseada em regras (fallback quando modelo não treinado).
        
        Args:
            indicators: Indicadores de risco
            
        Returns:
            RiskAssessment baseado em regras
        """
        # Calcular score baseado em regras
        risk_score = 0.0
        
        # Contribuição do estoque
        if indicators.stock_days < 7:
            risk_score += 0.4
        elif indicators.stock_days < 15:
            risk_score += 0.3
        elif indicators.stock_days < 30:
            risk_score += 0.2
        
        # Contribuição da tendência de demanda
        if indicators.demand_trend > 0.3:
            risk_score += 0.2
        elif indicators.demand_trend > 0.1:
            risk_score += 0.1
        
        # Contribuição da volatilidade
        if indicators.supply_volatility > 0.5:
            risk_score += 0.15
        
        # Contribuição de eventos externos
        if indicators.external_events > 2:
            risk_score += 0.15
        elif indicators.external_events > 0:
            risk_score += 0.1
        
        # Contribuição sazonal
        if abs(indicators.seasonal_factor) > 0.3:
            risk_score += 0.1
        
        # Limitar score
        risk_score = min(risk_score, 1.0)
        
        # Determinar nível de risco
        if risk_score >= 0.8:
            risk_level = RiskLevel.CRITICO
        elif risk_score >= 0.6:
            risk_level = RiskLevel.ALTO
        elif risk_score >= 0.3:
            risk_level = RiskLevel.MEDIO
        else:
            risk_level = RiskLevel.BAIXO
        
        # Estimar dias até escassez
        days_until_shortage = self._estimate_days_until_shortage(indicators)
        
        # Fatores contribuintes
        contributing_factors = self._identify_contributing_factors(indicators)
        
        # Recomendações
        recommendations = self._generate_recommendations(indicators, risk_level.value)
        
        return RiskAssessment(
            risk_level=risk_level,
            risk_score=risk_score,
            probability=risk_score,
            days_until_shortage=days_until_shortage,
            confidence=0.7,  # Confiança moderada para análise baseada em regras
            contributing_factors=contributing_factors,
            recommendations=recommendations
        )
    
    def _estimate_days_until_shortage(
        self, 
        indicators: RiskIndicators
    ) -> Optional[int]:
        """
        Estimar dias até possível escassez.
        
        Args:
            indicators: Indicadores de risco
            
        Returns:
            Número estimado de dias até escassez ou None
        """
        if indicators.stock_days <= 0:
            return 0
        
        # Ajustar por tendência de demanda
        demand_multiplier = 1 + max(indicators.demand_trend, 0)
        adjusted_stock_days = indicators.stock_days / demand_multiplier
        
        # Ajustar por fatores externos
        if indicators.external_events > 0:
            adjusted_stock_days *= 0.8
        
        # Ajustar por sazonalidade
        if indicators.seasonal_factor > 0.2:
            adjusted_stock_days *= 0.9
        
        return max(int(adjusted_stock_days), 0)
    
    def _calculate_confidence(
        self, 
        risk_proba: np.ndarray, 
        anomaly_score: float
    ) -> float:
        """
        Calcular confiança na predição.
        
        Args:
            risk_proba: Probabilidades de cada classe
            anomaly_score: Score de anomalia
            
        Returns:
            Confiança (0-1)
        """
        # Confiança baseada na certeza da predição
        max_proba = np.max(risk_proba)
        entropy = -np.sum(risk_proba * np.log(risk_proba + 1e-10))
        
        # Normalizar entropia (log(4) para 4 classes)
        normalized_entropy = entropy / np.log(4)
        certainty_confidence = 1 - normalized_entropy
        
        # Ajustar por anomalia
        anomaly_confidence = 1 - abs(anomaly_score) / 2
        
        # Combinar confiança
        final_confidence = (certainty_confidence + anomaly_confidence) / 2
        
        return np.clip(final_confidence, 0.1, 1.0)
    
    def _identify_contributing_factors(
        self, 
        indicators: RiskIndicators
    ) -> Dict[str, float]:
        """
        Identificar fatores que contribuem para o risco.
        
        Args:
            indicators: Indicadores de risco
            
        Returns:
            Dicionário com fatores e suas contribuições
        """
        factors = {}
        
        # Fator estoque
        if indicators.stock_days < 30:
            stock_contribution = 1 - (indicators.stock_days / 30)
            factors['Baixo Estoque'] = min(stock_contribution, 1.0)
        
        # Fator demanda
        if indicators.demand_trend > 0.1:
            factors['Aumento da Demanda'] = min(indicators.demand_trend, 1.0)
        
        # Fator fornecimento
        if indicators.supply_volatility > 0.3:
            factors['Instabilidade no Fornecimento'] = min(indicators.supply_volatility, 1.0)
        
        # Fator sazonal
        if abs(indicators.seasonal_factor) > 0.2:
            factors['Variação Sazonal'] = min(abs(indicators.seasonal_factor), 1.0)
        
        # Eventos externos
        if indicators.external_events > 0:
            event_contribution = min(indicators.external_events / 5, 1.0)
            factors['Eventos Externos'] = event_contribution
        
        # Confiabilidade do fornecedor
        if indicators.supplier_reliability < 0.8:
            reliability_contribution = 1 - indicators.supplier_reliability
            factors['Baixa Confiabilidade do Fornecedor'] = reliability_contribution
        
        return factors
    
    def _generate_recommendations(
        self, 
        indicators: RiskIndicators, 
        risk_level: str
    ) -> List[str]:
        """
        Gerar recomendações baseadas no risco identificado.
        
        Args:
            indicators: Indicadores de risco
            risk_level: Nível de risco identificado
            
        Returns:
            Lista de recomendações
        """
        recommendations = []
        
        if risk_level == RiskLevel.CRITICO.value:
            recommendations.extend([
                "🚨 AÇÃO IMEDIATA: Ativar fornecedores de emergência",
                "📞 Contatar fornecedores alternativos urgentemente",
                "📋 Revisar protocolos de distribuição de emergência",
                "⚠️ Notificar autoridades de saúde sobre possível escassez"
            ])
        
        elif risk_level == RiskLevel.ALTO.value:
            recommendations.extend([
                "📈 Acelerar próximos pedidos de compra",
                "🔍 Monitorar estoque diariamente",
                "📞 Confirmar prazos de entrega com fornecedores",
                "📊 Analisar possibilidade de redistribuição entre unidades"
            ])
        
        elif risk_level == RiskLevel.MEDIO.value:
            recommendations.extend([
                "📅 Antecipar próximo pedido de reposição",
                "📈 Monitorar tendências de demanda",
                "🔄 Revisar políticas de estoque de segurança"
            ])
        
        # Recomendações específicas baseadas em indicadores
        if indicators.demand_trend > 0.2:
            recommendations.append("📊 Ajustar previsões de demanda para tendência crescente")
        
        if indicators.supply_volatility > 0.5:
            recommendations.append("🔄 Diversificar fornecedores para reduzir volatilidade")
        
        if indicators.external_events > 2:
            recommendations.append("📰 Monitorar eventos externos que podem afetar fornecimento")
        
        if indicators.supplier_reliability < 0.8:
            recommendations.append("🏭 Avaliar confiabilidade dos fornecedores atuais")
        
        return recommendations
    
    def batch_risk_analysis(
        self,
        batch_data: List[Dict[str, Any]]
    ) -> List[RiskAssessment]:
        """
        Análise de risco em lote.
        
        Args:
            batch_data: Lista de dados para análise
            
        Returns:
            Lista de RiskAssessment
        """
        results = []
        
        for data in batch_data:
            # Extrair indicadores dos dados
            indicators = RiskIndicators(
                stock_days=data.get('stock_days', 30),
                demand_trend=data.get('demand_trend', 0),
                supply_volatility=data.get('supply_volatility', 0.3),
                seasonal_factor=data.get('seasonal_factor', 0),
                external_events=data.get('external_events', 0),
                lead_time_variance=data.get('lead_time_variance', 0.2),
                supplier_reliability=data.get('supplier_reliability', 0.9)
            )
            
            # Analisar risco
            assessment = self.analyze_risk(
                indicators,
                data.get('municipality_id'),
                data.get('medication_id')
            )
            
            results.append(assessment)
        
        return results
    
    def get_model_info(self) -> Dict[str, Any]:
        """
        Obter informações sobre o modelo.
        
        Returns:
            Dicionário com informações do modelo
        """
        info = {
            'is_fitted': self.is_fitted,
            'risk_threshold_days': self.risk_threshold_days,
            'anomaly_contamination': self.anomaly_contamination,
            'seasonal_periods': self.seasonal_periods,
            'feature_count': len(self.feature_names) if self.feature_names else None
        }
        
        if self.is_fitted and hasattr(self.risk_classifier, 'classes_'):
            info['risk_classes'] = self.label_encoder.classes_.tolist()
            info['feature_importance'] = dict(
                zip(self.feature_names, self.risk_classifier.feature_importances_)
            ) if self.feature_names else None
        
        return info

class RiskMonitor:
    """
    Monitor contínuo de risco para alertas em tempo real.
    """
    
    def __init__(
        self,
        risk_analyzer: RiskAnalyzer,
        alert_thresholds: Dict[str, float] = None
    ):
        """
        Inicializar monitor de risco.
        
        Args:
            risk_analyzer: Analisador de risco configurado
            alert_thresholds: Thresholds para alertas
        """
        self.risk_analyzer = risk_analyzer
        self.alert_thresholds = alert_thresholds or {
            'critico': 0.8,
            'alto': 0.6,
            'medio': 0.3
        }
        self.alert_history = []
    
    def check_alerts(
        self,
        current_data: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Verificar alertas baseado nos dados atuais.
        
        Args:
            current_data: Dados atuais para verificação
            
        Returns:
            Lista de alertas gerados
        """
        alerts = []
        
        # Calcular indicadores
        indicators = RiskIndicators(
            stock_days=current_data.get('stock_days', 30),
            demand_trend=current_data.get('demand_trend', 0),
            supply_volatility=current_data.get('supply_volatility', 0.3),
            seasonal_factor=current_data.get('seasonal_factor', 0),
            external_events=current_data.get('external_events', 0),
            lead_time_variance=current_data.get('lead_time_variance', 0.2),
            supplier_reliability=current_data.get('supplier_reliability', 0.9)
        )
        
        # Analisar risco
        assessment = self.risk_analyzer.analyze_risk(indicators)
        
        # Verificar thresholds
        if assessment.risk_score >= self.alert_thresholds['critico']:
            alert = {
                'level': 'CRÍTICO',
                'message': f'Risco crítico de escassez detectado (Score: {assessment.risk_score:.2f})',
                'risk_assessment': assessment,
                'timestamp': datetime.now(),
                'priority': 1
            }
            alerts.append(alert)
            
        elif assessment.risk_score >= self.alert_thresholds['alto']:
            alert = {
                'level': 'ALTO',
                'message': f'Alto risco de escassez detectado (Score: {assessment.risk_score:.2f})',
                'risk_assessment': assessment,
                'timestamp': datetime.now(),
                'priority': 2
            }
            alerts.append(alert)
            
        elif assessment.risk_score >= self.alert_thresholds['medio']:
            alert = {
                'level': 'MÉDIO',
                'message': f'Risco moderado de escassez detectado (Score: {assessment.risk_score:.2f})',
                'risk_assessment': assessment,
                'timestamp': datetime.now(),
                'priority': 3
            }
            alerts.append(alert)
        
        # Armazenar histórico
        self.alert_history.extend(alerts)
        
        return alerts
    
    def get_alert_summary(self, days: int = 7) -> Dict[str, Any]:
        """
        Obter resumo de alertas dos últimos dias.
        
        Args:
            days: Número de dias para o resumo
            
        Returns:
            Resumo dos alertas
        """
        cutoff_date = datetime.now() - timedelta(days=days)
        recent_alerts = [
            alert for alert in self.alert_history 
            if alert['timestamp'] >= cutoff_date
        ]
        
        summary = {
            'total_alerts': len(recent_alerts),
            'critical_alerts': len([a for a in recent_alerts if a['level'] == 'CRÍTICO']),
            'high_alerts': len([a for a in recent_alerts if a['level'] == 'ALTO']),
            'medium_alerts': len([a for a in recent_alerts if a['level'] == 'MÉDIO']),
            'period_days': days,
            'last_alert': recent_alerts[-1]['timestamp'] if recent_alerts else None
        }
        
        return summary

if __name__ == "__main__":
    # Exemplo de uso
    import random
    
    # Criar dados de exemplo
    np.random.seed(42)
    
    # Simular dados históricos
    dates = pd.date_range(start='2023-01-01', end='2023-12-31', freq='D')
    n_days = len(dates)
    
    historical_data = pd.DataFrame({
        'data': dates,
        'stock_days': np.random.uniform(5, 60, n_days),
        'demand_trend': np.random.uniform(-0.5, 0.5, n_days),
        'supply_volatility': np.random.uniform(0.1, 0.8, n_days),
        'seasonal_factor': np.random.uniform(-0.3, 0.3, n_days),
        'external_events': np.random.poisson(1, n_days)
    })
    
    # Criar e treinar analisador
    analyzer = RiskAnalyzer()
    analyzer.fit(historical_data)
    
    # Testar análise de risco
    test_indicators = RiskIndicators(
        stock_days=15,
        demand_trend=0.3,
        supply_volatility=0.6,
        seasonal_factor=0.2,
        external_events=2,
        lead_time_variance=0.3,
        supplier_reliability=0.8
    )
    
    assessment = analyzer.analyze_risk(test_indicators)
    
    print(f"Análise de Risco:")
    print(f"  Nível: {assessment.risk_level.value}")
    print(f"  Score: {assessment.risk_score:.2f}")
    print(f"  Probabilidade: {assessment.probability:.2f}")
    print(f"  Dias até escassez: {assessment.days_until_shortage}")
    print(f"  Confiança: {assessment.confidence:.2f}")
    print(f"  Fatores contribuintes: {assessment.contributing_factors}")
    print(f"  Recomendações: {assessment.recommendations}")