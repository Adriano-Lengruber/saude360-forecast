"""Utilitários para cálculo de métricas de avaliação de modelos.

Este módulo contém funções para calcular métricas específicas
para os modelos de previsão do Saúde360 Forecast.
"""

import numpy as np
import pandas as pd
from typing import Union, List, Tuple
from sklearn.metrics import precision_score, recall_score


def calculate_mape(y_true: Union[np.ndarray, pd.Series], 
                  y_pred: Union[np.ndarray, pd.Series]) -> float:
    """Calcula Mean Absolute Percentage Error (MAPE).
    
    Args:
        y_true: Valores reais
        y_pred: Valores preditos
        
    Returns:
        MAPE em percentual
    """
    y_true = np.array(y_true)
    y_pred = np.array(y_pred)
    
    # Evitar divisão por zero
    mask = y_true != 0
    if not mask.any():
        return np.inf
    
    return np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100


def calculate_smape(y_true: Union[np.ndarray, pd.Series], 
                   y_pred: Union[np.ndarray, pd.Series]) -> float:
    """Calcula Symmetric Mean Absolute Percentage Error (SMAPE).
    
    Args:
        y_true: Valores reais
        y_pred: Valores preditos
        
    Returns:
        SMAPE em percentual
    """
    y_true = np.array(y_true)
    y_pred = np.array(y_pred)
    
    denominator = (np.abs(y_true) + np.abs(y_pred)) / 2
    
    # Evitar divisão por zero
    mask = denominator != 0
    if not mask.any():
        return 0.0
    
    return np.mean(np.abs(y_true[mask] - y_pred[mask]) / denominator[mask]) * 100


def calculate_wmape(y_true: Union[np.ndarray, pd.Series], 
                   y_pred: Union[np.ndarray, pd.Series]) -> float:
    """Calcula Weighted Mean Absolute Percentage Error (WMAPE).
    
    Args:
        y_true: Valores reais
        y_pred: Valores preditos
        
    Returns:
        WMAPE em percentual
    """
    y_true = np.array(y_true)
    y_pred = np.array(y_pred)
    
    if np.sum(np.abs(y_true)) == 0:
        return np.inf
    
    return np.sum(np.abs(y_true - y_pred)) / np.sum(np.abs(y_true)) * 100


def calculate_precision_at_k(y_true: Union[np.ndarray, pd.Series],
                            y_scores: Union[np.ndarray, pd.Series],
                            k: float) -> float:
    """Calcula precision@k para problemas de classificação.
    
    Args:
        y_true: Labels verdadeiros (0 ou 1)
        y_scores: Scores de probabilidade
        k: Percentil para threshold (0.0 a 1.0)
        
    Returns:
        Precision no percentil k
    """
    y_true = np.array(y_true)
    y_scores = np.array(y_scores)
    
    # Calcular threshold baseado no percentil k
    threshold = np.percentile(y_scores, k * 100)
    
    # Fazer predições baseadas no threshold
    y_pred = (y_scores >= threshold).astype(int)
    
    # Calcular precision
    return precision_score(y_true, y_pred, zero_division=0)


def calculate_recall_at_k(y_true: Union[np.ndarray, pd.Series],
                         y_scores: Union[np.ndarray, pd.Series],
                         k: float) -> float:
    """Calcula recall@k para problemas de classificação.
    
    Args:
        y_true: Labels verdadeiros (0 ou 1)
        y_scores: Scores de probabilidade
        k: Percentil para threshold (0.0 a 1.0)
        
    Returns:
        Recall no percentil k
    """
    y_true = np.array(y_true)
    y_scores = np.array(y_scores)
    
    # Calcular threshold baseado no percentil k
    threshold = np.percentile(y_scores, k * 100)
    
    # Fazer predições baseadas no threshold
    y_pred = (y_scores >= threshold).astype(int)
    
    # Calcular recall
    return recall_score(y_true, y_pred, zero_division=0)


def calculate_forecast_accuracy_metrics(y_true: Union[np.ndarray, pd.Series],
                                      y_pred: Union[np.ndarray, pd.Series]) -> dict:
    """Calcula múltiplas métricas de acurácia para previsões.
    
    Args:
        y_true: Valores reais
        y_pred: Valores preditos
        
    Returns:
        Dicionário com múltiplas métricas
    """
    from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
    
    y_true = np.array(y_true)
    y_pred = np.array(y_pred)
    
    metrics = {
        'mae': mean_absolute_error(y_true, y_pred),
        'rmse': np.sqrt(mean_squared_error(y_true, y_pred)),
        'mape': calculate_mape(y_true, y_pred),
        'smape': calculate_smape(y_true, y_pred),
        'wmape': calculate_wmape(y_true, y_pred),
        'r2': r2_score(y_true, y_pred)
    }
    
    return metrics


def calculate_directional_accuracy(y_true: Union[np.ndarray, pd.Series],
                                 y_pred: Union[np.ndarray, pd.Series]) -> float:
    """Calcula acurácia direcional (se a previsão acertou a direção da mudança).
    
    Args:
        y_true: Valores reais
        y_pred: Valores preditos
        
    Returns:
        Acurácia direcional (0.0 a 1.0)
    """
    y_true = np.array(y_true)
    y_pred = np.array(y_pred)
    
    if len(y_true) < 2:
        return 0.0
    
    # Calcular diferenças (mudanças)
    true_changes = np.diff(y_true)
    pred_changes = np.diff(y_pred)
    
    # Verificar se as direções são iguais
    correct_directions = np.sign(true_changes) == np.sign(pred_changes)
    
    return np.mean(correct_directions)


def calculate_coverage_probability(y_true: Union[np.ndarray, pd.Series],
                                 y_lower: Union[np.ndarray, pd.Series],
                                 y_upper: Union[np.ndarray, pd.Series]) -> float:
    """Calcula probabilidade de cobertura para intervalos de confiança.
    
    Args:
        y_true: Valores reais
        y_lower: Limite inferior do intervalo
        y_upper: Limite superior do intervalo
        
    Returns:
        Probabilidade de cobertura (0.0 a 1.0)
    """
    y_true = np.array(y_true)
    y_lower = np.array(y_lower)
    y_upper = np.array(y_upper)
    
    # Verificar se valores reais estão dentro do intervalo
    within_interval = (y_true >= y_lower) & (y_true <= y_upper)
    
    return np.mean(within_interval)


def calculate_interval_width(y_lower: Union[np.ndarray, pd.Series],
                           y_upper: Union[np.ndarray, pd.Series]) -> float:
    """Calcula largura média dos intervalos de confiança.
    
    Args:
        y_lower: Limite inferior do intervalo
        y_upper: Limite superior do intervalo
        
    Returns:
        Largura média dos intervalos
    """
    y_lower = np.array(y_lower)
    y_upper = np.array(y_upper)
    
    return np.mean(y_upper - y_lower)


def calculate_bias(y_true: Union[np.ndarray, pd.Series],
                  y_pred: Union[np.ndarray, pd.Series]) -> float:
    """Calcula bias (viés) das previsões.
    
    Args:
        y_true: Valores reais
        y_pred: Valores preditos
        
    Returns:
        Bias médio
    """
    y_true = np.array(y_true)
    y_pred = np.array(y_pred)
    
    return np.mean(y_pred - y_true)


def calculate_forecast_skill(y_true: Union[np.ndarray, pd.Series],
                           y_pred: Union[np.ndarray, pd.Series],
                           y_baseline: Union[np.ndarray, pd.Series]) -> float:
    """Calcula skill score comparando com baseline.
    
    Args:
        y_true: Valores reais
        y_pred: Valores preditos pelo modelo
        y_baseline: Previsões baseline (ex: média histórica)
        
    Returns:
        Skill score (valores > 0 indicam melhoria sobre baseline)
    """
    from sklearn.metrics import mean_squared_error
    
    mse_model = mean_squared_error(y_true, y_pred)
    mse_baseline = mean_squared_error(y_true, y_baseline)
    
    if mse_baseline == 0:
        return 1.0 if mse_model == 0 else -np.inf
    
    return 1 - (mse_model / mse_baseline)


def evaluate_time_series_forecast(y_true: pd.Series,
                                y_pred: pd.Series,
                                y_lower: pd.Series = None,
                                y_upper: pd.Series = None,
                                confidence_level: float = 0.95) -> dict:
    """Avaliação completa para previsões de séries temporais.
    
    Args:
        y_true: Valores reais com índice temporal
        y_pred: Valores preditos com índice temporal
        y_lower: Limite inferior do intervalo de confiança
        y_upper: Limite superior do intervalo de confiança
        confidence_level: Nível de confiança esperado
        
    Returns:
        Dicionário com métricas completas
    """
    # Alinhar séries pelo índice
    aligned_data = pd.DataFrame({
        'true': y_true,
        'pred': y_pred
    }).dropna()
    
    if len(aligned_data) == 0:
        return {'error': 'Nenhum dado válido para avaliação'}
    
    y_true_aligned = aligned_data['true']
    y_pred_aligned = aligned_data['pred']
    
    # Métricas básicas
    metrics = calculate_forecast_accuracy_metrics(y_true_aligned, y_pred_aligned)
    
    # Métricas adicionais
    metrics['bias'] = calculate_bias(y_true_aligned, y_pred_aligned)
    metrics['directional_accuracy'] = calculate_directional_accuracy(y_true_aligned, y_pred_aligned)
    
    # Métricas de intervalo de confiança
    if y_lower is not None and y_upper is not None:
        # Alinhar intervalos
        interval_data = pd.DataFrame({
            'true': y_true,
            'lower': y_lower,
            'upper': y_upper
        }).dropna()
        
        if len(interval_data) > 0:
            metrics['coverage_probability'] = calculate_coverage_probability(
                interval_data['true'], interval_data['lower'], interval_data['upper']
            )
            metrics['mean_interval_width'] = calculate_interval_width(
                interval_data['lower'], interval_data['upper']
            )
            metrics['coverage_deviation'] = abs(metrics['coverage_probability'] - confidence_level)
    
    return metrics


def calculate_business_metrics(y_true: Union[np.ndarray, pd.Series],
                             y_pred: Union[np.ndarray, pd.Series],
                             cost_underestimate: float = 1.0,
                             cost_overestimate: float = 0.5) -> dict:
    """Calcula métricas orientadas a negócio.
    
    Args:
        y_true: Valores reais
        y_pred: Valores preditos
        cost_underestimate: Custo de subestimar (ex: falta de medicamento)
        cost_overestimate: Custo de superestimar (ex: excesso de estoque)
        
    Returns:
        Dicionário com métricas de negócio
    """
    y_true = np.array(y_true)
    y_pred = np.array(y_pred)
    
    errors = y_pred - y_true
    underestimates = errors[errors < 0]
    overestimates = errors[errors > 0]
    
    # Custos assimétricos
    total_cost = (np.sum(np.abs(underestimates)) * cost_underestimate + 
                  np.sum(np.abs(overestimates)) * cost_overestimate)
    
    metrics = {
        'total_asymmetric_cost': total_cost,
        'underestimate_frequency': len(underestimates) / len(errors),
        'overestimate_frequency': len(overestimates) / len(errors),
        'mean_underestimate': np.mean(underestimates) if len(underestimates) > 0 else 0,
        'mean_overestimate': np.mean(overestimates) if len(overestimates) > 0 else 0
    }
    
    return metrics