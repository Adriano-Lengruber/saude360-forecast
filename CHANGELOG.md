# Changelog

Todas as mudanças notáveis neste projeto serão documentadas neste arquivo.

O formato é baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.0.0/),
e este projeto adere ao [Semantic Versioning](https://semver.org/lang/pt-BR/).

## [Não Lançado]

### Adicionado
- Sistema completo de previsão de demanda de medicamentos
- Análise de risco de desabastecimento com ML
- Dashboard interativo com Streamlit
- API RESTful com FastAPI
- Pipelines de ML com Prefect
- Tracking de experimentos com MLflow
- Testes automatizados (unitários, integração, API)
- CI/CD com GitHub Actions
- Containerização com Docker
- Documentação completa

## [0.1.0] - 2024-01-15

### Adicionado
- Estrutura inicial do projeto
- Configuração de dependências Python
- Modelos de banco de dados SQLAlchemy
- Schemas Pydantic para validação
- Routers FastAPI básicos
- Interface Streamlit inicial
- Modelos de Machine Learning:
  - TimeSeriesForecaster (Random Forest, Gradient Boosting, ARIMA)
  - RiskAnalyzer para análise de risco
  - EnsembleForecaster para combinação de modelos
- Pipelines Prefect:
  - Pipeline de previsão de demanda
  - Pipeline de análise de risco
- Configuração Docker e docker-compose
- Scripts de setup e verificação de ambiente
- Makefile para automação de tarefas
- Testes unitários e de integração
- Configuração de CI/CD
- Documentação técnica e guias

### Funcionalidades
- ✅ CRUD completo para municípios e medicamentos
- ✅ Gestão de estoque com alertas de baixo estoque
- ✅ Previsão de demanda com múltiplos algoritmos
- ✅ Análise de risco com classificação automática
- ✅ Dashboard com visualizações interativas
- ✅ API documentada com OpenAPI/Swagger
- ✅ Sistema de cache com Redis
- ✅ Logging estruturado
- ✅ Monitoramento de performance
- ✅ Validação de dados robusta
- ✅ Tratamento de erros abrangente

### Técnico
- ✅ Arquitetura modular e escalável
- ✅ Padrões de código consistentes
- ✅ Type hints em todo o código
- ✅ Documentação de API automática
- ✅ Testes com cobertura > 80%
- ✅ Linting e formatação automática
- ✅ Segurança com validação de entrada
- ✅ Performance otimizada com cache
- ✅ Containerização para deploy
- ✅ CI/CD automatizado

### Dependências Principais
- Python 3.11+
- FastAPI 0.104+
- Streamlit 1.28+
- SQLAlchemy 2.0+
- Pandas 2.1+
- Scikit-learn 1.3+
- Prefect 2.14+
- MLflow 2.8+
- PostgreSQL 13+
- Redis 6+

---

## Formato do Changelog

### Tipos de Mudanças
- `Adicionado` para novas funcionalidades
- `Alterado` para mudanças em funcionalidades existentes
- `Descontinuado` para funcionalidades que serão removidas
- `Removido` para funcionalidades removidas
- `Corrigido` para correções de bugs
- `Segurança` para vulnerabilidades corrigidas

### Versionamento Semântico
- **MAJOR**: Mudanças incompatíveis na API
- **MINOR**: Funcionalidades adicionadas de forma compatível
- **PATCH**: Correções de bugs compatíveis

### Exemplo de Entrada
```markdown
## [1.0.0] - 2024-02-01

### Adicionado
- Nova funcionalidade X
- Suporte para Y

### Alterado
- Melhoria na performance de Z
- Atualização da interface W

### Corrigido
- Bug na função A
- Problema de memória em B

### Removido
- Funcionalidade obsoleta C
```