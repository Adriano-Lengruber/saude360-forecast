"""Modelo de previsão de risco de desabastecimento de medicamentos.

Este módulo implementa modelos de machine learning para prever riscos de
desabastecimento de medicamentos no Sistema Único de Saúde (SUS).
"""

import logging
import warnings
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Union

import lightgbm as lgb
import numpy as np
import pandas as pd
from prophet import Prophet
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, roc_auc_score, precision_recall_curve
from sklearn.model_selection import TimeSeriesSplit
from sklearn.preprocessing import LabelEncoder, StandardScaler

from ..base.base_model import BaseMLModel
from ...utils.metrics import calculate_precision_at_k, calculate_recall_at_k

warnings.filterwarnings('ignore', category=FutureWarning)
logging.getLogger('prophet').setLevel(logging.WARNING)
logging.getLogger('lightgbm').setLevel(logging.WARNING)


class ShortageRiskModel(BaseMLModel):
    """Modelo para previsão de risco de desabastecimento.
    
    Combina análise de tendências de vendas, eventos da ANVISA e
    padrões sazonais para identificar riscos de desabastecimento.
    """
    
    def __init__(self, 
                 model_type: str = 'lightgbm',
                 horizon_weeks: int = 8,
                 risk_threshold: float = 0.7):
        """Inicializa o modelo de risco.
        
        Args:
            model_type: Tipo do modelo ('lightgbm', 'random_forest')
            horizon_weeks: Horizonte de previsão em semanas
            risk_threshold: Threshold para classificação de risco alto
        """
        super().__init__()
        self.model_type = model_type
        self.horizon_weeks = horizon_weeks
        self.risk_threshold = risk_threshold
        
        # Modelos
        self.model = None
        self.scaler = StandardScaler()
        
        # Encoders
        self.label_encoders = {}
        
        # Métricas
        self.metrics = {}
        
        # Logger
        self.logger = logging.getLogger(__name__)
        
    def prepare_features(self, df_vendas: pd.DataFrame, 
                        df_eventos: pd.DataFrame = None) -> pd.DataFrame:
        """Prepara features para o modelo de risco.
        
        Args:
            df_vendas: DataFrame com dados de vendas mensais
            df_eventos: DataFrame com eventos da ANVISA
            
        Returns:
            DataFrame com features preparadas
        """
        df = df_vendas.copy()
        
        # Garantir que data_referencia é datetime
        df['data_referencia'] = pd.to_datetime(df['data_referencia'])
        
        # Features temporais
        df['ano'] = df['data_referencia'].dt.year
        df['mes'] = df['data_referencia'].dt.month
        df['trimestre'] = df['data_referencia'].dt.quarter
        df['semestre'] = (df['mes'] - 1) // 6 + 1
        
        # Features de vendas
        # Tendência de vendas (últimos 3, 6, 12 meses)
        for window in [3, 6, 12]:
            df[f'vendas_trend_{window}m'] = df.groupby(['medicamento_id'])['qtd_vendida'].rolling(window).mean().reset_index(0, drop=True)
            df[f'vendas_std_{window}m'] = df.groupby(['medicamento_id'])['qtd_vendida'].rolling(window).std().reset_index(0, drop=True)
        
        # Variação percentual de vendas
        df['vendas_pct_change_1m'] = df.groupby(['medicamento_id'])['qtd_vendida'].pct_change(1)
        df['vendas_pct_change_3m'] = df.groupby(['medicamento_id'])['qtd_vendida'].pct_change(3)
        df['vendas_pct_change_12m'] = df.groupby(['medicamento_id'])['qtd_vendida'].pct_change(12)
        
        # Volatilidade das vendas
        df['vendas_volatility_6m'] = df.groupby(['medicamento_id'])['vendas_pct_change_1m'].rolling(6).std().reset_index(0, drop=True)
        
        # Sazonalidade
        df['vendas_seasonal_factor'] = df.groupby(['medicamento_id', 'mes'])['qtd_vendida'].transform(
            lambda x: x / x.expanding().mean()
        )
        
        # Features de estoque (baseado em vendas)
        # Assumindo que temos dados de estoque ou podemos estimar
        df['dias_estoque_estimado'] = df['qtd_vendida'] * 30  # Placeholder
        df['cobertura_meses'] = df['dias_estoque_estimado'] / 30
        
        # Features de eventos ANVISA
        if df_eventos is not None:
            df = self._add_anvisa_features(df, df_eventos)
        else:
            # Features padrão se não tiver eventos
            df['eventos_anvisa_30d'] = 0
            df['eventos_anvisa_90d'] = 0
            df['evento_critico_recente'] = 0
        
        # Features de mercado
        # Concentração de fornecedores (simulado)
        df['concentracao_fornecedores'] = np.random.uniform(0.3, 0.9, len(df))  # Placeholder
        
        # Medicamento controlado
        df['is_controlado'] = df['medicamento_id'].str.contains('CONTROLADO', na=False).astype(int)
        
        # Features de demanda
        # Crescimento da demanda
        df['demanda_growth_3m'] = df.groupby(['medicamento_id'])['qtd_vendida'].pct_change(3)
        df['demanda_acceleration'] = df.groupby(['medicamento_id'])['demanda_growth_3m'].diff()
        
        # Encoding de variáveis categóricas
        categorical_cols = ['medicamento_id']
        for col in categorical_cols:
            if col not in self.label_encoders:
                self.label_encoders[col] = LabelEncoder()
                df[f'{col}_encoded'] = self.label_encoders[col].fit_transform(df[col].astype(str))
            else:
                try:
                    df[f'{col}_encoded'] = self.label_encoders[col].transform(df[col].astype(str))
                except ValueError:
                    df[f'{col}_encoded'] = -1
        
        return df
    
    def _add_anvisa_features(self, df: pd.DataFrame, df_eventos: pd.DataFrame) -> pd.DataFrame:
        """Adiciona features baseadas em eventos da ANVISA."""
        df_eventos['data_evento'] = pd.to_datetime(df_eventos['data_evento'])
        
        # Para cada medicamento e data, contar eventos recentes
        for _, row in df.iterrows():
            medicamento_id = row['medicamento_id']
            data_ref = row['data_referencia']
            
            # Eventos nos últimos 30 e 90 dias
            eventos_med = df_eventos[df_eventos['medicamento_id'] == medicamento_id]
            
            eventos_30d = len(eventos_med[
                (eventos_med['data_evento'] >= data_ref - timedelta(days=30)) &
                (eventos_med['data_evento'] <= data_ref)
            ])
            
            eventos_90d = len(eventos_med[
                (eventos_med['data_evento'] >= data_ref - timedelta(days=90)) &
                (eventos_med['data_evento'] <= data_ref)
            ])
            
            # Eventos críticos recentes
            eventos_criticos = eventos_med[
                (eventos_med['tipo_evento'].isin(['RECALL', 'SUSPENSAO', 'INTERDIÇÃO'])) &
                (eventos_med['data_evento'] >= data_ref - timedelta(days=60)) &
                (eventos_med['data_evento'] <= data_ref)
            ]
            
            df.loc[df.index == row.name, 'eventos_anvisa_30d'] = eventos_30d
            df.loc[df.index == row.name, 'eventos_anvisa_90d'] = eventos_90d
            df.loc[df.index == row.name, 'evento_critico_recente'] = len(eventos_criticos)
        
        return df
    
    def create_risk_labels(self, df: pd.DataFrame) -> pd.Series:
        """Cria labels de risco baseado em critérios de negócio.
        
        Args:
            df: DataFrame com features preparadas
            
        Returns:
            Series com labels de risco (0: baixo, 1: alto)
        """
        risk_conditions = [
            # Queda acentuada nas vendas
            (df['vendas_pct_change_3m'] < -0.3),
            
            # Alta volatilidade
            (df['vendas_volatility_6m'] > df['vendas_volatility_6m'].quantile(0.8)),
            
            # Eventos ANVISA críticos
            (df['evento_critico_recente'] > 0),
            
            # Múltiplos eventos ANVISA
            (df['eventos_anvisa_90d'] >= 3),
            
            # Baixa cobertura de estoque
            (df['cobertura_meses'] < 1.5),
            
            # Alta concentração de fornecedores + queda de vendas
            ((df['concentracao_fornecedores'] > 0.7) & (df['vendas_pct_change_1m'] < -0.15))
        ]
        
        # Risco alto se qualquer condição for verdadeira
        risk_labels = pd.Series(0, index=df.index)
        for condition in risk_conditions:
            risk_labels = risk_labels | condition.fillna(False).astype(int)
        
        return risk_labels
    
    def fit(self, df_vendas: pd.DataFrame, df_eventos: pd.DataFrame = None) -> 'ShortageRiskModel':
        """Treina o modelo de risco.
        
        Args:
            df_vendas: DataFrame com dados de vendas
            df_eventos: DataFrame com eventos da ANVISA
            
        Returns:
            Self para method chaining
        """
        self.logger.info(f"Iniciando treinamento do modelo de risco {self.model_type}")
        
        # Preparar features
        df_features = self.prepare_features(df_vendas, df_eventos)
        
        # Criar labels de risco
        risk_labels = self.create_risk_labels(df_features)
        
        # Remover linhas com NaN
        valid_mask = ~(df_features.isnull().any(axis=1) | risk_labels.isnull())
        df_features = df_features[valid_mask]
        risk_labels = risk_labels[valid_mask]
        
        # Split temporal
        split_date = df_features['data_referencia'].quantile(0.8)
        train_mask = df_features['data_referencia'] <= split_date
        
        # Features para modelo
        feature_cols = [col for col in df_features.columns 
                       if col not in ['data_referencia', 'medicamento_id']]
        
        X_train = df_features[train_mask][feature_cols].fillna(0)
        y_train = risk_labels[train_mask]
        X_val = df_features[~train_mask][feature_cols].fillna(0)
        y_val = risk_labels[~train_mask]
        
        # Normalizar features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_val_scaled = self.scaler.transform(X_val)
        
        # Treinar modelo
        if self.model_type == 'lightgbm':
            self.model = lgb.LGBMClassifier(
                objective='binary',
                metric='binary_logloss',
                boosting_type='gbdt',
                num_leaves=31,
                learning_rate=0.05,
                feature_fraction=0.9,
                bagging_fraction=0.8,
                bagging_freq=5,
                verbose=-1,
                random_state=42,
                n_estimators=1000
            )
            
            self.model.fit(
                X_train, y_train,
                eval_set=[(X_val, y_val)],
                callbacks=[lgb.early_stopping(50), lgb.log_evaluation(0)]
            )
            
        elif self.model_type == 'random_forest':
            self.model = RandomForestClassifier(
                n_estimators=200,
                max_depth=10,
                min_samples_split=5,
                min_samples_leaf=2,
                random_state=42,
                n_jobs=-1
            )
            self.model.fit(X_train_scaled, y_train)
        
        # Calcular métricas de validação
        if len(X_val) > 0:
            if self.model_type == 'lightgbm':
                y_pred_proba = self.model.predict_proba(X_val)[:, 1]
            else:
                y_pred_proba = self.model.predict_proba(X_val_scaled)[:, 1]
            
            y_pred = (y_pred_proba >= self.risk_threshold).astype(int)
            
            self.metrics = {
                'auc_roc': roc_auc_score(y_val, y_pred_proba),
                'precision_at_70': calculate_precision_at_k(y_val, y_pred_proba, 0.7),
                'recall_at_70': calculate_recall_at_k(y_val, y_pred_proba, 0.7),
                'classification_report': classification_report(y_val, y_pred, output_dict=True)
            }
            
            self.logger.info(f"AUC-ROC: {self.metrics['auc_roc']:.3f}")
            self.logger.info(f"Precision@70%: {self.metrics['precision_at_70']:.3f}")
            self.logger.info(f"Recall@70%: {self.metrics['recall_at_70']:.3f}")
        
        self.logger.info("Treinamento do modelo de risco concluído")
        return self
    
    def predict_risk(self, df_vendas: pd.DataFrame, 
                    df_eventos: pd.DataFrame = None) -> pd.DataFrame:
        """Prediz risco de desabastecimento.
        
        Args:
            df_vendas: DataFrame com dados de vendas
            df_eventos: DataFrame com eventos da ANVISA
            
        Returns:
            DataFrame com previsões de risco
        """
        if self.model is None:
            raise ValueError("Modelo não foi treinado")
        
        # Preparar features
        df_features = self.prepare_features(df_vendas, df_eventos)
        
        # Features para modelo
        feature_cols = [col for col in df_features.columns 
                       if col not in ['data_referencia', 'medicamento_id']]
        
        X = df_features[feature_cols].fillna(0)
        
        # Normalizar se necessário
        if self.model_type == 'random_forest':
            X = self.scaler.transform(X)
        
        # Fazer previsões
        risk_probabilities = self.model.predict_proba(X)[:, 1]
        risk_predictions = (risk_probabilities >= self.risk_threshold).astype(int)
        
        # Criar DataFrame de resultados
        results = df_features[['data_referencia', 'medicamento_id']].copy()
        results['probabilidade_risco'] = risk_probabilities
        results['risco_alto'] = risk_predictions
        results['nivel_risco'] = pd.cut(
            risk_probabilities,
            bins=[0, 0.3, 0.7, 1.0],
            labels=['BAIXO', 'MÉDIO', 'ALTO']
        )
        results['modelo_nome'] = self.model_type
        results['modelo_versao'] = '1.0.0'
        
        return results
    
    def get_feature_importance(self) -> Dict[str, float]:
        """Retorna importância das features."""
        if self.model is None:
            return {}
        
        if hasattr(self.model, 'feature_importances_'):
            if hasattr(self.model, 'feature_name_'):
                feature_names = self.model.feature_name_
            else:
                feature_names = [f'feature_{i}' for i in range(len(self.model.feature_importances_))]
            
            return dict(zip(feature_names, self.model.feature_importances_))
        
        return {}
    
    def save_model(self, filepath: str):
        """Salva o modelo treinado."""
        import joblib
        
        model_data = {
            'model_type': self.model_type,
            'horizon_weeks': self.horizon_weeks,
            'risk_threshold': self.risk_threshold,
            'model': self.model,
            'scaler': self.scaler,
            'label_encoders': self.label_encoders,
            'metrics': self.metrics
        }
        
        joblib.dump(model_data, filepath)
        self.logger.info(f"Modelo de risco salvo em {filepath}")
    
    @classmethod
    def load_model(cls, filepath: str) -> 'ShortageRiskModel':
        """Carrega modelo salvo."""
        import joblib
        
        model_data = joblib.load(filepath)
        
        model = cls(
            model_type=model_data['model_type'],
            horizon_weeks=model_data['horizon_weeks'],
            risk_threshold=model_data['risk_threshold']
        )
        
        model.model = model_data['model']
        model.scaler = model_data['scaler']
        model.label_encoders = model_data['label_encoders']
        model.metrics = model_data['metrics']
        
        return model