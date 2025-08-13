# =============================================================================
# SAÚDE360 FORECAST - API INTEGRATION TESTS
# =============================================================================

import pytest
import json
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch

from src.api.main import app
from src.database.models import (
    Municipio, Medicamento, EstoqueMedicamento, 
    FilaEspera, Previsao, AnaliseRisco
)

class TestHealthEndpoints:
    """Testes para endpoints de saúde da API."""
    
    @pytest.fixture
    def client(self):
        """Cliente de teste FastAPI."""
        return TestClient(app)
    
    def test_health_check(self, client):
        """Testar endpoint de health check."""
        response = client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert "version" in data
    
    def test_health_detailed(self, client):
        """Testar endpoint de health check detalhado."""
        response = client.get("/health/detailed")
        
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "services" in data
        assert "database" in data["services"]
        assert "ml_models" in data["services"]
        assert "external_apis" in data["services"]

class TestMunicipioEndpoints:
    """Testes para endpoints de municípios."""
    
    @pytest.fixture
    def client(self):
        return TestClient(app)
    
    def test_list_municipios(self, client, db_session):
        """Testar listagem de municípios."""
        # Criar municípios de teste
        municipios = [
            Municipio(nome="São Paulo", codigo_ibge="3550308", uf="SP", populacao=12000000),
            Municipio(nome="Rio de Janeiro", codigo_ibge="3304557", uf="RJ", populacao=6700000)
        ]
        
        for municipio in municipios:
            db_session.add(municipio)
        db_session.commit()
        
        response = client.get("/api/v1/municipios/")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert data[0]["nome"] == "São Paulo"
        assert data[1]["nome"] == "Rio de Janeiro"
    
    def test_get_municipio_by_id(self, client, db_session):
        """Testar obtenção de município por ID."""
        municipio = Municipio(
            nome="Belo Horizonte",
            codigo_ibge="3106200",
            uf="MG",
            populacao=2500000
        )
        db_session.add(municipio)
        db_session.commit()
        
        response = client.get(f"/api/v1/municipios/{municipio.id}")
        
        assert response.status_code == 200
        data = response.json()
        assert data["nome"] == "Belo Horizonte"
        assert data["codigo_ibge"] == "3106200"
        assert data["uf"] == "MG"
    
    def test_get_municipio_not_found(self, client):
        """Testar obtenção de município inexistente."""
        response = client.get("/api/v1/municipios/99999")
        
        assert response.status_code == 404
        data = response.json()
        assert "detail" in data
    
    def test_create_municipio(self, client):
        """Testar criação de município."""
        municipio_data = {
            "nome": "Curitiba",
            "codigo_ibge": "4106902",
            "uf": "PR",
            "populacao": 1900000
        }
        
        response = client.post("/api/v1/municipios/", json=municipio_data)
        
        assert response.status_code == 201
        data = response.json()
        assert data["nome"] == "Curitiba"
        assert data["codigo_ibge"] == "4106902"
        assert "id" in data
    
    def test_create_municipio_invalid_data(self, client):
        """Testar criação de município com dados inválidos."""
        municipio_data = {
            "nome": "",  # Nome vazio
            "codigo_ibge": "invalid",  # Código inválido
            "uf": "XX",  # UF inválida
            "populacao": -1000  # População negativa
        }
        
        response = client.post("/api/v1/municipios/", json=municipio_data)
        
        assert response.status_code == 422
        data = response.json()
        assert "detail" in data
    
    def test_update_municipio(self, client, db_session):
        """Testar atualização de município."""
        municipio = Municipio(
            nome="Salvador",
            codigo_ibge="2927408",
            uf="BA",
            populacao=2800000
        )
        db_session.add(municipio)
        db_session.commit()
        
        update_data = {
            "nome": "Salvador",
            "codigo_ibge": "2927408",
            "uf": "BA",
            "populacao": 2900000  # População atualizada
        }
        
        response = client.put(f"/api/v1/municipios/{municipio.id}", json=update_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["populacao"] == 2900000
    
    def test_delete_municipio(self, client, db_session):
        """Testar exclusão de município."""
        municipio = Municipio(
            nome="Fortaleza",
            codigo_ibge="2304400",
            uf="CE",
            populacao=2600000
        )
        db_session.add(municipio)
        db_session.commit()
        municipio_id = municipio.id
        
        response = client.delete(f"/api/v1/municipios/{municipio_id}")
        
        assert response.status_code == 204
        
        # Verificar que foi deletado
        response = client.get(f"/api/v1/municipios/{municipio_id}")
        assert response.status_code == 404

class TestMedicamentoEndpoints:
    """Testes para endpoints de medicamentos."""
    
    @pytest.fixture
    def client(self):
        return TestClient(app)
    
    def test_list_medicamentos(self, client, db_session):
        """Testar listagem de medicamentos."""
        medicamentos = [
            Medicamento(
                nome="Paracetamol",
                principio_ativo="Paracetamol",
                concentracao="500mg",
                forma_farmaceutica="Comprimido",
                categoria="Analgésico"
            ),
            Medicamento(
                nome="Ibuprofeno",
                principio_ativo="Ibuprofeno",
                concentracao="600mg",
                forma_farmaceutica="Comprimido",
                categoria="Anti-inflamatório"
            )
        ]
        
        for medicamento in medicamentos:
            db_session.add(medicamento)
        db_session.commit()
        
        response = client.get("/api/v1/medicamentos/")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert data[0]["nome"] == "Paracetamol"
        assert data[1]["nome"] == "Ibuprofeno"
    
    def test_filter_medicamentos_by_category(self, client, db_session):
        """Testar filtragem de medicamentos por categoria."""
        medicamentos = [
            Medicamento(
                nome="Paracetamol",
                principio_ativo="Paracetamol",
                concentracao="500mg",
                forma_farmaceutica="Comprimido",
                categoria="Analgésico"
            ),
            Medicamento(
                nome="Dipirona",
                principio_ativo="Dipirona",
                concentracao="500mg",
                forma_farmaceutica="Comprimido",
                categoria="Analgésico"
            ),
            Medicamento(
                nome="Amoxicilina",
                principio_ativo="Amoxicilina",
                concentracao="500mg",
                forma_farmaceutica="Cápsula",
                categoria="Antibiótico"
            )
        ]
        
        for medicamento in medicamentos:
            db_session.add(medicamento)
        db_session.commit()
        
        response = client.get("/api/v1/medicamentos/?categoria=Analgésico")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert all(med["categoria"] == "Analgésico" for med in data)
    
    def test_search_medicamentos(self, client, db_session):
        """Testar busca de medicamentos por nome."""
        medicamentos = [
            Medicamento(
                nome="Paracetamol 500mg",
                principio_ativo="Paracetamol",
                concentracao="500mg",
                forma_farmaceutica="Comprimido",
                categoria="Analgésico"
            ),
            Medicamento(
                nome="Paracetamol 750mg",
                principio_ativo="Paracetamol",
                concentracao="750mg",
                forma_farmaceutica="Comprimido",
                categoria="Analgésico"
            ),
            Medicamento(
                nome="Ibuprofeno",
                principio_ativo="Ibuprofeno",
                concentracao="600mg",
                forma_farmaceutica="Comprimido",
                categoria="Anti-inflamatório"
            )
        ]
        
        for medicamento in medicamentos:
            db_session.add(medicamento)
        db_session.commit()
        
        response = client.get("/api/v1/medicamentos/search?q=Paracetamol")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert all("Paracetamol" in med["nome"] for med in data)

class TestEstoqueEndpoints:
    """Testes para endpoints de estoque."""
    
    @pytest.fixture
    def client(self):
        return TestClient(app)
    
    @pytest.fixture
    def sample_data(self, db_session):
        """Dados de exemplo para testes."""
        municipio = Municipio(
            nome="São Paulo",
            codigo_ibge="3550308",
            uf="SP",
            populacao=12000000
        )
        
        medicamento = Medicamento(
            nome="Paracetamol",
            principio_ativo="Paracetamol",
            concentracao="500mg",
            forma_farmaceutica="Comprimido",
            categoria="Analgésico"
        )
        
        db_session.add(municipio)
        db_session.add(medicamento)
        db_session.commit()
        
        return municipio, medicamento
    
    def test_get_estoque_atual(self, client, db_session, sample_data):
        """Testar obtenção de estoque atual."""
        municipio, medicamento = sample_data
        
        estoque = EstoqueMedicamento(
            municipio_id=municipio.id,
            medicamento_id=medicamento.id,
            quantidade_atual=1000,
            quantidade_minima=100,
            quantidade_maxima=2000,
            data_ultima_atualizacao=datetime.now()
        )
        
        db_session.add(estoque)
        db_session.commit()
        
        response = client.get(
            f"/api/v1/estoque/{municipio.id}/{medicamento.id}"
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["quantidade_atual"] == 1000
        assert data["quantidade_minima"] == 100
        assert data["municipio_id"] == municipio.id
        assert data["medicamento_id"] == medicamento.id
    
    def test_update_estoque(self, client, db_session, sample_data):
        """Testar atualização de estoque."""
        municipio, medicamento = sample_data
        
        estoque = EstoqueMedicamento(
            municipio_id=municipio.id,
            medicamento_id=medicamento.id,
            quantidade_atual=1000,
            quantidade_minima=100,
            quantidade_maxima=2000,
            data_ultima_atualizacao=datetime.now()
        )
        
        db_session.add(estoque)
        db_session.commit()
        
        update_data = {
            "quantidade_atual": 1500,
            "observacoes": "Reabastecimento realizado"
        }
        
        response = client.put(
            f"/api/v1/estoque/{municipio.id}/{medicamento.id}",
            json=update_data
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["quantidade_atual"] == 1500
        assert data["observacoes"] == "Reabastecimento realizado"
    
    def test_get_estoque_baixo(self, client, db_session, sample_data):
        """Testar obtenção de estoques baixos."""
        municipio, medicamento = sample_data
        
        # Estoque baixo
        estoque_baixo = EstoqueMedicamento(
            municipio_id=municipio.id,
            medicamento_id=medicamento.id,
            quantidade_atual=50,  # Abaixo do mínimo
            quantidade_minima=100,
            quantidade_maxima=2000,
            data_ultima_atualizacao=datetime.now()
        )
        
        db_session.add(estoque_baixo)
        db_session.commit()
        
        response = client.get("/api/v1/estoque/baixo")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 1
        assert any(
            item["quantidade_atual"] < item["quantidade_minima"]
            for item in data
        )
    
    def test_get_historico_estoque(self, client, db_session, sample_data):
        """Testar obtenção de histórico de estoque."""
        municipio, medicamento = sample_data
        
        # Criar múltiplos registros de estoque
        base_date = datetime.now() - timedelta(days=30)
        
        for i in range(10):
            estoque = EstoqueMedicamento(
                municipio_id=municipio.id,
                medicamento_id=medicamento.id,
                quantidade_atual=1000 - (i * 50),
                quantidade_minima=100,
                quantidade_maxima=2000,
                data_ultima_atualizacao=base_date + timedelta(days=i*3)
            )
            db_session.add(estoque)
        
        db_session.commit()
        
        response = client.get(
            f"/api/v1/estoque/{municipio.id}/{medicamento.id}/historico"
        )
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 10
        # Verificar ordenação por data (mais recente primeiro)
        dates = [item["data_ultima_atualizacao"] for item in data]
        assert dates == sorted(dates, reverse=True)

class TestPrevisaoEndpoints:
    """Testes para endpoints de previsão."""
    
    @pytest.fixture
    def client(self):
        return TestClient(app)
    
    @patch('src.ml.pipelines.forecast_pipeline.forecast_flow')
    def test_create_previsao(self, mock_forecast_flow, client, db_session):
        """Testar criação de previsão."""
        # Mock do resultado do pipeline
        mock_forecast_flow.return_value = {
            'predictions': [100, 105, 110, 115, 120],
            'confidence_intervals': {
                'lower': [95, 100, 105, 110, 115],
                'upper': [105, 110, 115, 120, 125]
            },
            'model_info': {
                'model_type': 'random_forest',
                'accuracy_score': 0.85
            }
        }
        
        previsao_data = {
            "municipio_id": 1,
            "medicamento_id": 1,
            "horizonte_dias": 30,
            "modelo": "random_forest"
        }
        
        response = client.post("/api/v1/previsoes/", json=previsao_data)
        
        assert response.status_code == 201
        data = response.json()
        assert "id" in data
        assert data["municipio_id"] == 1
        assert data["medicamento_id"] == 1
        assert data["horizonte_dias"] == 30
        assert "previsoes" in data
    
    def test_get_previsoes_by_municipio(self, client, db_session):
        """Testar obtenção de previsões por município."""
        # Criar previsões de teste
        previsoes = [
            Previsao(
                municipio_id=1,
                medicamento_id=1,
                data_previsao=datetime.now(),
                horizonte_dias=30,
                previsoes=[100, 105, 110],
                intervalos_confianca={'lower': [95, 100, 105], 'upper': [105, 110, 115]},
                modelo_usado="random_forest",
                acuracia_modelo=0.85
            ),
            Previsao(
                municipio_id=1,
                medicamento_id=2,
                data_previsao=datetime.now(),
                horizonte_dias=30,
                previsoes=[200, 210, 220],
                intervalos_confianca={'lower': [190, 200, 210], 'upper': [210, 220, 230]},
                modelo_usado="gradient_boosting",
                acuracia_modelo=0.82
            )
        ]
        
        for previsao in previsoes:
            db_session.add(previsao)
        db_session.commit()
        
        response = client.get("/api/v1/previsoes/municipio/1")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert all(item["municipio_id"] == 1 for item in data)
    
    def test_get_previsao_by_id(self, client, db_session):
        """Testar obtenção de previsão por ID."""
        previsao = Previsao(
            municipio_id=1,
            medicamento_id=1,
            data_previsao=datetime.now(),
            horizonte_dias=30,
            previsoes=[100, 105, 110, 115, 120],
            intervalos_confianca={
                'lower': [95, 100, 105, 110, 115],
                'upper': [105, 110, 115, 120, 125]
            },
            modelo_usado="random_forest",
            acuracia_modelo=0.85
        )
        
        db_session.add(previsao)
        db_session.commit()
        
        response = client.get(f"/api/v1/previsoes/{previsao.id}")
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == previsao.id
        assert data["horizonte_dias"] == 30
        assert len(data["previsoes"]) == 5
        assert data["acuracia_modelo"] == 0.85

class TestAnaliseRiscoEndpoints:
    """Testes para endpoints de análise de risco."""
    
    @pytest.fixture
    def client(self):
        return TestClient(app)
    
    @patch('src.ml.pipelines.risk_pipeline.risk_analysis_flow')
    def test_create_analise_risco(self, mock_risk_flow, client):
        """Testar criação de análise de risco."""
        # Mock do resultado do pipeline
        mock_risk_flow.return_value = {
            'risk_level': 'high',
            'risk_score': 0.8,
            'confidence': 0.9,
            'indicators': {
                'stock_level': 50.0,
                'consumption_rate': 15.0,
                'days_until_shortage': 3.3
            },
            'contributing_factors': ['Estoque baixo', 'Alto consumo'],
            'recommendations': ['Reabastecer urgentemente']
        }
        
        analise_data = {
            "municipio_id": 1,
            "medicamento_id": 1
        }
        
        response = client.post("/api/v1/analise-risco/", json=analise_data)
        
        assert response.status_code == 201
        data = response.json()
        assert "id" in data
        assert data["nivel_risco"] == "high"
        assert data["score_risco"] == 0.8
        assert data["confianca"] == 0.9
    
    def test_get_analises_risco_criticas(self, client, db_session):
        """Testar obtenção de análises de risco críticas."""
        analises = [
            AnaliseRisco(
                municipio_id=1,
                medicamento_id=1,
                data_analise=datetime.now(),
                nivel_risco="critical",
                score_risco=0.95,
                confianca=0.9,
                indicadores={'stock_level': 10.0},
                fatores_contribuintes=['Estoque crítico'],
                recomendacoes=['Ação imediata']
            ),
            AnaliseRisco(
                municipio_id=1,
                medicamento_id=2,
                data_analise=datetime.now(),
                nivel_risco="low",
                score_risco=0.2,
                confianca=0.8,
                indicadores={'stock_level': 200.0},
                fatores_contribuintes=[],
                recomendacoes=[]
            )
        ]
        
        for analise in analises:
            db_session.add(analise)
        db_session.commit()
        
        response = client.get("/api/v1/analise-risco/criticas")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["nivel_risco"] == "critical"
    
    def test_get_dashboard_risco(self, client, db_session):
        """Testar obtenção de dashboard de risco."""
        # Criar análises com diferentes níveis de risco
        analises = [
            AnaliseRisco(
                municipio_id=1, medicamento_id=1, data_analise=datetime.now(),
                nivel_risco="critical", score_risco=0.95, confianca=0.9,
                indicadores={}, fatores_contribuintes=[], recomendacoes=[]
            ),
            AnaliseRisco(
                municipio_id=1, medicamento_id=2, data_analise=datetime.now(),
                nivel_risco="high", score_risco=0.8, confianca=0.85,
                indicadores={}, fatores_contribuintes=[], recomendacoes=[]
            ),
            AnaliseRisco(
                municipio_id=1, medicamento_id=3, data_analise=datetime.now(),
                nivel_risco="medium", score_risco=0.5, confianca=0.8,
                indicadores={}, fatores_contribuintes=[], recomendacoes=[]
            ),
            AnaliseRisco(
                municipio_id=1, medicamento_id=4, data_analise=datetime.now(),
                nivel_risco="low", score_risco=0.2, confianca=0.9,
                indicadores={}, fatores_contribuintes=[], recomendacoes=[]
            )
        ]
        
        for analise in analises:
            db_session.add(analise)
        db_session.commit()
        
        response = client.get("/api/v1/analise-risco/dashboard")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "total_analises" in data
        assert "distribuicao_risco" in data
        assert "score_medio" in data
        assert "confianca_media" in data
        
        assert data["total_analises"] == 4
        assert data["distribuicao_risco"]["critical"] == 1
        assert data["distribuicao_risco"]["high"] == 1
        assert data["distribuicao_risco"]["medium"] == 1
        assert data["distribuicao_risco"]["low"] == 1

@pytest.mark.integration
class TestAPIIntegration:
    """Testes de integração completos da API."""
    
    @pytest.fixture
    def client(self):
        return TestClient(app)
    
    def test_full_workflow(self, client, db_session):
        """Testar fluxo completo da API."""
        # 1. Criar município
        municipio_data = {
            "nome": "São Paulo",
            "codigo_ibge": "3550308",
            "uf": "SP",
            "populacao": 12000000
        }
        
        response = client.post("/api/v1/municipios/", json=municipio_data)
        assert response.status_code == 201
        municipio = response.json()
        municipio_id = municipio["id"]
        
        # 2. Criar medicamento
        medicamento_data = {
            "nome": "Paracetamol",
            "principio_ativo": "Paracetamol",
            "concentracao": "500mg",
            "forma_farmaceutica": "Comprimido",
            "categoria": "Analgésico"
        }
        
        response = client.post("/api/v1/medicamentos/", json=medicamento_data)
        assert response.status_code == 201
        medicamento = response.json()
        medicamento_id = medicamento["id"]
        
        # 3. Criar estoque
        estoque_data = {
            "municipio_id": municipio_id,
            "medicamento_id": medicamento_id,
            "quantidade_atual": 1000,
            "quantidade_minima": 100,
            "quantidade_maxima": 2000
        }
        
        response = client.post("/api/v1/estoque/", json=estoque_data)
        assert response.status_code == 201
        
        # 4. Verificar estoque criado
        response = client.get(f"/api/v1/estoque/{municipio_id}/{medicamento_id}")
        assert response.status_code == 200
        estoque = response.json()
        assert estoque["quantidade_atual"] == 1000
        
        # 5. Listar todos os recursos criados
        response = client.get("/api/v1/municipios/")
        assert response.status_code == 200
        municipios = response.json()
        assert len(municipios) >= 1
        
        response = client.get("/api/v1/medicamentos/")
        assert response.status_code == 200
        medicamentos = response.json()
        assert len(medicamentos) >= 1
    
    @patch('src.ml.pipelines.forecast_pipeline.forecast_flow')
    @patch('src.ml.pipelines.risk_pipeline.risk_analysis_flow')
    def test_ml_integration(self, mock_risk_flow, mock_forecast_flow, client, db_session):
        """Testar integração com pipelines de ML."""
        # Setup mocks
        mock_forecast_flow.return_value = {
            'predictions': [100, 105, 110],
            'confidence_intervals': {
                'lower': [95, 100, 105],
                'upper': [105, 110, 115]
            },
            'model_info': {'model_type': 'random_forest', 'accuracy_score': 0.85}
        }
        
        mock_risk_flow.return_value = {
            'risk_level': 'medium',
            'risk_score': 0.6,
            'confidence': 0.8,
            'indicators': {'stock_level': 100.0},
            'contributing_factors': ['Consumo estável'],
            'recommendations': ['Monitorar tendências']
        }
        
        # Criar dados base
        municipio_data = {"nome": "Test City", "codigo_ibge": "1234567", "uf": "SP", "populacao": 100000}
        response = client.post("/api/v1/municipios/", json=municipio_data)
        municipio_id = response.json()["id"]
        
        medicamento_data = {
            "nome": "Test Med", "principio_ativo": "Test", "concentracao": "100mg",
            "forma_farmaceutica": "Comprimido", "categoria": "Test"
        }
        response = client.post("/api/v1/medicamentos/", json=medicamento_data)
        medicamento_id = response.json()["id"]
        
        # Testar previsão
        previsao_data = {
            "municipio_id": municipio_id,
            "medicamento_id": medicamento_id,
            "horizonte_dias": 30,
            "modelo": "random_forest"
        }
        
        response = client.post("/api/v1/previsoes/", json=previsao_data)
        assert response.status_code == 201
        previsao = response.json()
        assert "previsoes" in previsao
        
        # Testar análise de risco
        analise_data = {
            "municipio_id": municipio_id,
            "medicamento_id": medicamento_id
        }
        
        response = client.post("/api/v1/analise-risco/", json=analise_data)
        assert response.status_code == 201
        analise = response.json()
        assert analise["nivel_risco"] == "medium"
        assert analise["score_risco"] == 0.6
        
        # Verificar que os mocks foram chamados
        mock_forecast_flow.assert_called_once()
        mock_risk_flow.assert_called_once()

@pytest.mark.slow
class TestAPIPerformance:
    """Testes de performance da API."""
    
    @pytest.fixture
    def client(self):
        return TestClient(app)
    
    def test_api_response_time(self, client, performance_monitor):
        """Testar tempo de resposta da API."""
        # Testar endpoint de health check
        performance_monitor.start()
        response = client.get("/health")
        performance_monitor.stop()
        
        assert response.status_code == 200
        performance_monitor.assert_duration_under(1.0)  # Menos de 1 segundo
    
    def test_bulk_operations_performance(self, client, db_session, performance_monitor):
        """Testar performance de operações em lote."""
        # Criar múltiplos municípios
        municipios_data = [
            {
                "nome": f"Cidade {i}",
                "codigo_ibge": f"123456{i:02d}",
                "uf": "SP",
                "populacao": 100000 + i * 1000
            }
            for i in range(50)
        ]
        
        performance_monitor.start()
        
        for municipio_data in municipios_data:
            response = client.post("/api/v1/municipios/", json=municipio_data)
            assert response.status_code == 201
        
        performance_monitor.stop()
        
        # Deve criar 50 municípios em menos de 10 segundos
        performance_monitor.assert_duration_under(10.0)
        
        # Testar listagem
        performance_monitor.start()
        response = client.get("/api/v1/municipios/")
        performance_monitor.stop()
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 50
        
        # Listagem deve ser rápida (menos de 2 segundos)
        performance_monitor.assert_duration_under(2.0)