# =============================================================================
# SAÚDE360 FORECAST - FACT MODELS
# =============================================================================

from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, Enum, ForeignKey, Numeric, Date
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from src.database.config import Base
import enum


class EventoTipo(enum.Enum):
    """Enum for ANVISA event types."""
    RECALL = "RECALL"
    SHORTAGE = "SHORTAGE"
    QUALITY_ISSUE = "QUALITY_ISSUE"
    REGULATORY_CHANGE = "REGULATORY_CHANGE"
    SUPPLY_DISRUPTION = "SUPPLY_DISRUPTION"


class RiscoNivel(enum.Enum):
    """Enum for risk levels."""
    BAIXO = "BAIXO"
    MEDIO = "MEDIO"
    ALTO = "ALTO"
    CRITICO = "CRITICO"


class FatoFilaDiaria(Base):
    """Fact table for daily queue data (TimescaleDB hypertable)."""
    __tablename__ = "fato_fila_diaria"

    id = Column(Integer, primary_key=True, index=True)
    data_referencia = Column(Date, nullable=False, index=True)
    municipio_id = Column(Integer, ForeignKey("dim_municipio.id"), nullable=False, index=True)
    especialidade_id = Column(Integer, ForeignKey("dim_especialidade.id"), nullable=False, index=True)
    
    # Queue metrics
    fila_total = Column(Integer, nullable=False)
    fila_prioritaria = Column(Integer, default=0)
    fila_eletiva = Column(Integer, default=0)
    consultas_realizadas = Column(Integer, default=0)
    consultas_canceladas = Column(Integer, default=0)
    consultas_faltaram = Column(Integer, default=0)
    
    # Time metrics (in days)
    tempo_espera_medio = Column(Integer)  # dias
    tempo_espera_mediano = Column(Integer)  # dias
    tempo_espera_p95 = Column(Integer)  # dias
    
    # Capacity metrics
    vagas_disponiveis = Column(Integer, default=0)
    vagas_ocupadas = Column(Integer, default=0)
    taxa_ocupacao = Column(Numeric(5, 2))  # percentage
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    municipio = relationship("DimMunicipio")
    especialidade = relationship("DimEspecialidade")

    def __repr__(self):
        return f"<FatoFilaDiaria(data={self.data_referencia}, municipio_id={self.municipio_id}, fila_total={self.fila_total})>"


class FatoVendasMensal(Base):
    """Fact table for monthly medication sales data."""
    __tablename__ = "fato_vendas_mensal"

    id = Column(Integer, primary_key=True, index=True)
    data_referencia = Column(Date, nullable=False, index=True)
    municipio_id = Column(Integer, ForeignKey("dim_municipio.id"), nullable=False, index=True)
    medicamento_id = Column(Integer, ForeignKey("dim_medicamento.id"), nullable=False, index=True)
    
    # Sales metrics
    quantidade_vendida = Column(Integer, nullable=False)
    valor_total = Column(Integer, nullable=False)  # em centavos
    numero_prescricoes = Column(Integer, default=0)
    
    # Stock metrics
    estoque_inicial = Column(Integer, default=0)
    estoque_final = Column(Integer, default=0)
    dias_estoque = Column(Integer)  # dias de estoque baseado na demanda
    
    # Market metrics
    participacao_mercado = Column(Numeric(5, 2))  # percentage
    preco_medio_unitario = Column(Integer)  # em centavos
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    municipio = relationship("DimMunicipio")
    medicamento = relationship("DimMedicamento")

    def __repr__(self):
        return f"<FatoVendasMensal(data={self.data_referencia}, medicamento_id={self.medicamento_id}, quantidade={self.quantidade_vendida})>"


class FatoEventoAnvisa(Base):
    """Fact table for ANVISA events."""
    __tablename__ = "fato_evento_anvisa"

    id = Column(Integer, primary_key=True, index=True)
    data_evento = Column(DateTime(timezone=True), nullable=False, index=True)
    medicamento_id = Column(Integer, ForeignKey("dim_medicamento.id"), nullable=False, index=True)
    
    # Event details
    tipo_evento = Column(Enum(EventoTipo), nullable=False, index=True)
    numero_processo = Column(String(50), unique=True, nullable=False)
    titulo = Column(String(500), nullable=False)
    descricao = Column(Text)
    
    # Impact metrics
    gravidade = Column(Enum(RiscoNivel), nullable=False, index=True)
    municipios_afetados = Column(Integer, default=0)
    lotes_afetados = Column(Text)  # JSON array of affected batches
    
    # Status
    status = Column(String(50), default="ATIVO")  # ATIVO, RESOLVIDO, MONITORAMENTO
    data_resolucao = Column(DateTime(timezone=True))
    
    # External references
    url_anvisa = Column(String(500))
    numero_publicacao = Column(String(100))
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    medicamento = relationship("DimMedicamento")

    def __repr__(self):
        return f"<FatoEventoAnvisa(id={self.id}, tipo={self.tipo_evento}, medicamento_id={self.medicamento_id})>"


class ForecastFilaSemana(Base):
    """Fact table for weekly queue forecasts."""
    __tablename__ = "forecast_fila_semana"

    id = Column(Integer, primary_key=True, index=True)
    data_semana = Column(Date, nullable=False, index=True)  # Monday of the week
    municipio_id = Column(Integer, ForeignKey("dim_municipio.id"), nullable=False, index=True)
    especialidade_id = Column(Integer, ForeignKey("dim_especialidade.id"), nullable=False, index=True)
    
    # Forecast metrics
    fila_prevista = Column(Integer, nullable=False)
    fila_prevista_min = Column(Integer)  # confidence interval lower bound
    fila_prevista_max = Column(Integer)  # confidence interval upper bound
    
    # Model metadata
    modelo_usado = Column(String(100), nullable=False)
    versao_modelo = Column(String(50))
    confianca = Column(Numeric(5, 2))  # confidence score
    mae = Column(Numeric(10, 2))  # mean absolute error
    mape = Column(Numeric(5, 2))  # mean absolute percentage error
    
    # Forecast horizon
    horizonte_dias = Column(Integer, default=7)  # forecast horizon in days
    data_geracao = Column(DateTime(timezone=True), server_default=func.now())
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    municipio = relationship("DimMunicipio")
    especialidade = relationship("DimEspecialidade")

    def __repr__(self):
        return f"<ForecastFilaSemana(semana={self.data_semana}, municipio_id={self.municipio_id}, fila_prevista={self.fila_prevista})>"


class ShortageRiskSemana(Base):
    """Fact table for weekly medication shortage risk."""
    __tablename__ = "shortage_risk_semana"

    id = Column(Integer, primary_key=True, index=True)
    data_semana = Column(Date, nullable=False, index=True)  # Monday of the week
    municipio_id = Column(Integer, ForeignKey("dim_municipio.id"), nullable=False, index=True)
    medicamento_id = Column(Integer, ForeignKey("dim_medicamento.id"), nullable=False, index=True)
    
    # Risk metrics
    risco_shortage = Column(Enum(RiscoNivel), nullable=False, index=True)
    probabilidade_shortage = Column(Numeric(5, 2), nullable=False)  # 0-100%
    dias_estoque_previsto = Column(Integer)
    
    # Contributing factors
    demanda_prevista = Column(Integer)
    estoque_atual = Column(Integer)
    fornecimento_previsto = Column(Integer)
    
    # External factors
    eventos_anvisa_ativos = Column(Integer, default=0)
    sazonalidade_score = Column(Numeric(5, 2))
    tendencia_score = Column(Numeric(5, 2))
    
    # Model metadata
    modelo_usado = Column(String(100), nullable=False)
    versao_modelo = Column(String(50))
    confianca = Column(Numeric(5, 2))
    
    # Actions recommended
    acoes_recomendadas = Column(Text)  # JSON array of recommended actions
    
    data_geracao = Column(DateTime(timezone=True), server_default=func.now())
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    municipio = relationship("DimMunicipio")
    medicamento = relationship("DimMedicamento")

    def __repr__(self):
        return f"<ShortageRiskSemana(semana={self.data_semana}, medicamento_id={self.medicamento_id}, risco={self.risco_shortage})>"