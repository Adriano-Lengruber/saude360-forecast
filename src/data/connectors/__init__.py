"""Conectores de dados para fontes públicas.

Este módulo fornece conectores unificados para integração com diversas
fontes de dados públicos relacionados à saúde no Brasil.
"""

import logging
import asyncio
from typing import Dict, List, Optional, Union
from datetime import datetime, timedelta
import pandas as pd

from .sus_connector import SUSDataConnector, create_sus_connector
from .anvisa_connector import ANVISAConnector, create_anvisa_connector

logger = logging.getLogger(__name__)


class UnifiedDataConnector:
    """Conector unificado para todas as fontes de dados públicos."""
    
    def __init__(self, cache_dir: Optional[str] = None):
        """Inicializa o conector unificado.
        
        Args:
            cache_dir: Diretório base para cache
        """
        self.cache_dir = cache_dir
        
        # Inicializar conectores específicos
        self.sus_connector = create_sus_connector(cache_dir)
        self.anvisa_connector = create_anvisa_connector(
            f"{cache_dir}/anvisa" if cache_dir else None
        )
        
        logger.info("Conector unificado inicializado")
    
    async def get_complete_municipality_data(self, state_code: str = "SC") -> Dict[str, pd.DataFrame]:
        """Obtém dados completos de municípios incluindo estabelecimentos.
        
        Args:
            state_code: Código do estado
            
        Returns:
            Dicionário com DataFrames de municípios e estabelecimentos
        """
        try:
            logger.info(f"Buscando dados completos de municípios: {state_code}")
            
            # Buscar dados de municípios
            municipalities = await self.sus_connector.get_municipalities_data(state_code)
            
            # Buscar estabelecimentos para cada município
            all_facilities = []
            
            for _, municipality in municipalities.iterrows():
                facilities = await self.sus_connector.get_health_facilities(
                    municipality['codigo_ibge']
                )
                all_facilities.append(facilities)
            
            facilities_df = pd.concat(all_facilities, ignore_index=True) if all_facilities else pd.DataFrame()
            
            return {
                'municipalities': municipalities,
                'facilities': facilities_df
            }
        
        except Exception as e:
            logger.error(f"Erro ao buscar dados completos de municípios: {e}")
            return {
                'municipalities': pd.DataFrame(),
                'facilities': pd.DataFrame()
            }
    
    async def get_medication_complete_data(self, medication_ids: List[str] = None) -> Dict[str, pd.DataFrame]:
        """Obtém dados completos de medicamentos de múltiplas fontes.
        
        Args:
            medication_ids: Lista de IDs de medicamentos
            
        Returns:
            Dicionário com DataFrames de diferentes aspectos dos medicamentos
        """
        try:
            logger.info(f"Buscando dados completos de medicamentos: {len(medication_ids or [])} itens")
            
            # Dados básicos de medicamentos
            medications = await self.sus_connector.get_medication_data()
            
            # Dados regulatórios da ANVISA
            registry_data = await self.anvisa_connector.get_medication_registry()
            
            # Alertas de desabastecimento
            shortage_alerts = await self.anvisa_connector.get_medication_shortage_alerts(medication_ids)
            
            # Dados de fabricantes
            manufacturers = await self.anvisa_connector.get_manufacturer_data()
            
            # Dados da cadeia de suprimentos para medicamentos específicos
            supply_chain_data = []
            if medication_ids:
                for med_id in medication_ids[:5]:  # Limitar para evitar muitas requisições
                    supply_data = await self.sus_connector.get_supply_chain_data(med_id)
                    supply_chain_data.append(supply_data)
            
            supply_chain_df = pd.concat(supply_chain_data, ignore_index=True) if supply_chain_data else pd.DataFrame()
            
            return {
                'medications': medications,
                'registry': registry_data,
                'shortage_alerts': shortage_alerts,
                'manufacturers': manufacturers,
                'supply_chain': supply_chain_df
            }
        
        except Exception as e:
            logger.error(f"Erro ao buscar dados completos de medicamentos: {e}")
            return {
                'medications': pd.DataFrame(),
                'registry': pd.DataFrame(),
                'shortage_alerts': pd.DataFrame(),
                'manufacturers': pd.DataFrame(),
                'supply_chain': pd.DataFrame()
            }
    
    async def get_queue_analysis_data(
        self, 
        municipality_id: str, 
        specialty_id: str,
        months_back: int = 12
    ) -> Dict[str, Union[pd.DataFrame, Dict]]:
        """Obtém dados para análise completa de filas.
        
        Args:
            municipality_id: ID do município
            specialty_id: ID da especialidade
            months_back: Meses de histórico para buscar
            
        Returns:
            Dicionário com dados históricos e contextuais
        """
        try:
            logger.info(f"Buscando dados para análise de filas: {municipality_id} - {specialty_id}")
            
            # Definir período
            end_date = datetime.now()
            start_date = end_date - timedelta(days=months_back * 30)
            
            # Dados históricos de filas
            queue_history = await self.sus_connector.get_queue_historical_data(
                municipality_id, specialty_id, start_date, end_date
            )
            
            # Dados do município
            state_code = municipality_id.split('_')[0] if '_' in municipality_id else 'SC'
            municipalities = await self.sus_connector.get_municipalities_data(state_code)
            municipality_data = municipalities[municipalities['id'] == municipality_id]
            
            # Estabelecimentos do município
            if not municipality_data.empty:
                facilities = await self.sus_connector.get_health_facilities(
                    municipality_data.iloc[0]['codigo_ibge']
                )
            else:
                facilities = pd.DataFrame()
            
            # Alertas sanitários recentes
            alert_start = end_date - timedelta(days=90)
            sanitary_alerts = await self.anvisa_connector.get_sanitary_alerts(alert_start, end_date)
            
            return {
                'queue_history': queue_history,
                'municipality_info': municipality_data,
                'facilities': facilities,
                'sanitary_alerts': sanitary_alerts,
                'analysis_period': {
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat(),
                    'months_analyzed': months_back
                }
            }
        
        except Exception as e:
            logger.error(f"Erro ao buscar dados para análise de filas: {e}")
            return {
                'queue_history': pd.DataFrame(),
                'municipality_info': pd.DataFrame(),
                'facilities': pd.DataFrame(),
                'sanitary_alerts': pd.DataFrame(),
                'analysis_period': {}
            }
    
    async def get_shortage_risk_data(self, medication_ids: List[str] = None) -> Dict[str, pd.DataFrame]:
        """Obtém dados para análise de risco de desabastecimento.
        
        Args:
            medication_ids: Lista de IDs de medicamentos
            
        Returns:
            Dicionário com dados relevantes para análise de risco
        """
        try:
            logger.info(f"Buscando dados para análise de risco de desabastecimento")
            
            # Alertas de desabastecimento da ANVISA
            shortage_alerts = await self.anvisa_connector.get_medication_shortage_alerts(medication_ids)
            
            # Alertas sanitários gerais
            alert_start = datetime.now() - timedelta(days=180)
            alert_end = datetime.now()
            sanitary_alerts = await self.anvisa_connector.get_sanitary_alerts(alert_start, alert_end)
            
            # Dados de fabricantes
            manufacturers = await self.anvisa_connector.get_manufacturer_data()
            
            # Dados da cadeia de suprimentos
            supply_chain_data = []
            if medication_ids:
                for med_id in medication_ids:
                    supply_data = await self.sus_connector.get_supply_chain_data(med_id)
                    supply_chain_data.append(supply_data)
            
            supply_chain_df = pd.concat(supply_chain_data, ignore_index=True) if supply_chain_data else pd.DataFrame()
            
            # Dados de regulação de preços (pode indicar problemas de mercado)
            price_regulation_data = []
            if medication_ids:
                for med_id in medication_ids[:3]:  # Limitar requisições
                    price_data = await self.anvisa_connector.get_price_regulation_data(med_id)
                    price_regulation_data.append(price_data)
            
            price_regulation_df = pd.concat(price_regulation_data, ignore_index=True) if price_regulation_data else pd.DataFrame()
            
            return {
                'shortage_alerts': shortage_alerts,
                'sanitary_alerts': sanitary_alerts,
                'manufacturers': manufacturers,
                'supply_chain': supply_chain_df,
                'price_regulation': price_regulation_df
            }
        
        except Exception as e:
            logger.error(f"Erro ao buscar dados para análise de risco: {e}")
            return {
                'shortage_alerts': pd.DataFrame(),
                'sanitary_alerts': pd.DataFrame(),
                'manufacturers': pd.DataFrame(),
                'supply_chain': pd.DataFrame(),
                'price_regulation': pd.DataFrame()
            }
    
    async def get_system_health_status(self) -> Dict:
        """Obtém status de saúde de todas as fontes de dados.
        
        Returns:
            Dicionário com status de cada fonte
        """
        try:
            logger.info("Verificando status de saúde do sistema")
            
            status = {
                'timestamp': datetime.now().isoformat(),
                'sources': {},
                'overall_status': 'OK'
            }
            
            # Testar SUS connector
            try:
                municipalities = await self.sus_connector.get_municipalities_data("SC")
                status['sources']['sus'] = {
                    'status': 'OK' if not municipalities.empty else 'WARNING',
                    'last_check': datetime.now().isoformat(),
                    'records_available': len(municipalities),
                    'message': 'Funcionando normalmente'
                }
            except Exception as e:
                status['sources']['sus'] = {
                    'status': 'ERROR',
                    'last_check': datetime.now().isoformat(),
                    'records_available': 0,
                    'message': f'Erro: {str(e)}'
                }
                status['overall_status'] = 'ERROR'
            
            # Testar ANVISA connector
            try:
                registry = await self.anvisa_connector.get_medication_registry()
                status['sources']['anvisa'] = {
                    'status': 'OK' if not registry.empty else 'WARNING',
                    'last_check': datetime.now().isoformat(),
                    'records_available': len(registry),
                    'message': 'Funcionando normalmente'
                }
            except Exception as e:
                status['sources']['anvisa'] = {
                    'status': 'ERROR',
                    'last_check': datetime.now().isoformat(),
                    'records_available': 0,
                    'message': f'Erro: {str(e)}'
                }
                if status['overall_status'] != 'ERROR':
                    status['overall_status'] = 'WARNING'
            
            # Relatório de qualidade dos dados
            quality_report = await self.sus_connector.get_data_quality_report()
            status['data_quality'] = quality_report
            
            return status
        
        except Exception as e:
            logger.error(f"Erro ao verificar status do sistema: {e}")
            return {
                'timestamp': datetime.now().isoformat(),
                'overall_status': 'ERROR',
                'error': str(e)
            }
    
    async def clear_all_caches(self):
        """Limpa todos os caches dos conectores."""
        try:
            logger.info("Limpando todos os caches")
            
            # Limpar cache do SUS
            await self.sus_connector.clear_cache()
            
            # Limpar cache da ANVISA
            await self.anvisa_connector.clear_cache()
            
            logger.info("Limpeza de caches concluída")
        
        except Exception as e:
            logger.error(f"Erro na limpeza de caches: {e}")
    
    async def get_available_data_summary(self) -> Dict:
        """Obtém resumo dos dados disponíveis em todas as fontes.
        
        Returns:
            Dicionário com resumo dos dados disponíveis
        """
        try:
            logger.info("Gerando resumo dos dados disponíveis")
            
            # Dados de municípios
            municipalities = await self.sus_connector.get_municipalities_data("SC")
            
            # Dados de medicamentos
            medications = await self.sus_connector.get_medication_data()
            
            # Registro ANVISA
            registry = await self.anvisa_connector.get_medication_registry()
            
            # Fabricantes
            manufacturers = await self.anvisa_connector.get_manufacturer_data()
            
            summary = {
                'timestamp': datetime.now().isoformat(),
                'data_sources': {
                    'municipalities': {
                        'total_records': len(municipalities),
                        'states_covered': municipalities['estado'].nunique() if not municipalities.empty else 0,
                        'sample_data': municipalities.head(3).to_dict('records') if not municipalities.empty else []
                    },
                    'medications': {
                        'total_records': len(medications),
                        'categories': medications['categoria'].nunique() if not medications.empty else 0,
                        'sample_data': medications.head(3).to_dict('records') if not medications.empty else []
                    },
                    'anvisa_registry': {
                        'total_records': len(registry),
                        'active_registrations': len(registry[registry['situacao'] == 'Válido']) if not registry.empty else 0,
                        'sample_data': registry.head(3).to_dict('records') if not registry.empty else []
                    },
                    'manufacturers': {
                        'total_records': len(manufacturers),
                        'active_manufacturers': len(manufacturers[manufacturers['situacao_anvisa'] == 'Ativa']) if not manufacturers.empty else 0,
                        'sample_data': manufacturers.head(3).to_dict('records') if not manufacturers.empty else []
                    }
                },
                'capabilities': {
                    'queue_forecasting': True,
                    'shortage_prediction': True,
                    'sanitary_alerts': True,
                    'regulatory_tracking': True,
                    'supply_chain_monitoring': True
                },
                'data_freshness': {
                    'municipalities': 'Atualizado mensalmente',
                    'medications': 'Atualizado diariamente',
                    'anvisa_registry': 'Atualizado semanalmente',
                    'alerts': 'Tempo real'
                }
            }
            
            return summary
        
        except Exception as e:
            logger.error(f"Erro ao gerar resumo dos dados: {e}")
            return {
                'timestamp': datetime.now().isoformat(),
                'error': str(e)
            }


# Função utilitária para criar instância do conector unificado
def create_unified_connector(cache_dir: Optional[str] = None) -> UnifiedDataConnector:
    """Cria uma instância do conector unificado.
    
    Args:
        cache_dir: Diretório base para cache (opcional)
        
    Returns:
        Instância configurada do UnifiedDataConnector
    """
    return UnifiedDataConnector(cache_dir=cache_dir)


# Exportar classes e funções principais
__all__ = [
    'SUSDataConnector',
    'ANVISADataConnector', 
    'UnifiedDataConnector',
    'create_sus_connector',
    'create_anvisa_connector',
    'create_unified_connector'
]


# Exemplo de uso
async def main():
    """Exemplo de uso do conector unificado."""
    connector = create_unified_connector()
    
    # Status do sistema
    status = await connector.get_system_health_status()
    print(f"Status geral: {status['overall_status']}")
    
    # Resumo dos dados disponíveis
    summary = await connector.get_available_data_summary()
    print(f"Municípios disponíveis: {summary['data_sources']['municipalities']['total_records']}")
    print(f"Medicamentos disponíveis: {summary['data_sources']['medications']['total_records']}")
    
    # Dados completos para análise de filas
    queue_data = await connector.get_queue_analysis_data('SC_FLORIANOPOLIS', 'CARDIOLOGIA')
    print(f"Registros históricos de fila: {len(queue_data['queue_history'])}")
    
    # Dados para análise de risco de desabastecimento
    risk_data = await connector.get_shortage_risk_data(['PARACETAMOL_500MG', 'IBUPROFENO_600MG'])
    print(f"Alertas de desabastecimento: {len(risk_data['shortage_alerts'])}")


if __name__ == "__main__":
    asyncio.run(main())