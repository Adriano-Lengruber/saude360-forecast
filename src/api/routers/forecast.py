"""Router para endpoints de previsão de filas do SUS.

Este módulo contém os endpoints para gerar previsões de tempo de espera
nas filas do Sistema Único de Saúde por especialidade e município.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from fastapi import APIRouter, HTTPException, Depends, Query, status
from pydantic import BaseModel, Field, validator
import pandas as pd

from ..models.forecast import ForecastRequest, ForecastResponse, ForecastBatch
from ..database import get_database

logger = logging.getLogger(__name__)
router = APIRouter()


def _generate_mock_predictions(historical_data, horizonte_semanas):
    """Gera previsões mock para MVP."""
    import pandas as pd
    import numpy as np
    from datetime import datetime, timedelta
    
    # Criar dados mock para demonstração
    predictions = []
    base_date = datetime.now()
    
    for i in range(horizonte_semanas):
        week_date = base_date + timedelta(weeks=i)
        # Valores mock baseados em tendência simulada
        base_value = 30 + np.random.normal(0, 5)
        
        predictions.append({
            'semana_referencia': week_date,
            'p50_semanas': max(1, base_value),
            'p80_min': max(1, base_value - 8),
            'p80_max': base_value + 8,
            'p95_min': max(1, base_value - 12),
            'p95_max': base_value + 12,
            'modelo_nome': 'mock_model',
            'modelo_versao': '1.0.0'
        })
    
    return pd.DataFrame(predictions)


async def _get_historical_queue_data(db, municipio_id, especialidade_id):
    """Busca dados históricos mock para MVP."""
    import pandas as pd
    from datetime import datetime, timedelta
    
    # Dados mock para demonstração
    dates = [datetime.now() - timedelta(weeks=i) for i in range(52, 0, -1)]
    data = [{
        'data_referencia': date,
        'municipio_id': municipio_id,
        'especialidade_id': especialidade_id,
        'tempo_espera_dias': 25 + np.random.normal(0, 8)
    } for date in dates]
    
    return pd.DataFrame(data)


class QueueForecastRequest(BaseModel):
    """Modelo de requisição para previsão de filas."""
    municipio_id: str = Field(..., description="ID do município")
    especialidade_id: str = Field(..., description="ID da especialidade médica")
    horizonte_semanas: int = Field(12, ge=1, le=52, description="Horizonte de previsão em semanas")
    incluir_intervalos: bool = Field(True, description="Incluir intervalos de confiança")
    
    @validator('municipio_id')
    def validate_municipio(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError('ID do município é obrigatório')
        return v.strip().upper()
    
    @validator('especialidade_id')
    def validate_especialidade(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError('ID da especialidade é obrigatório')
        return v.strip().upper()


class QueueForecastResponse(BaseModel):
    """Modelo de resposta para previsão de filas."""
    municipio_id: str
    especialidade_id: str
    previsoes: List[Dict]
    metadata: Dict
    
    class Config:
        schema_extra = {
            "example": {
                "municipio_id": "SC_FLORIANOPOLIS",
                "especialidade_id": "CARDIOLOGIA",
                "previsoes": [
                    {
                        "semana_referencia": "2024-01-08",
                        "tempo_medio_dias": 45.2,
                        "intervalo_confianca_80": {"min": 38.1, "max": 52.3},
                        "intervalo_confianca_95": {"min": 34.5, "max": 55.9}
                    }
                ],
                "metadata": {
                    "modelo_nome": "ensemble",
                    "modelo_versao": "1.0.0",
                    "data_geracao": "2024-01-01T10:00:00",
                    "horizonte_semanas": 12
                }
            }
        }


class BatchForecastRequest(BaseModel):
    """Modelo para requisições em lote."""
    requisicoes: List[QueueForecastRequest] = Field(..., max_items=50)
    
    @validator('requisicoes')
    def validate_requisicoes(cls, v):
        if not v:
            raise ValueError('Lista de requisições não pode estar vazia')
        return v


@router.post("/queue", response_model=QueueForecastResponse)
async def forecast_queue_wait_time(
    request: QueueForecastRequest,
    db = Depends(get_database)
):
    """Gera previsão de tempo de espera para uma fila específica.
    
    Retorna previsões semanais do tempo médio de espera em dias
    para uma combinação de município e especialidade médica.
    """
    try:
        logger.info(f"Gerando previsão para {request.municipio_id} - {request.especialidade_id}")
        
        # Buscar dados históricos do banco
        historical_data = await _get_historical_queue_data(
            db, request.municipio_id, request.especialidade_id
        )
        
        if historical_data.empty:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Dados históricos não encontrados para {request.municipio_id} - {request.especialidade_id}"
            )
        
        # Gerar previsões (implementação simplificada para MVP)
        # TODO: Implementar modelo de ML real
        predictions = _generate_mock_predictions(historical_data, request.horizonte_semanas)
        
        if predictions.empty:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Não foi possível gerar previsões com os dados disponíveis"
            )
        
        # Filtrar por horizonte solicitado
        predictions = predictions.head(request.horizonte_semanas)
        
        # Formatar resposta
        previsoes = []
        for _, row in predictions.iterrows():
            previsao = {
                "semana_referencia": row['semana_referencia'].strftime('%Y-%m-%d'),
                "tempo_medio_dias": round(row['p50_semanas'], 1)
            }
            
            if request.incluir_intervalos:
                previsao["intervalo_confianca_80"] = {
                    "min": round(row['p80_min'], 1),
                    "max": round(row['p80_max'], 1)
                }
                previsao["intervalo_confianca_95"] = {
                    "min": round(row['p95_min'], 1),
                    "max": round(row['p95_max'], 1)
                }
            
            previsoes.append(previsao)
        
        # Metadata
        metadata = {
            "modelo_nome": predictions.iloc[0]['modelo_nome'],
            "modelo_versao": predictions.iloc[0]['modelo_versao'],
            "data_geracao": datetime.now().isoformat(),
            "horizonte_semanas": len(previsoes),
            "dados_historicos_ate": historical_data['data_referencia'].max().strftime('%Y-%m-%d')
        }
        
        return QueueForecastResponse(
            municipio_id=request.municipio_id,
            especialidade_id=request.especialidade_id,
            previsoes=previsoes,
            metadata=metadata
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao gerar previsão: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno ao gerar previsão"
        )


@router.post("/queue/batch", response_model=List[QueueForecastResponse])
async def forecast_queue_batch(
    request: BatchForecastRequest,
    db = Depends(get_database)
):
    """Gera previsões em lote para múltiplas filas.
    
    Permite processar até 50 requisições de previsão simultaneamente
    para otimizar a performance em cenários de múltiplas consultas.
    """
    try:
        logger.info(f"Processando lote de {len(request.requisicoes)} previsões")
        
        responses = []
        errors = []
        
        for i, req in enumerate(request.requisicoes):
            try:
                # Reutilizar a lógica do endpoint individual
                response = await forecast_queue_wait_time(req, db)
                responses.append(response)
            except Exception as e:
                logger.warning(f"Erro na requisição {i}: {e}")
                errors.append({
                    "index": i,
                    "municipio_id": req.municipio_id,
                    "especialidade_id": req.especialidade_id,
                    "error": str(e)
                })
        
        if not responses and errors:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Nenhuma previsão pôde ser gerada. Erros: {errors}"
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


@router.get("/municipalities")
async def get_available_municipalities(
    estado: Optional[str] = Query(None, description="Filtrar por estado (ex: SC)"),
    db = Depends(get_database)
):
    """Lista municípios disponíveis para previsão.
    
    Retorna lista de municípios que possuem dados históricos
    suficientes para gerar previsões confiáveis.
    """
    try:
        # Consultar municípios com dados suficientes
        query = """
        SELECT DISTINCT 
            m.municipio_id,
            m.nome,
            m.estado,
            m.populacao,
            COUNT(f.data_referencia) as registros_historicos
        FROM dim_municipio m
        JOIN fato_fila_diaria f ON m.municipio_id = f.municipio_id
        WHERE f.data_referencia >= CURRENT_DATE - INTERVAL '2 years'
        """
        
        if estado:
            query += f" AND m.estado = '{estado.upper()}'"
        
        query += """
        GROUP BY m.municipio_id, m.nome, m.estado, m.populacao
        HAVING COUNT(f.data_referencia) >= 100
        ORDER BY m.estado, m.nome
        """
        
        # Simular dados para desenvolvimento
        municipios = [
            {
                "municipio_id": "SC_FLORIANOPOLIS",
                "nome": "Florianópolis",
                "estado": "SC",
                "populacao": 508826,
                "registros_historicos": 730
            },
            {
                "municipio_id": "SC_JOINVILLE",
                "nome": "Joinville",
                "estado": "SC",
                "populacao": 597658,
                "registros_historicos": 695
            },
            {
                "municipio_id": "SC_BLUMENAU",
                "nome": "Blumenau",
                "estado": "SC",
                "populacao": 361855,
                "registros_historicos": 680
            }
        ]
        
        if estado and estado.upper() != 'SC':
            municipios = []
        
        return {
            "municipios": municipios,
            "total": len(municipios),
            "filtros": {"estado": estado} if estado else {}
        }
        
    except Exception as e:
        logger.error(f"Erro ao buscar municípios: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro ao buscar municípios disponíveis"
        )


@router.get("/specialties")
async def get_available_specialties(
    municipio_id: Optional[str] = Query(None, description="Filtrar por município"),
    db = Depends(get_database)
):
    """Lista especialidades médicas disponíveis para previsão.
    
    Retorna especialidades que possuem dados históricos suficientes,
    opcionalmente filtradas por município.
    """
    try:
        # Simular dados para desenvolvimento
        especialidades = [
            {
                "especialidade_id": "CARDIOLOGIA",
                "nome": "Cardiologia",
                "categoria": "Clínica",
                "tempo_medio_atual": 42.5,
                "registros_historicos": 650
            },
            {
                "especialidade_id": "ORTOPEDIA",
                "nome": "Ortopedia e Traumatologia",
                "categoria": "Cirúrgica",
                "tempo_medio_atual": 68.2,
                "registros_historicos": 580
            },
            {
                "especialidade_id": "NEUROLOGIA",
                "nome": "Neurologia",
                "categoria": "Clínica",
                "tempo_medio_atual": 55.8,
                "registros_historicos": 420
            },
            {
                "especialidade_id": "DERMATOLOGIA",
                "nome": "Dermatologia",
                "categoria": "Clínica",
                "tempo_medio_atual": 35.1,
                "registros_historicos": 380
            }
        ]
        
        return {
            "especialidades": especialidades,
            "total": len(especialidades),
            "filtros": {"municipio_id": municipio_id} if municipio_id else {}
        }
        
    except Exception as e:
        logger.error(f"Erro ao buscar especialidades: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro ao buscar especialidades disponíveis"
        )


async def _get_historical_queue_data(db, municipio_id: str, especialidade_id: str) -> pd.DataFrame:
    """Busca dados históricos de filas para um município e especialidade."""
    # Em produção, faria query no banco de dados
    # Por enquanto, simular dados para desenvolvimento
    
    import numpy as np
    from datetime import datetime, timedelta
    
    # Gerar dados simulados para os últimos 2 anos
    start_date = datetime.now() - timedelta(days=730)
    dates = pd.date_range(start=start_date, end=datetime.now(), freq='D')
    
    # Simular padrão sazonal + ruído
    base_wait_time = 45  # dias base
    seasonal_pattern = 10 * np.sin(2 * np.pi * np.arange(len(dates)) / 365.25)  # Sazonalidade anual
    noise = np.random.normal(0, 5, len(dates))  # Ruído
    
    wait_times = base_wait_time + seasonal_pattern + noise
    wait_times = np.maximum(wait_times, 5)  # Mínimo 5 dias
    
    # Simular quantidade aguardando
    base_queue = 150
    queue_sizes = base_queue + 30 * np.sin(2 * np.pi * np.arange(len(dates)) / 365.25) + np.random.normal(0, 10, len(dates))
    queue_sizes = np.maximum(queue_sizes, 10)  # Mínimo 10 pessoas
    
    df = pd.DataFrame({
        'data_referencia': dates,
        'municipio_id': municipio_id,
        'especialidade_id': especialidade_id,
        'tempo_medio_dias': wait_times,
        'qtd_aguardando': queue_sizes
    })
    
    return df