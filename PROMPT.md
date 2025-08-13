Prompt de Desenvolvimento Profissional completo para um modelo especialista implementar o Saúde360 Forecast do zero.

Backlog detalhado (épicos, tarefas priorizadas, critérios de aceite e estimativas) para você começar já no dia 1.

PROMPT DE DESENVOLVIMENTO PROFISSIONAL — SAÚDE360 FORECAST

Objetivo e princípios

Objetivo: construir uma plataforma web gratuita que:
a) Preveja tempos de espera por especialidade e município/UF no SUS (média e intervalos de confiança).
b) Estime risco de desabastecimento de medicamentos por princípio ativo e UF.
c) Exiba correlações (indiciárias) entre picos de fila e eventos de oferta (quedas de vendas, notificações de descontinuação).
d) Ofereça um simulador what-if de capacidade (mutirões, ajustes) e de normalização de supply.

Público: recrutadores (mostrar domínio end-to-end), acadêmico (métodos transparentes e reprodutíveis) e potencial produto.

Princípios: uso exclusivo de dados públicos e agregados; reprodutibilidade; transparência metodológica; comunicação clara de incertezas; nada de aconselhamento clínico.

Escopo do MVP

Cobertura inicial:

Filas públicas de Santa Catarina (SC) e ao menos 1 capital adicional (Curitiba ou Porto Alegre).

Medicamentos com histórico de descontinuação segundo Anvisa e séries agregadas do SNGPC (antimicrobianos/controlados).

Funcionalidades:

Previsões semanais de tempo de espera por especialidade/município.

Risco de desabastecimento por princípio ativo/UF (horizonte 1–12 semanas).

Correlações com defasagem e teste de causalidade de Granger (indicativo).

Simulação de cenários com visualização antes/depois.

Painéis e API pública de leitura; documentação completa para leigos e técnicos.

Fontes de dados públicas (links)

Filas SUS SC e painéis municipais:

SC portal e dataset: https://www.saude.sc.gov.br/ e https://dados.sc.gov.br/dataset/listas-de-espera-no-sus

Curitiba Filas Públicas: https://www.transparencia.curitiba.pr.gov.br/conteudo/FilasPublicas.aspx

Porto Alegre transparência (saúde): https://prefeitura.poa.br/sms/transparencia

Anvisa descontinuação de medicamentos:

Página e dados abertos: https://www.gov.br/anvisa/pt-br/acessoainformacao/dadosabertos/informacoes-analiticas/descontinuacao-de-medicamentos

SNGPC – vendas agregadas:

https://dados.gov.br/dados/conjuntos-dados/venda-de-medicamentos-controlados-e-antimicrobianos---medicamentos-industrializados

Medicamentos registrados:

https://dados.gov.br/dados/conjuntos-dados/medicamentos-registrados-no-brasil

Observação: se algum dataset só estiver como planilha/HTML, implementar scraper respeitando robots e citar fonte.

Stack técnica (gratuita)

Linguagem: Python 3.11.

Data/ML: pandas ou Polars, scikit-learn, statsmodels (SARIMAX), LightGBM, Prophet opcional, ADTK (anomalias), shap, numpy, scipy, holidays.

Causalidade e correlação: statsmodels (Granger), numpy/scipy, dowhy opcional.

Orquestração: Prefect OSS.

Experimentos e artefatos: MLflow (local) + DVC para versionar dados e modelos.

Banco de dados: PostgreSQL 15 + TimescaleDB community; para dev local, DuckDB/SQLite opcional.

API: FastAPI + Uvicorn.

UI: Streamlit com Plotly/Altair; Folium/Plotly choropleth para mapas.

Infra: Docker Compose (db, api, ui, mlflow, prefect), GitHub Actions (CI), Black/Isort/Ruff, PyTest.

Documentação: MkDocs + Material, OpenAPI gerado pelo FastAPI.

Arquitetura e organização do repositório

Monorepo com serviços via Docker Compose:

db (Postgres+Timescale), api (FastAPI), ui (Streamlit), mlflow, prefect-server.

Estrutura de diretórios:

data/raw, data/processed, data/features (versionados com DVC).

src/ingestion (coleta e parsers com validações pydantic).

src/processing (limpeza/normalização; enriquecimento com feriados).

src/features (lags, rolling stats, eventos binários, sazonalidade).

src/models/waitlist e src/models/shortage (treino, previsão, avaliação).

src/analytics (correlação cruzada, Granger, anomalias).

src/simulator (lógica de cenários).

src/api (routers FastAPI, schemas de request/response).

src/utils (config, logging estruturado, helpers).

pipelines/ (Prefect flows e tasks).

docs/ (MkDocs), notebooks/ (EDA), ci/ (workflows).

Tabelas e camadas de dados (SQL ou Parquet):

Dimensões: dim_municipio (códigos IBGE, UF, nome), dim_especialidade, dim_medicamento (DCB, classe).

Fatos: fato_fila_diaria (data, municipio_id, especialidade_id, qtd_aguardando, tempo_medio, entradas, saidas), fato_vendas_mensal (ano_mes, uf, dcb, volume), fato_evento_anvisa (data_evento, dcb, tipo_evento, status).

Previsões: forecast_fila_semana (semana, municipio_id, especialidade_id, p50, p80_min/max, p95_min/max, modelo, versao), shortage_risk_semana (semana, uf, dcb, prob, classe_modelo, limiar_alerta).

Pipelines (Prefect)

Ingestão por fonte (diária ou semanal conforme atualização):

Baixar, validar schema (pandera), tratar duplicatas, normalizar encoding, salvar em data/raw e publicar em db.

Processamento e features:

Agregações de frequência (dia/semana/mês), criação de lags (1–12), médias móveis, volatilidade, feriados, flags de eventos Anvisa por janelas.

Treino e seleção:

Waitlist: comparar baseline sazonal, SARIMAX (com regressoras) e LightGBM (features tabulares), validação temporal rolling origin, escolha por RMSE/MAE e cobertura de intervalo.

Shortage: classificação probabilística (LightGBM) com features de tendência, nível, variância, eventos; alternativa forecast→regra de risco por queda relativa.

Publicação:

Escrever previsões nas tabelas forecast_*, registrar modelo no MLflow, versionar artefatos com DVC.

Monitoramento:

Detecção de anomalias e drift simples; logs estruturados; métricas operacionais.

Modelos e abordagem

Fila SUS (regressão probabilística por série município×especialidade):

Modelos: baseline sazonal (ingênuo), SARIMAX com regressoras (feriados, eventos, mutirões se dados existirem) e LightGBM/CatBoost com features de lags/rollings.

Intervalos: bootstrapping residual, Prophet opcional, ou previsão quantílica com Gradient Boosting Quantílico.

Desabastecimento (classificação de risco por dcb×UF):

Labels: risco semana futura acima de limiar com base em proxy de ruptura (queda abaixo de quantil histórico com persistência) ou eventos de descontinuação.

Features: nível e tendência, mudança percentual, sazonalidade, volatilidade, eventos Anvisa recentes, janelas de 4–12 semanas.

Métrica alvo: PR AUC e Brier score; calibrar probabilidades (isotonic).

Correlação e causalidade:

Correlação cruzada com defasagens; Granger indicativo com documentação clara de limitações.

Anomalias:

Spikes e rupturas em filas e vendas; marcar e exibir no dashboard.

Simulador what-if

Entradas: município, especialidade, delta_capacidade (atendimentos/semana), duração, normalização_supply (boolean para remover eventos negativos), data de início.

Lógica:

Aproximação por teoria de filas (Little’s Law) e ajuste nos parâmetros de chegada/serviço.

Recomputar horizonte e tempo mediano com bandas.

Saídas: série antes/depois, variação em semanas, download dos resultados em CSV.

API FastAPI (pública de leitura; admin controlado)

Endpoints:

GET /health

POST /ingest/{fonte} (admin) para disparar flow Prefect de ingestão.

GET /waitlist/forecast?uf=SC&municipio=Florianopolis&especialidade=Cardiologia&h=12

GET /shortage/risk?uf=SC&dcb=AMOXICILINA&h=12

GET /correlation?uf=SC&municipio=Florianopolis&especialidade=Ortopedia&dcb=CEFAZOLINA

POST /what-if com JSON contendo parâmetros do simulador.

GET /metadata/sources e GET /docs/openapi.json

Respostas incluem: valores pontuais, bandas de confiança, metadados (modelo, versão, último update, fonte).

UI Streamlit

Visão geral:

Mapa por UF/município colorindo por tempo mediano, cartões de risco por dcb.

Filas:

Série histórica, previsão com bandas, métricas do modelo, comparação entre especialidades.

Desabastecimento:

Séries SNGPC, sobreposição de eventos Anvisa, ranking de risco por ativo/UF.

Correlações:

Heatmap de correlação por defasagens, texto interpretativo com ressalvas.

Simulador:

Controles e visualização antes/depois; exportação CSV; explicação simples.

Metodologia e limitações:

Explicações leigas paralelas às técnicas e glosário.

Métricas e avaliação

Filas: MAE, RMSE, MAPE; cobertura dos intervalos (80%/95%).

Risco: ROC AUC, PR AUC, Brier score, Recall@Top-K por UF; calibração.

Anomalias: precisão/recall vs heurísticas.

Operacionais: latência pipeline, frescor de dados, taxa de erro da API, uso de CPU/memória.

Produto: uso do simulador e consultas por endpoint.

Segurança, privacidade e compliance

Somente dados públicos e agregados; não coletar PII.

Validação e sanitização de inputs; rate limiting básico; CORS restrito.

Segredos via variáveis de ambiente; dependências pinadas; varredura de vulnerabilidades.

Licenças e termos de uso dos datasets documentados.

Testes e qualidade

Unitários: parsers, transformações, feature engineering, funções de modelo com seeds.

Integração: pipelines Prefect em modo teste; ingestão→previsão end-to-end com dataset de amostra.

Contratos de API: OpenAPI validado, testes com Schemathesis.

Dados: testes de schema com pandera; checks de ranges e duplicatas; drift KS-test.

Cobertura alvo: ≥70% em src/ (UI excluída).

Documentação completa

Público leigo:

O que o sistema faz, como ler gráficos e previsões, glossário, limitações, perguntas frequentes.

Público técnico:

Arquitetura, dados, pipelines, modelos, métricas, instruções de dev/deploy, endpoints com exemplos de curl, decisões de design.

Artefatos:

Datasheets de datasets (origem, atualização, qualidade).

Model Cards por modelo (escopo, dados, métricas, limitações, riscos).

Changelog e notas de versão.

Avisos: uso informativo, não clínico.

Ferramentas: MkDocs + Material; publicar no GitHub Pages; link na página inicial do repositório.

Entregáveis

Repositório público com código completo, Docker Compose, Makefile.

Banco seed com amostras para rodar localmente.

MLflow com modelos registrados; artefatos versionados no DVC.

API online em free tier (se possível) e dashboard Streamlit online.

Documentação publicada.

Notebooks EDA e relatórios de avaliação salvos em docs/.

Cronograma sugerido (6 semanas)

S1: coleta/normalização SC + Anvisa; KB inicial; EDA; esqueleto repo e Docker.

S2: features e primeiros modelos de filas e risco; métricas; baseline comparativos.

S3: API com endpoints de forecast/risk; MLflow/DVC integrados.

S4: UI com páginas e simulador v1; mapas; correlações.

S5: MLOps (Prefect, CI, testes), segurança básica; documentação técnica.

S6: docs leigas, polimento, deploys free-tier, demo e release v1.0.

Requisitos e padrões

Python 3.11; libs principais: fastapi, uvicorn, pandas ou polars, scikit-learn, statsmodels, lightgbm, prophet (opcional), shap, adtk, prefect, mlflow, dvc, sqlalchemy, psycopg2-binary, timescaledb (extensão), pydantic, pandera, plotly, streamlit, folium, requests, beautifulsoup4, holidays, mkdocs, mkdocs-material, black, isort, ruff, pytest.

Padrões: Black/Isort/Ruff; docstrings; logs estruturados; seeds fixos; timezone consistente; i18n pt-BR.

Critérios de aceite do MVP

API com previsões e bandas para ao menos 3 especialidades e 5 municípios de SC.

Risco de desabastecimento para ao menos 10 princípios ativos com histórico Anvisa.

UI com 4 páginas mínimas: Visão Geral, Filas, Desabastecimento, Simulador.

Documentação publicada com Model Cards e Datasheets.

Testes com cobertura mínima 70% em src/.

Ética e comunicação

Deixar claro que é ferramenta informativa de apoio à gestão, não substitui decisões clínicas.

Explicitar incertezas e limitações; evitar sobreinterpretação de causalidade.

BACKLOG DETALHADO (EPICS, TAREFAS, CRITÉRIOS DE ACEITE)

Convenções

Prioridade: P0 crítico, P1 alto, P2 médio.

Estimativa: em pontos (1 pequeno, 2 médio, 3 grande).

Cada tarefa deve ter definição de pronto: critérios de aceite listados.

Épico 0 — Setup e Infra
0.1 Criar repositório, licenças e templates (P0, 1)

Descrição: inicializar repo, LICENSE MIT, CODE_OF_CONDUCT, CONTRIBUTING, PR templates.

Aceite: repo público com arquivos básicos e branch main protegida.

0.2 Docker Compose básico (db, api placeholder, ui placeholder) (P0, 2)

Aceite: docker compose up sobe serviços “api” e “ui” de hello-world e Postgres acessível.

0.3 Configuração Black/Isort/Ruff, PyTest, pre-commit (P1, 1)

Aceite: pre-commit ativo, CI falha se lint falhar.

0.4 GitHub Actions CI (lint, tests, build) (P1, 2)

Aceite: pipeline roda em PRs e na main.

Épico 1 — Ingestão e Normalização de Dados
1.1 Conector Filas SC (P0, 3)

Descrição: baixar dataset SC, normalizar schema, salvar em data/raw e db.fato_fila_diaria.

Aceite: tabela populada, validação pandera ok, log com contagens.

1.2 Conector Curitiba OU Porto Alegre (P1, 2)

Aceite: dados integrados, mapeamento de especialidades consistente.

1.3 Conector Anvisa descontinuação (P0, 2)

Aceite: fato_evento_anvisa preenchida com dcb, tipo, status e datas.

1.4 Conector SNGPC vendas agregadas (P0, 3)

Aceite: fato_vendas_mensal preenchida por UF×DCB×mês.

1.5 Dimensões e chaves (IBGE, DCB) (P1, 2)

Aceite: dim_municipio, dim_medicamento e dim_especialidade preenchidas, FKs consistentes.

Épico 2 — Processamento e Features
2.1 Limpeza e enriquecimento de filas (P0, 2)

Aceite: colunas padronizadas, outliers marcados, feriados adicionados.

2.2 Features waitlist (lags, rollings, sazonalidade) (P1, 2)

Aceite: dataset features salvo em data/features e em schema no db.

2.3 Features shortage (tendência, volatilidade, eventos) (P1, 2)

Aceite: dataset pronto para treino com janelas e eventos.

Épico 3 — Modelagem Filas
3.1 Baseline sazonal e naïve (P0, 1)

Aceite: métricas baseline para 3 especialidades e 5 municípios.

3.2 SARIMAX com regressoras (P1, 3)

Aceite: melhora de RMSE vs baseline em pelo menos 2 séries; bandas geradas.

3.3 LightGBM tabular com quantis (P1, 3)

Aceite: previsões com quantis p50/p80/p95; shap disponível.

3.4 Seleção automática por série (P1, 2)

Aceite: cada série registra o melhor modelo no MLflow com tags.

Épico 4 — Modelagem Desabastecimento
4.1 Definição de label de risco (P0, 1)

Aceite: função determinística de label com documentação.

4.2 LightGBM classificação + calibração (P1, 3)

Aceite: PR AUC relatada; curva de calibração; Brier score.

4.3 Alternativa forecast→regra de risco (fallback) (P2, 2)

Aceite: método reserva acionável via flag.

Épico 5 — Correlação, Granger e Anomalias
5.1 Correlação cruzada fila×vendas/eventos (P1, 2)

Aceite: heatmaps e top defasagens por par.

5.2 Granger indicativo (P2, 2)

Aceite: resultados com p-valores e ressalvas.

5.3 ADTK anomalias (spike e level shift) (P2, 2)

Aceite: flags armazenadas e visíveis na UI.

Épico 6 — API FastAPI
6.1 Esqueleto FastAPI e OpenAPI (P0, 1)

Aceite: /health responde OK; docs geradas.

6.2 Endpoint GET /waitlist/forecast (P0, 2)

Aceite: retorna p50/p80/p95, metadados; validação de inputs.

6.3 Endpoint GET /shortage/risk (P0, 2)

Aceite: retorna probabilidade e classe de risco; fonte e versão.

6.4 Endpoint POST /what-if (P1, 2)

Aceite: aceita JSON, retorna antes/depois com deltas.

6.5 Endpoint GET /correlation (P2, 1)

Aceite: retorna top defasagens e estatísticas básicas.

6.6 Segurança básica, CORS, rate limit (P1, 1)

Aceite: CORS restrito; rate limit simples por IP.

6.7 Admin POST /ingest/{fonte} (autenticado) (P2, 1)

Aceite: dispara flow Prefect e retorna status.

Épico 7 — UI Streamlit
7.1 Layout base e navegação (P1, 1)

Aceite: páginas Visão Geral, Filas, Desabastecimento, Simulador disponíveis.

7.2 Mapa e cartões de risco (P1, 2)

Aceite: mapa por UF/município e ranking de risco por DCB.

7.3 Páginas Filas e Desabastecimento com séries e bandas (P1, 2)

Aceite: gráficos com bandas, tooltips, seleção dinâmica.

7.4 Página Correlações (P2, 1)

Aceite: heatmap de correlação e narrativa explicativa.

7.5 Simulador what-if (P1, 2)

Aceite: controles, resultados e download CSV.

7.6 Acessibilidade e i18n pt-BR (P2, 1)

Aceite: labels claros e descrições.

Épico 8 — MLOps e Pipelines
8.1 Prefect flows para ingestão e treino (P1, 2)

Aceite: jobs agendáveis; logs consistentes.

8.2 MLflow tracking e registry (P1, 2)

Aceite: modelos registrados com params, métricas e artefatos.

8.3 DVC para dados e artefatos (P1, 2)

Aceite: dvc.yaml e remotos configurados; versões marcadas.

8.4 Monitoramento de frescor e falhas (P2, 1)

Aceite: painel simples de status e alertas no log.

Épico 9 — Testes e Qualidade
9.1 Testes unitários de parsers e transforms (P0, 2)

Aceite: cobertura inicial >50%.

9.2 Testes de contrato da API (P1, 2)

Aceite: validação OpenAPI e casos principais.

9.3 Testes de dados com pandera (P1, 1)

Aceite: schemas aplicados nas pipelines.

9.4 Cobertura ≥70% (P1, 1)

Aceite: relatório de cobertura no CI.

Épico 10 — Documentação
10.1 MkDocs estrutura e tema (P0, 1)

Aceite: site local compila; navegação definida.

10.2 Guia leigo e glossário (P1, 2)

Aceite: páginas de como ler gráficos, limitações e FAQ.

10.3 Guia técnico completo (P1, 3)

Aceite: arquitetura, dados, pipelines, modelos, deploy, endpoints com exemplos.

10.4 Datasheets e Model Cards (P1, 2)

Aceite: pelo menos 1 datasheet por fonte e 1 model card por modelo.

10.5 Publicação no GitHub Pages (P1, 1)

Aceite: docs públicas com link no README.

Épico 11 — Deploy
11.1 Deploy API em free tier (Render/Railway/Fly) (P1, 2)

Aceite: endpoint público read-only operacional.

11.2 Deploy Streamlit Cloud (P1, 1)

Aceite: dashboard acessível; cache básico.

11.3 Configurar variáveis de ambiente e segredos (P1, 1)

Aceite: .env.example e instruções no docs.

Épico 12 — Demo e Polimento
12.1 Vídeo de demo 3–5 min (P2, 1)

Aceite: link no README.

12.2 Revisão de segurança e licença de dados (P2, 1)

Aceite: seção de compliance na docs.

12.3 Release v1.0 e changelog (P1, 1)

Aceite: tag v1.0, changelog publicado.

Backlog inicial por semanas (sugestão)

Semana 1: 0.1, 0.2, 0.3, 1.1, 1.3, 10.1

Semana 2: 1.4, 1.5, 2.1, 2.3, 3.1, 4.1, 9.1

Semana 3: 2.2, 3.2, 4.2, 8.2, 6.1, 6.2

Semana 4: 3.3, 3.4, 5.1, 7.1, 7.3, 6.3

Semana 5: 7.2, 7.5, 6.4, 8.1, 8.3, 9.2, 10.2, 10.3

Semana 6: 5.2, 5.3, 7.4, 6.6, 11.1, 11.2, 10.4, 10.5, 12.3

Definição de pronto geral

Código com lint e testes passando no CI, documentação atualizada, métricas registradas e resultados reproduzíveis localmente via Docker Compose.