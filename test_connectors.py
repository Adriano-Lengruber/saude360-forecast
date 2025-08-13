#!/usr/bin/env python3
"""Script de teste para conectores DATASUS e ANVISA.

Este script testa os conectores implementados para verificar
se estão funcionando corretamente com dados reais ou mock.

Autor: Sistema Saúde360 Forecast
Data: 2024
"""

import asyncio
import logging
import sys
from datetime import datetime, timedelta
from pathlib import Path

# Adicionar src ao path
sys.path.append(str(Path(__file__).parent / 'src'))

from data.connectors.datasus_connector import create_datasus_connector
from data.connectors.anvisa_connector import create_anvisa_connector
from data.connectors.auth_config import api_config_manager

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ConnectorTester:
    """Classe para testar conectores de APIs externas."""
    
    def __init__(self):
        """Inicializa o testador."""
        self.results = {
            'datasus': {'success': False, 'errors': [], 'data_counts': {}},
            'anvisa': {'success': False, 'errors': [], 'data_counts': {}}
        }
    
    async def test_datasus_connector(self):
        """Testa o conector DATASUS."""
        logger.info("=== Testando Conector DATASUS ===")
        
        try:
            connector = create_datasus_connector()
            
            # Teste 1: Unidades de saúde
            logger.info("Teste 1: Obtendo unidades de saúde para SC")
            units = await connector.get_health_units('SC')
            
            if not units.empty:
                logger.info(f"✅ Obtidas {len(units)} unidades de saúde")
                logger.info(f"Colunas: {list(units.columns)}")
                logger.info(f"Amostra: {units.head(2).to_dict('records')}")
                self.results['datasus']['data_counts']['health_units'] = len(units)
            else:
                logger.warning("⚠️ Nenhuma unidade de saúde obtida")
                self.results['datasus']['errors'].append('Nenhuma unidade de saúde obtida')
            
            # Teste 2: Dados de filas
            logger.info("\nTeste 2: Obtendo dados de filas")
            start_date = datetime(2024, 1, 1)
            end_date = datetime(2024, 6, 30)
            queues = await connector.get_queue_data('SC', 'CARDIOLOGIA', start_date, end_date)
            
            if not queues.empty:
                logger.info(f"✅ Obtidos {len(queues)} registros de filas")
                logger.info(f"Colunas: {list(queues.columns)}")
                logger.info(f"Amostra: {queues.head(2).to_dict('records')}")
                self.results['datasus']['data_counts']['queue_data'] = len(queues)
            else:
                logger.warning("⚠️ Nenhum dado de fila obtido")
                self.results['datasus']['errors'].append('Nenhum dado de fila obtido')
            
            # Teste 3: Dados de procedimentos
            logger.info("\nTeste 3: Obtendo dados de procedimentos")
            procedures = await connector.get_procedure_data('SC', 2024)
            
            if not procedures.empty:
                logger.info(f"✅ Obtidos {len(procedures)} procedimentos")
                logger.info(f"Colunas: {list(procedures.columns)}")
                logger.info(f"Amostra: {procedures.head(2).to_dict('records')}")
                self.results['datasus']['data_counts']['procedures'] = len(procedures)
            else:
                logger.warning("⚠️ Nenhum procedimento obtido")
                self.results['datasus']['errors'].append('Nenhum procedimento obtido')
            
            # Teste 4: Dados hospitalares
            logger.info("\nTeste 4: Obtendo dados hospitalares")
            hospital_data = await connector.get_hospital_data('SC')
            
            if not hospital_data.empty:
                logger.info(f"✅ Obtidos {len(hospital_data)} registros hospitalares")
                logger.info(f"Colunas: {list(hospital_data.columns)}")
                logger.info(f"Amostra: {hospital_data.head(2).to_dict('records')}")
                self.results['datasus']['data_counts']['hospital_data'] = len(hospital_data)
            else:
                logger.warning("⚠️ Nenhum dado hospitalar obtido")
                self.results['datasus']['errors'].append('Nenhum dado hospitalar obtido')
            
            # Marcar como sucesso se pelo menos um teste passou
            if any(self.results['datasus']['data_counts'].values()):
                self.results['datasus']['success'] = True
                logger.info("✅ Conector DATASUS funcionando")
            else:
                logger.error("❌ Conector DATASUS com problemas")
            
            connector.close()
            
        except Exception as e:
            logger.error(f"❌ Erro no teste DATASUS: {e}")
            self.results['datasus']['errors'].append(str(e))
    
    async def test_anvisa_connector(self):
        """Testa o conector ANVISA."""
        logger.info("\n=== Testando Conector ANVISA ===")
        
        try:
            connector = create_anvisa_connector()
            
            # Teste 1: Registro de medicamentos
            logger.info("Teste 1: Obtendo registro de medicamentos")
            registry = await connector.get_medication_registry(name='DIPIRONA')
            
            if not registry.empty:
                logger.info(f"✅ Obtidos {len(registry)} registros de medicamentos")
                logger.info(f"Colunas: {list(registry.columns)}")
                logger.info(f"Amostra: {registry.head(2).to_dict('records')}")
                self.results['anvisa']['data_counts']['medication_registry'] = len(registry)
            else:
                logger.warning("⚠️ Nenhum registro de medicamento obtido")
                self.results['anvisa']['errors'].append('Nenhum registro de medicamento obtido')
            
            # Teste 2: Preços de medicamentos
            logger.info("\nTeste 2: Obtendo preços de medicamentos")
            prices = await connector.get_medication_prices(medication_name='PARACETAMOL')
            
            if not prices.empty:
                logger.info(f"✅ Obtidos {len(prices)} preços de medicamentos")
                logger.info(f"Colunas: {list(prices.columns)}")
                logger.info(f"Amostra: {prices.head(2).to_dict('records')}")
                self.results['anvisa']['data_counts']['medication_prices'] = len(prices)
            else:
                logger.warning("⚠️ Nenhum preço de medicamento obtido")
                self.results['anvisa']['errors'].append('Nenhum preço de medicamento obtido')
            
            # Teste 3: Disponibilidade de medicamentos
            logger.info("\nTeste 3: Obtendo disponibilidade de medicamentos")
            availability = await connector.get_medication_availability('SC')
            
            if not availability.empty:
                logger.info(f"✅ Obtidos {len(availability)} registros de disponibilidade")
                logger.info(f"Colunas: {list(availability.columns)}")
                logger.info(f"Amostra: {availability.head(2).to_dict('records')}")
                self.results['anvisa']['data_counts']['medication_availability'] = len(availability)
            else:
                logger.warning("⚠️ Nenhum dado de disponibilidade obtido")
                self.results['anvisa']['errors'].append('Nenhum dado de disponibilidade obtido')
            
            # Teste 4: Cadeia de suprimentos
            logger.info("\nTeste 4: Obtendo dados da cadeia de suprimentos")
            supply_chain = await connector.get_supply_chain_data('SC')
            
            if not supply_chain.empty:
                logger.info(f"✅ Obtidos {len(supply_chain)} registros da cadeia")
                logger.info(f"Colunas: {list(supply_chain.columns)}")
                logger.info(f"Amostra: {supply_chain.head(2).to_dict('records')}")
                self.results['anvisa']['data_counts']['supply_chain'] = len(supply_chain)
            else:
                logger.warning("⚠️ Nenhum dado da cadeia obtido")
                self.results['anvisa']['errors'].append('Nenhum dado da cadeia obtido')
            
            # Marcar como sucesso se pelo menos um teste passou
            if any(self.results['anvisa']['data_counts'].values()):
                self.results['anvisa']['success'] = True
                logger.info("✅ Conector ANVISA funcionando")
            else:
                logger.error("❌ Conector ANVISA com problemas")
            
            connector.close()
            
        except Exception as e:
            logger.error(f"❌ Erro no teste ANVISA: {e}")
            self.results['anvisa']['errors'].append(str(e))
    
    def test_auth_config(self):
        """Testa as configurações de autenticação."""
        logger.info("\n=== Testando Configurações de Autenticação ===")
        
        try:
            # Carregar configurações de ambiente
            api_config_manager.load_from_env()
            
            # Validar configurações
            errors = api_config_manager.validate_configs()
            
            if errors:
                logger.warning("⚠️ Erros encontrados nas configurações:")
                for api, api_errors in errors.items():
                    logger.warning(f"  {api}: {api_errors}")
            else:
                logger.info("✅ Todas as configurações são válidas")
            
            # Testar configurações específicas
            datasus_config = api_config_manager.get_auth_config('DATASUS')
            if datasus_config:
                logger.info(f"✅ Configuração DATASUS: {datasus_config.base_url}")
                logger.info(f"   Rate limit: {datasus_config.requests_per_second} req/s")
                logger.info(f"   Timeout: {datasus_config.timeout_seconds}s")
            
            anvisa_config = api_config_manager.get_auth_config('ANVISA')
            if anvisa_config:
                logger.info(f"✅ Configuração ANVISA: {anvisa_config.base_url}")
                logger.info(f"   Rate limit: {anvisa_config.requests_per_second} req/s")
                logger.info(f"   Timeout: {anvisa_config.timeout_seconds}s")
            
            # Testar parsers
            json_parser = api_config_manager.get_parser_config('json')
            if json_parser:
                logger.info("✅ Parser JSON disponível")
                
                # Testar parser com dados de exemplo
                sample_data = {'codigo': '123', 'nome': 'Teste', 'valor': 45.67}
                parsed = json_parser.parse_response(sample_data)
                logger.info(f"   Teste de parsing: {parsed}")
            
        except Exception as e:
            logger.error(f"❌ Erro no teste de configuração: {e}")
    
    def print_summary(self):
        """Imprime resumo dos testes."""
        logger.info("\n" + "="*50)
        logger.info("RESUMO DOS TESTES")
        logger.info("="*50)
        
        # DATASUS
        logger.info(f"\n📊 DATASUS: {'✅ SUCESSO' if self.results['datasus']['success'] else '❌ FALHA'}")
        if self.results['datasus']['data_counts']:
            for data_type, count in self.results['datasus']['data_counts'].items():
                logger.info(f"   {data_type}: {count} registros")
        if self.results['datasus']['errors']:
            logger.info("   Erros:")
            for error in self.results['datasus']['errors']:
                logger.info(f"     - {error}")
        
        # ANVISA
        logger.info(f"\n💊 ANVISA: {'✅ SUCESSO' if self.results['anvisa']['success'] else '❌ FALHA'}")
        if self.results['anvisa']['data_counts']:
            for data_type, count in self.results['anvisa']['data_counts'].items():
                logger.info(f"   {data_type}: {count} registros")
        if self.results['anvisa']['errors']:
            logger.info("   Erros:")
            for error in self.results['anvisa']['errors']:
                logger.info(f"     - {error}")
        
        # Status geral
        total_success = self.results['datasus']['success'] and self.results['anvisa']['success']
        logger.info(f"\n🎯 STATUS GERAL: {'✅ TODOS OS CONECTORES FUNCIONANDO' if total_success else '⚠️ ALGUNS CONECTORES COM PROBLEMAS'}")
        
        if total_success:
            logger.info("\n🚀 Sistema pronto para coleta de dados reais!")
        else:
            logger.info("\n🔧 Verifique os erros acima e ajuste as configurações.")
    
    async def run_all_tests(self):
        """Executa todos os testes."""
        logger.info("🧪 Iniciando testes dos conectores...")
        
        # Testar configurações
        self.test_auth_config()
        
        # Testar conectores
        await self.test_datasus_connector()
        await self.test_anvisa_connector()
        
        # Imprimir resumo
        self.print_summary()


async def main():
    """Função principal."""
    tester = ConnectorTester()
    await tester.run_all_tests()


if __name__ == "__main__":
    # Executar testes
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("\n⏹️ Testes interrompidos pelo usuário")
    except Exception as e:
        logger.error(f"❌ Erro durante execução dos testes: {e}")
        sys.exit(1)