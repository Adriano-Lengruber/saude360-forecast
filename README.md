# Saúde360 Forecast 🏥📊

> Sistema de previsão inteligente para filas do SUS e desabastecimento de medicamentos em Santa Catarina

## 📋 Visão Geral

O **Saúde360 Forecast** é uma plataforma de análise preditiva desenvolvida para auxiliar gestores de saúde pública na tomada de decisões estratégicas. O sistema utiliza algoritmos de Machine Learning para prever:

- 🕐 **Tempos de espera** em filas do SUS por especialidade e município
- 💊 **Risco de desabastecimento** de medicamentos essenciais
- 📈 **Simulações "what-if"** para planejamento de cenários

## 🏗️ Arquitetura

```
📦 Saúde360 Forecast
├── 🔧 src/
│   ├── 🚀 api/              # API FastAPI
│   │   ├── main.py          # Aplicação principal
│   │   ├── database.py      # Conexão com banco
│   │   └── routers/         # Endpoints da API
│   ├── 🎨 frontend/         # Interface Streamlit
│   │   ├── app.py           # Dashboard principal
│   │   └── pages/           # Páginas específicas
│   ├── 🤖 models/           # Modelos de ML
│   │   ├── base/            # Classe base
│   │   ├── queue/           # Previsão de filas
│   │   └── shortage/        # Risco de desabastecimento
│   ├── 📊 data/             # Conectores de dados
│   │   └── connectors/      # SUS, ANVISA, etc.
│   ├── 🗄️ database/         # Configuração do banco
│   │   └── setup.py         # Script de inicialização
│   └── 🛠️ utils/            # Utilitários
├── 🐳 docker-compose.yml    # Serviços Docker
├── 📋 requirements.txt      # Dependências Python
├── ⚙️ setup_dev_environment.py # Setup automatizado
└── 📚 .trae/documents/      # Documentação técnica
```

## 🚀 Quick Start

### Pré-requisitos

- 🐍 **Python 3.9+**
- 🐳 **Docker & Docker Compose**
- 🔧 **Git**

### Instalação Automatizada

```bash
# 1. Clone o repositório
git clone <repository-url>
cd Proj_Data_Science

# 2. Execute o setup automatizado
python setup_dev_environment.py
```

O script automatizado irá:
- ✅ Verificar requisitos do sistema
- 📦 Instalar dependências Python
- 🐳 Iniciar serviços Docker (PostgreSQL, Redis, PgAdmin)
- 🗄️ Configurar banco de dados com dados de exemplo
- 📝 Criar arquivos de configuração

### Instalação Manual

<details>
<summary>Clique para ver instruções manuais</summary>

```bash
# 1. Instalar dependências Python
pip install -r requirements.txt

# 2. Iniciar serviços Docker
docker-compose up -d

# 3. Aguardar serviços ficarem prontos
sleep 10

# 4. Configurar banco de dados
python -c "import asyncio; from src.database.setup import setup_database; asyncio.run(setup_database('postgresql://postgres:password@localhost:5432/saude360_forecast', reset_if_exists=True))"
```

</details>

### Inicialização dos Serviços

```bash
# Terminal 1: API FastAPI
python scripts/start_api.py

# Terminal 2: Interface Streamlit
python scripts/start_streamlit.py
```

## 🌐 Acesso às Aplicações

| Serviço | URL | Descrição |
|---------|-----|-----------|
| 🎨 **Streamlit Dashboard** | http://localhost:8501 | Interface principal do usuário |
| 🚀 **API FastAPI** | http://localhost:8000 | API REST para integração |
| 📖 **API Documentation** | http://localhost:8000/docs | Documentação interativa da API |
| 🗄️ **PgAdmin** | http://localhost:8080 | Administração do banco de dados |
| 📊 **Prometheus** | http://localhost:9090 | Métricas de monitoramento |

## 🔑 Credenciais Padrão

### Sistema
- **Admin**: `admin@saude360.gov.br` / `admin123`

### PgAdmin
- **Email**: `admin@saude360.local`
- **Senha**: `admin123`

### Banco de dados
- **Host**: `localhost:5432`
- **Database**: `saude360_forecast`
- **User**: `postgres`
- **Password**: `password`

## 📊 Funcionalidades

### 🕐 Previsão de Filas do SUS

- Análise histórica de tempos de espera
- Previsões por município e especialidade
- Intervalos de confiança
- Alertas de deterioração
- Comparação entre regiões

### 💊 Análise de Risco de Desabastecimento

- Monitoramento da cadeia de suprimentos
- Previsão de probabilidade de desabastecimento
- Alertas por nível de criticidade
- Recomendações de ação
- Análise de medicamentos alternativos

### 🎯 Simulações "What-If"

- Cenários de aumento/redução de capacidade
- Impacto de mudanças na demanda
- Análise de investimentos
- Otimização de recursos

## 🤖 Modelos de Machine Learning

### Previsão de Filas
- **Algoritmo**: LightGBM / Random Forest
- **Features**: Dados históricos, sazonalidade, eventos especiais
- **Métricas**: MAPE, RMSE, Directional Accuracy

### Risco de Desabastecimento
- **Algoritmo**: LightGBM / XGBoost
- **Features**: Estoque, demanda, fornecedores, eventos ANVISA
- **Métricas**: Precision@K, Recall@K, AUC-ROC

## 📊 Dados de Exemplo

O sistema inclui dados simulados para desenvolvimento:

- **5 municípios** de Santa Catarina
- **7 especialidades** médicas
- **5 medicamentos** essenciais
- **12 meses** de dados históricos
- **Alertas e eventos** simulados

## 🔧 Desenvolvimento

### Estrutura de Dados

```sql
-- Principais tabelas
municipalities       -- Municípios de SC
medical_specialties  -- Especialidades médicas
queue_history        -- Histórico de filas
medications          -- Medicamentos RENAME
supply_chain         -- Cadeia de suprimentos
shortage_alerts      -- Alertas de desabastecimento
```

### API Endpoints

```
GET  /health                    # Status da aplicação
POST /forecast/queue           # Previsão de fila
POST /shortage/risk            # Análise de risco
POST /simulation/scenario      # Simulação de cenário
GET  /data/municipalities      # Lista municípios
GET  /data/specialties         # Lista especialidades
```

### Testes

```bash
# Executar testes
pytest tests/ -v

# Cobertura de código
pytest --cov=src tests/

# Testes de integração
pytest tests/integration/ -v
```

### Linting e Formatação

```bash
# Formatação de código
black src/ tests/
isort src/ tests/

# Verificação de qualidade
flake8 src/ tests/
mypy src/
```

## 🐳 Docker

### Serviços Disponíveis

- **PostgreSQL 15**: Banco de dados principal
- **Redis 7**: Cache e sessões
- **PgAdmin 4**: Interface de administração

### Comandos Úteis

```bash
# Iniciar todos os serviços
docker-compose up -d

# Ver logs
docker-compose logs -f

# Parar serviços
docker-compose down

# Resetar volumes (CUIDADO: apaga dados)
docker-compose down -v
```

## 📈 Monitoramento

### Métricas Disponíveis

- Tempo de resposta da API
- Uso de recursos (CPU, memória)
- Número de previsões realizadas
- Taxa de erro dos modelos
- Conexões ativas no banco

### Logs

```bash
# Logs da aplicação
tail -f logs/app.log

# Logs do setup
tail -f setup.log

# Logs do Docker
docker-compose logs -f postgres
```

## 🚨 Troubleshooting

### Problemas Comuns

**Erro de conexão com banco:**
```bash
# Verificar se PostgreSQL está rodando
docker-compose ps postgres

# Reiniciar serviços
docker-compose restart postgres
```

**Dependências Python:**
```bash
# Reinstalar dependências
pip install -r requirements.txt --force-reinstall
```

**Porta já em uso:**
```bash
# Verificar processos usando a porta
netstat -tulpn | grep :8000

# Matar processo
kill -9 <PID>
```

### Logs de Debug

```bash
# Habilitar debug no .env
DEBUG=true
LOG_LEVEL=DEBUG

# Reiniciar aplicação
```

## 🤝 Contribuição

1. Fork o projeto
2. Crie uma branch para sua feature (`git checkout -b feature/AmazingFeature`)
3. Commit suas mudanças (`git commit -m 'Add some AmazingFeature'`)
4. Push para a branch (`git push origin feature/AmazingFeature`)
5. Abra um Pull Request

### Padrões de Código

- Use **Black** para formatação
- Siga **PEP 8** para estilo
- Adicione **docstrings** em funções públicas
- Escreva **testes** para novas funcionalidades
- Mantenha **cobertura > 80%**

## 📄 Licença

Este projeto está sob a licença MIT. Veja o arquivo `LICENSE` para mais detalhes.

## 📞 Suporte

- 📧 **Email**: suporte@saude360.gov.br
- 📖 **Documentação**: [Link para docs]
- 🐛 **Issues**: [Link para issues]
- 💬 **Discussões**: [Link para discussões]

---

<div align="center">

**Desenvolvido com ❤️ para a saúde pública de Santa Catarina**

[![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)](https://fastapi.tiangolo.com)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.28+-red.svg)](https://streamlit.io)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15+-blue.svg)](https://postgresql.org)
[![Docker](https://img.shields.io/badge/Docker-Ready-blue.svg)](https://docker.com)

</div>