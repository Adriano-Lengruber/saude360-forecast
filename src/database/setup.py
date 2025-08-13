"""Script de configuração do banco de dados PostgreSQL.

Este módulo configura o banco de dados PostgreSQL com as tabelas necessárias
e dados de exemplo para o projeto Saúde360 Forecast.
"""

import logging
import asyncio
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import asyncpg
import psycopg2
from psycopg2.extras import RealDictCursor
from pathlib import Path
import json
import os
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import create_async_engine

logger = logging.getLogger(__name__)


class DatabaseSetup:
    """Classe para configuração do banco de dados."""
    
    def __init__(self, connection_string: str):
        """Inicializa a configuração do banco.
        
        Args:
            connection_string: String de conexão PostgreSQL
        """
        self.connection_string = connection_string
        self.async_connection_string = connection_string.replace('postgresql://', 'postgresql+asyncpg://')
        
        # Diretório para scripts SQL
        self.sql_dir = Path(__file__).parent / 'sql'
        self.sql_dir.mkdir(exist_ok=True)
        
        logger.info("DatabaseSetup inicializado")
    
    async def create_database_schema(self):
        """Cria o schema do banco de dados."""
        try:
            logger.info("Criando schema do banco de dados")
            
            # SQL para criação das tabelas
            schema_sql = """
            -- Extensões necessárias
            CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
            CREATE EXTENSION IF NOT EXISTS "pg_trgm";
            
            -- Tabela de municípios
            CREATE TABLE IF NOT EXISTS municipalities (
                id VARCHAR(50) PRIMARY KEY,
                codigo_ibge VARCHAR(10) UNIQUE NOT NULL,
                nome VARCHAR(100) NOT NULL,
                estado VARCHAR(2) NOT NULL,
                regiao_imediata VARCHAR(100),
                populacao INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            
            -- Tabela de estabelecimentos de saúde
            CREATE TABLE IF NOT EXISTS health_facilities (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                cnes VARCHAR(20) UNIQUE NOT NULL,
                nome VARCHAR(200) NOT NULL,
                tipo VARCHAR(100) NOT NULL,
                municipio_codigo VARCHAR(10) REFERENCES municipalities(codigo_ibge),
                especialidades TEXT[], -- Array de especialidades
                capacidade_atendimento INTEGER,
                ativo BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            
            -- Tabela de especialidades médicas
            CREATE TABLE IF NOT EXISTS medical_specialties (
                id VARCHAR(50) PRIMARY KEY,
                nome VARCHAR(100) NOT NULL,
                categoria VARCHAR(50),
                tempo_consulta_minutos INTEGER DEFAULT 30,
                complexidade VARCHAR(20) DEFAULT 'MEDIA',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            
            -- Tabela de dados históricos de filas
            CREATE TABLE IF NOT EXISTS queue_history (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                data_referencia DATE NOT NULL,
                municipio_id VARCHAR(50) REFERENCES municipalities(id),
                especialidade_id VARCHAR(50) REFERENCES medical_specialties(id),
                tempo_medio_dias DECIMAL(5,1) NOT NULL,
                pacientes_fila INTEGER NOT NULL,
                atendimentos_dia INTEGER NOT NULL,
                taxa_ocupacao DECIMAL(3,2),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(data_referencia, municipio_id, especialidade_id)
            );
            
            -- Tabela de medicamentos
            CREATE TABLE IF NOT EXISTS medications (
                id VARCHAR(50) PRIMARY KEY,
                nome VARCHAR(200) NOT NULL,
                principio_ativo VARCHAR(100) NOT NULL,
                categoria VARCHAR(50),
                forma_farmaceutica VARCHAR(50),
                concentracao VARCHAR(20),
                fabricante_principal VARCHAR(100),
                codigo_anvisa VARCHAR(20),
                rename BOOLEAN DEFAULT FALSE,
                essencial BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            
            -- Tabela de dados da cadeia de suprimentos
            CREATE TABLE IF NOT EXISTS supply_chain (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                data_referencia DATE NOT NULL,
                medicamento_id VARCHAR(50) REFERENCES medications(id),
                fornecimento_semanal INTEGER NOT NULL,
                demanda_semanal INTEGER NOT NULL,
                estoque_atual INTEGER NOT NULL,
                dias_estoque INTEGER NOT NULL,
                fornecedor_principal VARCHAR(100),
                preco_unitario DECIMAL(8,2),
                eventos_risco TEXT[],
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(data_referencia, medicamento_id)
            );
            
            -- Tabela de alertas de desabastecimento
            CREATE TABLE IF NOT EXISTS shortage_alerts (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                medicamento_id VARCHAR(50) REFERENCES medications(id),
                data_inicio DATE NOT NULL,
                data_prevista_normalizacao DATE,
                motivo TEXT,
                fabricantes_afetados TEXT[],
                nivel_criticidade VARCHAR(20) DEFAULT 'MEDIO',
                regioes_afetadas TEXT[],
                alternativas_disponiveis BOOLEAN DEFAULT FALSE,
                impacto_estimado TEXT,
                status VARCHAR(20) DEFAULT 'ATIVO',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            
            -- Tabela de previsões de filas
            CREATE TABLE IF NOT EXISTS queue_forecasts (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                municipio_id VARCHAR(50) REFERENCES municipalities(id),
                especialidade_id VARCHAR(50) REFERENCES medical_specialties(id),
                data_previsao DATE NOT NULL,
                horizonte_dias INTEGER NOT NULL,
                tempo_previsto_dias DECIMAL(5,1) NOT NULL,
                intervalo_confianca_inferior DECIMAL(5,1),
                intervalo_confianca_superior DECIMAL(5,1),
                modelo_usado VARCHAR(50),
                confianca DECIMAL(3,2),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(municipio_id, especialidade_id, data_previsao, horizonte_dias)
            );
            
            -- Tabela de previsões de desabastecimento
            CREATE TABLE IF NOT EXISTS shortage_forecasts (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                medicamento_id VARCHAR(50) REFERENCES medications(id),
                data_previsao DATE NOT NULL,
                horizonte_dias INTEGER NOT NULL,
                probabilidade_desabastecimento DECIMAL(3,2) NOT NULL,
                dias_estoque_previsto INTEGER,
                nivel_risco VARCHAR(20),
                fatores_risco TEXT[],
                recomendacoes TEXT[],
                modelo_usado VARCHAR(50),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(medicamento_id, data_previsao, horizonte_dias)
            );
            
            -- Tabela de usuários (para autenticação)
            CREATE TABLE IF NOT EXISTS users (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                email VARCHAR(255) UNIQUE NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                nome VARCHAR(100) NOT NULL,
                role VARCHAR(50) DEFAULT 'USER',
                municipio_id VARCHAR(50) REFERENCES municipalities(id),
                ativo BOOLEAN DEFAULT TRUE,
                ultimo_login TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            
            -- Tabela de logs de auditoria
            CREATE TABLE IF NOT EXISTS audit_logs (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                user_id UUID REFERENCES users(id),
                acao VARCHAR(100) NOT NULL,
                tabela_afetada VARCHAR(50),
                registro_id VARCHAR(100),
                dados_anteriores JSONB,
                dados_novos JSONB,
                ip_address INET,
                user_agent TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            
            -- Índices para performance
            CREATE INDEX IF NOT EXISTS idx_queue_history_date ON queue_history(data_referencia);
            CREATE INDEX IF NOT EXISTS idx_queue_history_municipio ON queue_history(municipio_id);
            CREATE INDEX IF NOT EXISTS idx_queue_history_especialidade ON queue_history(especialidade_id);
            CREATE INDEX IF NOT EXISTS idx_supply_chain_date ON supply_chain(data_referencia);
            CREATE INDEX IF NOT EXISTS idx_supply_chain_medicamento ON supply_chain(medicamento_id);
            CREATE INDEX IF NOT EXISTS idx_shortage_alerts_status ON shortage_alerts(status);
            CREATE INDEX IF NOT EXISTS idx_shortage_alerts_medicamento ON shortage_alerts(medicamento_id);
            CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
            CREATE INDEX IF NOT EXISTS idx_audit_logs_user ON audit_logs(user_id);
            CREATE INDEX IF NOT EXISTS idx_audit_logs_date ON audit_logs(created_at);
            
            -- Triggers para updated_at
            CREATE OR REPLACE FUNCTION update_updated_at_column()
            RETURNS TRIGGER AS $$
            BEGIN
                NEW.updated_at = CURRENT_TIMESTAMP;
                RETURN NEW;
            END;
            $$ language 'plpgsql';
            
            CREATE TRIGGER update_municipalities_updated_at BEFORE UPDATE ON municipalities
                FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
            
            CREATE TRIGGER update_health_facilities_updated_at BEFORE UPDATE ON health_facilities
                FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
            
            CREATE TRIGGER update_medications_updated_at BEFORE UPDATE ON medications
                FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
            
            CREATE TRIGGER update_shortage_alerts_updated_at BEFORE UPDATE ON shortage_alerts
                FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
            
            CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
                FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
            """
            
            # Executar SQL
            engine = create_engine(self.connection_string)
            with engine.connect() as conn:
                conn.execute(text(schema_sql))
                conn.commit()
            
            logger.info("Schema do banco de dados criado com sucesso")
        
        except Exception as e:
            logger.error(f"Erro ao criar schema: {e}")
            raise
    
    async def populate_sample_data(self):
        """Popula o banco com dados de exemplo."""
        try:
            logger.info("Populando banco com dados de exemplo")
            
            engine = create_engine(self.connection_string)
            
            # Dados de municípios de SC
            municipalities_data = [
                {
                    'id': 'SC_FLORIANOPOLIS',
                    'codigo_ibge': '4205407',
                    'nome': 'Florianópolis',
                    'estado': 'SC',
                    'regiao_imediata': 'Florianópolis',
                    'populacao': 508826
                },
                {
                    'id': 'SC_JOINVILLE',
                    'codigo_ibge': '4209102',
                    'nome': 'Joinville',
                    'estado': 'SC',
                    'regiao_imediata': 'Joinville',
                    'populacao': 597658
                },
                {
                    'id': 'SC_BLUMENAU',
                    'codigo_ibge': '4202404',
                    'nome': 'Blumenau',
                    'estado': 'SC',
                    'regiao_imediata': 'Blumenau',
                    'populacao': 361855
                },
                {
                    'id': 'SC_CHAPECO',
                    'codigo_ibge': '4204202',
                    'nome': 'Chapecó',
                    'estado': 'SC',
                    'regiao_imediata': 'Chapecó',
                    'populacao': 224013
                },
                {
                    'id': 'SC_SAO_JOSE',
                    'codigo_ibge': '4216602',
                    'nome': 'São José',
                    'estado': 'SC',
                    'regiao_imediata': 'Florianópolis',
                    'populacao': 230988
                }
            ]
            
            # Especialidades médicas
            specialties_data = [
                {'id': 'CARDIOLOGIA', 'nome': 'Cardiologia', 'categoria': 'CLINICA', 'tempo_consulta_minutos': 45, 'complexidade': 'ALTA'},
                {'id': 'ORTOPEDIA', 'nome': 'Ortopedia', 'categoria': 'CIRURGICA', 'tempo_consulta_minutos': 30, 'complexidade': 'MEDIA'},
                {'id': 'NEUROLOGIA', 'nome': 'Neurologia', 'categoria': 'CLINICA', 'tempo_consulta_minutos': 60, 'complexidade': 'ALTA'},
                {'id': 'ONCOLOGIA', 'nome': 'Oncologia', 'categoria': 'CLINICA', 'tempo_consulta_minutos': 45, 'complexidade': 'ALTA'},
                {'id': 'DERMATOLOGIA', 'nome': 'Dermatologia', 'categoria': 'CLINICA', 'tempo_consulta_minutos': 20, 'complexidade': 'BAIXA'},
                {'id': 'GINECOLOGIA', 'nome': 'Ginecologia', 'categoria': 'CLINICA', 'tempo_consulta_minutos': 30, 'complexidade': 'MEDIA'},
                {'id': 'PEDIATRIA', 'nome': 'Pediatria', 'categoria': 'CLINICA', 'tempo_consulta_minutos': 25, 'complexidade': 'MEDIA'}
            ]
            
            # Medicamentos
            medications_data = [
                {
                    'id': 'PARACETAMOL_500MG',
                    'nome': 'Paracetamol 500mg',
                    'principio_ativo': 'Paracetamol',
                    'categoria': 'Analgésico',
                    'forma_farmaceutica': 'Comprimido',
                    'concentracao': '500mg',
                    'fabricante_principal': 'EMS',
                    'codigo_anvisa': '123456789',
                    'rename': True,
                    'essencial': True
                },
                {
                    'id': 'IBUPROFENO_600MG',
                    'nome': 'Ibuprofeno 600mg',
                    'principio_ativo': 'Ibuprofeno',
                    'categoria': 'Anti-inflamatório',
                    'forma_farmaceutica': 'Comprimido',
                    'concentracao': '600mg',
                    'fabricante_principal': 'Medley',
                    'codigo_anvisa': '987654321',
                    'rename': True,
                    'essencial': True
                },
                {
                    'id': 'AMOXICILINA_500MG',
                    'nome': 'Amoxicilina 500mg',
                    'principio_ativo': 'Amoxicilina',
                    'categoria': 'Antibiótico',
                    'forma_farmaceutica': 'Cápsula',
                    'concentracao': '500mg',
                    'fabricante_principal': 'Neo Química',
                    'codigo_anvisa': '456789123',
                    'rename': True,
                    'essencial': True
                },
                {
                    'id': 'LOSARTANA_50MG',
                    'nome': 'Losartana Potássica 50mg',
                    'principio_ativo': 'Losartana Potássica',
                    'categoria': 'Anti-hipertensivo',
                    'forma_farmaceutica': 'Comprimido',
                    'concentracao': '50mg',
                    'fabricante_principal': 'Eurofarma',
                    'codigo_anvisa': '789123456',
                    'rename': True,
                    'essencial': True
                },
                {
                    'id': 'METFORMINA_850MG',
                    'nome': 'Cloridrato de Metformina 850mg',
                    'principio_ativo': 'Metformina',
                    'categoria': 'Antidiabético',
                    'forma_farmaceutica': 'Comprimido',
                    'concentracao': '850mg',
                    'fabricante_principal': 'Glenmark',
                    'codigo_anvisa': '321654987',
                    'rename': True,
                    'essencial': True
                }
            ]
            
            # Inserir dados
            with engine.connect() as conn:
                # Municípios
                for municipality in municipalities_data:
                    conn.execute(
                        text("""
                        INSERT INTO municipalities (id, codigo_ibge, nome, estado, regiao_imediata, populacao)
                        VALUES (:id, :codigo_ibge, :nome, :estado, :regiao_imediata, :populacao)
                        ON CONFLICT (id) DO UPDATE SET
                            nome = EXCLUDED.nome,
                            populacao = EXCLUDED.populacao,
                            updated_at = CURRENT_TIMESTAMP
                        """),
                        municipality
                    )
                
                # Especialidades
                for specialty in specialties_data:
                    conn.execute(
                        text("""
                        INSERT INTO medical_specialties (id, nome, categoria, tempo_consulta_minutos, complexidade)
                        VALUES (:id, :nome, :categoria, :tempo_consulta_minutos, :complexidade)
                        ON CONFLICT (id) DO UPDATE SET
                            nome = EXCLUDED.nome,
                            categoria = EXCLUDED.categoria
                        """),
                        specialty
                    )
                
                # Medicamentos
                for medication in medications_data:
                    conn.execute(
                        text("""
                        INSERT INTO medications (id, nome, principio_ativo, categoria, forma_farmaceutica, 
                                               concentracao, fabricante_principal, codigo_anvisa, rename, essencial)
                        VALUES (:id, :nome, :principio_ativo, :categoria, :forma_farmaceutica,
                                :concentracao, :fabricante_principal, :codigo_anvisa, :rename, :essencial)
                        ON CONFLICT (id) DO UPDATE SET
                            nome = EXCLUDED.nome,
                            fabricante_principal = EXCLUDED.fabricante_principal,
                            updated_at = CURRENT_TIMESTAMP
                        """),
                        medication
                    )
                
                conn.commit()
            
            # Gerar dados históricos
            await self._generate_historical_data(engine)
            
            logger.info("Dados de exemplo inseridos com sucesso")
        
        except Exception as e:
            logger.error(f"Erro ao popular dados de exemplo: {e}")
            raise
    
    async def _generate_historical_data(self, engine):
        """Gera dados históricos de filas e suprimentos."""
        try:
            logger.info("Gerando dados históricos")
            
            # Período de dados históricos (últimos 12 meses)
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=365)
            
            municipalities = ['SC_FLORIANOPOLIS', 'SC_JOINVILLE', 'SC_BLUMENAU', 'SC_CHAPECO', 'SC_SAO_JOSE']
            specialties = ['CARDIOLOGIA', 'ORTOPEDIA', 'NEUROLOGIA', 'ONCOLOGIA', 'DERMATOLOGIA']
            medications = ['PARACETAMOL_500MG', 'IBUPROFENO_600MG', 'AMOXICILINA_500MG', 'LOSARTANA_50MG', 'METFORMINA_850MG']
            
            with engine.connect() as conn:
                # Gerar dados de filas
                current_date = start_date
                while current_date <= end_date:
                    for municipality in municipalities:
                        for specialty in specialties:
                            # Parâmetros base por especialidade
                            specialty_params = {
                                'CARDIOLOGIA': {'base_wait': 45, 'volatility': 8},
                                'ORTOPEDIA': {'base_wait': 35, 'volatility': 6},
                                'NEUROLOGIA': {'base_wait': 55, 'volatility': 10},
                                'ONCOLOGIA': {'base_wait': 25, 'volatility': 5},
                                'DERMATOLOGIA': {'base_wait': 40, 'volatility': 7}
                            }
                            
                            params = specialty_params.get(specialty, {'base_wait': 40, 'volatility': 7})
                            
                            # Componente sazonal
                            seasonal = 1 + 0.2 * np.sin(2 * np.pi * current_date.timetuple().tm_yday / 365)
                            
                            # Ruído
                            noise = np.random.normal(0, params['volatility'])
                            
                            # Tempo de espera
                            wait_time = max(5, params['base_wait'] * seasonal + noise)
                            
                            # Outros indicadores
                            queue_size = int(wait_time * np.random.uniform(2, 5))
                            daily_appointments = np.random.randint(10, 50)
                            
                            conn.execute(
                                text("""
                                INSERT INTO queue_history 
                                (data_referencia, municipio_id, especialidade_id, tempo_medio_dias, 
                                 pacientes_fila, atendimentos_dia, taxa_ocupacao)
                                VALUES (:data_referencia, :municipio_id, :especialidade_id, :tempo_medio_dias,
                                        :pacientes_fila, :atendimentos_dia, :taxa_ocupacao)
                                ON CONFLICT (data_referencia, municipio_id, especialidade_id) DO NOTHING
                                """),
                                {
                                    'data_referencia': current_date,
                                    'municipio_id': municipality,
                                    'especialidade_id': specialty,
                                    'tempo_medio_dias': round(wait_time, 1),
                                    'pacientes_fila': queue_size,
                                    'atendimentos_dia': daily_appointments,
                                    'taxa_ocupacao': min(1.0, queue_size / (daily_appointments * 30))
                                }
                            )
                    
                    current_date += timedelta(days=7)  # Dados semanais
                
                # Gerar dados de cadeia de suprimentos
                current_date = start_date
                while current_date <= end_date:
                    for medication in medications:
                        # Simular dados de fornecimento
                        base_supply = 1000
                        seasonal_factor = 1 + 0.3 * np.sin(2 * np.pi * current_date.timetuple().tm_yday / 365)
                        supply_variation = np.random.normal(0, 0.2)
                        
                        weekly_supply = max(100, int(base_supply * seasonal_factor * (1 + supply_variation)))
                        weekly_demand = max(50, int(weekly_supply * np.random.uniform(0.7, 1.3)))
                        
                        # Calcular estoque
                        stock_level = max(0, weekly_supply - weekly_demand + np.random.randint(-50, 100))
                        
                        # Eventos de risco
                        risk_events = []
                        if np.random.random() < 0.1:  # 10% chance de evento
                            risk_events.append(np.random.choice([
                                'Atraso na entrega',
                                'Problema de qualidade',
                                'Fornecedor indisponível'
                            ]))
                        
                        conn.execute(
                            text("""
                            INSERT INTO supply_chain 
                            (data_referencia, medicamento_id, fornecimento_semanal, demanda_semanal,
                             estoque_atual, dias_estoque, fornecedor_principal, preco_unitario, eventos_risco)
                            VALUES (:data_referencia, :medicamento_id, :fornecimento_semanal, :demanda_semanal,
                                    :estoque_atual, :dias_estoque, :fornecedor_principal, :preco_unitario, :eventos_risco)
                            ON CONFLICT (data_referencia, medicamento_id) DO NOTHING
                            """),
                            {
                                'data_referencia': current_date,
                                'medicamento_id': medication,
                                'fornecimento_semanal': weekly_supply,
                                'demanda_semanal': weekly_demand,
                                'estoque_atual': stock_level,
                                'dias_estoque': max(1, int(stock_level / (weekly_demand / 7))),
                                'fornecedor_principal': f'FORNECEDOR_{np.random.randint(1, 5)}',
                                'preco_unitario': round(np.random.uniform(0.10, 5.00), 2),
                                'eventos_risco': risk_events
                            }
                        )
                    
                    current_date += timedelta(days=7)  # Dados semanais
                
                conn.commit()
            
            logger.info("Dados históricos gerados com sucesso")
        
        except Exception as e:
            logger.error(f"Erro ao gerar dados históricos: {e}")
            raise
    
    async def create_admin_user(self, email: str, password: str, nome: str):
        """Cria usuário administrador.
        
        Args:
            email: Email do usuário
            password: Senha (será hasheada)
            nome: Nome do usuário
        """
        try:
            import bcrypt
            
            logger.info(f"Criando usuário administrador: {email}")
            
            # Hash da senha
            password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
            
            engine = create_engine(self.connection_string)
            with engine.connect() as conn:
                conn.execute(
                    text("""
                    INSERT INTO users (email, password_hash, nome, role, ativo)
                    VALUES (:email, :password_hash, :nome, 'ADMIN', TRUE)
                    ON CONFLICT (email) DO UPDATE SET
                        password_hash = EXCLUDED.password_hash,
                        nome = EXCLUDED.nome,
                        updated_at = CURRENT_TIMESTAMP
                    """),
                    {
                        'email': email,
                        'password_hash': password_hash,
                        'nome': nome
                    }
                )
                conn.commit()
            
            logger.info("Usuário administrador criado com sucesso")
        
        except Exception as e:
            logger.error(f"Erro ao criar usuário administrador: {e}")
            raise
    
    async def verify_setup(self) -> Dict:
        """Verifica se a configuração foi bem-sucedida.
        
        Returns:
            Dicionário com status da verificação
        """
        try:
            logger.info("Verificando configuração do banco")
            
            engine = create_engine(self.connection_string)
            
            verification = {
                'timestamp': datetime.now().isoformat(),
                'database_connected': False,
                'tables_created': False,
                'sample_data_loaded': False,
                'table_counts': {},
                'errors': []
            }
            
            with engine.connect() as conn:
                # Verificar conexão
                conn.execute(text("SELECT 1"))
                verification['database_connected'] = True
                
                # Verificar tabelas
                tables_query = text("""
                SELECT table_name FROM information_schema.tables 
                WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
                """)
                
                result = conn.execute(tables_query)
                tables = [row[0] for row in result]
                
                expected_tables = [
                    'municipalities', 'health_facilities', 'medical_specialties',
                    'queue_history', 'medications', 'supply_chain', 'shortage_alerts',
                    'queue_forecasts', 'shortage_forecasts', 'users', 'audit_logs'
                ]
                
                verification['tables_created'] = all(table in tables for table in expected_tables)
                
                # Contar registros
                for table in expected_tables:
                    if table in tables:
                        count_result = conn.execute(text(f"SELECT COUNT(*) FROM {table}"))
                        verification['table_counts'][table] = count_result.scalar()
                
                # Verificar se há dados de exemplo
                verification['sample_data_loaded'] = (
                    verification['table_counts'].get('municipalities', 0) > 0 and
                    verification['table_counts'].get('medications', 0) > 0 and
                    verification['table_counts'].get('queue_history', 0) > 0
                )
            
            verification['setup_successful'] = (
                verification['database_connected'] and
                verification['tables_created'] and
                verification['sample_data_loaded']
            )
            
            logger.info(f"Verificação concluída: {verification['setup_successful']}")
            return verification
        
        except Exception as e:
            logger.error(f"Erro na verificação: {e}")
            return {
                'timestamp': datetime.now().isoformat(),
                'setup_successful': False,
                'error': str(e)
            }
    
    async def reset_database(self):
        """Reseta o banco de dados (CUIDADO: apaga todos os dados)."""
        try:
            logger.warning("RESETANDO BANCO DE DADOS - TODOS OS DADOS SERÃO PERDIDOS")
            
            engine = create_engine(self.connection_string)
            with engine.connect() as conn:
                # Desabilitar verificações de chave estrangeira temporariamente
                conn.execute(text("SET session_replication_role = replica;"))
                
                # Listar todas as tabelas
                tables_query = text("""
                SELECT table_name FROM information_schema.tables 
                WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
                """)
                
                result = conn.execute(tables_query)
                tables = [row[0] for row in result]
                
                # Dropar todas as tabelas
                for table in tables:
                    conn.execute(text(f"DROP TABLE IF EXISTS {table} CASCADE"))
                
                # Reabilitar verificações
                conn.execute(text("SET session_replication_role = DEFAULT;"))
                
                conn.commit()
            
            logger.info("Banco de dados resetado com sucesso")
        
        except Exception as e:
            logger.error(f"Erro ao resetar banco: {e}")
            raise


# Função principal para configuração completa
async def setup_database(
    connection_string: str,
    reset_if_exists: bool = False,
    admin_email: str = "admin@saude360.gov.br",
    admin_password: str = "admin123",
    admin_name: str = "Administrador Sistema"
) -> Dict:
    """Configura o banco de dados completo.
    
    Args:
        connection_string: String de conexão PostgreSQL
        reset_if_exists: Se deve resetar banco existente
        admin_email: Email do usuário administrador
        admin_password: Senha do usuário administrador
        admin_name: Nome do usuário administrador
        
    Returns:
        Dicionário com resultado da configuração
    """
    setup = DatabaseSetup(connection_string)
    
    try:
        if reset_if_exists:
            await setup.reset_database()
        
        await setup.create_database_schema()
        await setup.populate_sample_data()
        await setup.create_admin_user(admin_email, admin_password, admin_name)
        
        verification = await setup.verify_setup()
        
        return {
            'success': verification['setup_successful'],
            'verification': verification,
            'admin_user': {
                'email': admin_email,
                'password': admin_password,
                'name': admin_name
            }
        }
    
    except Exception as e:
        logger.error(f"Erro na configuração do banco: {e}")
        return {
            'success': False,
            'error': str(e)
        }


# Script principal
if __name__ == "__main__":
    import sys
    
    # Configuração padrão (ajustar conforme necessário)
    default_connection = "postgresql://postgres:password@localhost:5432/saude360_forecast"
    
    connection_string = sys.argv[1] if len(sys.argv) > 1 else default_connection
    
    async def main():
        result = await setup_database(
            connection_string=connection_string,
            reset_if_exists=True  # Cuidado: apaga dados existentes
        )
        
        if result['success']:
            print("✅ Banco de dados configurado com sucesso!")
            print(f"📊 Tabelas criadas: {len(result['verification']['table_counts'])}")
            print(f"👤 Usuário admin: {result['admin_user']['email']}")
            print(f"🔑 Senha admin: {result['admin_user']['password']}")
        else:
            print(f"❌ Erro na configuração: {result.get('error', 'Erro desconhecido')}")
            sys.exit(1)
    
    asyncio.run(main())