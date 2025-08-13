-- =============================================================================
-- SAÚDE360 FORECAST - DATABASE INITIALIZATION SCRIPT
-- =============================================================================

-- Enable TimescaleDB extension
CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE;

-- Enable other useful extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_stat_statements";
CREATE EXTENSION IF NOT EXISTS "btree_gin";

-- Create schemas
CREATE SCHEMA IF NOT EXISTS analytics;
CREATE SCHEMA IF NOT EXISTS ml_models;
CREATE SCHEMA IF NOT EXISTS monitoring;

-- Set timezone
SET timezone = 'America/Sao_Paulo';

-- Create custom types
CREATE TYPE especialidade_tipo AS ENUM (
    'CLINICA_MEDICA',
    'CARDIOLOGIA', 
    'NEUROLOGIA',
    'ORTOPEDIA',
    'PEDIATRIA',
    'GINECOLOGIA',
    'PSIQUIATRIA',
    'DERMATOLOGIA',
    'OFTALMOLOGIA',
    'OTORRINOLARINGOLOGIA',
    'UROLOGIA',
    'ENDOCRINOLOGIA',
    'GASTROENTEROLOGIA',
    'PNEUMOLOGIA',
    'REUMATOLOGIA',
    'ONCOLOGIA',
    'CIRURGIA_GERAL',
    'ANESTESIOLOGIA',
    'RADIOLOGIA',
    'PATOLOGIA'
);

CREATE TYPE medicamento_categoria AS ENUM (
    'ANTIBIOTICO',
    'ANALGESICO',
    'ANTI_INFLAMATORIO',
    'ANTIHIPERTENSIVO',
    'ANTIDIABETICO',
    'ANTICOAGULANTE',
    'BRONCODILATADOR',
    'CORTICOIDE',
    'DIURETICO',
    'ANTICONVULSIVANTE',
    'ANTIDEPRESSIVO',
    'ANSIOLITICO',
    'ANTIHISTAMINICO',
    'VACINA',
    'OUTROS'
);

CREATE TYPE evento_tipo AS ENUM (
    'RECALL',
    'SHORTAGE',
    'QUALITY_ISSUE',
    'REGULATORY_CHANGE',
    'SUPPLY_DISRUPTION'
);

CREATE TYPE risco_nivel AS ENUM (
    'BAIXO',
    'MEDIO',
    'ALTO',
    'CRITICO'
);

-- Create function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Grant permissions to application user (if needed)
-- Note: In production, create a specific application user
-- CREATE USER saude360_app WITH PASSWORD 'secure_password';
-- GRANT CONNECT ON DATABASE saude360 TO saude360_app;
-- GRANT USAGE ON SCHEMA public, analytics, ml_models, monitoring TO saude360_app;

-- Create indexes for better performance (will be created with tables)
-- Performance tuning settings
ALTER SYSTEM SET shared_preload_libraries = 'timescaledb';
ALTER SYSTEM SET max_connections = 200;
ALTER SYSTEM SET shared_buffers = '256MB';
ALTER SYSTEM SET effective_cache_size = '1GB';
ALTER SYSTEM SET maintenance_work_mem = '64MB';
ALTER SYSTEM SET checkpoint_completion_target = 0.9;
ALTER SYSTEM SET wal_buffers = '16MB';
ALTER SYSTEM SET default_statistics_target = 100;

-- Log successful initialization
DO $$
BEGIN
    RAISE NOTICE 'Saúde360 Forecast database initialized successfully at %', NOW();
END $$;