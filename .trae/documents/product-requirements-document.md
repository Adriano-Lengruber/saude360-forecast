# Documento de Requisitos do Produto - Saúde360 Forecast

## 1. Visão Geral do Produto

O **Saúde360 Forecast** é uma plataforma web gratuita que utiliza inteligência artificial para prever tempos de espera no SUS e estimar riscos de desabastecimento de medicamentos. A plataforma resolve problemas críticos de gestão em saúde pública, oferecendo insights preditivos para gestores, pesquisadores e sociedade civil.

O produto visa democratizar o acesso a análises preditivas em saúde, promovendo transparência e apoiando a tomada de decisão baseada em dados no Sistema Único de Saúde brasileiro.

## 2. Funcionalidades Principais

### 2.1 Perfis de Usuário

| Perfil | Método de Acesso | Permissões Principais |
|--------|------------------|----------------------|
| Usuário Público | Acesso livre via web | Visualizar previsões, usar simulador, baixar dados agregados |
| Gestor Público | Cadastro com validação | Acesso a relatórios detalhados, alertas personalizados |
| Pesquisador | Cadastro acadêmico | Acesso a metodologia completa, dados históricos, API avançada |
| Administrador | Credenciais internas | Gerenciar pipelines, monitorar sistema, configurar alertas |

### 2.2 Módulos Funcionais

Nossa plataforma consiste nas seguintes páginas principais:

1. **Página Inicial**: painel de visão geral, navegação principal, mapas interativos de risco
2. **Previsões de Filas**: séries temporais, intervalos de confiança, comparações por especialidade
3. **Riscos de Desabastecimento**: alertas por medicamento, tendências de supply, eventos ANVISA
4. **Análise de Correlações**: correlações cruzadas, testes de causalidade, detecção de anomalias
5. **Simulador What-If**: cenários de capacidade, impacto de intervenções, exportação de resultados
6. **Documentação**: metodologia, limitações, guias de uso, glossário técnico

### 2.3 Detalhes das Páginas

| Nome da Página | Nome do Módulo | Descrição da Funcionalidade |
|----------------|----------------|-----------------------------|
| Página Inicial | Painel de Controle | Exibir mapa interativo do Brasil com cores por tempo de espera médio, cartões de risco por UF, indicadores-chave de performance |
| Página Inicial | Sistema de Navegação | Fornecer menu intuitivo, breadcrumbs, filtros globais por UF/município |
| Previsões de Filas | Visualização de Séries | Renderizar gráficos interativos com bandas de confiança, permitir zoom temporal, comparar múltiplas especialidades |
| Previsões de Filas | Métricas de Modelo | Mostrar acurácia histórica, intervalos de confiança, última atualização, fonte dos dados |
| Riscos de Desabastecimento | Alertas de Medicamentos | Listar medicamentos em risco, classificar por probabilidade, mostrar tendências de vendas SNGPC |
| Riscos de Desabastecimento | Eventos ANVISA | Sobrepor eventos de descontinuação, correlacionar com picos de risco, timeline interativa |
| Análise de Correlações | Correlação Cruzada | Calcular e visualizar correlações com defasagens, heatmaps interativos, significância estatística |
| Análise de Correlações | Causalidade de Granger | Executar testes indicativos, apresentar p-valores, documentar limitações metodológicas |
| Simulador What-If | Configuração de Cenários | Permitir ajuste de capacidade, duração de intervenções, seleção de município/especialidade |
| Simulador What-If | Visualização de Impacto | Mostrar comparação antes/depois, calcular redução em semanas, exportar resultados em CSV |
| Documentação | Guia do Usuário | Explicar interpretação de gráficos, limitações dos modelos, glossário de termos técnicos |
| Documentação | Metodologia Técnica | Detalhar algoritmos utilizados, fontes de dados, processo de validação, reprodutibilidade |

## 3. Processo Principal

**Fluxo do Usuário Público:**
O usuário acessa a página inicial e visualiza o mapa geral de tempos de espera. Seleciona uma UF/município de interesse e navega para a página de previsões específicas. Analisa as séries temporais com bandas de confiança e utiliza o simulador para testar cenários de melhoria. Exporta os resultados para uso próprio.

**Fluxo do Gestor Público:**
O gestor se cadastra e acessa relatórios detalhados de sua região. Configura alertas personalizados para especialidades críticas. Utiliza o simulador para planejar mutirões e intervenções. Monitora correlações entre desabastecimento e picos de demanda.

**Fluxo do Pesquisador:**
O pesquisador acessa a documentação metodológica completa. Utiliza a API para extrair dados históricos. Analisa correlações e testes de causalidade. Reproduz experimentos usando os artefatos versionados.

```mermaid
graph TD
    A[Página Inicial] --> B[Seleção UF/Município]
    B --> C[Previsões de Filas]
    B --> D[Riscos de Desabastecimento]
    C --> E[Simulador What-If]
    D --> E
    E --> F[Exportação de Resultados]
    C --> G[Análise de Correlações]
    D --> G
    A --> H[Documentação]
```

## 4. Design da Interface do Usuário

### 4.1 Estilo de Design

- **Cores Primárias**: Azul SUS (#0066CC), Verde Saúde (#28A745), Vermelho Alerta (#DC3545)
- **Cores Secundárias**: Cinza Neutro (#6C757D), Branco (#FFFFFF), Azul Claro (#E3F2FD)
- **Estilo de Botões**: Arredondados com sombra sutil, hover com transição suave
- **Tipografia**: Inter para títulos (16-24px), Source Sans Pro para corpo (14-16px)
- **Layout**: Design responsivo com grid system, navegação superior fixa, sidebar colapsível
- **Ícones**: Material Design Icons, estilo outline, cores consistentes com a paleta

### 4.2 Visão Geral do Design das Páginas

| Nome da Página | Nome do Módulo | Elementos da UI |
|----------------|----------------|----------------|
| Página Inicial | Painel de Controle | Mapa coroplético do Brasil, gradiente azul-vermelho para tempos de espera, cartões de métricas com ícones, layout em grid responsivo |
| Página Inicial | Sistema de Navegação | Header fixo azul SUS, logo à esquerda, menu horizontal, filtros dropdown, breadcrumbs abaixo do header |
| Previsões de Filas | Visualização de Séries | Gráficos Plotly com bandas de confiança em tons de azul, eixo temporal interativo, legenda clara, tooltips informativos |
| Previsões de Filas | Métricas de Modelo | Cards com métricas (MAE, RMSE), barras de progresso para acurácia, badges de status, timestamp de atualização |
| Riscos de Desabastecimento | Alertas de Medicamentos | Tabela sortável com indicadores de risco (vermelho/amarelo/verde), progress bars para probabilidades, filtros por classe terapêutica |
| Riscos de Desabastecimento | Eventos ANVISA | Timeline vertical com eventos marcados, sobreposição em gráficos de vendas, modal com detalhes do evento |
| Análise de Correlações | Correlação Cruzada | Heatmap interativo com escala de cores, slider para defasagens, tooltips com valores de correlação |
| Simulador What-If | Configuração de Cenários | Formulário em sidebar, sliders para parâmetros, botões de ação primários, preview em tempo real |
| Simulador What-If | Visualização de Impacto | Gráfico comparativo antes/depois, métricas de impacto destacadas, botão de download estilizado |

### 4.3 Responsividade

A plataforma é desenvolvida com abordagem mobile-first, garantindo experiência otimizada em dispositivos móveis. Inclui otimizações para toque, navegação simplificada em telas pequenas e carregamento progressivo de dados para melhor performance em conexões lentas.

## 5. Processo Central

**Fluxo de Dados e Predição:**
Os dados são coletados automaticamente das fontes públicas através de pipelines Prefect. Passam por validação, limpeza e feature engineering. Os modelos de ML são treinados e validados temporalmente. As previsões são armazenadas no banco e servidas via API FastAPI. A interface Streamlit consome a API e apresenta visualizações interativas aos usuários.

**Fluxo de Monitoramento:**
O sistema monitora continuamente a qualidade dos dados, performance dos modelos e saúde da infraestrutura. Alertas são disparados para anomalias ou degradação de performance. Logs estruturados permitem debugging e auditoria completa.

**Fluxo de Atualização:**
Novos dados disparam re-treinamento automático dos modelos. Validação A/B compara performance com modelos anteriores. Deploy automático ocorre apenas se métricas melhoram. Rollback automático em caso de degradação detectada.