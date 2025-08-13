# =============================================================================
# SAÚDE360 FORECAST - FORECAST MODELS UNIT TESTS
# =============================================================================

import pytest
import numpy as np
import pandas as pd
from unittest.mock import Mock, patch
from datetime import datetime, timedelta

from src.ml.models.forecast_models import (
    TimeSeriesForecaster,
    EnsembleForecaster,
    ForecastValidator
)

class TestTimeSeriesForecaster:
    """Testes para TimeSeriesForecaster."""
    
    @pytest.fixture
    def sample_data(self):
        """Dados de exemplo para testes."""
        np.random.seed(42)
        n_samples = 100
        
        # Features
        X = pd.DataFrame({
            'feature_1': np.random.randn(n_samples),
            'feature_2': np.random.randn(n_samples),
            'feature_3': np.random.randn(n_samples)
        })
        
        # Target com alguma relação com as features
        y = pd.Series(
            X['feature_1'] * 2 + X['feature_2'] * 1.5 + np.random.randn(n_samples) * 0.5
        )
        
        return X, y
    
    def test_initialization_random_forest(self):
        """Testar inicialização com Random Forest."""
        forecaster = TimeSeriesForecaster(model_type="random_forest")
        
        assert forecaster.model_type == "random_forest"
        assert forecaster.model is not None
        assert not forecaster.is_fitted
        assert forecaster.scaler is None
    
    def test_initialization_gradient_boosting(self):
        """Testar inicialização com Gradient Boosting."""
        forecaster = TimeSeriesForecaster(
            model_type="gradient_boosting",
            n_estimators=50,
            learning_rate=0.05
        )
        
        assert forecaster.model_type == "gradient_boosting"
        assert forecaster.model.n_estimators == 50
        assert forecaster.model.learning_rate == 0.05
    
    def test_initialization_linear_regression(self):
        """Testar inicialização com Linear Regression."""
        forecaster = TimeSeriesForecaster(model_type="linear_regression")
        
        assert forecaster.model_type == "linear_regression"
        assert forecaster.scaler is None  # Será criado no fit
    
    def test_invalid_model_type(self):
        """Testar inicialização com tipo de modelo inválido."""
        with pytest.raises(ValueError, match="Tipo de modelo não suportado"):
            TimeSeriesForecaster(model_type="invalid_model")
    
    def test_fit_random_forest(self, sample_data):
        """Testar treinamento com Random Forest."""
        X, y = sample_data
        forecaster = TimeSeriesForecaster(model_type="random_forest")
        
        result = forecaster.fit(X, y)
        
        assert result is forecaster  # Retorna self
        assert forecaster.is_fitted
        assert forecaster.feature_names == X.columns.tolist()
    
    def test_fit_linear_regression(self, sample_data):
        """Testar treinamento com Linear Regression."""
        X, y = sample_data
        forecaster = TimeSeriesForecaster(model_type="linear_regression")
        
        forecaster.fit(X, y)
        
        assert forecaster.is_fitted
        assert forecaster.scaler is not None  # Scaler criado para linear regression
    
    def test_predict_before_fit(self, sample_data):
        """Testar predição antes do treinamento."""
        X, _ = sample_data
        forecaster = TimeSeriesForecaster(model_type="random_forest")
        
        with pytest.raises(ValueError, match="Modelo deve ser treinado"):
            forecaster.predict(X)
    
    def test_predict_after_fit(self, sample_data):
        """Testar predição após treinamento."""
        X, y = sample_data
        forecaster = TimeSeriesForecaster(model_type="random_forest")
        
        forecaster.fit(X, y)
        predictions = forecaster.predict(X)
        
        assert isinstance(predictions, np.ndarray)
        assert len(predictions) == len(X)
        assert not np.isnan(predictions).any()
    
    def test_predict_with_intervals(self, sample_data):
        """Testar predição com intervalos de confiança."""
        X, y = sample_data
        forecaster = TimeSeriesForecaster(model_type="random_forest")
        
        forecaster.fit(X, y)
        predictions, lower, upper = forecaster.predict_with_intervals(X)
        
        assert len(predictions) == len(lower) == len(upper) == len(X)
        assert np.all(lower <= predictions)
        assert np.all(predictions <= upper)
    
    def test_score(self, sample_data):
        """Testar cálculo de score."""
        X, y = sample_data
        forecaster = TimeSeriesForecaster(model_type="random_forest")
        
        forecaster.fit(X, y)
        score = forecaster.score(X, y)
        
        assert isinstance(score, float)
        assert -1 <= score <= 1  # R² pode ser negativo
    
    def test_feature_importance(self, sample_data):
        """Testar obtenção de importância das features."""
        X, y = sample_data
        forecaster = TimeSeriesForecaster(model_type="random_forest")
        
        # Antes do fit
        assert forecaster.get_feature_importance() is None
        
        # Após o fit
        forecaster.fit(X, y)
        importance = forecaster.get_feature_importance()
        
        assert isinstance(importance, dict)
        assert len(importance) == len(X.columns)
        assert all(isinstance(v, float) for v in importance.values())
        assert np.isclose(sum(importance.values()), 1.0, atol=1e-10)
    
    def test_model_info(self, sample_data):
        """Testar obtenção de informações do modelo."""
        X, y = sample_data
        forecaster = TimeSeriesForecaster(model_type="random_forest")
        
        # Antes do fit
        info = forecaster.get_model_info()
        assert info['is_fitted'] is False
        assert info['feature_count'] is None
        
        # Após o fit
        forecaster.fit(X, y)
        info = forecaster.get_model_info()
        
        assert info['is_fitted'] is True
        assert info['model_type'] == "random_forest"
        assert info['feature_count'] == len(X.columns)
        assert 'model_params' in info
    
    @pytest.mark.skipif(
        not hasattr(pytest, 'importorskip') or 
        pytest.importorskip('statsmodels', reason="statsmodels not available") is None,
        reason="statsmodels not available"
    )
    def test_arima_model(self):
        """Testar modelo ARIMA (se statsmodels disponível)."""
        # Dados de série temporal simples
        np.random.seed(42)
        y = np.cumsum(np.random.randn(50)) + 100
        X = np.arange(len(y)).reshape(-1, 1)
        
        forecaster = TimeSeriesForecaster(
            model_type="arima",
            order=(1, 1, 1)
        )
        
        forecaster.fit(X, y)
        predictions = forecaster.predict(5)  # Prever 5 períodos
        
        assert len(predictions) == 5
        assert not np.isnan(predictions).any()

class TestEnsembleForecaster:
    """Testes para EnsembleForecaster."""
    
    @pytest.fixture
    def sample_data(self):
        """Dados de exemplo para testes."""
        np.random.seed(42)
        n_samples = 100
        
        X = pd.DataFrame({
            'feature_1': np.random.randn(n_samples),
            'feature_2': np.random.randn(n_samples)
        })
        
        y = pd.Series(
            X['feature_1'] * 2 + X['feature_2'] * 1.5 + np.random.randn(n_samples) * 0.5
        )
        
        return X, y
    
    def test_initialization_default(self):
        """Testar inicialização com configuração padrão."""
        ensemble = EnsembleForecaster()
        
        assert len(ensemble.model_configs) == 3  # RF, GB, LR por padrão
        assert ensemble.voting == "soft"
        assert ensemble.weights is None
        assert not ensemble.is_fitted
    
    def test_initialization_custom(self):
        """Testar inicialização com configuração customizada."""
        models = [
            {'model_type': 'random_forest', 'n_estimators': 50},
            {'model_type': 'linear_regression'}
        ]
        weights = [0.7, 0.3]
        
        ensemble = EnsembleForecaster(
            models=models,
            weights=weights
        )
        
        assert len(ensemble.model_configs) == 2
        assert ensemble.weights == weights
    
    def test_fit(self, sample_data):
        """Testar treinamento do ensemble."""
        X, y = sample_data
        ensemble = EnsembleForecaster()
        
        result = ensemble.fit(X, y)
        
        assert result is ensemble
        assert ensemble.is_fitted
        assert len(ensemble.models) == len(ensemble.model_configs)
        assert all(model.is_fitted for model in ensemble.models)
    
    def test_predict(self, sample_data):
        """Testar predição do ensemble."""
        X, y = sample_data
        ensemble = EnsembleForecaster()
        
        ensemble.fit(X, y)
        predictions = ensemble.predict(X)
        
        assert isinstance(predictions, np.ndarray)
        assert len(predictions) == len(X)
        assert not np.isnan(predictions).any()
    
    def test_predict_with_intervals(self, sample_data):
        """Testar predição com intervalos do ensemble."""
        X, y = sample_data
        ensemble = EnsembleForecaster()
        
        ensemble.fit(X, y)
        predictions, lower, upper = ensemble.predict_with_intervals(X)
        
        assert len(predictions) == len(lower) == len(upper) == len(X)
        assert np.all(lower <= upper)
    
    def test_weighted_prediction(self, sample_data):
        """Testar predição com pesos."""
        X, y = sample_data
        
        # Ensemble com pesos
        ensemble_weighted = EnsembleForecaster(
            weights=[0.5, 0.3, 0.2]
        )
        
        # Ensemble sem pesos
        ensemble_unweighted = EnsembleForecaster()
        
        ensemble_weighted.fit(X, y)
        ensemble_unweighted.fit(X, y)
        
        pred_weighted = ensemble_weighted.predict(X[:10])
        pred_unweighted = ensemble_unweighted.predict(X[:10])
        
        # Predições devem ser diferentes
        assert not np.allclose(pred_weighted, pred_unweighted)
    
    def test_get_model_scores(self, sample_data):
        """Testar obtenção de scores individuais."""
        X, y = sample_data
        ensemble = EnsembleForecaster()
        
        ensemble.fit(X, y)
        scores = ensemble.get_model_scores(X, y)
        
        assert isinstance(scores, dict)
        assert 'ensemble' in scores
        assert len(scores) == len(ensemble.models) + 1  # +1 para ensemble
        assert all(isinstance(score, float) for score in scores.values())

class TestForecastValidator:
    """Testes para ForecastValidator."""
    
    @pytest.fixture
    def time_series_data(self):
        """Dados de série temporal para testes."""
        np.random.seed(42)
        dates = pd.date_range(start='2023-01-01', periods=100, freq='D')
        
        # Série temporal com tendência e ruído
        trend = np.linspace(100, 200, 100)
        noise = np.random.randn(100) * 10
        y = pd.Series(trend + noise)
        
        X = pd.DataFrame({
            'data': dates,
            'day_of_week': dates.dayofweek,
            'month': dates.month
        })
        
        return X, y
    
    def test_time_series_split_validate(self, time_series_data):
        """Testar validação cruzada temporal."""
        X, y = time_series_data
        model = TimeSeriesForecaster(model_type="random_forest")
        
        metrics = ForecastValidator.time_series_split_validate(
            model, X, y, n_splits=3, test_size=10
        )
        
        assert isinstance(metrics, dict)
        expected_metrics = ['mae', 'rmse', 'mape', 'r2']
        assert all(metric in metrics for metric in expected_metrics)
        assert all(isinstance(values, list) for values in metrics.values())
        assert all(len(values) <= 3 for values in metrics.values())  # n_splits
    
    def test_calculate_forecast_accuracy(self):
        """Testar cálculo de métricas de acurácia."""
        np.random.seed(42)
        y_true = np.array([100, 105, 110, 115, 120])
        y_pred = np.array([98, 107, 108, 117, 122])
        
        metrics = ForecastValidator.calculate_forecast_accuracy(y_true, y_pred)
        
        assert isinstance(metrics, dict)
        expected_metrics = ['mae', 'rmse', 'mape', 'r2', 'bias', 'max_error']
        assert all(metric in metrics for metric in expected_metrics)
        assert all(isinstance(value, float) for value in metrics.values())
        
        # Verificar valores razoáveis
        assert metrics['mae'] >= 0
        assert metrics['rmse'] >= 0
        assert metrics['mape'] >= 0
        assert -1 <= metrics['r2'] <= 1
    
    def test_calculate_forecast_accuracy_perfect_prediction(self):
        """Testar métricas com predição perfeita."""
        y_true = np.array([100, 105, 110, 115, 120])
        y_pred = y_true.copy()
        
        metrics = ForecastValidator.calculate_forecast_accuracy(y_true, y_pred)
        
        assert metrics['mae'] == 0
        assert metrics['rmse'] == 0
        assert metrics['mape'] == 0
        assert metrics['r2'] == 1.0
        assert metrics['bias'] == 0
        assert metrics['max_error'] == 0

@pytest.mark.integration
class TestForecastModelsIntegration:
    """Testes de integração para modelos de forecasting."""
    
    def test_full_forecasting_pipeline(self):
        """Testar pipeline completo de forecasting."""
        # Gerar dados sintéticos
        np.random.seed(42)
        dates = pd.date_range(start='2023-01-01', periods=200, freq='D')
        
        # Série temporal com padrões
        trend = np.linspace(50, 150, 200)
        seasonal = 20 * np.sin(2 * np.pi * np.arange(200) / 30)  # Ciclo de 30 dias
        noise = np.random.randn(200) * 5
        
        y = pd.Series(trend + seasonal + noise)
        X = pd.DataFrame({
            'data': dates,
            'day_of_week': dates.dayofweek,
            'month': dates.month,
            'day_of_year': dates.dayofyear
        })
        
        # Split temporal
        split_idx = 150
        X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
        y_train, y_test = y.iloc[:split_idx], y.iloc[split_idx:]
        
        # Treinar modelo
        forecaster = TimeSeriesForecaster(model_type="random_forest")
        forecaster.fit(X_train.drop('data', axis=1), y_train)
        
        # Fazer predições
        predictions = forecaster.predict(X_test.drop('data', axis=1))
        
        # Avaliar
        validator = ForecastValidator()
        metrics = validator.calculate_forecast_accuracy(y_test.values, predictions)
        
        # Verificar que o modelo aprendeu algo útil
        assert metrics['r2'] > 0.3  # R² razoável
        assert metrics['mae'] < 50   # MAE aceitável
        
        # Testar predições com intervalos
        pred, lower, upper = forecaster.predict_with_intervals(
            X_test.drop('data', axis=1)
        )
        
        assert np.all(lower <= pred)
        assert np.all(pred <= upper)
    
    def test_ensemble_vs_single_model(self):
        """Testar se ensemble performa melhor que modelo único."""
        # Gerar dados
        np.random.seed(42)
        n_samples = 150
        X = pd.DataFrame({
            'feature_1': np.random.randn(n_samples),
            'feature_2': np.random.randn(n_samples),
            'feature_3': np.random.randn(n_samples)
        })
        
        # Target com relação complexa
        y = pd.Series(
            X['feature_1'] ** 2 + 
            X['feature_2'] * X['feature_3'] + 
            np.random.randn(n_samples) * 0.5
        )
        
        # Split
        split_idx = 100
        X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
        y_train, y_test = y.iloc[:split_idx], y.iloc[split_idx:]
        
        # Modelo único
        single_model = TimeSeriesForecaster(model_type="random_forest")
        single_model.fit(X_train, y_train)
        single_pred = single_model.predict(X_test)
        single_score = single_model.score(X_test, y_test)
        
        # Ensemble
        ensemble = EnsembleForecaster()
        ensemble.fit(X_train, y_train)
        ensemble_pred = ensemble.predict(X_test)
        ensemble_score = ensemble.score(X_test, y_test)
        
        # Ensemble deve ter performance similar ou melhor
        # (não sempre melhor devido à aleatoriedade, mas deve ser competitivo)
        assert ensemble_score >= single_score - 0.1
        
        # Predições devem ser diferentes
        assert not np.allclose(single_pred, ensemble_pred, rtol=0.1)

@pytest.mark.slow
class TestForecastModelsPerformance:
    """Testes de performance para modelos de forecasting."""
    
    def test_training_time_reasonable(self, performance_monitor):
        """Testar se tempo de treinamento é razoável."""
        # Dados grandes
        np.random.seed(42)
        n_samples = 1000
        X = pd.DataFrame({
            f'feature_{i}': np.random.randn(n_samples)
            for i in range(10)
        })
        y = pd.Series(np.random.randn(n_samples))
        
        forecaster = TimeSeriesForecaster(model_type="random_forest")
        
        performance_monitor.start()
        forecaster.fit(X, y)
        performance_monitor.stop()
        
        # Treinamento deve ser rápido (menos de 10 segundos)
        performance_monitor.assert_duration_under(10.0)
    
    def test_prediction_time_reasonable(self, performance_monitor):
        """Testar se tempo de predição é razoável."""
        # Treinar modelo pequeno
        np.random.seed(42)
        X_train = pd.DataFrame({
            'feature_1': np.random.randn(100),
            'feature_2': np.random.randn(100)
        })
        y_train = pd.Series(np.random.randn(100))
        
        forecaster = TimeSeriesForecaster(model_type="random_forest")
        forecaster.fit(X_train, y_train)
        
        # Dados grandes para predição
        X_test = pd.DataFrame({
            'feature_1': np.random.randn(10000),
            'feature_2': np.random.randn(10000)
        })
        
        performance_monitor.start()
        predictions = forecaster.predict(X_test)
        performance_monitor.stop()
        
        # Predição deve ser rápida (menos de 5 segundos)
        performance_monitor.assert_duration_under(5.0)
        assert len(predictions) == len(X_test)