"""Classe base para modelos de Machine Learning.

Este módulo define a interface comum para todos os modelos de ML
do projeto Saúde360 Forecast.
"""

import logging
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional, Union

import pandas as pd
import numpy as np


class BaseMLModel(ABC):
    """Classe base abstrata para modelos de ML.
    
    Define a interface comum que todos os modelos devem implementar,
    incluindo métodos para treinamento, previsão e avaliação.
    """
    
    def __init__(self):
        """Inicializa o modelo base."""
        self.is_trained = False
        self.training_date = None
        self.model_version = "1.0.0"
        self.logger = logging.getLogger(self.__class__.__name__)
        
    @abstractmethod
    def fit(self, *args, **kwargs) -> 'BaseMLModel':
        """Treina o modelo.
        
        Returns:
            Self para method chaining
        """
        pass
    
    @abstractmethod
    def predict(self, *args, **kwargs) -> Union[pd.DataFrame, np.ndarray]:
        """Gera previsões.
        
        Returns:
            Previsões do modelo
        """
        pass
    
    def validate_input(self, df: pd.DataFrame, required_columns: List[str]) -> bool:
        """Valida se o DataFrame de entrada possui as colunas necessárias.
        
        Args:
            df: DataFrame para validação
            required_columns: Lista de colunas obrigatórias
            
        Returns:
            True se válido, False caso contrário
        """
        missing_columns = set(required_columns) - set(df.columns)
        
        if missing_columns:
            self.logger.error(f"Colunas obrigatórias ausentes: {missing_columns}")
            return False
        
        if df.empty:
            self.logger.error("DataFrame está vazio")
            return False
        
        return True
    
    def get_model_info(self) -> Dict[str, Any]:
        """Retorna informações sobre o modelo.
        
        Returns:
            Dicionário com informações do modelo
        """
        return {
            'model_class': self.__class__.__name__,
            'model_version': self.model_version,
            'is_trained': self.is_trained,
            'training_date': self.training_date,
            'parameters': self._get_model_parameters()
        }
    
    def _get_model_parameters(self) -> Dict[str, Any]:
        """Retorna parâmetros específicos do modelo.
        
        Deve ser sobrescrito pelas classes filhas.
        
        Returns:
            Dicionário com parâmetros do modelo
        """
        return {}
    
    def log_training_start(self, dataset_info: Dict[str, Any] = None):
        """Registra início do treinamento.
        
        Args:
            dataset_info: Informações sobre o dataset de treino
        """
        self.logger.info(f"Iniciando treinamento do modelo {self.__class__.__name__}")
        
        if dataset_info:
            self.logger.info(f"Dataset info: {dataset_info}")
    
    def log_training_end(self, metrics: Dict[str, float] = None):
        """Registra fim do treinamento.
        
        Args:
            metrics: Métricas de avaliação do modelo
        """
        self.training_date = datetime.now()
        self.is_trained = True
        
        self.logger.info(f"Treinamento concluído em {self.training_date}")
        
        if metrics:
            self.logger.info(f"Métricas finais: {metrics}")
    
    def check_data_quality(self, df: pd.DataFrame, 
                          target_column: str = None) -> Dict[str, Any]:
        """Verifica qualidade dos dados.
        
        Args:
            df: DataFrame para análise
            target_column: Nome da coluna target (opcional)
            
        Returns:
            Relatório de qualidade dos dados
        """
        quality_report = {
            'total_rows': len(df),
            'total_columns': len(df.columns),
            'missing_values': df.isnull().sum().to_dict(),
            'duplicate_rows': df.duplicated().sum(),
            'data_types': df.dtypes.to_dict()
        }
        
        # Análise específica da coluna target
        if target_column and target_column in df.columns:
            target_series = df[target_column]
            quality_report['target_analysis'] = {
                'missing_values': target_series.isnull().sum(),
                'unique_values': target_series.nunique(),
                'min_value': target_series.min() if pd.api.types.is_numeric_dtype(target_series) else None,
                'max_value': target_series.max() if pd.api.types.is_numeric_dtype(target_series) else None,
                'mean_value': target_series.mean() if pd.api.types.is_numeric_dtype(target_series) else None
            }
        
        # Log warnings para problemas de qualidade
        if quality_report['duplicate_rows'] > 0:
            self.logger.warning(f"Encontradas {quality_report['duplicate_rows']} linhas duplicadas")
        
        missing_pct = (df.isnull().sum() / len(df) * 100)
        high_missing = missing_pct[missing_pct > 20]
        if not high_missing.empty:
            self.logger.warning(f"Colunas com >20% de valores ausentes: {high_missing.to_dict()}")
        
        return quality_report
    
    def preprocess_dates(self, df: pd.DataFrame, 
                        date_columns: List[str]) -> pd.DataFrame:
        """Preprocessa colunas de data.
        
        Args:
            df: DataFrame com colunas de data
            date_columns: Lista de nomes das colunas de data
            
        Returns:
            DataFrame com datas processadas
        """
        df_processed = df.copy()
        
        for col in date_columns:
            if col in df_processed.columns:
                try:
                    df_processed[col] = pd.to_datetime(df_processed[col])
                    self.logger.debug(f"Coluna {col} convertida para datetime")
                except Exception as e:
                    self.logger.error(f"Erro ao converter coluna {col} para datetime: {e}")
        
        return df_processed
    
    def handle_outliers(self, df: pd.DataFrame, 
                       columns: List[str],
                       method: str = 'iqr',
                       factor: float = 1.5) -> pd.DataFrame:
        """Trata outliers nos dados.
        
        Args:
            df: DataFrame com dados
            columns: Colunas para tratamento de outliers
            method: Método para detecção ('iqr', 'zscore')
            factor: Fator multiplicativo para detecção
            
        Returns:
            DataFrame com outliers tratados
        """
        df_processed = df.copy()
        
        for col in columns:
            if col not in df_processed.columns:
                continue
                
            if not pd.api.types.is_numeric_dtype(df_processed[col]):
                continue
            
            if method == 'iqr':
                Q1 = df_processed[col].quantile(0.25)
                Q3 = df_processed[col].quantile(0.75)
                IQR = Q3 - Q1
                
                lower_bound = Q1 - factor * IQR
                upper_bound = Q3 + factor * IQR
                
                # Substituir outliers pelos valores dos limites
                df_processed[col] = df_processed[col].clip(lower_bound, upper_bound)
                
            elif method == 'zscore':
                mean_val = df_processed[col].mean()
                std_val = df_processed[col].std()
                
                z_scores = np.abs((df_processed[col] - mean_val) / std_val)
                outlier_mask = z_scores > factor
                
                # Substituir outliers pela mediana
                median_val = df_processed[col].median()
                df_processed.loc[outlier_mask, col] = median_val
        
        return df_processed
    
    def create_time_features(self, df: pd.DataFrame, 
                           date_column: str) -> pd.DataFrame:
        """Cria features temporais a partir de uma coluna de data.
        
        Args:
            df: DataFrame com coluna de data
            date_column: Nome da coluna de data
            
        Returns:
            DataFrame com features temporais adicionadas
        """
        df_processed = df.copy()
        
        if date_column not in df_processed.columns:
            self.logger.error(f"Coluna {date_column} não encontrada")
            return df_processed
        
        # Garantir que é datetime
        df_processed[date_column] = pd.to_datetime(df_processed[date_column])
        
        # Features básicas
        df_processed[f'{date_column}_year'] = df_processed[date_column].dt.year
        df_processed[f'{date_column}_month'] = df_processed[date_column].dt.month
        df_processed[f'{date_column}_day'] = df_processed[date_column].dt.day
        df_processed[f'{date_column}_dayofweek'] = df_processed[date_column].dt.dayofweek
        df_processed[f'{date_column}_quarter'] = df_processed[date_column].dt.quarter
        
        # Features cíclicas
        df_processed[f'{date_column}_month_sin'] = np.sin(2 * np.pi * df_processed[f'{date_column}_month'] / 12)
        df_processed[f'{date_column}_month_cos'] = np.cos(2 * np.pi * df_processed[f'{date_column}_month'] / 12)
        df_processed[f'{date_column}_dayofweek_sin'] = np.sin(2 * np.pi * df_processed[f'{date_column}_dayofweek'] / 7)
        df_processed[f'{date_column}_dayofweek_cos'] = np.cos(2 * np.pi * df_processed[f'{date_column}_dayofweek'] / 7)
        
        return df_processed
    
    def __str__(self) -> str:
        """Representação string do modelo."""
        return f"{self.__class__.__name__}(version={self.model_version}, trained={self.is_trained})"
    
    def __repr__(self) -> str:
        """Representação detalhada do modelo."""
        return self.__str__()