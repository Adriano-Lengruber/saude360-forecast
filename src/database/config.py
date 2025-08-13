# =============================================================================
# SAÚDE360 FORECAST - DATABASE CONFIGURATION
# =============================================================================

from sqlalchemy import create_engine, MetaData
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool
from typing import Generator
import os
from loguru import logger

# Database URL from environment
DATABASE_URL = os.getenv(
    "DATABASE_URL", 
    "postgresql://postgres:password@localhost:5432/saude360"
)

# SQLAlchemy engine configuration
engine = create_engine(
    DATABASE_URL,
    poolclass=QueuePool,
    pool_size=20,
    max_overflow=30,
    pool_pre_ping=True,
    pool_recycle=3600,
    echo=os.getenv("SQL_DEBUG", "false").lower() == "true",
    connect_args={
        "options": "-c timezone=America/Sao_Paulo"
    }
)

# Session factory
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# Base class for models
Base = declarative_base()

# Metadata with naming convention for constraints
metadata = MetaData(
    naming_convention={
        "ix": "ix_%(column_0_label)s",
        "uq": "uq_%(table_name)s_%(column_0_name)s",
        "ck": "ck_%(table_name)s_%(constraint_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
        "pk": "pk_%(table_name)s"
    }
)

Base.metadata = metadata


def get_db() -> Generator[Session, None, None]:
    """
    Dependency to get database session.
    
    Yields:
        Session: SQLAlchemy database session
    """
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        logger.error(f"Database session error: {e}")
        db.rollback()
        raise
    finally:
        db.close()


def init_db() -> None:
    """
    Initialize database tables.
    """
    try:
        # Import all models to ensure they are registered
        from src.database.models import (
            dimension_models,
            fact_models,
            ml_models
        )
        
        # Create all tables
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables created successfully")
        
    except Exception as e:
        logger.error(f"Error initializing database: {e}")
        raise


def check_db_connection() -> bool:
    """
    Check if database connection is working.
    
    Returns:
        bool: True if connection is successful
    """
    try:
        with engine.connect() as conn:
            conn.execute("SELECT 1")
        logger.info("Database connection successful")
        return True
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        return False


# TimescaleDB specific functions
def create_hypertable(table_name: str, time_column: str = "created_at") -> None:
    """
    Create TimescaleDB hypertable for time-series data.
    
    Args:
        table_name: Name of the table to convert
        time_column: Name of the time column for partitioning
    """
    try:
        with engine.connect() as conn:
            conn.execute(
                f"SELECT create_hypertable('{table_name}', '{time_column}', if_not_exists => TRUE)"
            )
        logger.info(f"Hypertable created for {table_name}")
    except Exception as e:
        logger.error(f"Error creating hypertable for {table_name}: {e}")
        raise


def setup_timescaledb_tables() -> None:
    """
    Setup TimescaleDB hypertables for time-series tables.
    """
    time_series_tables = [
        ("fato_fila_diaria", "data_referencia"),
        ("fato_vendas_mensal", "data_referencia"),
        ("fato_evento_anvisa", "data_evento"),
        ("forecast_fila_semana", "data_semana"),
        ("shortage_risk_semana", "data_semana")
    ]
    
    for table_name, time_column in time_series_tables:
        create_hypertable(table_name, time_column)