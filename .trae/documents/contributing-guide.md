# Guia de Contribuição - Saúde360 Forecast

## 🎯 Bem-vindo ao Projeto!

Obrigado pelo seu interesse em contribuir para o Saúde360 Forecast! Este projeto visa democratizar o acesso a informações de saúde pública através de previsões inteligentes de filas do SUS e riscos de desabastecimento de medicamentos.

## 📋 Índice

- [Como Contribuir](#como-contribuir)
- [Configuração do Ambiente](#configuração-do-ambiente)
- [Padrões de Desenvolvimento](#padrões-de-desenvolvimento)
- [Processo de Pull Request](#processo-de-pull-request)
- [Tipos de Contribuição](#tipos-de-contribuição)
- [Governança do Projeto](#governança-do-projeto)
- [Código de Conduta](#código-de-conduta)
- [Reconhecimento](#reconhecimento)

## 🚀 Como Contribuir

### 1. Encontre uma Issue

Visite nossa [página de issues](https://github.com/saude360/forecast/issues) e procure por:
- 🟢 **good first issue**: Ideal para novos contribuidores
- 🔵 **help wanted**: Precisamos de ajuda específica
- 🟡 **enhancement**: Novas funcionalidades
- 🔴 **bug**: Correções necessárias

### 2. Fork e Clone

```bash
# Fork o repositório no GitHub, depois:
git clone https://github.com/SEU_USERNAME/saude360-forecast.git
cd saude360-forecast

# Adicione o repositório original como upstream
git remote add upstream https://github.com/saude360/forecast.git
```

### 3. Crie uma Branch

```bash
# Sempre crie uma nova branch para sua contribuição
git checkout -b feature/nome-da-funcionalidade
# ou
git checkout -b fix/nome-do-bug
# ou
git checkout -b docs/melhoria-documentacao
```

### 4. Faça suas Alterações

Siga nossos [padrões de desenvolvimento](#padrões-de-desenvolvimento) e certifique-se de:
- ✅ Escrever testes para novas funcionalidades
- ✅ Atualizar documentação quando necessário
- ✅ Seguir convenções de código
- ✅ Adicionar docstrings apropriadas

### 5. Teste suas Alterações

```bash
# Execute todos os testes
make test

# Execute linting
make lint

# Execute verificação de tipos
make type-check

# Execute testes de integração
make test-integration
```

### 6. Commit e Push

```bash
# Faça commits seguindo o padrão Conventional Commits
git add .
git commit -m "feat: adiciona previsão de risco para medicamentos controlados"
git push origin feature/nome-da-funcionalidade
```

### 7. Abra um Pull Request

Abra um PR no GitHub seguindo nosso [template de PR](#template-de-pull-request).

## 🛠️ Configuração do Ambiente

### Pré-requisitos

- Python 3.11+
- Docker e Docker Compose
- Git
- Make (opcional, mas recomendado)

### Setup Rápido

```bash
# Clone o repositório
git clone https://github.com/saude360/forecast.git
cd saude360-forecast

# Configure o ambiente virtual
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate  # Windows

# Instale dependências de desenvolvimento
pip install -r requirements/dev.txt

# Configure variáveis de ambiente
cp .env.example .env
# Edite .env com suas configurações

# Inicie serviços de desenvolvimento
docker-compose -f docker-compose.dev.yml up -d

# Execute migrações
alembic upgrade head

# Carregue dados de exemplo
python scripts/load_sample_data.py

# Execute testes para verificar setup
pytest tests/ -v
```

### Estrutura do Projeto

```
saude360-forecast/
├── src/                    # Código fonte principal
│   ├── api/               # FastAPI backend
│   ├── ml/                # Modelos de Machine Learning
│   ├── data/              # Pipelines de dados
│   ├── ui/                # Interface Streamlit
│   └── shared/            # Código compartilhado
├── tests/                 # Testes automatizados
│   ├── unit/             # Testes unitários
│   ├── integration/      # Testes de integração
│   └── e2e/              # Testes end-to-end
├── docs/                  # Documentação
├── scripts/               # Scripts utilitários
├── docker/                # Dockerfiles
├── .github/               # GitHub Actions
├── requirements/          # Dependências
└── data/                  # Dados e schemas
```

## 📏 Padrões de Desenvolvimento

### Convenções de Código

#### Python

```python
# Use type hints sempre
def predict_waitlist(
    municipality: str,
    specialty: str,
    horizon: int = 12
) -> List[WaitlistPrediction]:
    """Prediz tempo de espera para especialidade médica.
    
    Args:
        municipality: Nome do município
        specialty: Especialidade médica
        horizon: Horizonte de previsão em semanas
        
    Returns:
        Lista de previsões por semana
        
    Raises:
        ValueError: Se município ou especialidade não encontrados
    """
    pass

# Use dataclasses para estruturas de dados
@dataclass
class WaitlistPrediction:
    week: date
    median_weeks: float
    confidence_interval_80: Tuple[float, float]
    confidence_interval_95: Tuple[float, float]

# Use enums para constantes
class RiskLevel(Enum):
    LOW = "baixo"
    MEDIUM = "médio"
    HIGH = "alto"

# Logging estruturado
import structlog

logger = structlog.get_logger()

def process_data(data: pd.DataFrame) -> pd.DataFrame:
    logger.info(
        "processing_data",
        rows=len(data),
        columns=list(data.columns)
    )
    # ...
    return processed_data
```

#### Formatação e Linting

```bash
# Black para formatação
black src/ tests/ --line-length 88

# isort para imports
isort src/ tests/ --profile black

# flake8 para linting
flake8 src/ tests/ --max-line-length 88 --extend-ignore E203,W503

# mypy para type checking
mypy src/ --strict
```

### Convenções de Commit

Usamos [Conventional Commits](https://www.conventionalcommits.org/):

```bash
# Formato: <tipo>[escopo opcional]: <descrição>

# Tipos principais:
feat: nova funcionalidade
fix: correção de bug
docs: mudanças na documentação
style: formatação, sem mudança de lógica
refactor: refatoração de código
test: adição ou correção de testes
chore: tarefas de manutenção

# Exemplos:
feat(api): adiciona endpoint para simulação what-if
fix(ml): corrige cálculo de intervalo de confiança
docs(readme): atualiza instruções de instalação
test(data): adiciona testes para pipeline de ingestão
refactor(ui): simplifica componente de gráficos
```

### Testes

#### Estrutura de Testes

```python
# tests/unit/test_ml_models.py
import pytest
from unittest.mock import Mock, patch
from src.ml.models import WaitlistPredictor

class TestWaitlistPredictor:
    @pytest.fixture
    def predictor(self):
        return WaitlistPredictor(model_version="test")
    
    @pytest.fixture
    def sample_data(self):
        return pd.DataFrame({
            'municipality': ['Florianópolis'] * 100,
            'specialty': ['Cardiologia'] * 100,
            'queue_size': range(100),
            'date': pd.date_range('2020-01-01', periods=100, freq='W')
        })
    
    def test_predict_returns_correct_format(self, predictor, sample_data):
        """Testa se previsão retorna formato correto."""
        predictions = predictor.predict(
            data=sample_data,
            horizon=4
        )
        
        assert len(predictions) == 4
        assert all(isinstance(p.median_weeks, float) for p in predictions)
        assert all(len(p.confidence_interval_80) == 2 for p in predictions)
    
    @patch('src.ml.models.mlflow.load_model')
    def test_predict_with_mocked_model(self, mock_load_model, predictor):
        """Testa previsão com modelo mockado."""
        mock_model = Mock()
        mock_model.predict.return_value = [1.0, 2.0, 3.0, 4.0]
        mock_load_model.return_value = mock_model
        
        # Test implementation
        pass
    
    @pytest.mark.integration
    def test_predict_with_real_data(self, predictor):
        """Teste de integração com dados reais."""
        # Carrega dados de teste
        data = load_test_data('waitlist_sample.csv')
        
        predictions = predictor.predict(data, horizon=2)
        
        # Validações específicas
        assert all(p.median_weeks > 0 for p in predictions)
        assert predictions[0].median_weeks < predictions[1].median_weeks
```

#### Cobertura de Testes

```bash
# Execute com cobertura
pytest tests/ --cov=src --cov-report=html --cov-report=term

# Meta: manter cobertura > 85%
# Arquivos críticos (ml/, api/endpoints/) devem ter > 95%
```

### Documentação

#### Docstrings

```python
def calculate_shortage_risk(
    medication_data: pd.DataFrame,
    events_data: pd.DataFrame,
    horizon_weeks: int = 12
) -> List[ShortageRisk]:
    """Calcula risco de desabastecimento para medicamentos.
    
    Esta função utiliza dados históricos de vendas e eventos de
    descontinuação para prever probabilidades de desabastecimento.
    
    Args:
        medication_data: DataFrame com dados de vendas/estoque
            Colunas obrigatórias: ['dcb', 'date', 'quantity', 'uf']
        events_data: DataFrame com eventos ANVISA
            Colunas obrigatórias: ['dcb', 'event_date', 'event_type']
        horizon_weeks: Horizonte de previsão em semanas (1-52)
    
    Returns:
        Lista de objetos ShortageRisk com previsões por semana
        
    Raises:
        ValueError: Se dados obrigatórios estão ausentes
        ModelNotFoundError: Se modelo não está disponível
        
    Example:
        >>> med_data = load_medication_data('SC', '2023-01-01', '2024-01-01')
        >>> events = load_anvisa_events('2023-01-01', '2024-01-01')
        >>> risks = calculate_shortage_risk(med_data, events, horizon_weeks=8)
        >>> print(f"Risco para semana 1: {risks[0].risk_probability:.2%}")
        Risco para semana 1: 15.30%
    
    Note:
        - Modelo é retreinado semanalmente
        - Previsões são probabilísticas, não determinísticas
        - Considere fatores externos não capturados pelo modelo
    """
    pass
```

#### README e Documentação

- Mantenha README.md atualizado
- Documente mudanças em CHANGELOG.md
- Atualize docs/ para mudanças significativas
- Use diagramas Mermaid para fluxos complexos

## 🔄 Processo de Pull Request

### Template de Pull Request

```markdown
## 📝 Descrição

Descreva brevemente as mudanças implementadas.

## 🎯 Tipo de Mudança

- [ ] 🐛 Bug fix (mudança que corrige um problema)
- [ ] ✨ Nova funcionalidade (mudança que adiciona funcionalidade)
- [ ] 💥 Breaking change (mudança que quebra compatibilidade)
- [ ] 📚 Documentação (mudanças apenas na documentação)
- [ ] 🎨 Refatoração (mudança que não adiciona funcionalidade nem corrige bugs)
- [ ] ⚡ Performance (mudança que melhora performance)
- [ ] ✅ Testes (adição ou correção de testes)

## 🧪 Como Testar

1. Descreva os passos para testar suas mudanças
2. Inclua dados de teste se necessário
3. Mencione casos edge que devem ser verificados

## 📋 Checklist

- [ ] Meu código segue os padrões do projeto
- [ ] Realizei self-review do meu código
- [ ] Comentei código em partes complexas
- [ ] Atualizei documentação relevante
- [ ] Minhas mudanças não geram novos warnings
- [ ] Adicionei testes que provam que minha correção/funcionalidade funciona
- [ ] Testes novos e existentes passam localmente
- [ ] Mudanças dependentes foram mergeadas

## 📊 Impacto

- **Performance**: Descreva impacto na performance
- **Compatibilidade**: Mudanças que quebram compatibilidade
- **Dependências**: Novas dependências adicionadas

## 📸 Screenshots (se aplicável)

Adicione screenshots para mudanças na UI.

## 🔗 Issues Relacionadas

Fixes #123
Related to #456
```

### Processo de Review

1. **Automated Checks**: CI/CD deve passar
2. **Code Review**: Pelo menos 1 aprovação de maintainer
3. **Testing**: Testes manuais se necessário
4. **Documentation**: Verificar se docs estão atualizadas

### Critérios de Aprovação

- ✅ Todos os testes passam
- ✅ Cobertura de testes mantida/melhorada
- ✅ Código segue padrões estabelecidos
- ✅ Documentação atualizada
- ✅ Performance não degradada
- ✅ Segurança não comprometida

## 🎨 Tipos de Contribuição

### 💻 Desenvolvimento

#### Backend (FastAPI)
- Novos endpoints da API
- Melhorias de performance
- Integração com fontes de dados
- Autenticação e autorização

#### Machine Learning
- Novos modelos preditivos
- Feature engineering
- Otimização de hiperparâmetros
- Validação e métricas

#### Frontend (Streamlit)
- Novos componentes de visualização
- Melhorias de UX/UI
- Dashboards interativos
- Responsividade

#### Data Engineering
- Pipelines de ingestão
- Transformações de dados
- Qualidade de dados
- Monitoramento

### 📚 Documentação

- Tutoriais e guias
- Documentação de API
- Exemplos de uso
- Tradução

### 🧪 Testes

- Testes unitários
- Testes de integração
- Testes de performance
- Testes de segurança

### 🐛 Bug Reports

#### Template de Bug Report

```markdown
**Descrição do Bug**
Descrição clara e concisa do problema.

**Passos para Reproduzir**
1. Vá para '...'
2. Clique em '....'
3. Role para baixo até '....'
4. Veja o erro

**Comportamento Esperado**
Descrição do que deveria acontecer.

**Screenshots**
Se aplicável, adicione screenshots.

**Ambiente:**
 - OS: [e.g. Ubuntu 20.04]
 - Python: [e.g. 3.11.0]
 - Versão: [e.g. 1.2.0]

**Contexto Adicional**
Qualquer outra informação relevante.
```

### 💡 Feature Requests

#### Template de Feature Request

```markdown
**Sua feature request está relacionada a um problema?**
Descrição clara do problema. Ex: Estou sempre frustrado quando [...]

**Descreva a solução que você gostaria**
Descrição clara e concisa do que você quer que aconteça.

**Descreva alternativas consideradas**
Descrição de soluções ou features alternativas.

**Contexto Adicional**
Qualquer outra informação ou screenshots.

**Impacto**
- Quantos usuários seriam beneficiados?
- Qual a prioridade (baixa/média/alta)?
- Há workarounds disponíveis?
```

## 🏛️ Governança do Projeto

### Estrutura de Governança

#### Core Team
- **Project Lead**: Responsável pela visão geral e decisões estratégicas
- **Technical Lead**: Arquitetura técnica e padrões de código
- **ML Lead**: Estratégia de machine learning e modelos
- **Data Lead**: Pipelines de dados e qualidade

#### Maintainers
- Revisão de PRs
- Triagem de issues
- Release management
- Mentoria de contribuidores

#### Contributors
- Desenvolvimento de features
- Correção de bugs
- Documentação
- Testes

### Processo de Decisão

1. **Issues Menores**: Decisão dos maintainers
2. **Features Significativas**: Discussão em issues/discussions
3. **Mudanças Arquiteturais**: RFC (Request for Comments)
4. **Decisões Estratégicas**: Core team + comunidade

### RFC Process

Para mudanças significativas:

1. Crie issue com label `rfc`
2. Descreva problema, solução proposta, alternativas
3. Período de discussão (1-2 semanas)
4. Decisão do core team
5. Implementação após aprovação

### Release Process

```bash
# Versionamento semântico: MAJOR.MINOR.PATCH
# MAJOR: Breaking changes
# MINOR: New features (backward compatible)
# PATCH: Bug fixes

# Release schedule:
# - Patch releases: Conforme necessário
# - Minor releases: Mensalmente
# - Major releases: Semestralmente
```

## 📜 Código de Conduta

### Nosso Compromisso

Nós, como membros, contribuidores e líderes, nos comprometemos a fazer da participação em nossa comunidade uma experiência livre de assédio para todos, independentemente de idade, tamanho corporal, deficiência visível ou invisível, etnia, características sexuais, identidade e expressão de gênero, nível de experiência, educação, status socioeconômico, nacionalidade, aparência pessoal, raça, religião ou identidade e orientação sexual.

### Padrões da Comunidade

#### Comportamentos Encorajados ✅

- Demonstrar empatia e bondade
- Respeitar opiniões, pontos de vista e experiências diferentes
- Dar e aceitar feedback construtivo graciosamente
- Aceitar responsabilidade e pedir desculpas aos afetados por nossos erros
- Focar no que é melhor não apenas para nós como indivíduos, mas para a comunidade

#### Comportamentos Inaceitáveis ❌

- Uso de linguagem ou imagens sexualizadas
- Trolling, comentários insultuosos ou depreciativos
- Assédio público ou privado
- Publicar informações privadas de outros sem permissão
- Outras condutas que poderiam ser consideradas inadequadas

### Aplicação

Instâncias de comportamento abusivo, de assédio ou inaceitável podem ser reportadas para [conduct@saude360forecast.com]. Todas as reclamações serão revisadas e investigadas prontamente e de forma justa.

## 🏆 Reconhecimento

### Hall of Fame

Reconhecemos contribuidores em:
- README.md principal
- Página de contribuidores no site
- Release notes
- Redes sociais

### Tipos de Reconhecimento

- 🥇 **Gold Contributor**: 50+ commits significativos
- 🥈 **Silver Contributor**: 20+ commits significativos  
- 🥉 **Bronze Contributor**: 5+ commits significativos
- 📚 **Documentation Hero**: Contribuições significativas em docs
- 🐛 **Bug Hunter**: Múltiplos bug reports de qualidade
- 🎨 **Design Contributor**: Melhorias de UX/UI
- 🧪 **Testing Champion**: Contribuições significativas em testes

### Swag e Recompensas

- Stickers do projeto
- Camisetas para contribuidores ativos
- Convites para eventos e meetups
- Certificados de contribuição

## 📞 Suporte e Comunicação

### Canais de Comunicação

- 💬 **Discord**: [Servidor da Comunidade] - Chat em tempo real
- 📧 **Email**: contribute@saude360forecast.com
- 🐦 **Twitter**: [@saude360forecast]
- 📱 **LinkedIn**: [Página do Projeto]

### Horários de Suporte

- **Issues/PRs**: Resposta em 24-48h (dias úteis)
- **Discord**: Comunidade ativa 24/7
- **Email**: Resposta em 2-3 dias úteis

### Mentoria

Oferecem mentoria para novos contribuidores:
- Sessões 1:1 para onboarding
- Code review educativo
- Pair programming sessions
- Workshops técnicos

## 🎓 Recursos de Aprendizado

### Documentação Técnica
- [Guia de Desenvolvimento](./development-guide.md)
- [Documentação da API](./api-reference.md)
- [Arquitetura Técnica](./technical-architecture-document.md)

### Tutoriais
- Como configurar ambiente de desenvolvimento
- Como criar seu primeiro modelo ML
- Como adicionar uma nova fonte de dados
- Como criar testes efetivos

### Recursos Externos
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Streamlit Documentation](https://docs.streamlit.io/)
- [MLflow Documentation](https://mlflow.org/docs/latest/index.html)
- [Prefect Documentation](https://docs.prefect.io/)

---

## 🙏 Agradecimentos

Obrigado por considerar contribuir para o Saúde360 Forecast! Sua participação é fundamental para democratizar o acesso a informações de saúde pública no Brasil.

Juntos, podemos construir uma ferramenta que realmente impacte a vida das pessoas! 🇧🇷💚

---

*Este guia é um documento vivo e será atualizado conforme o projeto evolui. Sugestões de melhoria são sempre bem-vindas!*

**Última atualização**: Janeiro 2024  
**Versão**: 1.0.0