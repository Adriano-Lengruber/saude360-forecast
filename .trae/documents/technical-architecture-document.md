# Documento de Arquitetura Técnica - Saúde360 Forecast

## 1. Design da Arquitetura

```mermaid
graph TD
    A[Navegador do Usuário] --> B[Streamlit Frontend]
    A --> C[FastAPI Backend]
    
    B --> C
    C --> D[PostgreSQL + TimescaleDB]
    C --> E[MLflow Model Registry]
    C --> F[Prefect Orchestrator]
    
    G[Fontes de Dados Públicas] --> H[Pipelines de Ingestão]
    H --> F
    F --> I[Feature Engineering]
    I --> J[Treinamento de Modelos]
    J --> E
    E --> C
    
    K[DVC Data Versioning] --> D
    L[Docker Compose] --> M[Todos os Serviços]
    
    subgraph "Camada Frontend"
        B
    end
    
    subgraph "Camada Backend"
        C
        F
    end
    
    subgraph "Camada de Dados"
        D
        E
        K
    end
    
    subgraph "Camada de ML"
        I
        J
    end
    
    subgraph "Fontes Externas"
        G
    end
    
    subgraph "Infraestrutura"
        L
        M
    end
```

## 2. Descrição das Tecnologias

* **Frontend**: Streamlit\@1.28.1 + Plotly\@5.17.0 + Folium\@0.15.0

* **Backend**: FastAPI\@0.104.1 + Uvicorn\@0.24.0 + SQLAlchemy\@2.0.23

* **Banco de Dados**: PostgreSQL\@15 + TimescaleDB\@2.12.0

* **Machine Learning**: scikit-learn\@1.3.2 + LightGBM\@4.1.0 + statsmodels\@0.14.0 + Prophet\@1.1.5

* **MLOps**: MLflow\@2.8.1 + Prefect\@2.14.9 + DVC\@3.27.0

* **Orquestração**: Docker Compose\@2.23.0

* **Qualidade**: Black\@23.11.0 + Ruff\@0.1.6 + PyTest\@7.4.3

## 3. Definições de Rotas

| Rota            | Propósito                                                  |
| --------------- | ---------------------------------------------------------- |
| `/`             | Página inicial com visão geral e mapas interativos         |
| `/filas`        | Página de previsões de filas por especialidade e município |
| `/medicamentos` | Página de riscos de desabastecimento por princípio ativo   |
| `/correlacoes`  | Página de análise de correlações e causalidade             |
| `/simulador`    | Página do simulador what-if para cenários                  |
| `/metodologia`  | Página de documentação técnica e metodológica              |
| `/api/docs`     | Documentação interativa da API (Swagger UI)                |

## 4. Definições da API

### 4.1 API Principal

**Autenticação e Saúde**

```
GET /api/v1/health
```

Response:

| Nome do Parâmetro | Tipo do Parâmetro | Descrição                                            |
| ----------------- | ----------------- | ---------------------------------------------------- |
| status            | string            | Status do sistema ("healthy", "degraded", "down")    |
| timestamp         | string            | Timestamp ISO 8601 da verificação                    |
| services          | object            | Status individual dos serviços (db, mlflow, prefect) |

Exemplo:

```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00Z",
  "services": {
    "database": "healthy",
    "mlflow": "healthy",
    "prefect": "healthy"
  }
}
```

**Previsões de Filas**

```
GET /api/v1/waitlist/forecast
```

Request:

| Nome do Parâmetro | Tipo do Parâmetro | Obrigatório | Descrição                                     |
| ----------------- | ----------------- | ----------- | --------------------------------------------- |
| uf                | string            | true        | Unidade Federativa (ex: "SC", "PR")           |
| municipio         | string            | false       | Nome do município                             |
| especialidade     | string            | false       | Nome da especialidade médica                  |
| horizon           | integer           | false       | Horizonte de previsão em semanas (padrão: 12) |

Response:

| Nome do Parâmetro     | Tipo do Parâmetro | Descrição                                |
| --------------------- | ----------------- | ---------------------------------------- |
| predictions           | array             | Array de previsões por semana            |
| metadata              | object            | Metadados do modelo e última atualização |
| confidence\_intervals | object            | Intervalos de confiança 80% e 95%        |

Exemplo:

```json
{
  "predictions": [
    {
      "week": "2024-01-15",
      "median_weeks": 8.5,
      "p80_min": 6.2,
      "p80_max": 11.8,
      "p95_min": 4.1,
      "p95_max": 15.3
    }
  ],
  "metadata": {
    "model_name": "lightgbm_ensemble",
    "model_version": "v1.2.0",
    "last_updated": "2024-01-14T08:00:00Z",
    "data_source": "filas_sus_sc"
  }
}
```

**Riscos de Desabastecimento**

```
GET /api/v1/shortage/risk
```

Request:

| Nome do Parâmetro | Tipo do Parâmetro | Obrigatório | Descrição                                         |
| ----------------- | ----------------- | ----------- | ------------------------------------------------- |
| uf                | string            | true        | Unidade Federativa                                |
| dcb               | string            | false       | Denominação Comum Brasileira do medicamento       |
| horizon           | integer           | false       | Horizonte de previsão em semanas                  |
| threshold         | float             | false       | Limiar de probabilidade para alerta (padrão: 0.7) |

Response:

| Nome do Parâmetro     | Tipo do Parâmetro | Descrição                                         |
| --------------------- | ----------------- | ------------------------------------------------- |
| risk\_scores          | array             | Probabilidades de risco por semana                |
| risk\_class           | string            | Classificação do risco ("baixo", "médio", "alto") |
| contributing\_factors | array             | Principais fatores de risco identificados         |

**Simulador What-If**

```
POST /api/v1/what-if
```

Request:

| Nome do Parâmetro  | Tipo do Parâmetro | Obrigatório | Descrição                                   |
| ------------------ | ----------------- | ----------- | ------------------------------------------- |
| municipio          | string            | true        | Nome do município                           |
| especialidade      | string            | true        | Especialidade médica                        |
| delta\_capacidade  | integer           | true        | Mudança na capacidade (atendimentos/semana) |
| duracao\_semanas   | integer           | true        | Duração da intervenção em semanas           |
| data\_inicio       | string            | true        | Data de início da intervenção (ISO 8601)    |
| normalizar\_supply | boolean           | false       | Remover eventos negativos de supply         |

Response:

| Nome do Parâmetro | Tipo do Parâmetro | Descrição                                       |
| ----------------- | ----------------- | ----------------------------------------------- |
| scenario\_before  | array             | Previsões antes da intervenção                  |
| scenario\_after   | array             | Previsões após a intervenção                    |
| impact\_metrics   | object            | Métricas de impacto (redução média, pico, etc.) |

Exemplo:

```json
{
  "municipio": "Florianópolis",
  "especialidade": "Cardiologia",
  "delta_capacidade": 50,
  "duracao_semanas": 8,
  "data_inicio": "2024-02-01",
  "normalizar_supply": false
}
```

## 5. Diagrama da Arquitetura do Servidor

```mermaid
graph TD
    A[Cliente / Frontend] --> B[Camada de Controle]
    B --> C[Camada de Serviço]
    C --> D[Camada de Repositório]
    D --> E[(Banco de Dados)]
    
    B --> F[Middleware de Autenticação]
    B --> G[Middleware de Rate Limiting]
    B --> H[Middleware de CORS]
    
    C --> I[Serviço de Previsão]
    C --> J[Serviço de Risco]
    C --> K[Serviço de Simulação]
    C --> L[Serviço de Correlação]
    
    I --> M[MLflow Model Registry]
    J --> M
    K --> M
    
    D --> N[Repository de Filas]
    D --> O[Repository de Medicamentos]
    D --> P[Repository de Previsões]
    
    subgraph "Servidor FastAPI"
        B
        C
        D
        F
        G
        H
        I
        J
        K
        L
        N
        O
        P
    end
    
    subgraph "Serviços Externos"
        M
        E
    end
```

## 6. Modelo de Dados

### 6.1 Definição do Modelo de Dados

```mermaid
erDiagram
    DIM_MUNICIPIO ||--o{ FATO_FILA_DIARIA : tem
    DIM_ESPECIALIDADE ||--o{ FATO_FILA_DIARIA : possui
    DIM_MEDICAMENTO ||--o{ FATO_VENDAS_MENSAL : inclui
    DIM_MEDICAMENTO ||--o{ FATO_EVENTO_ANVISA : afeta
    
    DIM_MUNICIPIO {
        uuid id PK
        string codigo_ibge UK
        string nome
        string uf
        float latitude
        float longitude
        timestamp created_at
    }
    
    DIM_ESPECIALIDADE {
        uuid id PK
        string nome UK
        string categoria
        string descricao
        timestamp created_at
    }
    
    DIM_MEDICAMENTO {
        uuid id PK
        string dcb UK
        string nome_comercial
        string classe_terapeutica
        string principio_ativo
        timestamp created_at
    }
    
    FATO_FILA_DIARIA {
        uuid id PK
        date data_referencia
        uuid municipio_id FK
        uuid especialidade_id FK
        integer qtd_aguardando
        float tempo_medio_dias
        integer entradas_dia
        integer saidas_dia
        timestamp created_at
    }
    
    FATO_VENDAS_MENSAL {
        uuid id PK
        date ano_mes
        string uf
        uuid medicamento_id FK
        bigint volume_vendas
        decimal valor_total
        timestamp created_at
    }
    
    FATO_EVENTO_ANVISA {
        uuid id PK
        date data_evento
        uuid medicamento_id FK
        string tipo_evento
        string status
        text descricao
        timestamp created_at
    }
    
    FORECAST_FILA_SEMANA {
        uuid id PK
        date semana_referencia
        uuid municipio_id FK
        uuid especialidade_id FK
        float p50_semanas
        float p80_min
        float p80_max
        float p95_min
        float p95_max
        string modelo_nome
        string modelo_versao
        timestamp created_at
    }
    
    SHORTAGE_RISK_SEMANA {
        uuid id PK
        date semana_referencia
        string uf
        uuid medicamento_id FK
        float probabilidade_risco
        string classe_risco
        string modelo_nome
        timestamp created_at
    }
```

### 6.2 Linguagem de Definição de Dados (DDL)

**Tabela de Municípios**

```sql
-- Criar tabela de dimensão de municípios
CREATE TABLE dim_municipio (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    codigo_ibge VARCHAR(7) UNIQUE NOT NULL,
    nome VARCHAR(100) NOT NULL,
    uf VARCHAR(2) NOT NULL,
    latitude DECIMAL(10,8),
    longitude DECIMAL(11,8),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Criar índices
CREATE INDEX idx_dim_municipio_uf ON dim_municipio(uf);
CREATE INDEX idx_dim_municipio_nome ON dim_municipio(nome);

-- Permissões Supabase
GRANT SELECT ON dim_municipio TO anon;
GRANT ALL PRIVILEGES ON dim_municipio TO authenticated;
```

**Tabela de Especialidades**

```sql
-- Criar tabela de dimensão de especialidades
CREATE TABLE dim_especialidade (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nome VARCHAR(100) UNIQUE NOT NULL,
    categoria VARCHAR(50),
    descricao TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Criar índices
CREATE INDEX idx_dim_especialidade_categoria ON dim_especialidade(categoria);

-- Permissões Supabase
GRANT SELECT ON dim_especialidade TO anon;
GRANT ALL PRIVILEGES ON dim_especialidade TO authenticated;
```

**Tabela de Medicamentos**

```sql
-- Criar tabela de dimensão de medicamentos
CREATE TABLE dim_medicamento (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dcb VARCHAR(100) UNIQUE NOT NULL,
    nome_comercial VARCHAR(200),
    classe_terapeutica VARCHAR(100),
    principio_ativo VARCHAR(200),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Criar índices
CREATE INDEX idx_dim_medicamento_dcb ON dim_medicamento(dcb);
CREATE INDEX idx_dim_medicamento_classe ON dim_medicamento(classe_terapeutica);

-- Permissões Supabase
GRANT SELECT ON dim_medicamento TO anon;
GRANT ALL PRIVILEGES ON dim_medicamento TO authenticated;
```

**Tabela de Fatos - Filas Diárias (TimescaleDB)**

```sql
-- Criar tabela de fatos de filas (hypertable)
CREATE TABLE fato_fila_diaria (
    id UUID DEFAULT gen_random_uuid(),
    data_referencia DATE NOT NULL,
    municipio_id UUID NOT NULL REFERENCES dim_municipio(id),
    especialidade_id UUID NOT NULL REFERENCES dim_especialidade(id),
    qtd_aguardando INTEGER NOT NULL CHECK (qtd_aguardando >= 0),
    tempo_medio_dias DECIMAL(8,2) CHECK (tempo_medio_dias >= 0),
    entradas_dia INTEGER DEFAULT 0 CHECK (entradas_dia >= 0),
    saidas_dia INTEGER DEFAULT 0 CHECK (saidas_dia >= 0),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    PRIMARY KEY (id, data_referencia)
);

-- Converter para hypertable (TimescaleDB)
SELECT create_hypertable('fato_fila_diaria', 'data_referencia');

-- Criar índices otimizados para séries temporais
CREATE INDEX idx_fato_fila_municipio_data ON fato_fila_diaria(municipio_id, data_referencia DESC);
CREATE INDEX idx_fato_fila_especialidade_data ON fato_fila_diaria(especialidade_id, data_referencia DESC);
CREATE INDEX idx_fato_fila_composto ON fato_fila_diaria(municipio_id, especialidade_id, data_referencia DESC);

-- Permissões Supabase
GRANT SELECT ON fato_fila_diaria TO anon;
GRANT ALL PRIVILEGES ON fato_fila_diaria TO authenticated;
```

**Tabela de Previsões**

```sql
-- Criar tabela de previsões de filas
CREATE TABLE forecast_fila_semana (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    semana_referencia DATE NOT NULL,
    municipio_id UUID NOT NULL REFERENCES dim_municipio(id),
    especialidade_id UUID NOT NULL REFERENCES dim_especialidade(id),
    p50_semanas DECIMAL(6,2) NOT NULL,
    p80_min DECIMAL(6,2) NOT NULL,
    p80_max DECIMAL(6,2) NOT NULL,
    p95_min DECIMAL(6,2) NOT NULL,
    p95_max DECIMAL(6,2) NOT NULL,
    modelo_nome VARCHAR(50) NOT NULL,
    modelo_versao VARCHAR(20) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(semana_referencia, municipio_id, especialidade_id, modelo_nome)
);

-- Criar índices
CREATE INDEX idx_forecast_semana_municipio ON forecast_fila_semana(semana_referencia DESC, municipio_id);
CREATE INDEX idx_forecast_modelo ON forecast_fila_semana(modelo_nome, modelo_versao);

-- Permissões Supabase
GRANT SELECT ON forecast_fila_semana TO anon;
GRANT ALL PRIVILEGES ON forecast_fila_semana TO authenticated;
```

**Dados Iniciais**

```sql
-- Inserir municípios de Santa Catarina (amostra)
INSERT INTO dim_municipio (codigo_ibge, nome, uf, latitude, longitude) VALUES
('4205407', 'Florianópolis', 'SC', -27.5954, -48.5480),
('4209102', 'Joinville', 'SC', -26.3044, -48.8487),
('4202404', 'Blumenau', 'SC', -26.9194, -49.0661),
('4216602', 'São José', 'SC', -27.5969, -48.6394),
('4204202', 'Criciúma', 'SC', -28.6773, -49.3695);

-- Inserir especialidades médicas principais
INSERT INTO dim_especialidade (nome, categoria) VALUES
('Cardiologia', 'Clínica'),
('Ortopedia', 'Cirúrgica'),
('Neurologia', 'Clínica'),
('Oftalmologia', 'Cirúrgica'),
('Dermatologia', 'Clínica'),
('Ginecologia', 'Cirúrgica'),
('Urologia', 'Cirúrgica'),
('Endocrinologia', 'Clínica');

-- Inserir medicamentos controlados (amostra)
INSERT INTO dim_medicamento (dcb, classe_terapeutica, principio_ativo) VALUES
('AMOXICILINA', 'Antibiótico', 'Amoxicilina'),
('CEFAZOLINA', 'Antibiótico', 'Cefazolina'),
('METFORMINA', 'Antidiabético', 'Cloridrato de Metformina'),
('LOSARTANA', 'Anti-hipertensivo', 'Losartana Potássica'),
('OMEPRAZOL', 'Inibidor da Bomba de Prótons', 'Omeprazol');
```

