# =============================================================================
# SAÚDE360 FORECAST - SPECIALTIES ROUTER
# =============================================================================

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import List, Optional
from loguru import logger

from src.database.config import get_db
from src.database.models.dimension_models import DimEspecialidade, EspecialidadeTipo

router = APIRouter()

class EspecialidadeResponse(BaseModel):
    """Response model for specialty data."""
    id: int
    nome: str
    codigo_cnes: str
    tipo: EspecialidadeTipo
    descricao: Optional[str]
    ativo: bool
    
    class Config:
        from_attributes = True

class EspecialidadeCreate(BaseModel):
    """Request model for creating specialty."""
    nome: str = Field(..., min_length=2, max_length=100)
    codigo_cnes: str = Field(..., min_length=2, max_length=10)
    tipo: EspecialidadeTipo
    descricao: Optional[str] = Field(None, max_length=500)

@router.get("/especialidades", response_model=List[EspecialidadeResponse])
async def list_especialidades(
    tipo: Optional[EspecialidadeTipo] = Query(None, description="Filtrar por tipo"),
    ativo: bool = Query(True, description="Filtrar por status ativo"),
    limit: int = Query(100, le=500, description="Limite de resultados"),
    offset: int = Query(0, ge=0, description="Offset para paginação"),
    db: Session = Depends(get_db)
):
    """Listar especialidades com filtros opcionais."""
    try:
        query = db.query(DimEspecialidade).filter(DimEspecialidade.ativo == ativo)
        
        if tipo:
            query = query.filter(DimEspecialidade.tipo == tipo)
            
        especialidades = query.offset(offset).limit(limit).all()
        return especialidades
        
    except Exception as e:
        logger.error(f"Error listing specialties: {e}")
        raise HTTPException(status_code=500, detail="Erro ao listar especialidades")

@router.get("/especialidades/{especialidade_id}", response_model=EspecialidadeResponse)
async def get_especialidade(
    especialidade_id: int,
    db: Session = Depends(get_db)
):
    """Obter detalhes de uma especialidade específica."""
    try:
        especialidade = db.query(DimEspecialidade).filter(
            DimEspecialidade.id == especialidade_id,
            DimEspecialidade.ativo == True
        ).first()
        
        if not especialidade:
            raise HTTPException(status_code=404, detail="Especialidade não encontrada")
            
        return especialidade
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching specialty {especialidade_id}: {e}")
        raise HTTPException(status_code=500, detail="Erro ao buscar especialidade")

@router.post("/especialidades", response_model=EspecialidadeResponse, status_code=201)
async def create_especialidade(
    especialidade: EspecialidadeCreate,
    db: Session = Depends(get_db)
):
    """Criar nova especialidade."""
    try:
        # Verificar se já existe
        existing = db.query(DimEspecialidade).filter(
            DimEspecialidade.codigo_cnes == especialidade.codigo_cnes
        ).first()
        
        if existing:
            raise HTTPException(status_code=400, detail="Especialidade já existe")
            
        db_especialidade = DimEspecialidade(
            nome=especialidade.nome,
            codigo_cnes=especialidade.codigo_cnes,
            tipo=especialidade.tipo,
            descricao=especialidade.descricao,
            ativo=True
        )
        
        db.add(db_especialidade)
        db.commit()
        db.refresh(db_especialidade)
        
        return db_especialidade
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating specialty: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail="Erro ao criar especialidade")

@router.get("/especialidades/search")
async def search_especialidades(
    q: str = Query(..., min_length=2, description="Termo de busca"),
    limit: int = Query(10, le=50, description="Limite de resultados"),
    db: Session = Depends(get_db)
):
    """Buscar especialidades por nome."""
    try:
        especialidades = db.query(DimEspecialidade).filter(
            DimEspecialidade.nome.ilike(f"%{q}%"),
            DimEspecialidade.ativo == True
        ).limit(limit).all()
        
        return [{
            "id": e.id,
            "nome": e.nome,
            "codigo_cnes": e.codigo_cnes,
            "tipo": e.tipo
        } for e in especialidades]
        
    except Exception as e:
        logger.error(f"Error searching specialties: {e}")
        raise HTTPException(status_code=500, detail="Erro na busca")

@router.get("/especialidades/tipos")
async def get_tipos_especialidade():
    """Listar tipos de especialidade disponíveis."""
    return {
        "tipos": [
            {"value": tipo.value, "label": tipo.value.replace("_", " ").title()}
            for tipo in EspecialidadeTipo
        ]
    }