"""Router para endpoints de risco de desabastecimento de medicamentos.

Este módulo contém os endpoints para avaliar e prever riscos de
desabastecimento de medicamentos no Sistema Único de Saúde.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from fastapi import APIRouter, HTTPException, Depends, Query, status
from pydantic import BaseModel, Field, validator
import pandas as pd

from ..database import get_database
from ...models.shortage.risk_model import ShortageRiskModel

logger = logging.getLogger(__name__)
router = APIRouter()


class ShortageRiskRequest(BaseModel):
    """Modelo de requisição para análise de risco de desabastecimento."""
    medicamento_id: str = Field(..., description="ID do medicamento")
    horizonte_semanas: int = Field(8, ge=1, le=26, description="Horizonte de análise em semanas")
    incluir_detalhes: bool = Field(True, description="Incluir detalhes dos fatores de risco")
    
    @validator('medicamento_id')
    def validate_medicamento(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError('ID do medicamento é obrigatório')
        return v.strip().upper()


class RiskFactor(BaseModel):
    """Fator de risco individual."""
    fator: str
    impacto: float = Field(..., ge=0, le=1)
    descricao: str
    criticidade: str = Field(..., pattern="^(BAIXA|MÉDIA|ALTA)$")


class ShortageRiskResponse(BaseModel):
    """Modelo de resposta para análise de risco."""
    medicamento_id: str
    nome_medicamento: str
    probabilidade_risco: float = Field(..., ge=0, le=1)
    nivel_risco: str = Field(..., pattern="^(BAIXO|MÉDIO|ALTO)$")
    fatores_risco: Optional[List[RiskFactor]] = None
    recomendacoes: List[str]
    metadata: Dict
    
    class Config:
        schema_extra = {
            "example": {
                "medicamento_id": "MED_INSULINA_REGULAR",
                "nome_medicamento": "Insulina Humana Regular",
                "probabilidade_risco": 0.75,
                "nivel_risco": "ALTO",
                "fatores_risco": [
                    {
                        "fator": "queda_vendas",
                        "impacto": 0.6,
                        "descricao": "Redução de 40% nas vendas nos últimos 3 meses",
                        "criticidade": "ALTA"
                    }
                ],
                "recomendacoes": [
                    "Monitorar estoque com frequência semanal",
                    "Contatar fornecedores alternativos"
                ],
                "metadata": {
                    "modelo_nome": "lightgbm",
                    "modelo_versao": "1.0.0",
                    "data_analise": "2024-01-01T10:00:00"
                }
            }
        }


class BatchRiskRequest(BaseModel):
    """Modelo para análise de risco em lote."""
    medicamentos: List[str] = Field(..., max_items=100)
    horizonte_semanas: int = Field(8, ge=1, le=26)
    incluir_detalhes: bool = Field(False, description="Detalhes desabilitados por padrão em lote")
    
    @validator('medicamentos')
    def validate_medicamentos(cls, v):
        if not v:
            raise ValueError('Lista de medicamentos não pode estar vazia')
        return [med.strip().upper() for med in v]


@router.post("/risk", response_model=ShortageRiskResponse)
async def analyze_shortage_risk(
    request: ShortageRiskRequest,
    model: ShortageRiskModel = Depends(),
    db = Depends(get_database)
):
    """Analisa risco de desabastecimento para um medicamento específico.
    
    Avalia múltiplos fatores como tendências de vendas, eventos regulatórios,
    sazonalidade e concentração de fornecedores para determinar o risco.
    """
    try:
        logger.info(f"Analisando risco de desabastecimento para {request.medicamento_id}")
        
        # Buscar dados de vendas e eventos
        vendas_data = await _get_sales_data(db, request.medicamento_id)
        eventos_data = await _get_anvisa_events(db, request.medicamento_id)
        
        if vendas_data.empty:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Dados de vendas não encontrados para {request.medicamento_id}"
            )
        
        # Gerar análise de risco
        risk_analysis = model.predict_risk(vendas_data, eventos_data)
        
        if risk_analysis.empty:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Não foi possível gerar análise de risco"
            )
        
        # Pegar resultado mais recente
        latest_analysis = risk_analysis.iloc[-1]
        
        # Buscar informações do medicamento
        med_info = await _get_medication_info(db, request.medicamento_id)
        
        # Gerar fatores de risco detalhados
        fatores_risco = None
        if request.incluir_detalhes:
            fatores_risco = await _generate_risk_factors(
                vendas_data, eventos_data, latest_analysis
            )
        
        # Gerar recomendações
        recomendacoes = _generate_recommendations(
            latest_analysis['nivel_risco'], 
            latest_analysis['probabilidade_risco']
        )
        
        # Metadata
        metadata = {
            "modelo_nome": latest_analysis['modelo_nome'],
            "modelo_versao": latest_analysis['modelo_versao'],
            "data_analise": datetime.now().isoformat(),
            "periodo_analise": {
                "inicio": vendas_data['data_referencia'].min().strftime('%Y-%m-%d'),
                "fim": vendas_data['data_referencia'].max().strftime('%Y-%m-%d')
            }
        }
        
        return ShortageRiskResponse(
            medicamento_id=request.medicamento_id,
            nome_medicamento=med_info['nome'],
            probabilidade_risco=round(latest_analysis['probabilidade_risco'], 3),
            nivel_risco=latest_analysis['nivel_risco'],
            fatores_risco=fatores_risco,
            recomendacoes=recomendacoes,
            metadata=metadata
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro na análise de risco: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno na análise de risco"
        )


@router.post("/risk/batch", response_model=List[ShortageRiskResponse])
async def analyze_shortage_risk_batch(
    request: BatchRiskRequest,
    model: ShortageRiskModel = Depends(),
    db = Depends(get_database)
):
    """Analisa risco de desabastecimento para múltiplos medicamentos.
    
    Processa até 100 medicamentos simultaneamente para análise
    eficiente de riscos em larga escala.
    """
    try:
        logger.info(f"Analisando risco em lote para {len(request.medicamentos)} medicamentos")
        
        responses = []
        errors = []
        
        for i, medicamento_id in enumerate(request.medicamentos):
            try:
                # Criar requisição individual
                individual_request = ShortageRiskRequest(
                    medicamento_id=medicamento_id,
                    horizonte_semanas=request.horizonte_semanas,
                    incluir_detalhes=request.incluir_detalhes
                )
                
                # Reutilizar lógica do endpoint individual
                response = await analyze_shortage_risk(individual_request, model, db)
                responses.append(response)
                
            except Exception as e:
                logger.warning(f"Erro na análise do medicamento {medicamento_id}: {e}")
                errors.append({
                    "index": i,
                    "medicamento_id": medicamento_id,
                    "error": str(e)
                })
        
        if not responses and errors:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Nenhuma análise pôde ser realizada. Erros: {errors}"
            )
        
        if errors:
            logger.warning(f"Lote processado com {len(errors)} erros: {errors}")
        
        return responses
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro no processamento em lote: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno no processamento em lote"
        )


@router.get("/medications")
async def get_available_medications(
    categoria: Optional[str] = Query(None, description="Filtrar por categoria"),
    controlado: Optional[bool] = Query(None, description="Filtrar medicamentos controlados"),
    db = Depends(get_database)
):
    """Lista medicamentos disponíveis para análise de risco.
    
    Retorna medicamentos que possuem dados históricos suficientes
    para análise confiável de risco de desabastecimento.
    """
    try:
        # Simular dados para desenvolvimento
        medicamentos = [
            {
                "medicamento_id": "MED_INSULINA_REGULAR",
                "nome": "Insulina Humana Regular",
                "categoria": "HORMÔNIO",
                "controlado": True,
                "risco_atual": "ALTO",
                "probabilidade_risco": 0.75
            },
            {
                "medicamento_id": "MED_METFORMINA_500MG",
                "nome": "Metformina 500mg",
                "categoria": "ANTIDIABÉTICO",
                "controlado": False,
                "risco_atual": "BAIXO",
                "probabilidade_risco": 0.15
            },
            {
                "medicamento_id": "MED_CAPTOPRIL_25MG",
                "nome": "Captopril 25mg",
                "categoria": "ANTI-HIPERTENSIVO",
                "controlado": False,
                "risco_atual": "MÉDIO",
                "probabilidade_risco": 0.45
            },
            {
                "medicamento_id": "MED_MORFINA_10MG",
                "nome": "Morfina 10mg",
                "categoria": "ANALGÉSICO",
                "controlado": True,
                "risco_atual": "ALTO",
                "probabilidade_risco": 0.82
            }
        ]
        
        # Aplicar filtros
        if categoria:
            medicamentos = [m for m in medicamentos if m['categoria'] == categoria.upper()]
        
        if controlado is not None:
            medicamentos = [m for m in medicamentos if m['controlado'] == controlado]
        
        return {
            "medicamentos": medicamentos,
            "total": len(medicamentos),
            "filtros": {
                "categoria": categoria,
                "controlado": controlado
            }
        }
        
    except Exception as e:
        logger.error(f"Erro ao buscar medicamentos: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro ao buscar medicamentos disponíveis"
        )


@router.get("/alerts")
async def get_shortage_alerts(
    nivel_minimo: str = Query("MÉDIO", pattern="^(BAIXO|MÉDIO|ALTO)$"),
    limit: int = Query(50, ge=1, le=200),
    db = Depends(get_database)
):
    """Retorna alertas ativos de risco de desabastecimento.
    
    Lista medicamentos com risco igual ou superior ao nível especificado,
    ordenados por probabilidade de risco decrescente.
    """
    try:
        # Simular alertas para desenvolvimento
        alertas = [
            {
                "medicamento_id": "MED_MORFINA_10MG",
                "nome_medicamento": "Morfina 10mg",
                "nivel_risco": "ALTO",
                "probabilidade_risco": 0.82,
                "data_deteccao": "2024-01-01T08:00:00",
                "fatores_principais": ["eventos_anvisa", "concentracao_fornecedores"]
            },
            {
                "medicamento_id": "MED_INSULINA_REGULAR",
                "nome_medicamento": "Insulina Humana Regular",
                "nivel_risco": "ALTO",
                "probabilidade_risco": 0.75,
                "data_deteccao": "2024-01-01T09:15:00",
                "fatores_principais": ["queda_vendas", "sazonalidade"]
            },
            {
                "medicamento_id": "MED_CAPTOPRIL_25MG",
                "nome_medicamento": "Captopril 25mg",
                "nivel_risco": "MÉDIO",
                "probabilidade_risco": 0.45,
                "data_deteccao": "2024-01-01T10:30:00",
                "fatores_principais": ["volatilidade_vendas"]
            }
        ]
        
        # Filtrar por nível mínimo
        nivel_ordem = {"BAIXO": 1, "MÉDIO": 2, "ALTO": 3}
        nivel_min_num = nivel_ordem[nivel_minimo]
        
        alertas_filtrados = [
            alerta for alerta in alertas 
            if nivel_ordem[alerta['nivel_risco']] >= nivel_min_num
        ]
        
        # Ordenar por probabilidade decrescente e limitar
        alertas_filtrados.sort(key=lambda x: x['probabilidade_risco'], reverse=True)
        alertas_filtrados = alertas_filtrados[:limit]
        
        return {
            "alertas": alertas_filtrados,
            "total": len(alertas_filtrados),
            "filtros": {"nivel_minimo": nivel_minimo},
            "resumo": {
                "alto_risco": len([a for a in alertas_filtrados if a['nivel_risco'] == 'ALTO']),
                "medio_risco": len([a for a in alertas_filtrados if a['nivel_risco'] == 'MÉDIO']),
                "baixo_risco": len([a for a in alertas_filtrados if a['nivel_risco'] == 'BAIXO'])
            }
        }
        
    except Exception as e:
        logger.error(f"Erro ao buscar alertas: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro ao buscar alertas de desabastecimento"
        )


# Funções auxiliares
async def _get_sales_data(db, medicamento_id: str) -> pd.DataFrame:
    """Busca dados históricos de vendas."""
    import numpy as np
    
    # Simular dados de vendas para desenvolvimento
    dates = pd.date_range(start='2022-01-01', end='2024-01-01', freq='M')
    
    # Simular padrão de vendas com tendência e sazonalidade
    base_sales = 1000
    trend = np.linspace(0, -200, len(dates))  # Tendência de queda
    seasonal = 100 * np.sin(2 * np.pi * np.arange(len(dates)) / 12)  # Sazonalidade
    noise = np.random.normal(0, 50, len(dates))
    
    sales = base_sales + trend + seasonal + noise
    sales = np.maximum(sales, 100)  # Mínimo 100 unidades
    
    df = pd.DataFrame({
        'data_referencia': dates,
        'medicamento_id': medicamento_id,
        'qtd_vendida': sales
    })
    
    return df


async def _get_anvisa_events(db, medicamento_id: str) -> pd.DataFrame:
    """Busca eventos da ANVISA relacionados ao medicamento."""
    # Simular alguns eventos para desenvolvimento
    if 'MORFINA' in medicamento_id:
        events = [
            {
                'data_evento': '2023-11-15',
                'medicamento_id': medicamento_id,
                'tipo_evento': 'RECALL',
                'descricao': 'Recall voluntário por problemas de qualidade'
            }
        ]
    else:
        events = []
    
    return pd.DataFrame(events)


async def _get_medication_info(db, medicamento_id: str) -> Dict:
    """Busca informações básicas do medicamento."""
    # Simular informações para desenvolvimento
    med_names = {
        'MED_INSULINA_REGULAR': 'Insulina Humana Regular',
        'MED_METFORMINA_500MG': 'Metformina 500mg',
        'MED_CAPTOPRIL_25MG': 'Captopril 25mg',
        'MED_MORFINA_10MG': 'Morfina 10mg'
    }
    
    return {
        'nome': med_names.get(medicamento_id, 'Medicamento Desconhecido'),
        'categoria': 'MEDICAMENTO',
        'controlado': 'CONTROLADO' in medicamento_id or 'MORFINA' in medicamento_id
    }


async def _generate_risk_factors(vendas_data: pd.DataFrame, 
                               eventos_data: pd.DataFrame,
                               analysis: pd.Series) -> List[RiskFactor]:
    """Gera fatores de risco detalhados."""
    factors = []
    
    # Analisar tendência de vendas
    recent_sales = vendas_data.tail(6)['qtd_vendida']
    older_sales = vendas_data.head(6)['qtd_vendida']
    
    if recent_sales.mean() < older_sales.mean() * 0.8:
        factors.append(RiskFactor(
            fator="queda_vendas",
            impacto=0.6,
            descricao=f"Redução de {((1 - recent_sales.mean()/older_sales.mean()) * 100):.0f}% nas vendas recentes",
            criticidade="ALTA"
        ))
    
    # Analisar eventos ANVISA
    if not eventos_data.empty:
        factors.append(RiskFactor(
            fator="eventos_anvisa",
            impacto=0.8,
            descricao=f"{len(eventos_data)} evento(s) regulatório(s) recente(s)",
            criticidade="ALTA"
        ))
    
    # Volatilidade
    volatility = vendas_data['qtd_vendida'].std() / vendas_data['qtd_vendida'].mean()
    if volatility > 0.3:
        factors.append(RiskFactor(
            fator="volatilidade_vendas",
            impacto=0.4,
            descricao=f"Alta volatilidade nas vendas (CV: {volatility:.2f})",
            criticidade="MÉDIA"
        ))
    
    return factors


def _generate_recommendations(nivel_risco: str, probabilidade: float) -> List[str]:
    """Gera recomendações baseadas no nível de risco."""
    recommendations = []
    
    if nivel_risco == "ALTO":
        recommendations.extend([
            "Monitorar estoque diariamente",
            "Contatar fornecedores alternativos imediatamente",
            "Considerar compra de emergência",
            "Notificar gestores de saúde pública"
        ])
    elif nivel_risco == "MÉDIO":
        recommendations.extend([
            "Monitorar estoque semanalmente",
            "Revisar contratos com fornecedores",
            "Avaliar demanda histórica"
        ])
    else:
        recommendations.extend([
            "Manter monitoramento mensal",
            "Revisar periodicamente"
        ])
    
    return recommendations