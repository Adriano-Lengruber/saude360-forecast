# =============================================================================
# SAÚDE360 FORECAST - FORECAST MODELS
# =============================================================================

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta
import logging

from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

try:
    from statsmodels.tsa.arima.model import ARIMA
    from statsmodels.tsa.exponential_smoothing.ets import ETSModel
    STATSMODELS_AVAILABLE = True
except ImportError:
    STATSMODELS_AVAILABLE = False
    logging.warning("Statsmodels não disponível. Alguns modelos de séries temporais não estarão disponíveis.")

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TimeSeriesForecaster(BaseEstimator, RegressorMixin):
    """
    Classe unificada para forecasting de séries temporais.
    
    Suporta múltiplos algoritmos:
    - Random Forest
    - Gradient Boosting
    - Linear Regression
    - ARIMA (se statsmodels disponível)
    - ETS (se statsmodels disponível)
    """
    
    def __init__(
        self,
        model_type: str = "random_forest",
        **model_params
    ):
        """
        Inicializar forecaster.
        
        Args:
            model_type: Tipo do modelo ('random_forest', 'gradient_boosting', 
                       'linear_regression', 'arima', 'ets')
            **model_params: Parâmetros específicos do modelo
        """
        self.model_type = model_type
        self.model_params = model_params
        self.model = None
        self.scaler = None
        self.feature_names = None
        self.is_fitted = False
        
        # Inicializar modelo baseado no tipo
        self._initialize_model()
    
    def _initialize_model(self):
        """
        Inicializar modelo baseado no tipo especificado.
        """
        if self.model_type == "random_forest":
            default_params = {
                'n_estimators': 100,
                'max_depth': 10,
                'random_state': 42,
                'n_jobs': -1
            }
            default_params.update(self.model_params)
            self.model = RandomForestRegressor(**default_params)
            
        elif self.model_type == "gradient_boosting":
            default_params = {
                'n_estimators': 100,
                'max_depth': 6,
                'learning_rate': 0.1,
                'random_state': 42
            }
            default_params.update(self.model_params)
            self.model = GradientBoostingRegressor(**default_params)
            
        elif self.model_type == "linear_regression":
            self.model = LinearRegression(**self.model_params)
            
        elif self.model_type == "arima":
            if not STATSMODELS_AVAILABLE:
                raise ImportError("Statsmodels necessário para modelo ARIMA")
            # ARIMA será inicializado no fit
            self.model = None
            
        elif self.model_type == "ets":
            if not STATSMODELS_AVAILABLE:
                raise ImportError("Statsmodels necessário para modelo ETS")
            # ETS será inicializado no fit
            self.model = None
            
        else:
            raise ValueError(f"Tipo de modelo não suportado: {self.model_type}")
    
    def fit(self, X, y):
        """
        Treinar o modelo.
        
        Args:
            X: Features (DataFrame ou array)
            y: Target (Series ou array)
            
        Returns:
            self
        """
        logger.info(f"Treinando modelo {self.model_type}")
        
        # Converter para numpy se necessário
        if isinstance(X, pd.DataFrame):
            self.feature_names = X.columns.tolist()
            X = X.values
        if isinstance(y, pd.Series):
            y = y.values
        
        # Modelos que precisam de normalização
        if self.model_type in ["linear_regression"]:
            self.scaler = StandardScaler()
            X = self.scaler.fit_transform(X)
        
        # Treinar modelo específico
        if self.model_type in ["random_forest", "gradient_boosting", "linear_regression"]:
            self.model.fit(X, y)
            
        elif self.model_type == "arima":
            # Para ARIMA, assumimos que y é uma série temporal
            order = self.model_params.get('order', (1, 1, 1))
            self.model = ARIMA(y, order=order)
            self.model = self.model.fit()
            
        elif self.model_type == "ets":
            # Para ETS, assumimos que y é uma série temporal
            trend = self.model_params.get('trend', 'add')
            seasonal = self.model_params.get('seasonal', 'add')
            seasonal_periods = self.model_params.get('seasonal_periods', 7)
            
            self.model = ETSModel(
                y, 
                trend=trend, 
                seasonal=seasonal,
                seasonal_periods=seasonal_periods
            )
            self.model = self.model.fit()
        
        self.is_fitted = True
        logger.info(f"Modelo {self.model_type} treinado com sucesso")
        
        return self
    
    def predict(self, X):
        """
        Fazer predições.
        
        Args:
            X: Features para predição
            
        Returns:
            Array com predições
        """
        if not self.is_fitted:
            raise ValueError("Modelo deve ser treinado antes de fazer predições")
        
        # Converter para numpy se necessário
        if isinstance(X, pd.DataFrame):
            X = X.values
        
        # Aplicar normalização se necessário
        if self.scaler is not None:
            X = self.scaler.transform(X)
        
        # Fazer predições baseado no tipo de modelo
        if self.model_type in ["random_forest", "gradient_boosting", "linear_regression"]:
            predictions = self.model.predict(X)
            
        elif self.model_type == "arima":
            # Para ARIMA, X representa o número de períodos para prever
            steps = len(X) if hasattr(X, '__len__') else X
            forecast_result = self.model.forecast(steps=steps)
            predictions = forecast_result
            
        elif self.model_type == "ets":
            # Para ETS, X representa o número de períodos para prever
            steps = len(X) if hasattr(X, '__len__') else X
            forecast_result = self.model.forecast(steps=steps)
            predictions = forecast_result
        
        return predictions
    
    def predict_with_intervals(
        self, 
        X, 
        confidence_level: float = 0.95
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Fazer predições com intervalos de confiança.
        
        Args:
            X: Features para predição
            confidence_level: Nível de confiança (0-1)
            
        Returns:
            Tuple com (predições, limite_inferior, limite_superior)
        """
        predictions = self.predict(X)
        
        if self.model_type in ["arima", "ets"] and STATSMODELS_AVAILABLE:
            # Modelos statsmodels têm intervalos de confiança nativos
            steps = len(X) if hasattr(X, '__len__') else X
            
            if self.model_type == "arima":
                forecast_result = self.model.get_forecast(steps=steps)
                conf_int = forecast_result.conf_int(alpha=1-confidence_level)
                lower = conf_int.iloc[:, 0].values
                upper = conf_int.iloc[:, 1].values
            else:  # ETS
                forecast_result = self.model.get_forecast(steps=steps)
                conf_int = forecast_result.conf_int(alpha=1-confidence_level)
                lower = conf_int.iloc[:, 0].values
                upper = conf_int.iloc[:, 1].values
        else:
            # Para outros modelos, estimar intervalos baseado na variância
            std_error = self._estimate_prediction_std(X, predictions)
            z_score = 1.96 if confidence_level == 0.95 else 2.576  # Aproximação
            
            lower = predictions - z_score * std_error
            upper = predictions + z_score * std_error
        
        return predictions, lower, upper
    
    def _estimate_prediction_std(self, X, predictions):
        """
        Estimar desvio padrão das predições (método simplificado).
        """
        if self.model_type == "random_forest":
            # Para Random Forest, usar variância das árvores
            tree_predictions = np.array([tree.predict(X) for tree in self.model.estimators_])
            return np.std(tree_predictions, axis=0)
        else:
            # Estimativa simples baseada na magnitude da predição
            return predictions * 0.1  # 10% da predição como desvio padrão
    
    def score(self, X, y):
        """
        Calcular R² score.
        
        Args:
            X: Features
            y: Target verdadeiro
            
        Returns:
            R² score
        """
        predictions = self.predict(X)
        return r2_score(y, predictions)
    
    def get_feature_importance(self) -> Optional[Dict[str, float]]:
        """
        Obter importância das features (se disponível).
        
        Returns:
            Dicionário com importância das features ou None
        """
        if not self.is_fitted:
            return None
        
        if hasattr(self.model, 'feature_importances_'):
            if self.feature_names:
                return dict(zip(self.feature_names, self.model.feature_importances_))
            else:
                return {f'feature_{i}': imp for i, imp in enumerate(self.model.feature_importances_)}
        
        return None
    
    def get_model_info(self) -> Dict[str, Any]:
        """
        Obter informações sobre o modelo.
        
        Returns:
            Dicionário com informações do modelo
        """
        info = {
            'model_type': self.model_type,
            'is_fitted': self.is_fitted,
            'feature_count': len(self.feature_names) if self.feature_names else None,
            'uses_scaler': self.scaler is not None
        }
        
        # Adicionar parâmetros específicos do modelo
        if hasattr(self.model, 'get_params'):
            info['model_params'] = self.model.get_params()
        
        return info

class EnsembleForecaster(BaseEstimator, RegressorMixin):
    """
    Ensemble de múltiplos modelos de forecasting.
    """
    
    def __init__(
        self,
        models: List[Dict[str, Any]] = None,
        voting: str = "soft",
        weights: List[float] = None
    ):
        """
        Inicializar ensemble.
        
        Args:
            models: Lista de configurações de modelos
            voting: Tipo de votação ('soft' para média ponderada)
            weights: Pesos para cada modelo
        """
        if models is None:
            models = [
                {'model_type': 'random_forest'},
                {'model_type': 'gradient_boosting'},
                {'model_type': 'linear_regression'}
            ]
        
        self.model_configs = models
        self.voting = voting
        self.weights = weights
        self.models = []
        self.is_fitted = False
    
    def fit(self, X, y):
        """
        Treinar todos os modelos do ensemble.
        
        Args:
            X: Features
            y: Target
            
        Returns:
            self
        """
        logger.info(f"Treinando ensemble com {len(self.model_configs)} modelos")
        
        self.models = []
        
        for i, config in enumerate(self.model_configs):
            logger.info(f"Treinando modelo {i+1}/{len(self.model_configs)}: {config['model_type']}")
            
            model = TimeSeriesForecaster(**config)
            model.fit(X, y)
            self.models.append(model)
        
        self.is_fitted = True
        logger.info("Ensemble treinado com sucesso")
        
        return self
    
    def predict(self, X):
        """
        Fazer predições usando ensemble.
        
        Args:
            X: Features
            
        Returns:
            Predições do ensemble
        """
        if not self.is_fitted:
            raise ValueError("Ensemble deve ser treinado antes de fazer predições")
        
        # Obter predições de todos os modelos
        predictions = np.array([model.predict(X) for model in self.models])
        
        # Combinar predições
        if self.voting == "soft":
            if self.weights is not None:
                weights = np.array(self.weights)
                ensemble_pred = np.average(predictions, axis=0, weights=weights)
            else:
                ensemble_pred = np.mean(predictions, axis=0)
        else:
            # Implementar outros tipos de votação se necessário
            ensemble_pred = np.mean(predictions, axis=0)
        
        return ensemble_pred
    
    def predict_with_intervals(
        self, 
        X, 
        confidence_level: float = 0.95
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Predições com intervalos usando ensemble.
        
        Args:
            X: Features
            confidence_level: Nível de confiança
            
        Returns:
            Tuple com (predições, limite_inferior, limite_superior)
        """
        # Obter predições de todos os modelos
        all_predictions = np.array([model.predict(X) for model in self.models])
        
        # Predição do ensemble
        ensemble_pred = self.predict(X)
        
        # Calcular intervalos baseado na variância entre modelos
        pred_std = np.std(all_predictions, axis=0)
        z_score = 1.96 if confidence_level == 0.95 else 2.576
        
        lower = ensemble_pred - z_score * pred_std
        upper = ensemble_pred + z_score * pred_std
        
        return ensemble_pred, lower, upper
    
    def score(self, X, y):
        """
        Calcular R² score do ensemble.
        
        Args:
            X: Features
            y: Target verdadeiro
            
        Returns:
            R² score
        """
        predictions = self.predict(X)
        return r2_score(y, predictions)
    
    def get_model_scores(self, X, y) -> Dict[str, float]:
        """
        Obter scores individuais de cada modelo.
        
        Args:
            X: Features
            y: Target
            
        Returns:
            Dicionário com scores de cada modelo
        """
        scores = {}
        
        for i, model in enumerate(self.models):
            model_name = f"{model.model_type}_{i}"
            scores[model_name] = model.score(X, y)
        
        # Score do ensemble
        scores['ensemble'] = self.score(X, y)
        
        return scores

class ForecastValidator:
    """
    Classe para validação de modelos de forecasting.
    """
    
    @staticmethod
    def time_series_split_validate(
        model,
        X: pd.DataFrame,
        y: pd.Series,
        n_splits: int = 5,
        test_size: int = 30
    ) -> Dict[str, List[float]]:
        """
        Validação cruzada para séries temporais.
        
        Args:
            model: Modelo a ser validado
            X: Features
            y: Target
            n_splits: Número de splits
            test_size: Tamanho do conjunto de teste
            
        Returns:
            Dicionário com métricas de cada split
        """
        metrics = {
            'mae': [],
            'rmse': [],
            'mape': [],
            'r2': []
        }
        
        # Ordenar por data se houver coluna de data
        if 'data' in X.columns:
            sort_idx = X['data'].argsort()
            X = X.iloc[sort_idx]
            y = y.iloc[sort_idx]
        
        # Criar splits temporais
        total_size = len(X)
        min_train_size = total_size - n_splits * test_size
        
        for i in range(n_splits):
            # Definir índices de treino e teste
            train_end = min_train_size + i * test_size
            test_start = train_end
            test_end = test_start + test_size
            
            if test_end > total_size:
                break
            
            # Dividir dados
            X_train = X.iloc[:train_end]
            y_train = y.iloc[:train_end]
            X_test = X.iloc[test_start:test_end]
            y_test = y.iloc[test_start:test_end]
            
            # Treinar e avaliar
            model_copy = TimeSeriesForecaster(
                model_type=model.model_type,
                **model.model_params
            )
            
            model_copy.fit(X_train, y_train)
            y_pred = model_copy.predict(X_test)
            
            # Calcular métricas
            metrics['mae'].append(mean_absolute_error(y_test, y_pred))
            metrics['rmse'].append(np.sqrt(mean_squared_error(y_test, y_pred)))
            metrics['mape'].append(np.mean(np.abs((y_test - y_pred) / y_test)) * 100)
            metrics['r2'].append(r2_score(y_test, y_pred))
        
        return metrics
    
    @staticmethod
    def calculate_forecast_accuracy(
        y_true: np.ndarray,
        y_pred: np.ndarray
    ) -> Dict[str, float]:
        """
        Calcular métricas de acurácia de forecasting.
        
        Args:
            y_true: Valores verdadeiros
            y_pred: Valores preditos
            
        Returns:
            Dicionário com métricas
        """
        metrics = {
            'mae': mean_absolute_error(y_true, y_pred),
            'rmse': np.sqrt(mean_squared_error(y_true, y_pred)),
            'mape': np.mean(np.abs((y_true - y_pred) / y_true)) * 100,
            'r2': r2_score(y_true, y_pred),
            'bias': np.mean(y_pred - y_true),
            'max_error': np.max(np.abs(y_true - y_pred))
        }
        
        return metrics

if __name__ == "__main__":
    # Exemplo de uso
    from datetime import datetime, timedelta
    
    # Gerar dados de exemplo
    dates = pd.date_range(start='2023-01-01', end='2023-12-31', freq='D')
    n_days = len(dates)
    
    # Simular série temporal com tendência e sazonalidade
    trend = np.linspace(50, 100, n_days)
    seasonal = 20 * np.sin(2 * np.pi * np.arange(n_days) / 365)
    noise = np.random.normal(0, 5, n_days)
    
    y = trend + seasonal + noise
    
    # Criar features simples
    X = pd.DataFrame({
        'data': dates,
        'day_of_week': dates.dayofweek,
        'month': dates.month,
        'day_of_year': dates.dayofyear
    })
    
    # Testar modelo
    model = TimeSeriesForecaster(model_type='random_forest')
    
    # Split temporal
    split_idx = int(len(X) * 0.8)
    X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
    y_train, y_test = y[:split_idx], y[split_idx:]
    
    # Treinar
    model.fit(X_train.drop('data', axis=1), y_train)
    
    # Predizer
    y_pred = model.predict(X_test.drop('data', axis=1))
    
    # Avaliar
    validator = ForecastValidator()
    metrics = validator.calculate_forecast_accuracy(y_test, y_pred)
    
    print(f"Métricas do modelo:")
    for metric, value in metrics.items():
        print(f"  {metric}: {value:.2f}")