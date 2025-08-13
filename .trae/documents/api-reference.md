# API Reference - Saúde360 Forecast

## 📋 Visão Geral

A API do Saúde360 Forecast fornece acesso programático a previsões de filas SUS, riscos de desabastecimento de medicamentos, análises de correlação e simulações de cenários. Todas as respostas seguem o padrão REST e retornam dados em formato JSON.

**Base URL**: `https://api.saude360forecast.com/api/v1`

**Documentação Interativa**: `https://api.saude360forecast.com/docs`

## 🔐 Autenticação

### Acesso Público (Read-Only)

A maioria dos endpoints são públicos e não requerem autenticação:

```bash
curl -X GET "https://api.saude360forecast.com/api/v1/health"
```

### Acesso Administrativo

Endpoints administrativos requerem autenticação via API Key:

```bash
curl -X POST "https://api.saude360forecast.com/api/v1/admin/ingest/filas-sc" \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json"
```

### Rate Limiting

- **Usuários não autenticados**: 100 requests/hora
- **Usuários autenticados**: 1000 requests/hora
- **Headers de resposta**:
  - `X-RateLimit-Limit`: Limite total
  - `X-RateLimit-Remaining`: Requests restantes
  - `X-RateLimit-Reset`: Timestamp do reset

## 🏥 Endpoints de Saúde e Metadados

### GET /health

Verifica o status de saúde da API e serviços dependentes.

**Parâmetros**: Nenhum

**Resposta**:
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00Z",
  "version": "1.0.0",
  "services": {
    "database": "healthy",
    "mlflow": "healthy",
    "prefect": "healthy",
    "cache": "healthy"
  },
  "uptime_seconds": 86400
}
```

**Status Codes**:
- `200`: Sistema saudável
- `503`: Sistema degradado ou indisponível

### GET /metadata/sources

Retorna informações sobre as fontes de dados utilizadas.

**Resposta**:
```json
{
  "sources": [
    {
      "name": "filas_sus_sc",
      "description": "Filas de espera do SUS em Santa Catarina",
      "url": "https://dados.sc.gov.br/dataset/listas-de-espera-no-sus",
      "update_frequency": "weekly",
      "last_updated": "2024-01-14T08:00:00Z",
      "coverage": {
        "municipalities": 295,
        "specialties": 25,
        "date_range": {
          "start": "2020-01-01",
          "end": "2024-01-14"
        }
      }
    },
    {
      "name": "anvisa_descontinuacao",
      "description": "Eventos de descontinuação de medicamentos",
      "url": "https://www.gov.br/anvisa/pt-br/acessoainformacao/dadosabertos",
      "update_frequency": "monthly",
      "last_updated": "2024-01-01T00:00:00Z",
      "coverage": {
        "medications": 1250,
        "events": 3420
      }
    }
  ]
}
```

### GET /metadata/models

Retorna informações sobre os modelos de ML disponíveis.

**Resposta**:
```json
{
  "models": [
    {
      "name": "waitlist_lightgbm_v1.2.0",
      "type": "regression",
      "target": "waitlist_prediction",
      "algorithm": "LightGBM",
      "version": "1.2.0",
      "training_date": "2024-01-10T02:00:00Z",
      "metrics": {
        "mae": 1.8,
        "rmse": 2.4,
        "mape": 0.15,
        "coverage_80": 0.82,
        "coverage_95": 0.94
      },
      "features": [
        "queue_size_lag_1",
        "queue_size_lag_7",
        "rolling_mean_14",
        "is_holiday",
        "month",
        "day_of_week"
      ]
    }
  ]
}
```

## 📊 Endpoints de Previsão de Filas

### GET /waitlist/forecast

Retorna previsões de tempo de espera para especialidades médicas.

**Parâmetros de Query**:

| Parâmetro | Tipo | Obrigatório | Descrição | Exemplo |
|-----------|------|-------------|-----------|----------|
| `uf` | string | ✅ | Unidade Federativa | `SC`, `PR` |
| `municipio` | string | ❌ | Nome do município | `Florianópolis` |
| `especialidade` | string | ❌ | Especialidade médica | `Cardiologia` |
| `horizon` | integer | ❌ | Horizonte em semanas (1-52) | `12` |
| `confidence_levels` | array | ❌ | Níveis de confiança | `[0.8, 0.95]` |
| `model_version` | string | ❌ | Versão específica do modelo | `v1.2.0` |

**Exemplo de Request**:
```bash
curl -X GET "https://api.saude360forecast.com/api/v1/waitlist/forecast?uf=SC&municipio=Florianópolis&especialidade=Cardiologia&horizon=12"
```

**Resposta**:
```json
{
  "predictions": [
    {
      "week": "2024-01-15",
      "week_number": 1,
      "median_weeks": 8.5,
      "confidence_intervals": {
        "80": {
          "lower": 6.2,
          "upper": 11.8
        },
        "95": {
          "lower": 4.1,
          "upper": 15.3
        }
      }
    },
    {
      "week": "2024-01-22",
      "week_number": 2,
      "median_weeks": 9.1,
      "confidence_intervals": {
        "80": {
          "lower": 6.8,
          "upper": 12.4
        },
        "95": {
          "lower": 4.7,
          "upper": 16.1
        }
      }
    }
  ],
  "metadata": {
    "municipality": "Florianópolis",
    "specialty": "Cardiologia",
    "uf": "SC",
    "model_name": "waitlist_lightgbm_v1.2.0",
    "model_version": "1.2.0",
    "last_updated": "2024-01-14T08:00:00Z",
    "data_source": "filas_sus_sc",
    "prediction_date": "2024-01-15T10:30:00Z",
    "horizon_weeks": 12
  },
  "model_performance": {
    "mae": 1.8,
    "rmse": 2.4,
    "mape": 0.15,
    "last_validation_date": "2024-01-10T02:00:00Z"
  }
}
```

### GET /waitlist/historical

Retorna dados históricos de filas para análise.

**Parâmetros de Query**:

| Parâmetro | Tipo | Obrigatório | Descrição |
|-----------|------|-------------|-----------|
| `uf` | string | ✅ | Unidade Federativa |
| `municipio` | string | ❌ | Nome do município |
| `especialidade` | string | ❌ | Especialidade médica |
| `start_date` | string | ❌ | Data inicial (YYYY-MM-DD) |
| `end_date` | string | ❌ | Data final (YYYY-MM-DD) |
| `limit` | integer | ❌ | Limite de registros (max: 10000) |

**Resposta**:
```json
{
  "data": [
    {
      "date": "2024-01-01",
      "municipality": "Florianópolis",
      "specialty": "Cardiologia",
      "queue_size": 150,
      "avg_wait_days": 45.5,
      "entries": 12,
      "exits": 8
    }
  ],
  "pagination": {
    "total": 1500,
    "page": 1,
    "per_page": 100,
    "pages": 15
  }
}
```

## 💊 Endpoints de Desabastecimento

### GET /shortage/risk

Retorna probabilidades de risco de desabastecimento por medicamento.

**Parâmetros de Query**:

| Parâmetro | Tipo | Obrigatório | Descrição | Exemplo |
|-----------|------|-------------|-----------|----------|
| `uf` | string | ✅ | Unidade Federativa | `SC` |
| `dcb` | string | ❌ | Denominação Comum Brasileira | `AMOXICILINA` |
| `classe_terapeutica` | string | ❌ | Classe terapêutica | `Antibiótico` |
| `horizon` | integer | ❌ | Horizonte em semanas (1-52) | `12` |
| `threshold` | float | ❌ | Limiar de risco (0.0-1.0) | `0.7` |
| `sort_by` | string | ❌ | Ordenação (`risk_desc`, `name_asc`) | `risk_desc` |

**Exemplo de Request**:
```bash
curl -X GET "https://api.saude360forecast.com/api/v1/shortage/risk?uf=SC&dcb=AMOXICILINA&horizon=12"
```

**Resposta**:
```json
{
  "risk_assessments": [
    {
      "week": "2024-01-15",
      "week_number": 1,
      "risk_probability": 0.25,
      "risk_class": "baixo",
      "contributing_factors": [
        {
          "factor": "trend_decline",
          "importance": 0.35,
          "description": "Tendência de queda nas vendas"
        },
        {
          "factor": "seasonal_pattern",
          "importance": 0.20,
          "description": "Padrão sazonal histórico"
        }
      ]
    }
  ],
  "metadata": {
    "medication": {
      "dcb": "AMOXICILINA",
      "commercial_name": "Amoxicilina",
      "therapeutic_class": "Antibiótico",
      "active_principle": "Amoxicilina"
    },
    "uf": "SC",
    "model_name": "shortage_lightgbm_v1.1.0",
    "model_version": "1.1.0",
    "last_updated": "2024-01-14T08:00:00Z",
    "data_sources": ["sngpc_vendas", "anvisa_eventos"],
    "prediction_date": "2024-01-15T10:30:00Z"
  },
  "model_performance": {
    "roc_auc": 0.82,
    "pr_auc": 0.75,
    "brier_score": 0.18,
    "calibration_score": 0.92
  }
}
```

### GET /shortage/events

Retorna eventos de descontinuação e alertas da ANVISA.

**Parâmetros de Query**:

| Parâmetro | Tipo | Obrigatório | Descrição |
|-----------|------|-------------|-----------|
| `dcb` | string | ❌ | Denominação Comum Brasileira |
| `event_type` | string | ❌ | Tipo de evento (`descontinuacao`, `alerta`) |
| `start_date` | string | ❌ | Data inicial |
| `end_date` | string | ❌ | Data final |
| `status` | string | ❌ | Status (`ativo`, `resolvido`) |

**Resposta**:
```json
{
  "events": [
    {
      "id": "evt_123456",
      "date": "2024-01-10",
      "medication": {
        "dcb": "AMOXICILINA",
        "commercial_name": "Amoxicilina 500mg"
      },
      "event_type": "descontinuacao",
      "status": "ativo",
      "description": "Descontinuação temporária por problemas de produção",
      "expected_resolution": "2024-03-15",
      "impact_assessment": {
        "affected_states": ["SC", "PR", "RS"],
        "severity": "medium",
        "alternatives_available": true
      }
    }
  ]
}
```

## 🔗 Endpoints de Correlação

### GET /correlation/cross

Analisa correlações cruzadas entre filas e eventos de medicamentos.

**Parâmetros de Query**:

| Parâmetro | Tipo | Obrigatório | Descrição |
|-----------|------|-------------|-----------|
| `uf` | string | ✅ | Unidade Federativa |
| `municipio` | string | ❌ | Nome do município |
| `especialidade` | string | ❌ | Especialidade médica |
| `dcb` | string | ❌ | Medicamento para correlação |
| `max_lag` | integer | ❌ | Máximo lag em semanas (padrão: 12) |
| `min_correlation` | float | ❌ | Correlação mínima para retornar |

**Resposta**:
```json
{
  "correlations": [
    {
      "lag_weeks": 2,
      "correlation": 0.65,
      "p_value": 0.001,
      "significance": "high",
      "interpretation": "Picos de fila em Cardiologia precedem quedas de Amoxicilina em 2 semanas"
    },
    {
      "lag_weeks": 4,
      "correlation": 0.42,
      "p_value": 0.023,
      "significance": "medium",
      "interpretation": "Correlação moderada com lag de 4 semanas"
    }
  ],
  "metadata": {
    "analysis_period": {
      "start": "2020-01-01",
      "end": "2024-01-14"
    },
    "sample_size": 208,
    "method": "pearson",
    "multiple_testing_correction": "bonferroni"
  },
  "warnings": [
    "Correlação não implica causalidade",
    "Resultados são indicativos e requerem validação adicional"
  ]
}
```

### GET /correlation/granger

Executa testes de causalidade de Granger (indicativos).

**Parâmetros de Query**:

| Parâmetro | Tipo | Obrigatório | Descrição |
|-----------|------|-------------|-----------|
| `uf` | string | ✅ | Unidade Federativa |
| `municipio` | string | ✅ | Nome do município |
| `especialidade` | string | ✅ | Especialidade médica |
| `dcb` | string | ✅ | Medicamento |
| `max_lag` | integer | ❌ | Máximo lag para teste |

**Resposta**:
```json
{
  "granger_tests": [
    {
      "direction": "medication_to_queue",
      "description": "Eventos de medicamento causam mudanças na fila",
      "optimal_lag": 3,
      "f_statistic": 4.23,
      "p_value": 0.012,
      "significant": true,
      "confidence_level": 0.95
    },
    {
      "direction": "queue_to_medication",
      "description": "Mudanças na fila causam eventos de medicamento",
      "optimal_lag": 2,
      "f_statistic": 1.85,
      "p_value": 0.156,
      "significant": false,
      "confidence_level": 0.95
    }
  ],
  "interpretation": {
    "summary": "Evidência de causalidade unidirecional: eventos de medicamento → filas",
    "strength": "moderate",
    "reliability": "indicative_only"
  },
  "limitations": [
    "Teste assume relações lineares",
    "Não controla por variáveis confundidoras",
    "Resultados são indicativos, não definitivos"
  ]
}
```

## 🎯 Endpoints do Simulador

### POST /what-if/simulate

Simula cenários de mudança de capacidade ou normalização de supply.

**Request Body**:
```json
{
  "scenario": {
    "municipality": "Florianópolis",
    "specialty": "Cardiologia",
    "intervention_type": "capacity_increase",
    "parameters": {
      "delta_capacity": 50,
      "duration_weeks": 8,
      "start_date": "2024-02-01"
    }
  },
  "options": {
    "normalize_supply": false,
    "confidence_level": 0.95,
    "include_sensitivity": true
  }
}
```

**Resposta**:
```json
{
  "simulation_id": "sim_789012",
  "scenario": {
    "municipality": "Florianópolis",
    "specialty": "Cardiologia",
    "intervention": {
      "type": "capacity_increase",
      "delta_capacity": 50,
      "duration_weeks": 8,
      "start_date": "2024-02-01",
      "end_date": "2024-03-28"
    }
  },
  "results": {
    "baseline": [
      {
        "week": "2024-02-01",
        "median_weeks": 8.5,
        "confidence_interval": [6.2, 11.8]
      }
    ],
    "intervention": [
      {
        "week": "2024-02-01",
        "median_weeks": 6.8,
        "confidence_interval": [4.9, 9.2]
      }
    ],
    "impact_metrics": {
      "avg_reduction_weeks": 1.7,
      "max_reduction_weeks": 2.3,
      "reduction_percentage": 20.0,
      "weeks_to_stabilize": 3,
      "total_patients_benefited": 450
    }
  },
  "sensitivity_analysis": {
    "capacity_variations": [
      {
        "delta_capacity": 25,
        "avg_reduction_weeks": 0.9
      },
      {
        "delta_capacity": 75,
        "avg_reduction_weeks": 2.4
      }
    ]
  },
  "metadata": {
    "simulation_date": "2024-01-15T10:30:00Z",
    "model_version": "1.2.0",
    "assumptions": [
      "Capacidade adicional disponível imediatamente",
      "Não há mudanças na demanda durante intervenção",
      "Eficiência operacional mantida"
    ]
  }
}
```

### GET /what-if/results/{simulation_id}

Recupera resultados de simulação anterior.

**Parâmetros de Path**:
- `simulation_id`: ID da simulação

**Resposta**: Mesmo formato do endpoint de simulação.

### GET /what-if/export/{simulation_id}

Exporta resultados de simulação em CSV.

**Parâmetros de Query**:
- `format`: Formato de exportação (`csv`, `xlsx`)

**Resposta**: Arquivo para download

## 🔧 Endpoints Administrativos

### POST /admin/ingest/{source}

Dispara pipeline de ingestão para fonte específica (requer autenticação).

**Parâmetros de Path**:
- `source`: Nome da fonte (`filas-sc`, `anvisa`, `sngpc`)

**Request Body**:
```json
{
  "force_refresh": false,
  "date_range": {
    "start": "2024-01-01",
    "end": "2024-01-14"
  },
  "notify_completion": true
}
```

**Resposta**:
```json
{
  "job_id": "job_345678",
  "status": "started",
  "estimated_duration_minutes": 15,
  "progress_url": "/admin/jobs/job_345678/status"
}
```

### GET /admin/jobs/{job_id}/status

Verifica status de job de pipeline.

**Resposta**:
```json
{
  "job_id": "job_345678",
  "status": "running",
  "progress": 65,
  "started_at": "2024-01-15T10:30:00Z",
  "estimated_completion": "2024-01-15T10:45:00Z",
  "logs": [
    {
      "timestamp": "2024-01-15T10:32:00Z",
      "level": "INFO",
      "message": "Extracted 1500 records from source"
    }
  ]
}
```

## 📊 Schemas de Dados

### WaitlistForecast

```json
{
  "type": "object",
  "properties": {
    "week": {
      "type": "string",
      "format": "date",
      "description": "Data da semana (formato YYYY-MM-DD)"
    },
    "week_number": {
      "type": "integer",
      "minimum": 1,
      "description": "Número da semana na previsão"
    },
    "median_weeks": {
      "type": "number",
      "minimum": 0,
      "description": "Tempo mediano de espera em semanas"
    },
    "confidence_intervals": {
      "type": "object",
      "properties": {
        "80": {
          "type": "object",
          "properties": {
            "lower": {"type": "number"},
            "upper": {"type": "number"}
          }
        },
        "95": {
          "type": "object",
          "properties": {
            "lower": {"type": "number"},
            "upper": {"type": "number"}
          }
        }
      }
    }
  },
  "required": ["week", "median_weeks", "confidence_intervals"]
}
```

### ShortageRisk

```json
{
  "type": "object",
  "properties": {
    "week": {
      "type": "string",
      "format": "date"
    },
    "risk_probability": {
      "type": "number",
      "minimum": 0,
      "maximum": 1,
      "description": "Probabilidade de risco (0-1)"
    },
    "risk_class": {
      "type": "string",
      "enum": ["baixo", "médio", "alto"],
      "description": "Classificação qualitativa do risco"
    },
    "contributing_factors": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "factor": {"type": "string"},
          "importance": {"type": "number", "minimum": 0, "maximum": 1},
          "description": {"type": "string"}
        }
      }
    }
  },
  "required": ["week", "risk_probability", "risk_class"]
}
```

## ❌ Códigos de Erro

### Códigos HTTP Padrão

| Código | Descrição | Exemplo |
|--------|-----------|----------|
| `200` | Sucesso | Dados retornados com sucesso |
| `400` | Bad Request | Parâmetros inválidos |
| `401` | Unauthorized | API key inválida ou ausente |
| `403` | Forbidden | Acesso negado ao recurso |
| `404` | Not Found | Recurso não encontrado |
| `422` | Unprocessable Entity | Dados de entrada inválidos |
| `429` | Too Many Requests | Rate limit excedido |
| `500` | Internal Server Error | Erro interno do servidor |
| `503` | Service Unavailable | Serviço temporariamente indisponível |

### Formato de Erro

```json
{
  "error": {
    "code": "MUNICIPALITY_NOT_FOUND",
    "message": "Município 'Teste' não encontrado na UF 'SC'",
    "details": {
      "available_municipalities": ["Florianópolis", "Joinville", "Blumenau"],
      "suggestion": "Verifique a grafia ou use um dos municípios disponíveis"
    },
    "timestamp": "2024-01-15T10:30:00Z",
    "request_id": "req_123456789"
  }
}
```

### Códigos de Erro Específicos

| Código | Descrição |
|--------|----------|
| `MUNICIPALITY_NOT_FOUND` | Município não encontrado |
| `SPECIALTY_NOT_FOUND` | Especialidade não encontrada |
| `MEDICATION_NOT_FOUND` | Medicamento não encontrado |
| `MODEL_NOT_AVAILABLE` | Modelo não disponível |
| `INSUFFICIENT_DATA` | Dados insuficientes para previsão |
| `INVALID_DATE_RANGE` | Intervalo de datas inválido |
| `SIMULATION_FAILED` | Falha na simulação |
| `RATE_LIMIT_EXCEEDED` | Limite de requisições excedido |

## 📚 Exemplos de Uso

### Python com requests

```python
import requests
import json
from datetime import datetime, timedelta

# Configuração
BASE_URL = "https://api.saude360forecast.com/api/v1"
headers = {"Content-Type": "application/json"}

# Exemplo 1: Previsão de filas
def get_waitlist_forecast(uf, municipio, especialidade, horizon=12):
    url = f"{BASE_URL}/waitlist/forecast"
    params = {
        "uf": uf,
        "municipio": municipio,
        "especialidade": especialidade,
        "horizon": horizon
    }
    
    response = requests.get(url, params=params, headers=headers)
    
    if response.status_code == 200:
        return response.json()
    else:
        print(f"Erro: {response.status_code} - {response.text}")
        return None

# Exemplo 2: Simulação what-if
def simulate_capacity_increase(municipio, especialidade, delta_capacity, duration):
    url = f"{BASE_URL}/what-if/simulate"
    
    payload = {
        "scenario": {
            "municipality": municipio,
            "specialty": especialidade,
            "intervention_type": "capacity_increase",
            "parameters": {
                "delta_capacity": delta_capacity,
                "duration_weeks": duration,
                "start_date": (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d")
            }
        },
        "options": {
            "normalize_supply": False,
            "confidence_level": 0.95,
            "include_sensitivity": True
        }
    }
    
    response = requests.post(url, json=payload, headers=headers)
    
    if response.status_code == 200:
        return response.json()
    else:
        print(f"Erro: {response.status_code} - {response.text}")
        return None

# Uso
if __name__ == "__main__":
    # Previsão para Cardiologia em Florianópolis
    forecast = get_waitlist_forecast("SC", "Florianópolis", "Cardiologia")
    if forecast:
        print(f"Previsão mediana para próxima semana: {forecast['predictions'][0]['median_weeks']} semanas")
    
    # Simulação de aumento de capacidade
    simulation = simulate_capacity_increase("Florianópolis", "Cardiologia", 50, 8)
    if simulation:
        impact = simulation['results']['impact_metrics']
        print(f"Redução média esperada: {impact['avg_reduction_weeks']} semanas")
```

### JavaScript/Node.js

```javascript
const axios = require('axios');

const BASE_URL = 'https://api.saude360forecast.com/api/v1';

// Classe para interagir com a API
class Saude360API {
    constructor(apiKey = null) {
        this.baseURL = BASE_URL;
        this.headers = {
            'Content-Type': 'application/json'
        };
        
        if (apiKey) {
            this.headers['Authorization'] = `Bearer ${apiKey}`;
        }
    }
    
    async getWaitlistForecast(uf, municipio, especialidade, horizon = 12) {
        try {
            const response = await axios.get(`${this.baseURL}/waitlist/forecast`, {
                params: { uf, municipio, especialidade, horizon },
                headers: this.headers
            });
            
            return response.data;
        } catch (error) {
            console.error('Erro ao buscar previsão:', error.response?.data || error.message);
            throw error;
        }
    }
    
    async getShortageRisk(uf, dcb, horizon = 12) {
        try {
            const response = await axios.get(`${this.baseURL}/shortage/risk`, {
                params: { uf, dcb, horizon },
                headers: this.headers
            });
            
            return response.data;
        } catch (error) {
            console.error('Erro ao buscar risco:', error.response?.data || error.message);
            throw error;
        }
    }
    
    async simulateScenario(scenario) {
        try {
            const response = await axios.post(`${this.baseURL}/what-if/simulate`, {
                scenario,
                options: {
                    normalize_supply: false,
                    confidence_level: 0.95,
                    include_sensitivity: true
                }
            }, {
                headers: this.headers
            });
            
            return response.data;
        } catch (error) {
            console.error('Erro na simulação:', error.response?.data || error.message);
            throw error;
        }
    }
}

// Uso
async function exemplo() {
    const api = new Saude360API();
    
    try {
        // Previsão de filas
        const forecast = await api.getWaitlistForecast('SC', 'Florianópolis', 'Cardiologia');
        console.log('Previsão:', forecast.predictions[0]);
        
        // Risco de desabastecimento
        const risk = await api.getShortageRisk('SC', 'AMOXICILINA');
        console.log('Risco:', risk.risk_assessments[0]);
        
        // Simulação
        const simulation = await api.simulateScenario({
            municipality: 'Florianópolis',
            specialty: 'Cardiologia',
            intervention_type: 'capacity_increase',
            parameters: {
                delta_capacity: 50,
                duration_weeks: 8,
                start_date: '2024-02-01'
            }
        });
        console.log('Impacto da simulação:', simulation.results.impact_metrics);
        
    } catch (error) {
        console.error('Erro:', error);
    }
}

exemplo();
```

### cURL Examples

```bash
#!/bin/bash

# Configuração
BASE_URL="https://api.saude360forecast.com/api/v1"

# Exemplo 1: Verificar saúde da API
echo "=== Status da API ==="
curl -X GET "$BASE_URL/health" | jq .

# Exemplo 2: Previsão de filas
echo "\n=== Previsão de Filas ==="
curl -X GET "$BASE_URL/waitlist/forecast?uf=SC&municipio=Florianópolis&especialidade=Cardiologia&horizon=4" | jq .

# Exemplo 3: Risco de desabastecimento
echo "\n=== Risco de Desabastecimento ==="
curl -X GET "$BASE_URL/shortage/risk?uf=SC&dcb=AMOXICILINA&horizon=4" | jq .

# Exemplo 4: Simulação what-if
echo "\n=== Simulação What-If ==="
curl -X POST "$BASE_URL/what-if/simulate" \
  -H "Content-Type: application/json" \
  -d '{
    "scenario": {
      "municipality": "Florianópolis",
      "specialty": "Cardiologia",
      "intervention_type": "capacity_increase",
      "parameters": {
        "delta_capacity": 50,
        "duration_weeks": 8,
        "start_date": "2024-02-01"
      }
    },
    "options": {
      "normalize_supply": false,
      "confidence_level": 0.95
    }
  }' | jq .

# Exemplo 5: Correlações
echo "\n=== Análise de Correlações ==="
curl -X GET "$BASE_URL/correlation/cross?uf=SC&municipio=Florianópolis&especialidade=Cardiologia&dcb=AMOXICILINA" | jq .
```

## 🔄 Versionamento

A API segue versionamento semântico (SemVer):

- **Major**: Mudanças incompatíveis
- **Minor**: Novas funcionalidades compatíveis
- **Patch**: Correções de bugs

**Versão Atual**: `v1.0.0`

**Política de Suporte**:
- Versões major são suportadas por 2 anos
- Deprecação é anunciada com 6 meses de antecedência
- Changelog completo disponível em `/metadata/changelog`

## 📞 Suporte

**Documentação**:
- 📖 Docs Interativas: https://api.saude360forecast.com/docs
- 📚 Guias: https://docs.saude360forecast.com
- 🔧 Exemplos: https://github.com/saude360/examples

**Contato**:
- 📧 Email: api-support@saude360forecast.com
- 💬 Discord: [Servidor da Comunidade]
- 🐛 Issues: [GitHub Issues]

**Status da API**:
- 📊 Status Page: https://status.saude360forecast.com
- 📈 Métricas: https://metrics.saude360forecast.com

---

*Última atualização: Janeiro 2024 | Versão da API: v1.0.0*