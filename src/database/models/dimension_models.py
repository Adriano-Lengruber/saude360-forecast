# =============================================================================
# SAÚDE360 FORECAST - DIMENSION MODELS
# =============================================================================

from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, Enum
from sqlalchemy.sql import func
from src.database.config import Base
import enum


class EspecialidadeTipo(enum.Enum):
    """Enum for medical specialties."""
    CLINICA_MEDICA = "CLINICA_MEDICA"
    CARDIOLOGIA = "CARDIOLOGIA"
    NEUROLOGIA = "NEUROLOGIA"
    ORTOPEDIA = "ORTOPEDIA"
    PEDIATRIA = "PEDIATRIA"
    GINECOLOGIA = "GINECOLOGIA"
    PSIQUIATRIA = "PSIQUIATRIA"
    DERMATOLOGIA = "DERMATOLOGIA"
    OFTALMOLOGIA = "OFTALMOLOGIA"
    OTORRINOLARINGOLOGIA = "OTORRINOLARINGOLOGIA"
    UROLOGIA = "UROLOGIA"
    ENDOCRINOLOGIA = "ENDOCRINOLOGIA"
    GASTROENTEROLOGIA = "GASTROENTEROLOGIA"
    PNEUMOLOGIA = "PNEUMOLOGIA"
    REUMATOLOGIA = "REUMATOLOGIA"
    ONCOLOGIA = "ONCOLOGIA"
    CIRURGIA_GERAL = "CIRURGIA_GERAL"
    ANESTESIOLOGIA = "ANESTESIOLOGIA"
    RADIOLOGIA = "RADIOLOGIA"
    PATOLOGIA = "PATOLOGIA"


class MedicamentoCategoria(enum.Enum):
    """Enum for medication categories."""
    ANTIBIOTICO = "ANTIBIOTICO"
    ANALGESICO = "ANALGESICO"
    ANTI_INFLAMATORIO = "ANTI_INFLAMATORIO"
    ANTIHIPERTENSIVO = "ANTIHIPERTENSIVO"
    ANTIDIABETICO = "ANTIDIABETICO"
    ANTICOAGULANTE = "ANTICOAGULANTE"
    BRONCODILATADOR = "BRONCODILATADOR"
    CORTICOIDE = "CORTICOIDE"
    DIURETICO = "DIURETICO"
    ANTICONVULSIVANTE = "ANTICONVULSIVANTE"
    ANTIDEPRESSIVO = "ANTIDEPRESSIVO"
    ANSIOLITICO = "ANSIOLITICO"
    ANTIHISTAMINICO = "ANTIHISTAMINICO"
    VACINA = "VACINA"
    OUTROS = "OUTROS"


class DimMunicipio(Base):
    """Dimension table for municipalities."""
    __tablename__ = "dim_municipio"

    id = Column(Integer, primary_key=True, index=True)
    codigo_ibge = Column(String(7), unique=True, nullable=False, index=True)
    nome = Column(String(100), nullable=False, index=True)
    uf = Column(String(2), nullable=False, index=True)
    regiao = Column(String(20), nullable=False, index=True)
    populacao = Column(Integer)
    area_km2 = Column(Integer)
    densidade_demografica = Column(Integer)
    pib_per_capita = Column(Integer)
    idh = Column(String(10))
    ativo = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    def __repr__(self):
        return f"<DimMunicipio(id={self.id}, nome='{self.nome}', uf='{self.uf}')>"


class DimEspecialidade(Base):
    """Dimension table for medical specialties."""
    __tablename__ = "dim_especialidade"

    id = Column(Integer, primary_key=True, index=True)
    codigo = Column(String(20), unique=True, nullable=False, index=True)
    nome = Column(String(100), nullable=False, index=True)
    tipo = Column(Enum(EspecialidadeTipo), nullable=False, index=True)
    descricao = Column(Text)
    tempo_consulta_medio = Column(Integer)  # em minutos
    complexidade = Column(String(20))  # BAIXA, MEDIA, ALTA
    requer_exames = Column(Boolean, default=False)
    ativo = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    def __repr__(self):
        return f"<DimEspecialidade(id={self.id}, nome='{self.nome}', tipo='{self.tipo}')>"


class DimMedicamento(Base):
    """Dimension table for medications."""
    __tablename__ = "dim_medicamento"

    id = Column(Integer, primary_key=True, index=True)
    codigo_anvisa = Column(String(20), unique=True, nullable=False, index=True)
    nome_comercial = Column(String(200), nullable=False, index=True)
    principio_ativo = Column(String(200), nullable=False, index=True)
    categoria = Column(Enum(MedicamentoCategoria), nullable=False, index=True)
    laboratorio = Column(String(100), nullable=False, index=True)
    dosagem = Column(String(50))
    forma_farmaceutica = Column(String(50))  # comprimido, capsula, xarope, etc
    via_administracao = Column(String(50))  # oral, intravenosa, topica, etc
    controlado = Column(Boolean, default=False, nullable=False)
    lista_controle = Column(String(10))  # A1, A2, A3, B1, B2, C1, C2, C3, C4, C5
    generico_disponivel = Column(Boolean, default=False)
    preco_medio = Column(Integer)  # em centavos
    ativo = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    def __repr__(self):
        return f"<DimMedicamento(id={self.id}, nome='{self.nome_comercial}', categoria='{self.categoria}')>"