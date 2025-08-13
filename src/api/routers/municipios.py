# =============================================================================
# SAÚDE360 FORECAST - MUNICIPALITIES ROUTER
# =============================================================================

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import List, Optional
from loguru import logger

from src.database.config import get_db
from src.database.models.dimension_models import DimMunicipio

router = APIRouter()

class MunicipioResponse(BaseModel):
    """Response model for municipality data."""
    id: int
    nome: str
    codigo_ibge: str
    uf: str
    regiao: str
    populacao: Optional[int]
    ativo: bool
    
    class Config:
        from_attributes = True

class MunicipioCreate(BaseModel):
    """Request model for creating municipality."""
    nome: str = Field(..., min_length=2, max_length=100)
    codigo_ibge: str = Field(..., min_length=7, max_length=7)
    uf: str = Field(..., min_length=2, max_length=2)
    regiao: str = Field(..., min_length=2, max_length=20)
    populacao: Optional[int] = Field(None, ge=0)

@router.get("/municipios", response_model=List[MunicipioResponse])
async def list_municipios(
    uf: Optional[str] = Query(None, description="Filtrar por UF"),
    regiao: Optional[str] = Query(None, description="Filtrar por região"),
    ativo: bool = Query(True, description="Filtrar por status ativo"),
    limit: int = Query(100, le=1000, description="Limite de resultados"),
    offset: int = Query(0, ge=0, description="Offset para paginação"),
    db: Session = Depends(get_db)
):
    """Listar municípios com filtros opcionais."""
    try:
        query = db.query(DimMunicipio).filter(DimMunicipio.ativo == ativo)
        
        if uf:
            query = query.filter(DimMunicipio.uf == uf.upper())
        if regiao:
            query = query.filter(DimMunicipio.regiao == regiao)
            
        municipios = query.offset(offset).limit(limit).all()
        return municipios
        
    except Exception as e:
        logger.error(f"Error listing municipalities: {e}")
        raise HTTPException(status_code=500, detail="Erro ao listar municípios")

@router.get("/municipios/{municipio_id}", response_model=MunicipioResponse)
async def get_municipio(
    municipio_id: int,
    db: Session = Depends(get_db)
):
    """Obter detalhes de um município específico."""
    try:
        municipio = db.query(DimMunicipio).filter(
            DimMunicipio.id == municipio_id,
            DimMunicipio.ativo == True
        ).first()
        
        if not municipio:
            raise HTTPException(status_code=404, detail="Município não encontrado")
            
        return municipio
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching municipality {municipio_id}: {e}")
        raise HTTPException(status_code=500, detail="Erro ao buscar município")

@router.post("/municipios", response_model=MunicipioResponse, status_code=201)
async def create_municipio(
    municipio: MunicipioCreate,
    db: Session = Depends(get_db)
):
    """Criar novo município."""
    try:
        # Verificar se já existe
        existing = db.query(DimMunicipio).filter(
            DimMunicipio.codigo_ibge == municipio.codigo_ibge
        ).first()
        
        if existing:
            raise HTTPException(status_code=400, detail="Município já existe")
            
        db_municipio = DimMunicipio(
            nome=municipio.nome,
            codigo_ibge=municipio.codigo_ibge,
            uf=municipio.uf.upper(),
            regiao=municipio.regiao,
            populacao=municipio.populacao,
            ativo=True
        )
        
        db.add(db_municipio)
        db.commit()
        db.refresh(db_municipio)
        
        return db_municipio
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating municipality: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail="Erro ao criar município")

@router.get("/municipios/search")
async def search_municipios(
    q: str = Query(..., min_length=2, description="Termo de busca"),
    limit: int = Query(10, le=50, description="Limite de resultados"),
    db: Session = Depends(get_db)
):
    """Buscar municípios por nome."""
    try:
        municipios = db.query(DimMunicipio).filter(
            DimMunicipio.nome.ilike(f"%{q}%"),
            DimMunicipio.ativo == True
        ).limit(limit).all()
        
        return [{
            "id": m.id,
            "nome": m.nome,
            "uf": m.uf,
            "codigo_ibge": m.codigo_ibge
        } for m in municipios]
        
    except Exception as e:
        logger.error(f"Error searching municipalities: {e}")
        raise HTTPException(status_code=500, detail="Erro na busca")