# =============================================================================
# SAÚDE360 FORECAST - MEDICATIONS ROUTER
# =============================================================================

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import List, Optional
from loguru import logger

from src.database.config import get_db
from src.database.models.dimension_models import DimMedicamento, MedicamentoCategoria

router = APIRouter()

class MedicamentoResponse(BaseModel):
    """Response model for medication data."""
    id: int
    nome: str
    principio_ativo: str
    categoria: MedicamentoCategoria
    codigo_ean: Optional[str]
    dosagem: Optional[str]
    forma_farmaceutica: Optional[str]
    fabricante: Optional[str]
    ativo: bool
    
    class Config:
        from_attributes = True

class MedicamentoCreate(BaseModel):
    """Request model for creating medication."""
    nome: str = Field(..., min_length=2, max_length=200)
    principio_ativo: str = Field(..., min_length=2, max_length=100)
    categoria: MedicamentoCategoria
    codigo_ean: Optional[str] = Field(None, min_length=13, max_length=13)
    dosagem: Optional[str] = Field(None, max_length=50)
    forma_farmaceutica: Optional[str] = Field(None, max_length=50)
    fabricante: Optional[str] = Field(None, max_length=100)

@router.get("/medicamentos", response_model=List[MedicamentoResponse])
async def list_medicamentos(
    categoria: Optional[MedicamentoCategoria] = Query(None, description="Filtrar por categoria"),
    principio_ativo: Optional[str] = Query(None, description="Filtrar por princípio ativo"),
    fabricante: Optional[str] = Query(None, description="Filtrar por fabricante"),
    ativo: bool = Query(True, description="Filtrar por status ativo"),
    limit: int = Query(100, le=1000, description="Limite de resultados"),
    offset: int = Query(0, ge=0, description="Offset para paginação"),
    db: Session = Depends(get_db)
):
    """Listar medicamentos com filtros opcionais."""
    try:
        query = db.query(DimMedicamento).filter(DimMedicamento.ativo == ativo)
        
        if categoria:
            query = query.filter(DimMedicamento.categoria == categoria)
        if principio_ativo:
            query = query.filter(DimMedicamento.principio_ativo.ilike(f"%{principio_ativo}%"))
        if fabricante:
            query = query.filter(DimMedicamento.fabricante.ilike(f"%{fabricante}%"))
            
        medicamentos = query.offset(offset).limit(limit).all()
        return medicamentos
        
    except Exception as e:
        logger.error(f"Error listing medications: {e}")
        raise HTTPException(status_code=500, detail="Erro ao listar medicamentos")

@router.get("/medicamentos/{medicamento_id}", response_model=MedicamentoResponse)
async def get_medicamento(
    medicamento_id: int,
    db: Session = Depends(get_db)
):
    """Obter detalhes de um medicamento específico."""
    try:
        medicamento = db.query(DimMedicamento).filter(
            DimMedicamento.id == medicamento_id,
            DimMedicamento.ativo == True
        ).first()
        
        if not medicamento:
            raise HTTPException(status_code=404, detail="Medicamento não encontrado")
            
        return medicamento
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching medication {medicamento_id}: {e}")
        raise HTTPException(status_code=500, detail="Erro ao buscar medicamento")

@router.post("/medicamentos", response_model=MedicamentoResponse, status_code=201)
async def create_medicamento(
    medicamento: MedicamentoCreate,
    db: Session = Depends(get_db)
):
    """Criar novo medicamento."""
    try:
        # Verificar se já existe por código EAN (se fornecido)
        if medicamento.codigo_ean:
            existing = db.query(DimMedicamento).filter(
                DimMedicamento.codigo_ean == medicamento.codigo_ean
            ).first()
            
            if existing:
                raise HTTPException(status_code=400, detail="Medicamento com este código EAN já existe")
            
        db_medicamento = DimMedicamento(
            nome=medicamento.nome,
            principio_ativo=medicamento.principio_ativo,
            categoria=medicamento.categoria,
            codigo_ean=medicamento.codigo_ean,
            dosagem=medicamento.dosagem,
            forma_farmaceutica=medicamento.forma_farmaceutica,
            fabricante=medicamento.fabricante,
            ativo=True
        )
        
        db.add(db_medicamento)
        db.commit()
        db.refresh(db_medicamento)
        
        return db_medicamento
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating medication: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail="Erro ao criar medicamento")

@router.get("/medicamentos/search")
async def search_medicamentos(
    q: str = Query(..., min_length=2, description="Termo de busca"),
    limit: int = Query(10, le=50, description="Limite de resultados"),
    db: Session = Depends(get_db)
):
    """Buscar medicamentos por nome ou princípio ativo."""
    try:
        medicamentos = db.query(DimMedicamento).filter(
            db.or_(
                DimMedicamento.nome.ilike(f"%{q}%"),
                DimMedicamento.principio_ativo.ilike(f"%{q}%")
            ),
            DimMedicamento.ativo == True
        ).limit(limit).all()
        
        return [{
            "id": m.id,
            "nome": m.nome,
            "principio_ativo": m.principio_ativo,
            "categoria": m.categoria,
            "dosagem": m.dosagem
        } for m in medicamentos]
        
    except Exception as e:
        logger.error(f"Error searching medications: {e}")
        raise HTTPException(status_code=500, detail="Erro na busca")

@router.get("/medicamentos/categorias")
async def get_categorias_medicamento():
    """Listar categorias de medicamento disponíveis."""
    return {
        "categorias": [
            {"value": cat.value, "label": cat.value.replace("_", " ").title()}
            for cat in MedicamentoCategoria
        ]
    }

@router.get("/medicamentos/principios-ativos")
async def get_principios_ativos(
    limit: int = Query(100, le=500, description="Limite de resultados"),
    db: Session = Depends(get_db)
):
    """Listar princípios ativos únicos."""
    try:
        principios = db.query(DimMedicamento.principio_ativo).filter(
            DimMedicamento.ativo == True
        ).distinct().limit(limit).all()
        
        return {
            "principios_ativos": [p[0] for p in principios if p[0]]
        }
        
    except Exception as e:
        logger.error(f"Error fetching active principles: {e}")
        raise HTTPException(status_code=500, detail="Erro ao buscar princípios ativos")