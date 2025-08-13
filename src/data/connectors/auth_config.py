"""Configuração de autenticação e parsers para APIs externas.

Este módulo centraliza as configurações de autenticação, headers,
rate limiting e parsers para todas as APIs externas utilizadas
no sistema Saúde360 Forecast.

Autor: Sistema Saúde360 Forecast
Data: 2024
"""

import os
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, field
from pathlib import Path
import json

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class APIAuthConfig:
    """Configuração de autenticação para uma API específica."""
    
    name: str
    base_url: str
    auth_type: str = 'none'  # none, api_key, oauth2, basic, bearer
    api_key: Optional[str] = None
    api_secret: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    token: Optional[str] = None
    token_expires_at: Optional[datetime] = None
    
    # Headers customizados
    headers: Dict[str, str] = field(default_factory=dict)
    
    # Rate limiting
    requests_per_second: float = 1.0
    requests_per_minute: int = 60
    requests_per_hour: int = 1000
    
    # Configurações de retry
    max_retries: int = 3
    retry_delay: float = 1.0
    backoff_factor: float = 2.0
    
    # Timeout
    timeout_seconds: int = 30
    
    # Cache
    cache_enabled: bool = True
    cache_ttl_hours: int = 24
    
    def __post_init__(self):
        """Validação pós-inicialização."""
        if self.auth_type not in ['none', 'api_key', 'oauth2', 'basic', 'bearer']:
            raise ValueError(f"Tipo de autenticação inválido: {self.auth_type}")
        
        # Headers padrão
        default_headers = {
            'User-Agent': 'Saude360-Forecast/1.0 (https://saude360.gov.br)',
            'Accept': 'application/json, text/html, */*',
            'Accept-Language': 'pt-BR,pt;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive'
        }
        
        # Mesclar headers padrão com customizados
        self.headers = {**default_headers, **self.headers}
    
    def get_auth_headers(self) -> Dict[str, str]:
        """Retorna headers de autenticação.
        
        Returns:
            Dicionário com headers de autenticação
        """
        auth_headers = {}
        
        if self.auth_type == 'api_key' and self.api_key:
            auth_headers['X-API-Key'] = self.api_key
        elif self.auth_type == 'bearer' and self.token:
            auth_headers['Authorization'] = f'Bearer {self.token}'
        elif self.auth_type == 'basic' and self.username and self.password:
            import base64
            credentials = base64.b64encode(f'{self.username}:{self.password}'.encode()).decode()
            auth_headers['Authorization'] = f'Basic {credentials}'
        
        return auth_headers
    
    def is_token_expired(self) -> bool:
        """Verifica se o token está expirado.
        
        Returns:
            True se o token está expirado
        """
        if not self.token_expires_at:
            return False
        
        return datetime.now() >= self.token_expires_at
    
    def update_token(self, token: str, expires_in_seconds: int):
        """Atualiza o token de acesso.
        
        Args:
            token: Novo token
            expires_in_seconds: Tempo de expiração em segundos
        """
        self.token = token
        self.token_expires_at = datetime.now() + timedelta(seconds=expires_in_seconds)
        logger.info(f"Token atualizado para {self.name}, expira em {self.token_expires_at}")


@dataclass
class ParserConfig:
    """Configuração de parsers para diferentes tipos de resposta."""
    
    name: str
    content_type: str  # json, xml, html, csv, text
    encoding: str = 'utf-8'
    
    # Configurações específicas por tipo
    json_path: Optional[str] = None  # JSONPath para extrair dados
    xml_namespace: Optional[Dict[str, str]] = None
    html_selectors: Optional[Dict[str, str]] = None  # CSS selectors
    csv_delimiter: str = ','
    csv_has_header: bool = True
    
    # Mapeamento de campos
    field_mapping: Dict[str, str] = field(default_factory=dict)
    
    # Transformações
    date_format: str = '%Y-%m-%d'
    decimal_separator: str = '.'
    thousand_separator: str = ','
    
    def parse_response(self, response_data: Any) -> Dict[str, Any]:
        """Parseia resposta da API.
        
        Args:
            response_data: Dados da resposta
            
        Returns:
            Dados parseados
        """
        try:
            if self.content_type == 'json':
                return self._parse_json(response_data)
            elif self.content_type == 'xml':
                return self._parse_xml(response_data)
            elif self.content_type == 'html':
                return self._parse_html(response_data)
            elif self.content_type == 'csv':
                return self._parse_csv(response_data)
            else:
                return {'raw_data': response_data}
                
        except Exception as e:
            logger.error(f"Erro ao parsear resposta {self.name}: {e}")
            return {'error': str(e), 'raw_data': response_data}
    
    def _parse_json(self, data: Union[Dict, List, str]) -> Dict[str, Any]:
        """Parseia resposta JSON."""
        if isinstance(data, str):
            import json
            data = json.loads(data)
        
        if self.json_path:
            # Implementar JSONPath se necessário
            pass
        
        return self._apply_field_mapping(data)
    
    def _parse_xml(self, data: str) -> Dict[str, Any]:
        """Parseia resposta XML."""
        try:
            import xml.etree.ElementTree as ET
            root = ET.fromstring(data)
            
            # Converter XML para dict
            result = self._xml_to_dict(root)
            return self._apply_field_mapping(result)
            
        except Exception as e:
            logger.error(f"Erro ao parsear XML: {e}")
            return {'error': str(e)}
    
    def _parse_html(self, data: str) -> Dict[str, Any]:
        """Parseia resposta HTML."""
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(data, 'html.parser')
            
            result = {}
            
            if self.html_selectors:
                for field, selector in self.html_selectors.items():
                    elements = soup.select(selector)
                    if elements:
                        if len(elements) == 1:
                            result[field] = elements[0].get_text(strip=True)
                        else:
                            result[field] = [el.get_text(strip=True) for el in elements]
            
            return self._apply_field_mapping(result)
            
        except Exception as e:
            logger.error(f"Erro ao parsear HTML: {e}")
            return {'error': str(e)}
    
    def _parse_csv(self, data: str) -> Dict[str, Any]:
        """Parseia resposta CSV."""
        try:
            import csv
            import io
            
            reader = csv.DictReader(
                io.StringIO(data),
                delimiter=self.csv_delimiter
            )
            
            rows = list(reader)
            return {'data': [self._apply_field_mapping(row) for row in rows]}
            
        except Exception as e:
            logger.error(f"Erro ao parsear CSV: {e}")
            return {'error': str(e)}
    
    def _xml_to_dict(self, element) -> Dict[str, Any]:
        """Converte elemento XML para dicionário."""
        result = {}
        
        # Atributos
        if element.attrib:
            result.update(element.attrib)
        
        # Texto
        if element.text and element.text.strip():
            if len(element) == 0:  # Elemento folha
                return element.text.strip()
            else:
                result['text'] = element.text.strip()
        
        # Filhos
        for child in element:
            child_data = self._xml_to_dict(child)
            
            if child.tag in result:
                # Múltiplos elementos com mesmo nome
                if not isinstance(result[child.tag], list):
                    result[child.tag] = [result[child.tag]]
                result[child.tag].append(child_data)
            else:
                result[child.tag] = child_data
        
        return result
    
    def _apply_field_mapping(self, data: Any) -> Any:
        """Aplica mapeamento de campos."""
        if not self.field_mapping:
            return data
        
        if isinstance(data, dict):
            mapped_data = {}
            for key, value in data.items():
                new_key = self.field_mapping.get(key, key)
                mapped_data[new_key] = self._apply_field_mapping(value)
            return mapped_data
        elif isinstance(data, list):
            return [self._apply_field_mapping(item) for item in data]
        else:
            return data


class APIConfigManager:
    """Gerenciador de configurações de APIs."""
    
    def __init__(self, config_file: Optional[str] = None):
        """Inicializa o gerenciador.
        
        Args:
            config_file: Arquivo de configuração (opcional)
        """
        self.config_file = config_file or 'api_config.json'
        self.auth_configs: Dict[str, APIAuthConfig] = {}
        self.parser_configs: Dict[str, ParserConfig] = {}
        
        # Carregar configurações padrão
        self._load_default_configs()
        
        # Carregar configurações do arquivo se existir
        if Path(self.config_file).exists():
            self._load_from_file()
    
    def _load_default_configs(self):
        """Carrega configurações padrão para APIs conhecidas."""
        
        # Configuração DATASUS
        datasus_config = APIAuthConfig(
            name='DATASUS',
            base_url='https://datasus.saude.gov.br',
            auth_type='none',
            headers={
                'Referer': 'https://datasus.saude.gov.br',
                'Origin': 'https://datasus.saude.gov.br'
            },
            requests_per_second=0.5,  # Mais conservador
            timeout_seconds=45,
            cache_ttl_hours=12
        )
        
        # Configuração ANVISA
        anvisa_config = APIAuthConfig(
            name='ANVISA',
            base_url='https://consultas.anvisa.gov.br',
            auth_type='none',
            headers={
                'Referer': 'https://consultas.anvisa.gov.br',
                'Origin': 'https://consultas.anvisa.gov.br'
            },
            requests_per_second=2.0,
            timeout_seconds=30,
            cache_ttl_hours=24
        )
        
        # Configuração CNES
        cnes_config = APIAuthConfig(
            name='CNES',
            base_url='http://cnes.datasus.gov.br',
            auth_type='none',
            requests_per_second=1.0,
            timeout_seconds=60,
            cache_ttl_hours=48  # Dados menos voláteis
        )
        
        # Configuração IBGE
        ibge_config = APIAuthConfig(
            name='IBGE',
            base_url='https://servicodados.ibge.gov.br/api/v1',
            auth_type='none',
            requests_per_second=5.0,  # API mais robusta
            timeout_seconds=15,
            cache_ttl_hours=168  # 1 semana - dados demográficos
        )
        
        self.auth_configs.update({
            'DATASUS': datasus_config,
            'ANVISA': anvisa_config,
            'CNES': cnes_config,
            'IBGE': ibge_config
        })
        
        # Parsers padrão
        json_parser = ParserConfig(
            name='json_default',
            content_type='json'
        )
        
        html_parser = ParserConfig(
            name='html_default',
            content_type='html',
            html_selectors={
                'title': 'title',
                'tables': 'table',
                'forms': 'form'
            }
        )
        
        xml_parser = ParserConfig(
            name='xml_default',
            content_type='xml'
        )
        
        csv_parser = ParserConfig(
            name='csv_default',
            content_type='csv',
            csv_delimiter=';',  # Padrão brasileiro
            field_mapping={
                'CODIGO': 'codigo',
                'NOME': 'nome',
                'DESCRICAO': 'descricao'
            }
        )
        
        self.parser_configs.update({
            'json': json_parser,
            'html': html_parser,
            'xml': xml_parser,
            'csv': csv_parser
        })
    
    def get_auth_config(self, api_name: str) -> Optional[APIAuthConfig]:
        """Obtém configuração de autenticação.
        
        Args:
            api_name: Nome da API
            
        Returns:
            Configuração de autenticação ou None
        """
        return self.auth_configs.get(api_name.upper())
    
    def get_parser_config(self, parser_name: str) -> Optional[ParserConfig]:
        """Obtém configuração de parser.
        
        Args:
            parser_name: Nome do parser
            
        Returns:
            Configuração de parser ou None
        """
        return self.parser_configs.get(parser_name.lower())
    
    def add_auth_config(self, config: APIAuthConfig):
        """Adiciona configuração de autenticação.
        
        Args:
            config: Configuração de autenticação
        """
        self.auth_configs[config.name.upper()] = config
        logger.info(f"Configuração de autenticação adicionada: {config.name}")
    
    def add_parser_config(self, config: ParserConfig):
        """Adiciona configuração de parser.
        
        Args:
            config: Configuração de parser
        """
        self.parser_configs[config.name.lower()] = config
        logger.info(f"Configuração de parser adicionada: {config.name}")
    
    def update_api_credentials(self, api_name: str, **credentials):
        """Atualiza credenciais de uma API.
        
        Args:
            api_name: Nome da API
            **credentials: Credenciais a atualizar
        """
        config = self.get_auth_config(api_name)
        if config:
            for key, value in credentials.items():
                if hasattr(config, key):
                    setattr(config, key, value)
            logger.info(f"Credenciais atualizadas para {api_name}")
        else:
            logger.warning(f"Configuração não encontrada para {api_name}")
    
    def _load_from_file(self):
        """Carrega configurações do arquivo."""
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Carregar configurações de autenticação
            if 'auth_configs' in data:
                for name, config_data in data['auth_configs'].items():
                    # Converter datas se necessário
                    if 'token_expires_at' in config_data and config_data['token_expires_at']:
                        config_data['token_expires_at'] = datetime.fromisoformat(config_data['token_expires_at'])
                    
                    config = APIAuthConfig(**config_data)
                    self.auth_configs[name.upper()] = config
            
            # Carregar configurações de parsers
            if 'parser_configs' in data:
                for name, config_data in data['parser_configs'].items():
                    config = ParserConfig(**config_data)
                    self.parser_configs[name.lower()] = config
            
            logger.info(f"Configurações carregadas de {self.config_file}")
            
        except Exception as e:
            logger.error(f"Erro ao carregar configurações: {e}")
    
    def save_to_file(self):
        """Salva configurações no arquivo."""
        try:
            data = {
                'auth_configs': {},
                'parser_configs': {}
            }
            
            # Serializar configurações de autenticação
            for name, config in self.auth_configs.items():
                config_dict = {
                    'name': config.name,
                    'base_url': config.base_url,
                    'auth_type': config.auth_type,
                    'api_key': config.api_key,
                    'api_secret': config.api_secret,
                    'username': config.username,
                    'password': config.password,
                    'token': config.token,
                    'token_expires_at': config.token_expires_at.isoformat() if config.token_expires_at else None,
                    'headers': config.headers,
                    'requests_per_second': config.requests_per_second,
                    'requests_per_minute': config.requests_per_minute,
                    'requests_per_hour': config.requests_per_hour,
                    'max_retries': config.max_retries,
                    'retry_delay': config.retry_delay,
                    'backoff_factor': config.backoff_factor,
                    'timeout_seconds': config.timeout_seconds,
                    'cache_enabled': config.cache_enabled,
                    'cache_ttl_hours': config.cache_ttl_hours
                }
                data['auth_configs'][name] = config_dict
            
            # Serializar configurações de parsers
            for name, config in self.parser_configs.items():
                config_dict = {
                    'name': config.name,
                    'content_type': config.content_type,
                    'encoding': config.encoding,
                    'json_path': config.json_path,
                    'xml_namespace': config.xml_namespace,
                    'html_selectors': config.html_selectors,
                    'csv_delimiter': config.csv_delimiter,
                    'csv_has_header': config.csv_has_header,
                    'field_mapping': config.field_mapping,
                    'date_format': config.date_format,
                    'decimal_separator': config.decimal_separator,
                    'thousand_separator': config.thousand_separator
                }
                data['parser_configs'][name] = config_dict
            
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Configurações salvas em {self.config_file}")
            
        except Exception as e:
            logger.error(f"Erro ao salvar configurações: {e}")
    
    def load_from_env(self):
        """Carrega credenciais de variáveis de ambiente."""
        env_mappings = {
            'DATASUS_API_KEY': ('DATASUS', 'api_key'),
            'ANVISA_API_KEY': ('ANVISA', 'api_key'),
            'ANVISA_API_SECRET': ('ANVISA', 'api_secret'),
            'CNES_USERNAME': ('CNES', 'username'),
            'CNES_PASSWORD': ('CNES', 'password'),
            'IBGE_TOKEN': ('IBGE', 'token')
        }
        
        for env_var, (api_name, field) in env_mappings.items():
            value = os.getenv(env_var)
            if value:
                config = self.get_auth_config(api_name)
                if config:
                    setattr(config, field, value)
                    logger.info(f"Credencial {field} carregada para {api_name} via variável de ambiente")
    
    def validate_configs(self) -> Dict[str, List[str]]:
        """Valida todas as configurações.
        
        Returns:
            Dicionário com erros encontrados por API
        """
        errors = {}
        
        for name, config in self.auth_configs.items():
            api_errors = []
            
            # Validar autenticação
            if config.auth_type == 'api_key' and not config.api_key:
                api_errors.append("API key obrigatória para auth_type='api_key'")
            elif config.auth_type == 'basic' and (not config.username or not config.password):
                api_errors.append("Username e password obrigatórios para auth_type='basic'")
            elif config.auth_type == 'bearer' and not config.token:
                api_errors.append("Token obrigatório para auth_type='bearer'")
            
            # Validar rate limiting
            if config.requests_per_second <= 0:
                api_errors.append("requests_per_second deve ser maior que 0")
            
            # Validar timeout
            if config.timeout_seconds <= 0:
                api_errors.append("timeout_seconds deve ser maior que 0")
            
            if api_errors:
                errors[name] = api_errors
        
        return errors


# Instância global do gerenciador
api_config_manager = APIConfigManager()


# Funções de conveniência
def get_api_config(api_name: str) -> Optional[APIAuthConfig]:
    """Obtém configuração de API.
    
    Args:
        api_name: Nome da API
        
    Returns:
        Configuração da API
    """
    return api_config_manager.get_auth_config(api_name)


def get_parser(parser_name: str) -> Optional[ParserConfig]:
    """Obtém parser.
    
    Args:
        parser_name: Nome do parser
        
    Returns:
        Configuração do parser
    """
    return api_config_manager.get_parser_config(parser_name)


def setup_api_credentials(**credentials):
    """Configura credenciais de APIs.
    
    Args:
        **credentials: Credenciais por API
    """
    for api_name, creds in credentials.items():
        api_config_manager.update_api_credentials(api_name, **creds)


# Exemplo de uso
if __name__ == "__main__":
    # Carregar configurações
    manager = APIConfigManager()
    manager.load_from_env()
    
    # Validar configurações
    errors = manager.validate_configs()
    if errors:
        print("Erros encontrados:")
        for api, api_errors in errors.items():
            print(f"  {api}: {api_errors}")
    else:
        print("Todas as configurações são válidas")
    
    # Exemplo de uso de parser
    json_parser = manager.get_parser_config('json')
    if json_parser:
        sample_data = {'codigo': '123', 'nome': 'Teste'}
        parsed = json_parser.parse_response(sample_data)
        print(f"Dados parseados: {parsed}")
    
    # Salvar configurações
    manager.save_to_file()