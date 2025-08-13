# 🏥 Saúde360 Forecast

> **Plataforma de Inteligência Artificial para Previsão de Filas SUS e Desabastecimento de Medicamentos**

[![CI/CD](https://github.com/username/saude360-forecast/workflows/CI/badge.svg)](https://github.com/username/saude360-forecast/actions)
[![Coverage](https://codecov.io/gh/username/saude360-forecast/branch/main/graph/badge.svg)](https://codecov.io/gh/username/saude360-forecast)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.11](https://img.shields.io/badge/python-3.11-blue.svg)](https://www.python.org/downloads/release/python-3110/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104.1-009688.svg?style=flat&logo=FastAPI&logoColor=white)](https://fastapi.tiangolo.com)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.28.1-FF4B4B.svg?style=flat&logo=Streamlit&logoColor=white)](https://streamlit.io)

## 🎯 Visão Geral

O **Saúde360 Forecast** é uma plataforma web gratuita e open-source que utiliza técnicas avançadas de Machine Learning e análise de séries temporais para:

- 📊 **Prever tempos de espera** por especialidade médica e município no Sistema Único de Saúde (SUS)
- 💊 **Estimar riscos de desabastecimento** de medicamentos por princípio ativo e UF
- 🔗 **Identificar correlações** entre picos de fila e eventos de oferta farmacêutica
- 🎮 **Simular cenários** de capacidade e normalização de supply chain

### 🎯 Público-Alvo

- **Gestores Públicos**: Apoio à tomada de decisão em saúde pública
- **Pesquisadores**: Métodos transparentes e reprodutíveis
- **Recrutadores**: Demonstração de domínio técnico end-to-end
- **Sociedade Civil**: Transparência e accountability no SUS

## 🚀 Funcionalidades Principais

### 📈 Previsões Inteligentes
- Previsões semanais de tempo de espera com intervalos de confiança (80% e 95%)
- Modelos ensemble combinando SARIMAX, LightGBM e Prophet
- Validação temporal com rolling origin para garantir robustez

### ⚠️ Alertas de Desabastecimento
- Classificação probabilística de risco por princípio ativo
- Integração com dados da ANVISA sobre descontinuação
- Monitoramento de tendências no SNGPC

### 🔍 Análise de Correlações
- Correlação cruzada com defasagens temporais
- Testes de causalidade de Granger (indicativos)
- Detecção de anomalias e eventos disruptivos

### 🎯 Simulador What-If
- Simulação de cenários de capacidade (mutirões, ajustes)
- Análise de impacto de normalização de supply
- Visualização antes/depois com métricas de impacto

## 🏗️ Arquitetura Técnica

### 🛠️ Stack Tecnológica

**Backend & API**
- **Python 3.11** - Linguagem principal
- **FastAPI + Uvicorn** - API REST de alta performance
- **PostgreSQL 15 + TimescaleDB** - Banco de dados temporal
- **SQLAlchemy + Alembic** - ORM e migrações

**Machine Learning & Analytics**
- **scikit-learn** - Algoritmos de ML clássicos
- **LightGBM** - Gradient boosting otimizado
- **statsmodels** - Modelos SARIMAX e testes estatísticos
- **Prophet** - Previsão de séries temporais
- **SHAP** - Explicabilidade de modelos

**MLOps & Orquestração**
- **MLflow** - Tracking de experimentos e registry de modelos
- **Prefect OSS** - Orquestração de pipelines
- **DVC** - Versionamento de dados e artefatos
- **Docker Compose** - Containerização e orquestração

**Frontend & Visualização**
- **Streamlit** - Interface web interativa
- **Plotly + Altair** - Visualizações avançadas
- **Folium** - Mapas interativos

**DevOps & Qualidade**
- **GitHub Actions** - CI/CD
- **Black + Isort + Ruff** - Formatação e linting
- **PyTest + Coverage** - Testes automatizados
- **Pandera** - Validação de schemas de dados

### 🏛️ Arquitetura de Sistema

```mermaid
graph TB
    subgraph "Data Sources"
        A[Filas SUS SC]
        B[ANVISA Descontinuação]
        C[SNGPC Vendas]
        D[Dados Municipais]
    end
    
    subgraph "Data Layer"
        E[(PostgreSQL + TimescaleDB)]
        F[DVC Data Versioning]
    end
    
    subgraph "Processing Layer"
        G[Prefect Pipelines]
        H[Feature Engineering]
        I[Model Training]
    end
    
    subgraph "ML Layer"
        J[MLflow Registry]
        K[SARIMAX Models]
        L[LightGBM Models]
        M[Prophet Models]
    end
    
    subgraph "API Layer"
        N[FastAPI]
        O[Authentication]
        P[Rate Limiting]
    end
    
    subgraph "Frontend Layer"
        Q[Streamlit Dashboard]
        R[Interactive Maps]
        S[What-If Simulator]
    end
    
    A --> G
    B --> G
    C --> G
    D --> G
    G --> E
    G --> F
    G --> H
    H --> I
    I --> J
    J --> K
    J --> L
    J --> M
    K --> N
    L --> N
    M --> N
    N --> Q
    N --> R
    N --> S
```

## 📊 Dados e Fontes

### 🔗 Fontes Públicas Utilizadas

| Fonte | Descrição | Atualização | URL |
|-------|-----------|-------------|-----|
| **Filas SUS SC** | Listas de espera por especialidade | Semanal | [dados.sc.gov.br](https://dados.sc.gov.br/dataset/listas-de-espera-no-sus) |
| **ANVISA** | Descontinuação de medicamentos | Mensal | [gov.br/anvisa](https://www.gov.br/anvisa/pt-br/acessoainformacao/dadosabertos) |
| **SNGPC** | Vendas de medicamentos controlados | Mensal | [dados.gov.br](https://dados.gov.br/dados/conjuntos-dados/venda-de-medicamentos-controlados) |
| **Curitiba** | Filas públicas municipais | Semanal | [transparencia.curitiba.pr.gov.br](https://www.transparencia.curitiba.pr.gov.br) |

### 📋 Modelo de Dados

**Tabelas Dimensionais**
- `dim_municipio` - Códigos IBGE, UF, nomes
- `dim_especialidade` - Especialidades médicas padronizadas
- `dim_medicamento` - DCB, classes terapêuticas

**Tabelas Fato**
- `fato_fila_diaria` - Filas por data/município/especialidade
- `fato_vendas_mensal` - Vendas por UF/DCB/mês
- `fato_evento_anvisa` - Eventos de descontinuação

**Tabelas de Previsão**
- `forecast_fila_semana` - Previsões com intervalos de confiança
- `shortage_risk_semana` - Probabilidades de desabastecimento

## 🚀 Quick Start

### 📋 Pré-requisitos

- **Docker** e **Docker Compose**
- **Python 3.11+**
- **Git**
- **Make** (opcional, para comandos simplificados)

### ⚡ Instalação Rápida

```bash
# Clone o repositório
git clone https://github.com/username/saude360-forecast.git
cd saude360-forecast

# Configure variáveis de ambiente
cp .env.example .env
# Edite .env com suas configurações

# Inicie os serviços
docker compose up -d

# Execute migrações e seed inicial
make setup

# Acesse a aplicação
# Dashboard: http://localhost:8501
# API Docs: http://localhost:8000/docs
# MLflow: http://localhost:5000
```

### 🔧 Desenvolvimento Local

```bash
# Instale dependências
pip install -r requirements-dev.txt

# Configure pre-commit hooks
pre-commit install

# Execute testes
pytest --cov=src tests/

# Inicie pipeline de dados
prefect server start
python -m pipelines.ingest_all
```

## 📖 Documentação

### 📚 Guias Disponíveis

- **[Guia do Usuário](docs/user-guide.md)** - Como interpretar previsões e usar o simulador
- **[Guia Técnico](docs/technical-guide.md)** - Arquitetura, modelos e pipelines
- **[API Reference](docs/api-reference.md)** - Documentação completa da API
- **[Guia de Desenvolvimento](docs/development-guide.md)** - Setup, testes e contribuições
- **[Model Cards](docs/model-cards/)** - Documentação detalhada dos modelos ML
- **[Data Sheets](docs/data-sheets/)** - Especificações dos datasets

### 🔬 Metodologia

**Modelos de Previsão de Filas**
- Baseline sazonal ingênuo
- SARIMAX com regressoras externas
- LightGBM com features engineered
- Ensemble com seleção automática por série

**Modelos de Risco de Desabastecimento**
- Classificação probabilística com LightGBM
- Features de tendência, volatilidade e eventos
- Calibração isotônica para probabilidades

**Validação e Métricas**
- Validação temporal com rolling origin
- MAE, RMSE, MAPE para regressão
- ROC AUC, PR AUC, Brier Score para classificação
- Cobertura de intervalos de confiança

## 🔌 API Endpoints

### 📊 Previsões
```http
GET /api/v1/waitlist/forecast?uf=SC&municipio=Florianopolis&especialidade=Cardiologia&horizon=12
```

### ⚠️ Riscos
```http
GET /api/v1/shortage/risk?uf=SC&dcb=AMOXICILINA&horizon=12
```

### 🔗 Correlações
```http
GET /api/v1/correlation?uf=SC&municipio=Florianopolis&especialidade=Ortopedia&dcb=CEFAZOLINA
```

### 🎯 Simulador
```http
POST /api/v1/what-if
Content-Type: application/json

{
  "municipio": "Florianopolis",
  "especialidade": "Cardiologia",
  "delta_capacidade": 50,
  "duracao_semanas": 8,
  "data_inicio": "2024-01-15"
}
```

## 📈 Métricas e Performance

### 🎯 Métricas de Modelo
- **Filas**: MAE < 2 semanas, RMSE < 3 semanas, Cobertura 80%/95%
- **Desabastecimento**: PR AUC > 0.75, Brier Score < 0.2
- **Latência**: API < 200ms p95, Pipeline < 30min

### 📊 Métricas Operacionais
- **Disponibilidade**: > 99.5% uptime
- **Frescor de Dados**: < 48h para dados críticos
- **Cobertura de Testes**: > 70% em src/

## 🛡️ Segurança e Compliance

### 🔒 Princípios de Segurança
- **Dados Públicos Apenas**: Sem informações pessoais ou sensíveis
- **Validação de Inputs**: Sanitização e validação rigorosa
- **Rate Limiting**: Proteção contra abuso da API
- **CORS Restrito**: Controle de acesso cross-origin

### ⚖️ Compliance
- **Licença MIT**: Código aberto e transparente
- **LGPD Compliant**: Sem dados pessoais
- **Fontes Documentadas**: Todas as fontes citadas e licenciadas

## 🤝 Contribuindo

### 🔄 Processo de Contribuição

1. **Fork** o repositório
2. **Crie** uma branch para sua feature (`git checkout -b feature/amazing-feature`)
3. **Commit** suas mudanças (`git commit -m 'Add amazing feature'`)
4. **Push** para a branch (`git push origin feature/amazing-feature`)
5. **Abra** um Pull Request

### 📋 Guidelines

- Siga o [Code of Conduct](CODE_OF_CONDUCT.md)
- Mantenha cobertura de testes > 70%
- Use Black/Isort/Ruff para formatação
- Documente novas funcionalidades
- Inclua testes para novas features

## 📄 Licença

Este projeto está licenciado sob a Licença MIT - veja o arquivo [LICENSE](LICENSE) para detalhes.

## 🙏 Agradecimentos

- **Governo de Santa Catarina** - Dados abertos de filas SUS
- **ANVISA** - Dados de medicamentos e descontinuações
- **Ministério da Saúde** - Dados SNGPC
- **Comunidade Open Source** - Ferramentas e bibliotecas utilizadas

## 📞 Contato

- **Autor**: [Seu Nome](https://github.com/username)
- **Email**: seu.email@exemplo.com
- **LinkedIn**: [linkedin.com/in/seuperfil](https://linkedin.com/in/seuperfil)
- **Issues**: [GitHub Issues](https://github.com/username/saude360-forecast/issues)

---

<div align="center">
  <strong>🏥 Saúde360 Forecast - Inteligência Artificial a Serviço da Saúde Pública 🏥</strong>
  <br>
  <em>Desenvolvido com ❤️ para o SUS e a sociedade brasileira</em>
</div>