# Guia de Configuração das APIs - Saúde360 Forecast

## 📋 Visão Geral

Este guia fornece instruções detalhadas para configurar as APIs necessárias para coleta de dados reais do DATASUS e ANVISA no projeto Saúde360 Forecast.

## 🏥 DATASUS - Dados do SUS

### APIs Disponíveis

1. **CNES (Cadastro Nacional de Estabelecimentos de Saúde)**
   - URL Base: `https://cnes.datasus.gov.br/pages/estabelecimentos/consulta.jsp`
   - Dados: Unidades de saúde, leitos, profissionais
   - Formato: HTML/XML (requer parsing)

2. **SIA (Sistema de Informações Ambulatoriais)**
   - URL Base: `http://sia.datasus.gov.br/principal/index.php`
   - Dados: Procedimentos ambulatoriais, filas de espera
   - Formato: DBF/CSV (via FTP)

3. **SIH (Sistema de Informações Hospitalares)**
   - URL Base: `http://sih.datasus.gov.br/principal/index.php`
   - Dados: Internações, AIH
   - Formato: DBF/CSV (via FTP)

### Configuração DATASUS

```python
# src/data/connectors/datasus_connector.py
config = DATASUSConfig(
    base_urls={
        'cnes': 'https://cnes.datasus.gov.br',
        'sia': 'http://sia.datasus.gov.br',
        'sih': 'http://sih.datasus.gov.br',
        'ftp': 'ftp://ftp.datasus.gov.br'
    },
    timeout=60,  # Aumentar timeout para DATASUS
    max_retries=5,
    cache_ttl_hours=24
)
```

### Endpoints Importantes

- **Estabelecimentos**: `/pages/estabelecimentos/consulta.jsp`
- **Procedimentos**: `/pages/procedimentos/consulta.jsp`
- **Dados FTP**: `ftp://ftp.datasus.gov.br/dissemin/publicos/`

## 💊 ANVISA - Dados de Medicamentos

### APIs Disponíveis

1. **Consultas Públicas**
   - URL: `https://consultas.anvisa.gov.br/api/consulta/medicamentos`
   - Dados: Registro de medicamentos
   - Autenticação: Não requerida

2. **Dados Abertos**
   - URL: `https://dados.anvisa.gov.br/dados/`
   - Dados: Preços, disponibilidade
   - Formato: JSON/CSV

3. **CMED (Câmara de Regulação do Mercado de Medicamentos)**
   - URL: `https://www.gov.br/anvisa/pt-br/assuntos/medicamentos/cmed`
   - Dados: Preços máximos
   - Formato: Excel/PDF

### Configuração ANVISA

```python
# src/data/connectors/anvisa_connector.py
config = ANVISAConfig(
    base_urls={
        'consultas': 'https://consultas.anvisa.gov.br',
        'dados_abertos': 'https://dados.anvisa.gov.br',
        'cmed': 'https://www.gov.br/anvisa/pt-br/assuntos/medicamentos/cmed'
    },
    headers={
        'User-Agent': 'Saude360-Forecast/1.0',
        'Accept': 'application/json'
    },
    requests_per_second=2.0  # Rate limiting
)
```

## 🔐 Configuração de Autenticação

### Arquivo de Configuração

Crie o arquivo `.env` na raiz do projeto:

```bash
# .env

# DATASUS
DATASUS_BASE_URL=https://cnes.datasus.gov.br
DATASUS_TIMEOUT=60
DATASUS_MAX_RETRIES=5

# ANVISA
ANVISA_BASE_URL=https://consultas.anvisa.gov.br
ANVISA_API_KEY=  # Se necessário no futuro
ANVISA_RATE_LIMIT=2.0

# Cache
CACHE_TTL_HOURS=24
CACHE_DIR=./cache

# Logging
LOG_LEVEL=INFO
```

### Configuração no Código

```python
# src/config/settings.py
import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    # DATASUS
    DATASUS_BASE_URL = os.getenv('DATASUS_BASE_URL', 'https://cnes.datasus.gov.br')
    DATASUS_TIMEOUT = int(os.getenv('DATASUS_TIMEOUT', 60))
    DATASUS_MAX_RETRIES = int(os.getenv('DATASUS_MAX_RETRIES', 5))
    
    # ANVISA
    ANVISA_BASE_URL = os.getenv('ANVISA_BASE_URL', 'https://consultas.anvisa.gov.br')
    ANVISA_API_KEY = os.getenv('ANVISA_API_KEY')
    ANVISA_RATE_LIMIT = float(os.getenv('ANVISA_RATE_LIMIT', 2.0))
    
    # Cache
    CACHE_TTL_HOURS = int(os.getenv('CACHE_TTL_HOURS', 24))
    CACHE_DIR = os.getenv('CACHE_DIR', './cache')

settings = Settings()
```

## 🚀 Testando as Configurações

### 1. Teste Básico de Conectividade

```bash
# Testar conectores
python test_connectors.py
```

### 2. Teste Individual DATASUS

```python
# test_datasus.py
import asyncio
from src.data.connectors.datasus_connector import create_datasus_connector

async def test_datasus():
    connector = create_datasus_connector()
    
    # Testar unidades de saúde
    units = await connector.get_health_units('SC')
    print(f"Unidades encontradas: {len(units)}")
    
    connector.close()

asyncio.run(test_datasus())
```

### 3. Teste Individual ANVISA

```python
# test_anvisa.py
import asyncio
from src.data.connectors.anvisa_connector import create_anvisa_connector

async def test_anvisa():
    connector = create_anvisa_connector()
    
    # Testar registro de medicamentos
    registry = await connector.get_medication_registry()
    print(f"Medicamentos encontrados: {len(registry)}")
    
    await connector.close()

asyncio.run(test_anvisa())
```

## 📊 Monitoramento e Logs

### Configuração de Logs

```python
# src/utils/logging_config.py
import logging
import sys
from pathlib import Path

def setup_logging(log_level='INFO'):
    # Criar diretório de logs
    log_dir = Path('logs')
    log_dir.mkdir(exist_ok=True)
    
    # Configurar formatação
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Handler para arquivo
    file_handler = logging.FileHandler(log_dir / 'api_connectors.log')
    file_handler.setFormatter(formatter)
    
    # Handler para console
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    
    # Configurar logger raiz
    logging.basicConfig(
        level=getattr(logging, log_level),
        handlers=[file_handler, console_handler]
    )
```

## 🔧 Troubleshooting

### Problemas Comuns

1. **Timeout nas requisições**
   - Aumentar `timeout` na configuração
   - Verificar conectividade de rede
   - Usar VPN se necessário

2. **Rate limiting**
   - Reduzir `requests_per_second`
   - Implementar backoff exponencial
   - Usar cache mais agressivo

3. **Parsing de dados**
   - Verificar estrutura HTML/XML retornada
   - Atualizar seletores CSS/XPath
   - Implementar fallbacks

4. **Dados inconsistentes**
   - Validar dados antes de processar
   - Implementar limpeza de dados
   - Usar dados mock como fallback

### Comandos Úteis

```bash
# Verificar conectividade
curl -I https://consultas.anvisa.gov.br
curl -I https://cnes.datasus.gov.br

# Limpar cache
rm -rf cache/

# Verificar logs
tail -f logs/api_connectors.log

# Testar endpoints específicos
python -c "import requests; print(requests.get('https://consultas.anvisa.gov.br').status_code)"
```

## 📝 Próximos Passos

1. **Implementar autenticação OAuth2** (se necessário)
2. **Configurar monitoramento de uptime** das APIs
3. **Implementar cache distribuído** (Redis)
4. **Criar dashboard de status** das APIs
5. **Configurar alertas** para falhas

## 📞 Suporte

Para dúvidas sobre configuração:
- Documentação DATASUS: http://datasus.saude.gov.br/
- Documentação ANVISA: https://www.gov.br/anvisa/
- Issues do projeto: [GitHub Issues]

---

**Última atualização**: 13/08/2024
**Versão**: 1.0