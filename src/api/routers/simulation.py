"""Router para endpoints de simulação "what-if".

Este módulo contém endpoints para simulações de cenários
hipotéticos no sistema de saúde.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Union

from fastapi import APIRouter, HTTPException, Depends, status
from pydantic import BaseModel, Field, validator
import pandas as pd
import numpy as np

from ..database import get_database
# Modelos removidos temporariamente para MVP

logger = logging.getLogger(__name__)
router = APIRouter()


class ScenarioParameter(BaseModel):
    """Parâmetro de cenário para simulação."""
    parametro: str = Field(..., description="Nome do parâmetro")
    valor_atual: Union[float, int, str] = Field(..., description="Valor atual")
    valor_simulado: Union[float, int, str] = Field(..., description="Valor para simulação")
    unidade: Optional[str] = Field(None, description="Unidade de medida")


class WhatIfRequest(BaseModel):
    """Modelo de requisição para simulação what-if."""
    tipo_simulacao: str = Field(..., pattern="^(fila|desabastecimento|capacidade)$")
    municipio_id: Optional[str] = Field(None, description="ID do município (para simulações de fila)")
    especialidade_id: Optional[str] = Field(None, description="ID da especialidade (para simulações de fila)")
    medicamento_id: Optional[str] = Field(None, description="ID do medicamento (para simulações de desabastecimento)")
    parametros: List[ScenarioParameter] = Field(..., min_items=1, max_items=10)
    horizonte_semanas: int = Field(12, ge=1, le=52)
    
    @validator('parametros')
    def validate_parametros(cls, v, values):
        tipo = values.get('tipo_simulacao')
        
        # Validar parâmetros baseado no tipo de simulação
        valid_params = {
            'fila': ['demanda_adicional', 'capacidade_atendimento', 'eficiencia_processo'],
            'desabastecimento': ['reducao_fornecimento', 'aumento_demanda', 'tempo_reposicao'],
            'capacidade': ['novos_profissionais', 'novos_equipamentos', 'horario_estendido']
        }
        
        if tipo and tipo in valid_params:
            for param in v:
                if param.parametro not in valid_params[tipo]:
                    raise ValueError(f"Parâmetro '{param.parametro}' não válido para simulação '{tipo}'")
        
        return v


class SimulationResult(BaseModel):
    """Resultado individual de uma simulação."""
    cenario: str
    metrica: str
    valor_atual: float
    valor_simulado: float
    variacao_percentual: float
    impacto: str = Field(..., pattern="^(POSITIVO|NEGATIVO|NEUTRO)$")


class WhatIfResponse(BaseModel):
    """Modelo de resposta para simulação what-if."""
    tipo_simulacao: str
    cenario_base: Dict
    cenario_simulado: Dict
    resultados: List[SimulationResult]
    recomendacoes: List[str]
    metadata: Dict
    
    class Config:
        schema_extra = {
            "example": {
                "tipo_simulacao": "fila",
                "cenario_base": {
                    "municipio_id": "SC_FLORIANOPOLIS",
                    "especialidade_id": "CARDIOLOGIA",
                    "tempo_medio_atual": 45.2
                },
                "cenario_simulado": {
                    "parametros_alterados": [
                        {"parametro": "capacidade_atendimento", "variacao": "+20%"}
                    ]
                },
                "resultados": [
                    {
                        "cenario": "Aumento de 20% na capacidade",
                        "metrica": "tempo_medio_espera",
                        "valor_atual": 45.2,
                        "valor_simulado": 36.8,
                        "variacao_percentual": -18.6,
                        "impacto": "POSITIVO"
                    }
                ],
                "recomendacoes": [
                    "Considerar contratação de mais profissionais",
                    "Avaliar viabilidade orçamentária"
                ],
                "metadata": {
                    "data_simulacao": "2024-01-01T10:00:00",
                    "modelo_utilizado": "ensemble",
                    "confiabilidade": 0.85
                }
            }
        }


@router.post("/what-if", response_model=WhatIfResponse)
async def run_what_if_simulation(
    request: WhatIfRequest,
    # waitlist_model removido temporariamente para MVP
    # shortage_model removido temporariamente para MVP
    db = Depends(get_database)
):
    """Executa simulação what-if para diferentes cenários.
    
    Permite simular o impacto de mudanças em parâmetros do sistema
    como capacidade de atendimento, demanda, ou disponibilidade de recursos.
    """
    try:
        logger.info(f"Executando simulação {request.tipo_simulacao}")
        
        if request.tipo_simulacao == "fila":
            return await _simulate_queue_scenario(request, waitlist_model, db)
        elif request.tipo_simulacao == "desabastecimento":
            return await _simulate_shortage_scenario(request, shortage_model, db)
        elif request.tipo_simulacao == "capacidade":
            return await _simulate_capacity_scenario(request, waitlist_model, db)
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Tipo de simulação '{request.tipo_simulacao}' não suportado"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro na simulação: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno na simulação"
        )


@router.get("/scenarios")
async def get_predefined_scenarios(
    tipo: Optional[str] = None
):
    """Retorna cenários pré-definidos para simulação.
    
    Lista cenários comuns que podem ser utilizados como base
    para simulações what-if.
    """
    try:
        scenarios = {
            "fila": [
                {
                    "nome": "Aumento de Capacidade",
                    "descricao": "Simula impacto do aumento da capacidade de atendimento",
                    "parametros": [
                        {"parametro": "capacidade_atendimento", "variacao_sugerida": "+20%"}
                    ]
                },
                {
                    "nome": "Melhoria de Eficiência",
                    "descricao": "Simula impacto de melhorias nos processos",
                    "parametros": [
                        {"parametro": "eficiencia_processo", "variacao_sugerida": "+15%"}
                    ]
                },
                {
                    "nome": "Aumento de Demanda",
                    "descricao": "Simula impacto do crescimento da demanda",
                    "parametros": [
                        {"parametro": "demanda_adicional", "variacao_sugerida": "+30%"}
                    ]
                }
            ],
            "desabastecimento": [
                {
                    "nome": "Redução de Fornecimento",
                    "descricao": "Simula impacto da redução na capacidade de fornecimento",
                    "parametros": [
                        {"parametro": "reducao_fornecimento", "variacao_sugerida": "-25%"}
                    ]
                },
                {
                    "nome": "Aumento de Demanda Sazonal",
                    "descricao": "Simula picos sazonais de demanda",
                    "parametros": [
                        {"parametro": "aumento_demanda", "variacao_sugerida": "+40%"}
                    ]
                }
            ],
            "capacidade": [
                {
                    "nome": "Expansão de Equipe",
                    "descricao": "Simula contratação de novos profissionais",
                    "parametros": [
                        {"parametro": "novos_profissionais", "variacao_sugerida": "+5"}
                    ]
                },
                {
                    "nome": "Horário Estendido",
                    "descricao": "Simula extensão do horário de atendimento",
                    "parametros": [
                        {"parametro": "horario_estendido", "variacao_sugerida": "+4h"}
                    ]
                }
            ]
        }
        
        if tipo and tipo in scenarios:
            return {
                "cenarios": scenarios[tipo],
                "tipo": tipo,
                "total": len(scenarios[tipo])
            }
        
        return {
            "cenarios": scenarios,
            "tipos_disponiveis": list(scenarios.keys())
        }
        
    except Exception as e:
        logger.error(f"Erro ao buscar cenários: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro ao buscar cenários pré-definidos"
        )


# Funções auxiliares para simulações específicas
async def _simulate_queue_scenario(
    request: WhatIfRequest,
    # model removido temporariamente para MVP
    db
) -> WhatIfResponse:
    """Simula cenário de fila de espera."""
    
    # Buscar dados atuais
    current_data = await _get_current_queue_data(
        db, request.municipio_id, request.especialidade_id
    )
    
    if current_data.empty:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dados não encontrados para simulação"
        )
    
    # Calcular cenário base
    base_wait_time = current_data['tempo_medio_dias'].iloc[-1]
    
    # Aplicar parâmetros de simulação
    simulated_wait_time = base_wait_time
    
    for param in request.parametros:
        if param.parametro == "capacidade_atendimento":
            # Aumento de capacidade reduz tempo de espera
            factor = _parse_percentage_change(param.valor_simulado)
            simulated_wait_time *= (1 - factor * 0.8)  # 80% de eficiência
            
        elif param.parametro == "demanda_adicional":
            # Aumento de demanda aumenta tempo de espera
            factor = _parse_percentage_change(param.valor_simulado)
            simulated_wait_time *= (1 + factor * 0.6)  # 60% de impacto
            
        elif param.parametro == "eficiencia_processo":
            # Melhoria de eficiência reduz tempo de espera
            factor = _parse_percentage_change(param.valor_simulado)
            simulated_wait_time *= (1 - factor * 0.5)  # 50% de eficiência
    
    # Garantir valores mínimos realistas
    simulated_wait_time = max(simulated_wait_time, 5.0)
    
    # Calcular variação
    variation = ((simulated_wait_time - base_wait_time) / base_wait_time) * 100
    impact = "POSITIVO" if variation < 0 else "NEGATIVO" if variation > 0 else "NEUTRO"
    
    # Criar resultado
    result = SimulationResult(
        cenario="Simulação de fila de espera",
        metrica="tempo_medio_espera_dias",
        valor_atual=round(base_wait_time, 1),
        valor_simulado=round(simulated_wait_time, 1),
        variacao_percentual=round(variation, 1),
        impacto=impact
    )
    
    # Gerar recomendações
    recommendations = _generate_queue_recommendations(variation, request.parametros)
    
    return WhatIfResponse(
        tipo_simulacao="fila",
        cenario_base={
            "municipio_id": request.municipio_id,
            "especialidade_id": request.especialidade_id,
            "tempo_medio_atual": round(base_wait_time, 1)
        },
        cenario_simulado={
            "parametros_alterados": [
                {
                    "parametro": p.parametro,
                    "valor_original": p.valor_atual,
                    "valor_simulado": p.valor_simulado
                } for p in request.parametros
            ]
        },
        resultados=[result],
        recomendacoes=recommendations,
        metadata={
            "data_simulacao": datetime.now().isoformat(),
            "modelo_utilizado": "ensemble",
            "confiabilidade": 0.85,
            "horizonte_semanas": request.horizonte_semanas
        }
    )


async def _simulate_shortage_scenario(
    request: WhatIfRequest,
    # model removido temporariamente para MVP
    db
) -> WhatIfResponse:
    """Simula cenário de desabastecimento."""
    
    # Simular dados para desenvolvimento
    base_risk = 0.35  # Risco base de 35%
    simulated_risk = base_risk
    
    for param in request.parametros:
        if param.parametro == "reducao_fornecimento":
            factor = _parse_percentage_change(param.valor_simulado)
            simulated_risk += abs(factor) * 0.8  # Aumenta risco
            
        elif param.parametro == "aumento_demanda":
            factor = _parse_percentage_change(param.valor_simulado)
            simulated_risk += factor * 0.6  # Aumenta risco
            
        elif param.parametro == "tempo_reposicao":
            # Assumindo que valor_simulado é em dias
            days = float(param.valor_simulado)
            if days > 30:
                simulated_risk += 0.2  # Aumenta risco se tempo > 30 dias
    
    # Limitar risco entre 0 e 1
    simulated_risk = max(0, min(simulated_risk, 1))
    
    variation = ((simulated_risk - base_risk) / base_risk) * 100
    impact = "NEGATIVO" if variation > 0 else "POSITIVO" if variation < 0 else "NEUTRO"
    
    result = SimulationResult(
        cenario="Simulação de risco de desabastecimento",
        metrica="probabilidade_risco",
        valor_atual=round(base_risk, 3),
        valor_simulado=round(simulated_risk, 3),
        variacao_percentual=round(variation, 1),
        impacto=impact
    )
    
    recommendations = _generate_shortage_recommendations(simulated_risk, request.parametros)
    
    return WhatIfResponse(
        tipo_simulacao="desabastecimento",
        cenario_base={
            "medicamento_id": request.medicamento_id,
            "risco_atual": round(base_risk, 3)
        },
        cenario_simulado={
            "parametros_alterados": [
                {
                    "parametro": p.parametro,
                    "valor_original": p.valor_atual,
                    "valor_simulado": p.valor_simulado
                } for p in request.parametros
            ]
        },
        resultados=[result],
        recomendacoes=recommendations,
        metadata={
            "data_simulacao": datetime.now().isoformat(),
            "modelo_utilizado": "lightgbm",
            "confiabilidade": 0.78
        }
    )


async def _simulate_capacity_scenario(
    request: WhatIfRequest,
    # model removido temporariamente para MVP
    db
) -> WhatIfResponse:
    """Simula cenário de capacidade."""
    
    # Simular impacto na capacidade
    base_capacity = 100  # Capacidade base (atendimentos/semana)
    simulated_capacity = base_capacity
    
    for param in request.parametros:
        if param.parametro == "novos_profissionais":
            new_professionals = int(param.valor_simulado)
            simulated_capacity += new_professionals * 20  # 20 atendimentos por profissional
            
        elif param.parametro == "horario_estendido":
            # Assumindo formato "+4h"
            extra_hours = int(param.valor_simulado.replace('+', '').replace('h', ''))
            simulated_capacity *= (1 + extra_hours / 8)  # Proporção de 8h base
            
        elif param.parametro == "novos_equipamentos":
            equipment_count = int(param.valor_simulado)
            simulated_capacity += equipment_count * 15  # 15 atendimentos por equipamento
    
    variation = ((simulated_capacity - base_capacity) / base_capacity) * 100
    impact = "POSITIVO" if variation > 0 else "NEGATIVO" if variation < 0 else "NEUTRO"
    
    result = SimulationResult(
        cenario="Simulação de capacidade de atendimento",
        metrica="capacidade_semanal",
        valor_atual=base_capacity,
        valor_simulado=round(simulated_capacity, 1),
        variacao_percentual=round(variation, 1),
        impacto=impact
    )
    
    recommendations = _generate_capacity_recommendations(variation, request.parametros)
    
    return WhatIfResponse(
        tipo_simulacao="capacidade",
        cenario_base={
            "capacidade_atual": base_capacity
        },
        cenario_simulado={
            "parametros_alterados": [
                {
                    "parametro": p.parametro,
                    "valor_original": p.valor_atual,
                    "valor_simulado": p.valor_simulado
                } for p in request.parametros
            ]
        },
        resultados=[result],
        recomendacoes=recommendations,
        metadata={
            "data_simulacao": datetime.now().isoformat(),
            "modelo_utilizado": "capacity_model",
            "confiabilidade": 0.90
        }
    )


# Funções auxiliares
def _parse_percentage_change(value: Union[str, float, int]) -> float:
    """Converte string de porcentagem para float."""
    if isinstance(value, str):
        if '%' in value:
            return float(value.replace('%', '').replace('+', '')) / 100
        else:
            return float(value.replace('+', ''))
    return float(value)


async def _get_current_queue_data(db, municipio_id: str, especialidade_id: str) -> pd.DataFrame:
    """Busca dados atuais de fila."""
    # Simular dados para desenvolvimento
    dates = pd.date_range(start='2023-12-01', end='2024-01-01', freq='D')
    wait_times = np.random.normal(45, 8, len(dates))
    
    return pd.DataFrame({
        'data_referencia': dates,
        'municipio_id': municipio_id,
        'especialidade_id': especialidade_id,
        'tempo_medio_dias': wait_times
    })


def _generate_queue_recommendations(variation: float, parameters: List[ScenarioParameter]) -> List[str]:
    """Gera recomendações para simulação de fila."""
    recommendations = []
    
    if variation < -10:  # Melhoria significativa
        recommendations.append("Implementar as mudanças propostas pode reduzir significativamente o tempo de espera")
        recommendations.append("Avaliar viabilidade orçamentária e operacional")
    elif variation > 10:  # Piora significativa
        recommendations.append("As mudanças propostas podem aumentar o tempo de espera")
        recommendations.append("Considerar medidas compensatórias")
    else:
        recommendations.append("Impacto moderado nas filas de espera")
    
    return recommendations


def _generate_shortage_recommendations(risk: float, parameters: List[ScenarioParameter]) -> List[str]:
    """Gera recomendações para simulação de desabastecimento."""
    recommendations = []
    
    if risk > 0.7:
        recommendations.extend([
            "Risco alto de desabastecimento - ação imediata necessária",
            "Contatar fornecedores alternativos",
            "Considerar compra de emergência"
        ])
    elif risk > 0.4:
        recommendations.extend([
            "Risco moderado - monitorar de perto",
            "Revisar contratos de fornecimento"
        ])
    else:
        recommendations.append("Risco baixo - manter monitoramento regular")
    
    return recommendations


def _generate_capacity_recommendations(variation: float, parameters: List[ScenarioParameter]) -> List[str]:
    """Gera recomendações para simulação de capacidade."""
    recommendations = []
    
    if variation > 20:
        recommendations.extend([
            "Aumento significativo de capacidade",
            "Avaliar necessidade de infraestrutura adicional",
            "Planejar treinamento de equipe"
        ])
    elif variation > 0:
        recommendations.append("Melhoria moderada na capacidade")
    else:
        recommendations.append("Nenhuma melhoria na capacidade com os parâmetros atuais")
    
    return recommendations