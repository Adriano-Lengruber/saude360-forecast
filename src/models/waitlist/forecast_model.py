"""Modelo de previsão de filas do SUS.

Este módulo implementa modelos de machine learning para prever tempos de espera
nas filas do Sistema Único de Saúde (SUS) por especialidade e município.
"""

import logging
import warnings
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Union

import lightgbm as lgb
import numpy as np
import pandas as pd
from prophet import Prophet
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.model_selection import TimeSeriesSplit
from sklearn.preprocessing import LabelEncoder

from ..base.base_model import BaseMLModel
from ...utils.metrics import calculate_mape, calculate_smape

warnings.filterwarnings('ignore', category=FutureWarning)
logging.getLogger('prophet').setLevel(logging.WARNING)
logging.getLogger('lightgbm').setLevel(logging.WARNING)


class WaitlistForecastModel(BaseMLModel):
    """Modelo ensemble para previsão de filas do SUS.
    
    Combina LightGBM para features estruturadas e Prophet para
    componentes sazonais e tendências temporais.
    """
    
    def __init__(self, 
                 model_type: str = 'ensemble',
                 horizon_weeks: int = 12,
                 confidence_intervals: List[float] = [0.8, 0.95]):
        """Inicializa o modelo de previsão.
        
        Args:
            model_type: Tipo do modelo ('lightgbm', 'prophet', 'ensemble')
            horizon_weeks: Horizonte de previsão em semanas
            confidence_intervals: Intervalos de confiança para previsões
        """
        super().__init__()
        self.model_type = model_type
        self.horizon_weeks = horizon_weeks
        self.confidence_intervals = confidence_intervals
        
        # Modelos
        self.lgb_model = None
        self.prophet_model = None
        self.ensemble_weights = {'lgb': 0.6, 'prophet': 0.4}
        
        # Encoders
        self.label_encoders = {}
        
        # Métricas
        self.metrics = {}
        
        # Logger
        self.logger = logging.getLogger(__name__)
        
    def prepare_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Prepara features para o modelo.
        
        Args:
            df: DataFrame com dados históricos
            
        Returns:
            DataFrame com features preparadas
        """
        df = df.copy()
        
        # Garantir que data_referencia é datetime
        df['data_referencia'] = pd.to_datetime(df['data_referencia'])
        
        # Features temporais
        df['ano'] = df['data_referencia'].dt.year
        df['mes'] = df['data_referencia'].dt.month
        df['dia_semana'] = df['data_referencia'].dt.dayofweek
        df['semana_ano'] = df['data_referencia'].dt.isocalendar().week
        df['trimestre'] = df['data_referencia'].dt.quarter
        
        # Features de lag (valores passados)
        for lag in [7, 14, 30, 90]:
            df[f'tempo_medio_lag_{lag}'] = df.groupby(['municipio_id', 'especialidade_id'])['tempo_medio_dias'].shift(lag)
            df[f'qtd_aguardando_lag_{lag}'] = df.groupby(['municipio_id', 'especialidade_id'])['qtd_aguardando'].shift(lag)
        
        # Features de rolling window
        for window in [7, 14, 30]:
            df[f'tempo_medio_rolling_{window}'] = df.groupby(['municipio_id', 'especialidade_id'])['tempo_medio_dias'].rolling(window).mean().reset_index(0, drop=True)
            df[f'qtd_aguardando_rolling_{window}'] = df.groupby(['municipio_id', 'especialidade_id'])['qtd_aguardando'].rolling(window).mean().reset_index(0, drop=True)
        
        # Features de tendência
        df['tempo_medio_diff_7'] = df.groupby(['municipio_id', 'especialidade_id'])['tempo_medio_dias'].diff(7)
        df['qtd_aguardando_diff_7'] = df.groupby(['municipio_id', 'especialidade_id'])['qtd_aguardando'].diff(7)
        
        # Features de sazonalidade
        df['is_feriado'] = 0  # Placeholder - implementar calendário de feriados
        df['is_inicio_mes'] = (df['data_referencia'].dt.day <= 5).astype(int)
        df['is_fim_mes'] = (df['data_referencia'].dt.day >= 25).astype(int)
        
        # Encoding de variáveis categóricas
        categorical_cols = ['municipio_id', 'especialidade_id']
        for col in categorical_cols:
            if col not in self.label_encoders:
                self.label_encoders[col] = LabelEncoder()
                df[f'{col}_encoded'] = self.label_encoders[col].fit_transform(df[col].astype(str))
            else:
                # Para dados de teste, usar transform apenas
                try:
                    df[f'{col}_encoded'] = self.label_encoders[col].transform(df[col].astype(str))
                except ValueError:
                    # Valores não vistos no treino
                    df[f'{col}_encoded'] = -1
        
        return df
    
    def train_lightgbm(self, X_train: pd.DataFrame, y_train: pd.Series,
                      X_val: pd.DataFrame = None, y_val: pd.Series = None) -> lgb.LGBMRegressor:
        """Treina modelo LightGBM.
        
        Args:
            X_train: Features de treino
            y_train: Target de treino
            X_val: Features de validação
            y_val: Target de validação
            
        Returns:
            Modelo LightGBM treinado
        """
        # Parâmetros otimizados para séries temporais
        params = {
            'objective': 'regression',
            'metric': 'rmse',
            'boosting_type': 'gbdt',
            'num_leaves': 31,
            'learning_rate': 0.05,
            'feature_fraction': 0.9,
            'bagging_fraction': 0.8,
            'bagging_freq': 5,
            'verbose': -1,
            'random_state': 42
        }
        
        model = lgb.LGBMRegressor(**params, n_estimators=1000)
        
        # Treinar com early stopping se tiver validação
        if X_val is not None and y_val is not None:
            model.fit(
                X_train, y_train,
                eval_set=[(X_val, y_val)],
                callbacks=[lgb.early_stopping(50), lgb.log_evaluation(0)]
            )
        else:
            model.fit(X_train, y_train)
        
        return model
    
    def train_prophet(self, df: pd.DataFrame, target_col: str = 'tempo_medio_dias') -> Prophet:
        """Treina modelo Prophet.
        
        Args:
            df: DataFrame com dados históricos
            target_col: Nome da coluna target
            
        Returns:
            Modelo Prophet treinado
        """
        # Preparar dados para Prophet
        prophet_df = df[['data_referencia', target_col]].copy()
        prophet_df.columns = ['ds', 'y']
        prophet_df = prophet_df.dropna()
        
        # Configurar modelo Prophet
        model = Prophet(
            yearly_seasonality=True,
            weekly_seasonality=True,
            daily_seasonality=False,
            seasonality_mode='multiplicative',
            changepoint_prior_scale=0.05,
            seasonality_prior_scale=10.0
        )
        
        # Adicionar sazonalidades customizadas
        model.add_seasonality(name='monthly', period=30.5, fourier_order=5)
        model.add_seasonality(name='quarterly', period=91.25, fourier_order=3)
        
        # Treinar modelo
        model.fit(prophet_df)
        
        return model
    
    def fit(self, df: pd.DataFrame, target_col: str = 'tempo_medio_dias') -> 'WaitlistForecastModel':
        """Treina o modelo de previsão.
        
        Args:
            df: DataFrame com dados históricos
            target_col: Nome da coluna target
            
        Returns:
            Self para method chaining
        """
        self.logger.info(f"Iniciando treinamento do modelo {self.model_type}")
        
        # Preparar features
        df_features = self.prepare_features(df)
        
        # Remover linhas com NaN no target
        df_features = df_features.dropna(subset=[target_col])
        
        # Split temporal para validação
        split_date = df_features['data_referencia'].quantile(0.8)
        train_mask = df_features['data_referencia'] <= split_date
        
        df_train = df_features[train_mask]
        df_val = df_features[~train_mask]
        
        # Features para LightGBM
        feature_cols = [col for col in df_features.columns 
                       if col not in ['data_referencia', target_col, 'municipio_id', 'especialidade_id']]
        
        X_train = df_train[feature_cols].fillna(0)
        y_train = df_train[target_col]
        X_val = df_val[feature_cols].fillna(0)
        y_val = df_val[target_col]
        
        # Treinar modelos baseado no tipo
        if self.model_type in ['lightgbm', 'ensemble']:
            self.logger.info("Treinando modelo LightGBM")
            self.lgb_model = self.train_lightgbm(X_train, y_train, X_val, y_val)
        
        if self.model_type in ['prophet', 'ensemble']:
            self.logger.info("Treinando modelo Prophet")
            self.prophet_model = self.train_prophet(df_train, target_col)
        
        # Calcular métricas de validação
        self._calculate_validation_metrics(df_val, target_col)
        
        self.logger.info("Treinamento concluído")
        return self
    
    def _calculate_validation_metrics(self, df_val: pd.DataFrame, target_col: str):
        """Calcula métricas de validação."""
        if len(df_val) == 0:
            return
        
        y_true = df_val[target_col]
        predictions = self.predict(df_val)
        
        if predictions is not None and len(predictions) > 0:
            y_pred = predictions['p50_semanas'] if isinstance(predictions, pd.DataFrame) else predictions
            
            self.metrics = {
                'mae': mean_absolute_error(y_true, y_pred),
                'rmse': np.sqrt(mean_squared_error(y_true, y_pred)),
                'mape': calculate_mape(y_true, y_pred),
                'smape': calculate_smape(y_true, y_pred)
            }
            
            self.logger.info(f"Métricas de validação: {self.metrics}")
    
    def predict(self, df: pd.DataFrame) -> pd.DataFrame:
        """Gera previsões.
        
        Args:
            df: DataFrame com dados para previsão
            
        Returns:
            DataFrame com previsões e intervalos de confiança
        """
        if self.lgb_model is None and self.prophet_model is None:
            raise ValueError("Modelo não foi treinado")
        
        # Preparar features
        df_features = self.prepare_features(df)
        
        predictions = []
        
        # Agrupar por município e especialidade
        for (municipio_id, especialidade_id), group in df_features.groupby(['municipio_id', 'especialidade_id']):
            group_pred = self._predict_group(group, municipio_id, especialidade_id)
            predictions.append(group_pred)
        
        if predictions:
            return pd.concat(predictions, ignore_index=True)
        else:
            return pd.DataFrame()
    
    def _predict_group(self, df_group: pd.DataFrame, municipio_id: str, especialidade_id: str) -> pd.DataFrame:
        """Gera previsões para um grupo específico."""
        results = []
        
        # Última data disponível
        last_date = df_group['data_referencia'].max()
        
        # Gerar datas futuras
        future_dates = pd.date_range(
            start=last_date + timedelta(days=1),
            periods=self.horizon_weeks * 7,
            freq='D'
        )
        
        # Previsões LightGBM
        lgb_predictions = None
        if self.lgb_model is not None:
            # Usar última observação como base para features futuras
            last_row = df_group.iloc[-1:].copy()
            feature_cols = [col for col in df_group.columns 
                           if col not in ['data_referencia', 'tempo_medio_dias', 'municipio_id', 'especialidade_id']]
            
            X_pred = last_row[feature_cols].fillna(0)
            lgb_pred = self.lgb_model.predict(X_pred)[0]
            lgb_predictions = np.full(len(future_dates), lgb_pred)
        
        # Previsões Prophet
        prophet_predictions = None
        if self.prophet_model is not None:
            future_df = pd.DataFrame({'ds': future_dates})
            prophet_forecast = self.prophet_model.predict(future_df)
            prophet_predictions = prophet_forecast['yhat'].values
        
        # Combinar previsões (ensemble)
        if self.model_type == 'ensemble' and lgb_predictions is not None and prophet_predictions is not None:
            final_predictions = (self.ensemble_weights['lgb'] * lgb_predictions + 
                               self.ensemble_weights['prophet'] * prophet_predictions)
        elif lgb_predictions is not None:
            final_predictions = lgb_predictions
        elif prophet_predictions is not None:
            final_predictions = prophet_predictions
        else:
            final_predictions = np.zeros(len(future_dates))
        
        # Agrupar por semana
        future_df = pd.DataFrame({
            'data': future_dates,
            'prediction': final_predictions
        })
        future_df['semana'] = future_df['data'].dt.to_period('W').dt.start_time
        
        weekly_pred = future_df.groupby('semana')['prediction'].mean().reset_index()
        
        # Calcular intervalos de confiança (simplificado)
        std_pred = np.std(final_predictions) if len(final_predictions) > 1 else 0.1
        
        for _, row in weekly_pred.iterrows():
            pred_mean = row['prediction']
            
            # Intervalos de confiança baseados em distribuição normal
            ci_80_lower = pred_mean - 1.28 * std_pred
            ci_80_upper = pred_mean + 1.28 * std_pred
            ci_95_lower = pred_mean - 1.96 * std_pred
            ci_95_upper = pred_mean + 1.96 * std_pred
            
            results.append({
                'semana_referencia': row['semana'],
                'municipio_id': municipio_id,
                'especialidade_id': especialidade_id,
                'p50_semanas': max(0, pred_mean),  # Não pode ser negativo
                'p80_min': max(0, ci_80_lower),
                'p80_max': ci_80_upper,
                'p95_min': max(0, ci_95_lower),
                'p95_max': ci_95_upper,
                'modelo_nome': self.model_type,
                'modelo_versao': '1.0.0'
            })
        
        return pd.DataFrame(results)
    
    def get_feature_importance(self) -> Dict[str, float]:
        """Retorna importância das features do modelo LightGBM."""
        if self.lgb_model is None:
            return {}
        
        feature_names = self.lgb_model.feature_name_
        importance_scores = self.lgb_model.feature_importances_
        
        return dict(zip(feature_names, importance_scores))
    
    def save_model(self, filepath: str):
        """Salva o modelo treinado."""
        import joblib
        
        model_data = {
            'model_type': self.model_type,
            'horizon_weeks': self.horizon_weeks,
            'confidence_intervals': self.confidence_intervals,
            'lgb_model': self.lgb_model,
            'prophet_model': self.prophet_model,
            'label_encoders': self.label_encoders,
            'ensemble_weights': self.ensemble_weights,
            'metrics': self.metrics
        }
        
        joblib.dump(model_data, filepath)
        self.logger.info(f"Modelo salvo em {filepath}")
    
    @classmethod
    def load_model(cls, filepath: str) -> 'WaitlistForecastModel':
        """Carrega modelo salvo."""
        import joblib
        
        model_data = joblib.load(filepath)
        
        model = cls(
            model_type=model_data['model_type'],
            horizon_weeks=model_data['horizon_weeks'],
            confidence_intervals=model_data['confidence_intervals']
        )
        
        model.lgb_model = model_data['lgb_model']
        model.prophet_model = model_data['prophet_model']
        model.label_encoders = model_data['label_encoders']
        model.ensemble_weights = model_data['ensemble_weights']
        model.metrics = model_data['metrics']
        
        return model