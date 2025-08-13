"""Configuração e conexão com banco de dados.

Este módulo gerencia a conexão com PostgreSQL e fornece
utilidades para operações de banco de dados.
"""

import logging
import os
from typing import Optional, AsyncGenerator
from contextlib import asynccontextmanager

import asyncpg
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy.pool import NullPool

logger = logging.getLogger(__name__)

# Base para modelos SQLAlchemy
Base = declarative_base()

# Configuração do banco de dados
class DatabaseConfig:
    """Configuração do banco de dados."""
    
    def __init__(self):
        self.host = os.getenv("DB_HOST", "localhost")
        self.port = int(os.getenv("DB_PORT", "5432"))
        self.database = os.getenv("DB_NAME", "saude360")
        self.username = os.getenv("DB_USER", "postgres")
        self.password = os.getenv("DB_PASSWORD", "postgres")
        self.ssl_mode = os.getenv("DB_SSL_MODE", "prefer")
        
    @property
    def sync_url(self) -> str:
        """URL de conexão síncrona."""
        return f"postgresql://{self.username}:{self.password}@{self.host}:{self.port}/{self.database}"
    
    @property
    def async_url(self) -> str:
        """URL de conexão assíncrona."""
        return f"postgresql+asyncpg://{self.username}:{self.password}@{self.host}:{self.port}/{self.database}"
    
    @property
    def asyncpg_url(self) -> str:
        """URL para conexão direta com asyncpg."""
        return f"postgresql://{self.username}:{self.password}@{self.host}:{self.port}/{self.database}"


# Instância global da configuração
db_config = DatabaseConfig()

# Engine assíncrono do SQLAlchemy
async_engine = create_async_engine(
    db_config.async_url,
    poolclass=NullPool,
    echo=os.getenv("DB_ECHO", "false").lower() == "true"
)

# Session maker assíncrono
AsyncSessionLocal = async_sessionmaker(
    async_engine,
    class_=AsyncSession,
    expire_on_commit=False
)

# Engine síncrono para pandas
sync_engine = create_engine(
    db_config.sync_url,
    poolclass=NullPool
)


class DatabaseManager:
    """Gerenciador de conexões com banco de dados."""
    
    def __init__(self):
        self.config = db_config
        self._connection_pool: Optional[asyncpg.Pool] = None
    
    async def get_pool(self) -> asyncpg.Pool:
        """Obtém pool de conexões asyncpg."""
        if self._connection_pool is None:
            try:
                self._connection_pool = await asyncpg.create_pool(
                    self.config.asyncpg_url,
                    min_size=1,
                    max_size=10,
                    command_timeout=60
                )
                logger.info("Pool de conexões criado com sucesso")
            except Exception as e:
                logger.error(f"Erro ao criar pool de conexões: {e}")
                raise
        
        return self._connection_pool
    
    async def close_pool(self):
        """Fecha pool de conexões."""
        if self._connection_pool:
            await self._connection_pool.close()
            self._connection_pool = None
            logger.info("Pool de conexões fechado")
    
    @asynccontextmanager
    async def get_connection(self):
        """Context manager para obter conexão do pool."""
        pool = await self.get_pool()
        async with pool.acquire() as connection:
            try:
                yield connection
            except Exception as e:
                logger.error(f"Erro na conexão: {e}")
                raise
    
    async def execute_query(self, query: str, *args) -> list:
        """Executa query e retorna resultados."""
        async with self.get_connection() as conn:
            try:
                result = await conn.fetch(query, *args)
                return [dict(row) for row in result]
            except Exception as e:
                logger.error(f"Erro ao executar query: {e}")
                raise
    
    async def execute_query_one(self, query: str, *args) -> Optional[dict]:
        """Executa query e retorna um resultado."""
        async with self.get_connection() as conn:
            try:
                result = await conn.fetchrow(query, *args)
                return dict(result) if result else None
            except Exception as e:
                logger.error(f"Erro ao executar query: {e}")
                raise
    
    def read_dataframe(self, query: str, params: Optional[dict] = None) -> pd.DataFrame:
        """Lê dados em DataFrame usando pandas."""
        try:
            return pd.read_sql(query, sync_engine, params=params)
        except Exception as e:
            logger.error(f"Erro ao ler DataFrame: {e}")
            raise
    
    def write_dataframe(self, df: pd.DataFrame, table_name: str, 
                       if_exists: str = 'append', index: bool = False):
        """Escreve DataFrame no banco."""
        try:
            df.to_sql(table_name, sync_engine, if_exists=if_exists, index=index)
            logger.info(f"DataFrame escrito na tabela {table_name}")
        except Exception as e:
            logger.error(f"Erro ao escrever DataFrame: {e}")
            raise
    
    async def check_connection(self) -> bool:
        """Verifica se a conexão está funcionando."""
        try:
            async with self.get_connection() as conn:
                await conn.fetchval("SELECT 1")
                return True
        except Exception as e:
            logger.error(f"Erro na verificação de conexão: {e}")
            return False
    
    async def get_table_info(self, table_name: str) -> list:
        """Obtém informações sobre uma tabela."""
        query = """
        SELECT column_name, data_type, is_nullable, column_default
        FROM information_schema.columns
        WHERE table_name = $1
        ORDER BY ordinal_position
        """
        return await self.execute_query(query, table_name)
    
    async def table_exists(self, table_name: str) -> bool:
        """Verifica se uma tabela existe."""
        query = """
        SELECT EXISTS (
            SELECT FROM information_schema.tables 
            WHERE table_name = $1
        )
        """
        result = await self.execute_query_one(query, table_name)
        return result['exists'] if result else False


# Instância global do gerenciador
db_manager = DatabaseManager()


# Dependency para FastAPI
async def get_database() -> DatabaseManager:
    """Dependency para injeção do gerenciador de banco."""
    return db_manager


async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    """Dependency para sessão assíncrona do SQLAlchemy."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception as e:
            await session.rollback()
            logger.error(f"Erro na sessão: {e}")
            raise
        finally:
            await session.close()


# Funções utilitárias para dados simulados
async def get_sample_queue_data(municipio_id: str = None, especialidade_id: str = None) -> pd.DataFrame:
    """Retorna dados simulados de fila para desenvolvimento."""
    import numpy as np
    from datetime import datetime, timedelta
    
    # Gerar dados simulados
    dates = pd.date_range(start='2023-01-01', end='2024-01-01', freq='D')
    
    municipios = ['SC_FLORIANOPOLIS', 'SC_JOINVILLE', 'SC_BLUMENAU', 'SC_CHAPECO']
    especialidades = ['CARDIOLOGIA', 'ORTOPEDIA', 'NEUROLOGIA', 'ONCOLOGIA']
    
    data = []
    for date in dates:
        for mun in municipios:
            if municipio_id and mun != municipio_id:
                continue
            for esp in especialidades:
                if especialidade_id and esp != especialidade_id:
                    continue
                
                # Simular tempo de espera com sazonalidade
                base_wait = 30 + np.random.normal(0, 5)
                seasonal_factor = 1 + 0.2 * np.sin(2 * np.pi * date.dayofyear / 365)
                wait_time = max(5, base_wait * seasonal_factor)
                
                data.append({
                    'data_referencia': date,
                    'municipio_id': mun,
                    'especialidade_id': esp,
                    'tempo_medio_dias': wait_time,
                    'pacientes_fila': int(wait_time * np.random.uniform(2, 5)),
                    'atendimentos_dia': np.random.randint(10, 50)
                })
    
    return pd.DataFrame(data)


async def get_sample_shortage_data(medicamento_id: str = None) -> pd.DataFrame:
    """Retorna dados simulados de desabastecimento para desenvolvimento."""
    import numpy as np
    from datetime import datetime, timedelta
    
    dates = pd.date_range(start='2023-01-01', end='2024-01-01', freq='W')
    
    medicamentos = [
        'PARACETAMOL_500MG',
        'IBUPROFENO_600MG', 
        'AMOXICILINA_500MG',
        'LOSARTANA_50MG',
        'METFORMINA_850MG'
    ]
    
    data = []
    for date in dates:
        for med in medicamentos:
            if medicamento_id and med != medicamento_id:
                continue
            
            # Simular risco de desabastecimento
            base_risk = 0.2 + np.random.beta(2, 5)  # Distribuição beta
            
            # Adicionar eventos de risco
            if np.random.random() < 0.1:  # 10% chance de evento
                base_risk = min(0.9, base_risk + 0.3)
            
            data.append({
                'data_referencia': date,
                'medicamento_id': med,
                'risco_desabastecimento': base_risk,
                'estoque_dias': max(1, int(30 * (1 - base_risk) + np.random.normal(0, 5))),
                'demanda_semanal': np.random.randint(100, 1000),
                'fornecedor_principal': f'FORNECEDOR_{np.random.randint(1, 5)}'
            })
    
    return pd.DataFrame(data)


# Inicialização e limpeza
async def init_database():
    """Inicializa conexão com banco de dados."""
    try:
        # Testar conexão
        is_connected = await db_manager.check_connection()
        if is_connected:
            logger.info("Conexão com banco de dados estabelecida")
        else:
            logger.warning("Não foi possível conectar ao banco de dados")
            
        return is_connected
    except Exception as e:
        logger.error(f"Erro na inicialização do banco: {e}")
        return False


async def close_database():
    """Fecha conexões com banco de dados."""
    try:
        await db_manager.close_pool()
        await async_engine.dispose()
        sync_engine.dispose()
        logger.info("Conexões com banco de dados fechadas")
    except Exception as e:
        logger.error(f"Erro ao fechar conexões: {e}")


# Context manager para transações
@asynccontextmanager
async def database_transaction():
    """Context manager para transações de banco."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception as e:
            await session.rollback()
            logger.error(f"Erro na transação: {e}")
            raise
        finally:
            await session.close()