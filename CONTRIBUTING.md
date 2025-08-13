# 🤝 Guia de Contribuição

Obrigado por considerar contribuir para o **Saúde360 Forecast**! Este documento fornece diretrizes e informações para ajudar você a contribuir de forma efetiva.

## 📋 Índice

- [Código de Conduta](#código-de-conduta)
- [Como Posso Contribuir?](#como-posso-contribuir)
- [Configuração do Ambiente](#configuração-do-ambiente)
- [Processo de Desenvolvimento](#processo-de-desenvolvimento)
- [Padrões de Código](#padrões-de-código)
- [Testes](#testes)
- [Documentação](#documentação)
- [Pull Requests](#pull-requests)
- [Reportando Bugs](#reportando-bugs)
- [Sugerindo Funcionalidades](#sugerindo-funcionalidades)
- [Comunidade](#comunidade)

## 📜 Código de Conduta

Este projeto adere ao [Contributor Covenant Code of Conduct](CODE_OF_CONDUCT.md). Ao participar, você concorda em seguir este código. Por favor, reporte comportamentos inaceitáveis para [saude360@exemplo.com](mailto:saude360@exemplo.com).

## 🚀 Como Posso Contribuir?

### 🐛 Reportando Bugs

Antes de criar um bug report:
- Verifique se o bug já foi reportado nas [issues existentes](https://github.com/seu-usuario/saude360-forecast/issues)
- Verifique se você está usando a versão mais recente
- Colete informações sobre o ambiente (OS, Python version, etc.)

**Como criar um bom bug report:**
1. Use um título claro e descritivo
2. Descreva os passos exatos para reproduzir o problema
3. Descreva o comportamento que você observou
4. Explique qual comportamento você esperava
5. Inclua screenshots se aplicável
6. Inclua informações do ambiente

### 💡 Sugerindo Funcionalidades

Antes de sugerir uma funcionalidade:
- Verifique se já existe uma sugestão similar
- Considere se a funcionalidade se alinha com os objetivos do projeto

**Como criar uma boa sugestão:**
1. Use um título claro e descritivo
2. Forneça uma descrição detalhada da funcionalidade
3. Explique por que esta funcionalidade seria útil
4. Forneça exemplos de como seria usada
5. Considere implementações alternativas

### 🔧 Contribuindo com Código

1. **Fork** o repositório
2. **Clone** seu fork localmente
3. **Crie uma branch** para sua funcionalidade
4. **Faça suas alterações**
5. **Teste** suas alterações
6. **Commit** suas alterações
7. **Push** para sua branch
8. **Abra um Pull Request**

### 📚 Melhorando a Documentação

- Corrija erros de digitação
- Melhore explicações
- Adicione exemplos
- Traduza documentação
- Crie tutoriais

## ⚙️ Configuração do Ambiente

### Pré-requisitos

- Python 3.10+
- Git
- PostgreSQL 13+ (para testes de integração)
- Redis 6+ (para testes de integração)

### Configuração Inicial

```bash
# 1. Fork e clone o repositório
git clone https://github.com/seu-usuario/saude360-forecast.git
cd saude360-forecast

# 2. Configure o repositório upstream
git remote add upstream https://github.com/original-usuario/saude360-forecast.git

# 3. Crie um ambiente virtual
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate  # Windows

# 4. Instale dependências de desenvolvimento
pip install -r requirements-dev.txt

# 5. Configure pre-commit hooks
pre-commit install

# 6. Configure variáveis de ambiente
cp .env.example .env
# Edite .env com suas configurações

# 7. Execute migrações de banco
alembic upgrade head

# 8. Verifique a instalação
make check-env
pytest tests/ -v
```

### Comandos Úteis

```bash
# Executar testes
make test

# Verificar qualidade do código
make lint

# Formatar código
make format

# Executar type checking
make typecheck

# Executar API
make run-api

# Executar UI
make run-ui

# Limpar cache e arquivos temporários
make clean
```

## 🔄 Processo de Desenvolvimento

### Workflow Git

1. **Sincronize com upstream**:
```bash
git checkout main
git pull upstream main
```

2. **Crie uma branch para sua funcionalidade**:
```bash
git checkout -b feature/nome-da-funcionalidade
# ou
git checkout -b fix/nome-do-bug
# ou
git checkout -b docs/nome-da-documentacao
```

3. **Faça commits pequenos e focados**:
```bash
git add .
git commit -m "feat: adiciona funcionalidade X"
```

4. **Mantenha sua branch atualizada**:
```bash
git fetch upstream
git rebase upstream/main
```

5. **Push e abra PR**:
```bash
git push origin feature/nome-da-funcionalidade
```

### Convenções de Branch

- `feature/`: Novas funcionalidades
- `fix/`: Correções de bugs
- `docs/`: Documentação
- `refactor/`: Refatorações
- `test/`: Adição/melhoria de testes
- `chore/`: Tarefas de manutenção

### Convenções de Commit

Usamos [Conventional Commits](https://www.conventionalcommits.org/):

```
<tipo>[escopo opcional]: <descrição>

[corpo opcional]

[rodapé opcional]
```

**Tipos:**
- `feat`: Nova funcionalidade
- `fix`: Correção de bug
- `docs`: Documentação
- `style`: Formatação (não afeta funcionalidade)
- `refactor`: Refatoração de código
- `test`: Adição/modificação de testes
- `chore`: Tarefas de manutenção
- `perf`: Melhoria de performance
- `ci`: Mudanças em CI/CD

**Exemplos:**
```bash
feat: adiciona endpoint para análise de risco
fix: corrige cálculo de previsão de demanda
docs: atualiza README com instruções de instalação
test: adiciona testes para modelo de forecasting
refactor: reorganiza estrutura de diretórios
```

## 📝 Padrões de Código

### Python Style Guide

Seguimos [PEP 8](https://pep8.org/) com algumas extensões:

- **Formatação**: Black (linha máxima: 88 caracteres)
- **Imports**: isort
- **Linting**: Flake8
- **Type Hints**: MyPy
- **Docstrings**: Google Style

### Estrutura de Código

```python
"""Módulo para análise de risco de medicamentos.

Este módulo contém classes e funções para analisar o risco de
desabastecimento de medicamentos usando técnicas de ML.

Example:
    >>> analyzer = RiskAnalyzer()
    >>> risk = analyzer.analyze_risk(data)
    >>> print(risk.risk_level)
    RiskLevel.HIGH
"""

from typing import List, Optional, Dict, Any
import logging

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class RiskAnalyzer:
    """Analisador de risco de desabastecimento.
    
    Esta classe implementa algoritmos de ML para identificar
    riscos de desabastecimento de medicamentos.
    
    Attributes:
        model: Modelo de ML treinado
        threshold: Limiar para classificação de risco
    
    Example:
        >>> analyzer = RiskAnalyzer(threshold=0.7)
        >>> analyzer.fit(training_data)
        >>> risk = analyzer.predict(new_data)
    """
    
    def __init__(self, threshold: float = 0.5) -> None:
        """Inicializa o analisador de risco.
        
        Args:
            threshold: Limiar para classificação de risco (0-1)
            
        Raises:
            ValueError: Se threshold não estiver entre 0 e 1
        """
        if not 0 <= threshold <= 1:
            raise ValueError("Threshold deve estar entre 0 e 1")
            
        self.threshold = threshold
        self.model = None
        logger.info(f"RiskAnalyzer inicializado com threshold={threshold}")
    
    def fit(self, data: List[Dict[str, Any]]) -> None:
        """Treina o modelo com dados históricos.
        
        Args:
            data: Lista de dicionários com dados históricos
            
        Raises:
            ValueError: Se dados estão vazios ou inválidos
        """
        if not data:
            raise ValueError("Dados não podem estar vazios")
            
        # Implementação do treinamento
        logger.info(f"Treinando modelo com {len(data)} amostras")
        # ...
    
    def predict(self, data: Dict[str, Any]) -> float:
        """Prediz o risco de desabastecimento.
        
        Args:
            data: Dados para predição
            
        Returns:
            Score de risco entre 0 e 1
            
        Raises:
            RuntimeError: Se modelo não foi treinado
        """
        if self.model is None:
            raise RuntimeError("Modelo deve ser treinado antes da predição")
            
        # Implementação da predição
        score = self.model.predict_proba([data])[0][1]
        logger.debug(f"Score de risco calculado: {score}")
        
        return score
```

### Padrões de Nomenclatura

- **Classes**: PascalCase (`RiskAnalyzer`)
- **Funções/Métodos**: snake_case (`analyze_risk`)
- **Variáveis**: snake_case (`risk_score`)
- **Constantes**: UPPER_SNAKE_CASE (`MAX_RISK_SCORE`)
- **Arquivos**: snake_case (`risk_models.py`)
- **Diretórios**: snake_case (`ml_models/`)

### Type Hints

Use type hints em todas as funções:

```python
from typing import List, Dict, Optional, Union, Any
from datetime import datetime

def calculate_risk(
    data: List[Dict[str, Any]], 
    threshold: float = 0.5,
    include_confidence: bool = False
) -> Union[float, tuple[float, float]]:
    """Calcula o risco de desabastecimento."""
    # implementação
    pass
```

### Error Handling

```python
import logging
from typing import Optional

logger = logging.getLogger(__name__)

def process_data(data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Processa dados de entrada."""
    try:
        # Validação
        if not data:
            raise ValueError("Dados não podem estar vazios")
            
        # Processamento
        result = transform_data(data)
        logger.info("Dados processados com sucesso")
        return result
        
    except ValueError as e:
        logger.error(f"Erro de validação: {e}")
        raise
    except Exception as e:
        logger.error(f"Erro inesperado no processamento: {e}")
        return None
```

## 🧪 Testes

### Estrutura de Testes

```
tests/
├── unit/                 # Testes unitários
│   ├── test_models.py
│   ├── test_services.py
│   └── test_utils.py
├── integration/          # Testes de integração
│   ├── test_api.py
│   ├── test_database.py
│   └── test_ml_pipeline.py
├── fixtures/             # Dados de teste
│   ├── sample_data.json
│   └── mock_responses.py
└── conftest.py          # Configuração pytest
```

### Escrevendo Testes

```python
import pytest
from unittest.mock import Mock, patch
from datetime import datetime

from src.ml.models.risk_models import RiskAnalyzer
from src.database.models import Medicamento


class TestRiskAnalyzer:
    """Testes para RiskAnalyzer."""
    
    def setup_method(self):
        """Setup executado antes de cada teste."""
        self.analyzer = RiskAnalyzer(threshold=0.7)
        self.sample_data = [
            {"medicamento_id": 1, "estoque": 100, "demanda": 50},
            {"medicamento_id": 2, "estoque": 20, "demanda": 80},
        ]
    
    def test_init_valid_threshold(self):
        """Testa inicialização com threshold válido."""
        analyzer = RiskAnalyzer(threshold=0.5)
        assert analyzer.threshold == 0.5
        assert analyzer.model is None
    
    def test_init_invalid_threshold(self):
        """Testa inicialização com threshold inválido."""
        with pytest.raises(ValueError, match="Threshold deve estar entre 0 e 1"):
            RiskAnalyzer(threshold=1.5)
    
    def test_fit_empty_data(self):
        """Testa treinamento com dados vazios."""
        with pytest.raises(ValueError, match="Dados não podem estar vazios"):
            self.analyzer.fit([])
    
    def test_fit_valid_data(self):
        """Testa treinamento com dados válidos."""
        self.analyzer.fit(self.sample_data)
        assert self.analyzer.model is not None
    
    def test_predict_without_training(self):
        """Testa predição sem treinamento."""
        with pytest.raises(RuntimeError, match="Modelo deve ser treinado"):
            self.analyzer.predict({"estoque": 50, "demanda": 100})
    
    @patch('src.ml.models.risk_models.logger')
    def test_predict_with_training(self, mock_logger):
        """Testa predição após treinamento."""
        self.analyzer.fit(self.sample_data)
        
        result = self.analyzer.predict({"estoque": 30, "demanda": 80})
        
        assert isinstance(result, float)
        assert 0 <= result <= 1
        mock_logger.debug.assert_called_once()
    
    def test_integration_with_database(self, db_session):
        """Teste de integração com banco de dados."""
        # Criar dados de teste
        medicamento = Medicamento(nome="Paracetamol", codigo="PAR001")
        db_session.add(medicamento)
        db_session.commit()
        
        # Testar análise
        data = {"medicamento_id": medicamento.id, "estoque": 50}
        self.analyzer.fit([data])
        risk = self.analyzer.predict(data)
        
        assert isinstance(risk, float)


@pytest.mark.integration
class TestRiskAnalyzerIntegration:
    """Testes de integração para RiskAnalyzer."""
    
    def test_full_pipeline(self, sample_data, db_session):
        """Testa pipeline completo de análise de risco."""
        # Setup
        analyzer = RiskAnalyzer()
        
        # Treinamento
        analyzer.fit(sample_data)
        
        # Predição
        risk = analyzer.predict(sample_data[0])
        
        # Validação
        assert 0 <= risk <= 1
        assert analyzer.model is not None


@pytest.mark.performance
class TestRiskAnalyzerPerformance:
    """Testes de performance para RiskAnalyzer."""
    
    def test_prediction_time(self, large_dataset):
        """Testa tempo de predição com dataset grande."""
        analyzer = RiskAnalyzer()
        analyzer.fit(large_dataset[:1000])  # Treina com subset
        
        import time
        start_time = time.time()
        
        for data_point in large_dataset[1000:1100]:
            analyzer.predict(data_point)
        
        elapsed_time = time.time() - start_time
        
        # Deve processar 100 predições em menos de 1 segundo
        assert elapsed_time < 1.0
```

### Executando Testes

```bash
# Todos os testes
pytest

# Testes específicos
pytest tests/unit/test_risk_models.py

# Testes com coverage
pytest --cov=src --cov-report=html

# Testes de performance
pytest -m performance

# Testes de integração
pytest -m integration

# Testes paralelos
pytest -n auto

# Testes verbosos
pytest -v
```

### Fixtures

```python
# conftest.py
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from src.database.base import Base
from src.api.main import app


@pytest.fixture(scope="session")
def engine():
    """Engine de banco de dados para testes."""
    return create_engine("sqlite:///:memory:")


@pytest.fixture(scope="session")
def tables(engine):
    """Cria tabelas para testes."""
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture
def db_session(engine, tables):
    """Sessão de banco de dados para testes."""
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.rollback()
    session.close()


@pytest.fixture
def client():
    """Cliente de teste para API."""
    return TestClient(app)


@pytest.fixture
def sample_data():
    """Dados de exemplo para testes."""
    return [
        {"medicamento_id": 1, "estoque": 100, "demanda": 50},
        {"medicamento_id": 2, "estoque": 20, "demanda": 80},
        {"medicamento_id": 3, "estoque": 200, "demanda": 30},
    ]


@pytest.fixture
def large_dataset():
    """Dataset grande para testes de performance."""
    import random
    return [
        {
            "medicamento_id": i,
            "estoque": random.randint(10, 500),
            "demanda": random.randint(20, 200)
        }
        for i in range(10000)
    ]
```

## 📚 Documentação

### Docstrings

Use Google Style docstrings:

```python
def calculate_forecast(
    data: List[Dict[str, Any]], 
    horizon: int = 30,
    model_type: str = "random_forest"
) -> Dict[str, Any]:
    """Calcula previsão de demanda para medicamentos.
    
    Esta função utiliza algoritmos de Machine Learning para prever
    a demanda futura de medicamentos baseada em dados históricos.
    
    Args:
        data: Lista de dicionários com dados históricos de demanda.
            Cada dicionário deve conter as chaves 'date', 'quantity',
            e 'medicamento_id'.
        horizon: Número de dias para previsão. Deve ser positivo.
        model_type: Tipo de modelo ML a ser usado. Opções disponíveis:
            - 'random_forest': Random Forest Regressor
            - 'gradient_boosting': Gradient Boosting Regressor
            - 'linear_regression': Linear Regression
    
    Returns:
        Dicionário contendo:
            - 'predictions': Lista de valores previstos
            - 'confidence_intervals': Intervalos de confiança
            - 'model_metrics': Métricas do modelo (MAE, RMSE, R²)
            - 'feature_importance': Importância das features
    
    Raises:
        ValueError: Se data estiver vazio ou horizon for não-positivo
        KeyError: Se data não contiver as chaves obrigatórias
        ModelNotFoundError: Se model_type não for suportado
    
    Example:
        >>> data = [
        ...     {'date': '2024-01-01', 'quantity': 100, 'medicamento_id': 1},
        ...     {'date': '2024-01-02', 'quantity': 120, 'medicamento_id': 1}
        ... ]
        >>> result = calculate_forecast(data, horizon=7)
        >>> print(result['predictions'])
        [110.5, 115.2, 118.7, 122.1, 125.8, 129.3, 132.9]
    
    Note:
        Esta função requer pelo menos 30 pontos de dados históricos
        para gerar previsões confiáveis. Para datasets menores,
        considere usar modelos mais simples.
    
    See Also:
        validate_forecast_data: Valida dados de entrada
        evaluate_forecast_model: Avalia performance do modelo
    """
    # Implementação
    pass
```

### README e Documentação

- Mantenha o README atualizado
- Documente mudanças no CHANGELOG
- Adicione exemplos práticos
- Inclua diagramas quando necessário
- Documente APIs com OpenAPI/Swagger

## 🔄 Pull Requests

### Checklist do PR

Antes de abrir um PR, verifique:

- [ ] Código segue os padrões estabelecidos
- [ ] Testes foram adicionados/atualizados
- [ ] Todos os testes passam
- [ ] Documentação foi atualizada
- [ ] CHANGELOG foi atualizado (se aplicável)
- [ ] Commits seguem convenções
- [ ] Branch está atualizada com main
- [ ] PR tem descrição clara

### Template de PR

```markdown
## Descrição

Descreva brevemente as mudanças implementadas.

## Tipo de Mudança

- [ ] Bug fix (mudança que corrige um problema)
- [ ] Nova funcionalidade (mudança que adiciona funcionalidade)
- [ ] Breaking change (mudança que quebra compatibilidade)
- [ ] Documentação (mudança apenas na documentação)
- [ ] Refatoração (mudança que não adiciona funcionalidade nem corrige bugs)
- [ ] Performance (mudança que melhora performance)
- [ ] Testes (adição ou correção de testes)

## Como Testar

1. Descreva os passos para testar as mudanças
2. Inclua comandos específicos se necessário
3. Mencione dados de teste necessários

## Checklist

- [ ] Meu código segue os padrões do projeto
- [ ] Realizei self-review do código
- [ ] Comentei código complexo quando necessário
- [ ] Fiz mudanças correspondentes na documentação
- [ ] Minhas mudanças não geram novos warnings
- [ ] Adicionei testes que provam que minha correção/funcionalidade funciona
- [ ] Testes unitários novos e existentes passam localmente
- [ ] Mudanças dependentes foram mergeadas e publicadas

## Screenshots (se aplicável)

Adicione screenshots para mudanças na UI.

## Notas Adicionais

Qualquer informação adicional relevante para os revisores.
```

### Processo de Review

1. **Automated Checks**: CI/CD deve passar
2. **Code Review**: Pelo menos 1 aprovação necessária
3. **Testing**: Revisor deve testar as mudanças
4. **Documentation**: Verificar se documentação está adequada
5. **Merge**: Squash and merge preferido

## 🐛 Reportando Bugs

### Template de Bug Report

```markdown
**Descrição do Bug**
Descrição clara e concisa do bug.

**Para Reproduzir**
Passos para reproduzir o comportamento:
1. Vá para '...'
2. Clique em '....'
3. Role para baixo até '....'
4. Veja o erro

**Comportamento Esperado**
Descrição clara do que você esperava que acontecesse.

**Screenshots**
Se aplicável, adicione screenshots para ajudar a explicar o problema.

**Ambiente:**
 - OS: [e.g. Windows 10, Ubuntu 20.04]
 - Python Version: [e.g. 3.11.0]
 - Versão do Projeto: [e.g. 1.0.0]
 - Browser (se aplicável): [e.g. Chrome 91.0]

**Logs**
```
Cole logs relevantes aqui
```

**Contexto Adicional**
Qualquer outro contexto sobre o problema.
```

## 💡 Sugerindo Funcionalidades

### Template de Feature Request

```markdown
**A sua solicitação de funcionalidade está relacionada a um problema? Descreva.**
Descrição clara do problema. Ex. Estou sempre frustrado quando [...]

**Descreva a solução que você gostaria**
Descrição clara e concisa do que você quer que aconteça.

**Descreva alternativas que você considerou**
Descrição clara de soluções ou funcionalidades alternativas que você considerou.

**Contexto adicional**
Adicione qualquer outro contexto ou screenshots sobre a solicitação de funcionalidade aqui.

**Prioridade**
- [ ] Baixa
- [ ] Média
- [ ] Alta
- [ ] Crítica

**Impacto Estimado**
- [ ] Pequeno (poucos usuários)
- [ ] Médio (alguns usuários)
- [ ] Grande (muitos usuários)
- [ ] Crítico (todos os usuários)
```

## 🏷️ Labels e Milestones

### Labels

- `bug`: Algo não está funcionando
- `enhancement`: Nova funcionalidade ou solicitação
- `documentation`: Melhorias ou adições à documentação
- `good first issue`: Boa para novos contribuidores
- `help wanted`: Ajuda extra é desejada
- `question`: Mais informações são solicitadas
- `wontfix`: Isso não será trabalhado
- `duplicate`: Esta issue ou pull request já existe
- `invalid`: Isso não parece certo
- `priority:high`: Alta prioridade
- `priority:medium`: Média prioridade
- `priority:low`: Baixa prioridade

### Milestones

- `v1.0.0`: Primeira versão estável
- `v1.1.0`: Próxima versão minor
- `Backlog`: Funcionalidades futuras

## 🌍 Comunidade

### Canais de Comunicação

- **GitHub Issues**: Para bugs e feature requests
- **GitHub Discussions**: Para discussões gerais
- **Email**: saude360@exemplo.com
- **Discord**: [Link do servidor](https://discord.gg/exemplo)

### Eventos

- **Weekly Standup**: Segundas-feiras às 10h
- **Monthly Review**: Primeira sexta-feira do mês
- **Quarterly Planning**: Início de cada trimestre

### Reconhecimento

Contribuidores são reconhecidos:

- No arquivo CONTRIBUTORS.md
- Em releases notes
- Em posts de blog
- Com badges especiais

## 📋 Recursos Adicionais

- [Documentação Técnica](docs/technical-architecture.md)
- [Guia de Desenvolvimento](docs/development-guide.md)
- [API Documentation](http://localhost:8000/docs)
- [Roadmap do Projeto](ROADMAP.md)
- [FAQ](docs/FAQ.md)

## 🙏 Agradecimentos

Obrigado por contribuir para o Saúde360 Forecast! Sua ajuda torna este projeto melhor para toda a comunidade de saúde pública.

---

**Lembre-se**: Contribuições pequenas são tão valiosas quanto grandes. Não hesite em contribuir!