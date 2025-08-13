#!/usr/bin/env python3
"""Script de inicialização do ambiente de desenvolvimento Saúde360 Forecast.

Este script automatiza a configuração completa do ambiente de desenvolvimento,
incluindo banco de dados, dependências e verificações de sistema.
"""

import os
import sys
import subprocess
import asyncio
import logging
import time
from pathlib import Path
from typing import Dict, List, Optional
import json

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('setup.log')
    ]
)
logger = logging.getLogger(__name__)


class DevEnvironmentSetup:
    """Classe para configuração do ambiente de desenvolvimento."""
    
    def __init__(self):
        """Inicializa o setup do ambiente."""
        self.project_root = Path(__file__).parent
        self.requirements_file = self.project_root / "requirements.txt"
        self.docker_compose_file = self.project_root / "docker-compose.yml"
        
        # Configurações padrão
        self.db_config = {
            'host': 'localhost',
            'port': 5432,
            'database': 'saude360_forecast',
            'username': 'postgres',
            'password': 'password'
        }
        
        logger.info("DevEnvironmentSetup inicializado")
    
    def check_system_requirements(self) -> Dict[str, bool]:
        """Verifica os requisitos do sistema.
        
        Returns:
            Dicionário com status dos requisitos
        """
        logger.info("Verificando requisitos do sistema")
        
        requirements = {
            'python': False,
            'docker': False,
            'docker_compose': False,
            'git': False
        }
        
        try:
            # Verificar Python
            result = subprocess.run(['python', '--version'], capture_output=True, text=True)
            if result.returncode == 0 and 'Python 3.' in result.stdout:
                requirements['python'] = True
                logger.info(f"✅ Python encontrado: {result.stdout.strip()}")
            else:
                logger.warning("❌ Python 3.x não encontrado")
        except FileNotFoundError:
            logger.warning("❌ Python não encontrado no PATH")
        
        try:
            # Verificar Docker
            result = subprocess.run(['docker', '--version'], capture_output=True, text=True)
            if result.returncode == 0:
                requirements['docker'] = True
                logger.info(f"✅ Docker encontrado: {result.stdout.strip()}")
            else:
                logger.warning("❌ Docker não encontrado")
        except FileNotFoundError:
            logger.warning("❌ Docker não encontrado no PATH")
        
        try:
            # Verificar Docker Compose
            result = subprocess.run(['docker-compose', '--version'], capture_output=True, text=True)
            if result.returncode == 0:
                requirements['docker_compose'] = True
                logger.info(f"✅ Docker Compose encontrado: {result.stdout.strip()}")
            else:
                # Tentar docker compose (versão mais nova)
                result = subprocess.run(['docker', 'compose', 'version'], capture_output=True, text=True)
                if result.returncode == 0:
                    requirements['docker_compose'] = True
                    logger.info(f"✅ Docker Compose encontrado: {result.stdout.strip()}")
                else:
                    logger.warning("❌ Docker Compose não encontrado")
        except FileNotFoundError:
            logger.warning("❌ Docker Compose não encontrado no PATH")
        
        try:
            # Verificar Git
            result = subprocess.run(['git', '--version'], capture_output=True, text=True)
            if result.returncode == 0:
                requirements['git'] = True
                logger.info(f"✅ Git encontrado: {result.stdout.strip()}")
            else:
                logger.warning("❌ Git não encontrado")
        except FileNotFoundError:
            logger.warning("❌ Git não encontrado no PATH")
        
        return requirements
    
    def create_requirements_file(self):
        """Cria o arquivo requirements.txt se não existir."""
        if not self.requirements_file.exists():
            logger.info("Criando arquivo requirements.txt")
            
            requirements_content = """# Saúde360 Forecast - Dependências Python

# Framework Web
fastapi==0.104.1
uvicorn[standard]==0.24.0
starlette==0.27.0

# Interface do usuário
streamlit==1.28.1
plotly==5.17.0
altair==5.1.2

# Machine Learning
scikit-learn==1.3.2
lightgbm==4.1.0
xgboost==2.0.1
numpy==1.24.4
pandas==2.1.3
scipy==1.11.4
joblib==1.3.2

# Banco de dados
psycopg2-binary==2.9.9
asyncpg==0.29.0
sqlalchemy[asyncio]==2.0.23
alembic==1.12.1

# Cache e sessões
redis==5.0.1
hiredis==2.2.3

# Validação e serialização
pydantic==2.5.0
pydantic-settings==2.1.0

# HTTP e APIs
httpx==0.25.2
requests==2.31.0
aiohttp==3.9.1

# Autenticação e segurança
passlib[bcrypt]==1.7.4
python-jose[cryptography]==3.3.0
python-multipart==0.0.6

# Utilitários
python-dotenv==1.0.0
click==8.1.7
rich==13.7.0
typer==0.9.0

# Logging e monitoramento
loguru==0.7.2
prometheus-client==0.19.0

# Testes
pytest==7.4.3
pytest-asyncio==0.21.1
pytest-cov==4.1.0
httpx==0.25.2

# Desenvolvimento
black==23.11.0
isort==5.12.0
flake8==6.1.0
mypy==1.7.1
pre-commit==3.6.0

# Jupyter (opcional para análise)
jupyter==1.0.0
ipykernel==6.26.0
matplotlib==3.8.2
seaborn==0.13.0
"""
            
            with open(self.requirements_file, 'w', encoding='utf-8') as f:
                f.write(requirements_content)
            
            logger.info("✅ Arquivo requirements.txt criado")
        else:
            logger.info("📄 Arquivo requirements.txt já existe")
    
    def install_python_dependencies(self) -> bool:
        """Instala as dependências Python.
        
        Returns:
            True se instalação foi bem-sucedida
        """
        try:
            logger.info("Instalando dependências Python")
            
            # Atualizar pip
            subprocess.run([sys.executable, '-m', 'pip', 'install', '--upgrade', 'pip'], check=True)
            
            # Instalar dependências
            subprocess.run([
                sys.executable, '-m', 'pip', 'install', '-r', str(self.requirements_file)
            ], check=True)
            
            logger.info("✅ Dependências Python instaladas com sucesso")
            return True
        
        except subprocess.CalledProcessError as e:
            logger.error(f"❌ Erro ao instalar dependências: {e}")
            return False
    
    def start_docker_services(self) -> bool:
        """Inicia os serviços Docker.
        
        Returns:
            True se serviços foram iniciados com sucesso
        """
        try:
            logger.info("Iniciando serviços Docker")
            
            # Verificar se docker-compose.yml existe
            if not self.docker_compose_file.exists():
                logger.error("❌ Arquivo docker-compose.yml não encontrado")
                return False
            
            # Parar serviços existentes
            subprocess.run(['docker-compose', 'down'], cwd=self.project_root, capture_output=True)
            
            # Iniciar serviços
            result = subprocess.run([
                'docker-compose', 'up', '-d', '--build'
            ], cwd=self.project_root, capture_output=True, text=True)
            
            if result.returncode != 0:
                logger.error(f"❌ Erro ao iniciar Docker: {result.stderr}")
                return False
            
            logger.info("✅ Serviços Docker iniciados")
            
            # Aguardar serviços ficarem prontos
            logger.info("⏳ Aguardando serviços ficarem prontos...")
            time.sleep(10)
            
            return True
        
        except subprocess.CalledProcessError as e:
            logger.error(f"❌ Erro ao iniciar Docker: {e}")
            return False
        except FileNotFoundError:
            logger.error("❌ Docker Compose não encontrado")
            return False
    
    def wait_for_database(self, max_attempts: int = 30) -> bool:
        """Aguarda o banco de dados ficar disponível.
        
        Args:
            max_attempts: Número máximo de tentativas
            
        Returns:
            True se banco está disponível
        """
        logger.info("Aguardando banco de dados ficar disponível")
        
        for attempt in range(max_attempts):
            try:
                import psycopg2
                
                conn = psycopg2.connect(
                    host=self.db_config['host'],
                    port=self.db_config['port'],
                    database=self.db_config['database'],
                    user=self.db_config['username'],
                    password=self.db_config['password']
                )
                conn.close()
                
                logger.info("✅ Banco de dados disponível")
                return True
            
            except Exception:
                if attempt < max_attempts - 1:
                    logger.info(f"⏳ Tentativa {attempt + 1}/{max_attempts} - Aguardando...")
                    time.sleep(2)
                else:
                    logger.error("❌ Timeout aguardando banco de dados")
                    return False
        
        return False
    
    async def setup_database(self) -> bool:
        """Configura o banco de dados.
        
        Returns:
            True se configuração foi bem-sucedida
        """
        try:
            logger.info("Configurando banco de dados")
            
            # Importar módulo de setup do banco
            sys.path.append(str(self.project_root / 'src'))
            from database.setup import setup_database
            
            # String de conexão
            connection_string = (
                f"postgresql://{self.db_config['username']}:{self.db_config['password']}"
                f"@{self.db_config['host']}:{self.db_config['port']}/{self.db_config['database']}"
            )
            
            # Executar setup
            result = await setup_database(
                connection_string=connection_string,
                reset_if_exists=True
            )
            
            if result['success']:
                logger.info("✅ Banco de dados configurado com sucesso")
                logger.info(f"📊 Tabelas: {len(result['verification']['table_counts'])}")
                logger.info(f"👤 Admin: {result['admin_user']['email']}")
                return True
            else:
                logger.error(f"❌ Erro na configuração do banco: {result.get('error')}")
                return False
        
        except Exception as e:
            logger.error(f"❌ Erro ao configurar banco: {e}")
            return False
    
    def create_env_file(self):
        """Cria arquivo .env com configurações."""
        env_file = self.project_root / '.env'
        
        if not env_file.exists():
            logger.info("Criando arquivo .env")
            
            env_content = f"""# Saúde360 Forecast - Configurações de Ambiente

# Banco de dados
DATABASE_URL=postgresql://{self.db_config['username']}:{self.db_config['password']}@{self.db_config['host']}:{self.db_config['port']}/{self.db_config['database']}
DATABASE_HOST={self.db_config['host']}
DATABASE_PORT={self.db_config['port']}
DATABASE_NAME={self.db_config['database']}
DATABASE_USER={self.db_config['username']}
DATABASE_PASSWORD={self.db_config['password']}

# Redis
REDIS_URL=redis://localhost:6379/0
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0

# API
API_HOST=0.0.0.0
API_PORT=8000
API_RELOAD=true
API_DEBUG=true

# Streamlit
STREAMLIT_HOST=0.0.0.0
STREAMLIT_PORT=8501

# Segurança
SECRET_KEY=sua-chave-secreta-muito-segura-aqui-mude-em-producao
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=%(asctime)s - %(name)s - %(levelname)s - %(message)s

# Ambiente
ENVIRONMENT=development
DEBUG=true

# Monitoramento
ENABLE_METRICS=true
METRICS_PORT=9090
"""
            
            with open(env_file, 'w', encoding='utf-8') as f:
                f.write(env_content)
            
            logger.info("✅ Arquivo .env criado")
        else:
            logger.info("📄 Arquivo .env já existe")
    
    def create_startup_scripts(self):
        """Cria scripts de inicialização."""
        scripts_dir = self.project_root / 'scripts'
        scripts_dir.mkdir(exist_ok=True)
        
        # Script para iniciar API
        api_script = scripts_dir / 'start_api.py'
        if not api_script.exists():
            api_content = """#!/usr/bin/env python3
\"\"\"Script para iniciar a API FastAPI.\"\"\"

import uvicorn
import os
from pathlib import Path

# Adicionar src ao path
project_root = Path(__file__).parent.parent
src_path = project_root / 'src'
os.sys.path.insert(0, str(src_path))

if __name__ == "__main__":
    uvicorn.run(
        "api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
"""
            with open(api_script, 'w', encoding='utf-8') as f:
                f.write(api_content)
        
        # Script para iniciar Streamlit
        streamlit_script = scripts_dir / 'start_streamlit.py'
        if not streamlit_script.exists():
            streamlit_content = """#!/usr/bin/env python3
\"\"\"Script para iniciar o Streamlit.\"\"\"

import subprocess
import sys
import os
from pathlib import Path

# Adicionar src ao path
project_root = Path(__file__).parent.parent
src_path = project_root / 'src'
os.environ['PYTHONPATH'] = str(src_path)

if __name__ == "__main__":
    subprocess.run([
        sys.executable, '-m', 'streamlit', 'run',
        str(src_path / 'frontend' / 'app.py'),
        '--server.port=8501',
        '--server.address=0.0.0.0'
    ])
"""
            with open(streamlit_script, 'w', encoding='utf-8') as f:
                f.write(streamlit_content)
        
        logger.info("✅ Scripts de inicialização criados")
    
    async def run_setup(self) -> Dict:
        """Executa o setup completo do ambiente.
        
        Returns:
            Dicionário com resultado do setup
        """
        logger.info("🚀 Iniciando setup do ambiente de desenvolvimento")
        
        setup_result = {
            'timestamp': time.time(),
            'success': False,
            'steps': {},
            'errors': []
        }
        
        try:
            # 1. Verificar requisitos do sistema
            logger.info("📋 Passo 1: Verificando requisitos do sistema")
            requirements = self.check_system_requirements()
            setup_result['steps']['system_requirements'] = requirements
            
            if not all(requirements.values()):
                missing = [k for k, v in requirements.items() if not v]
                error_msg = f"Requisitos faltando: {', '.join(missing)}"
                setup_result['errors'].append(error_msg)
                logger.error(f"❌ {error_msg}")
                return setup_result
            
            # 2. Criar arquivos de configuração
            logger.info("📝 Passo 2: Criando arquivos de configuração")
            self.create_requirements_file()
            self.create_env_file()
            self.create_startup_scripts()
            setup_result['steps']['config_files'] = True
            
            # 3. Instalar dependências Python
            logger.info("🐍 Passo 3: Instalando dependências Python")
            if self.install_python_dependencies():
                setup_result['steps']['python_dependencies'] = True
            else:
                setup_result['errors'].append("Falha ao instalar dependências Python")
                return setup_result
            
            # 4. Iniciar serviços Docker
            logger.info("🐳 Passo 4: Iniciando serviços Docker")
            if self.start_docker_services():
                setup_result['steps']['docker_services'] = True
            else:
                setup_result['errors'].append("Falha ao iniciar serviços Docker")
                return setup_result
            
            # 5. Aguardar banco de dados
            logger.info("⏳ Passo 5: Aguardando banco de dados")
            if self.wait_for_database():
                setup_result['steps']['database_ready'] = True
            else:
                setup_result['errors'].append("Timeout aguardando banco de dados")
                return setup_result
            
            # 6. Configurar banco de dados
            logger.info("🗄️ Passo 6: Configurando banco de dados")
            if await self.setup_database():
                setup_result['steps']['database_setup'] = True
            else:
                setup_result['errors'].append("Falha ao configurar banco de dados")
                return setup_result
            
            setup_result['success'] = True
            logger.info("✅ Setup do ambiente concluído com sucesso!")
            
        except Exception as e:
            error_msg = f"Erro inesperado no setup: {e}"
            setup_result['errors'].append(error_msg)
            logger.error(f"❌ {error_msg}")
        
        return setup_result
    
    def print_setup_summary(self, result: Dict):
        """Imprime resumo do setup.
        
        Args:
            result: Resultado do setup
        """
        print("\n" + "="*60)
        print("📊 RESUMO DO SETUP - SAÚDE360 FORECAST")
        print("="*60)
        
        if result['success']:
            print("✅ Status: SUCESSO")
            print("\n🎯 Próximos passos:")
            print("1. Iniciar API: python scripts/start_api.py")
            print("2. Iniciar Streamlit: python scripts/start_streamlit.py")
            print("3. Acessar aplicação: http://localhost:8501")
            print("4. Acessar API docs: http://localhost:8000/docs")
            print("5. Acessar PgAdmin: http://localhost:8080")
            print("\n🔑 Credenciais:")
            print("- Admin Sistema: admin@saude360.gov.br / admin123")
            print("- PgAdmin: admin@saude360.local / admin123")
        else:
            print("❌ Status: FALHA")
            print("\n🚨 Erros encontrados:")
            for error in result['errors']:
                print(f"  • {error}")
        
        print("\n📋 Passos executados:")
        for step, status in result['steps'].items():
            status_icon = "✅" if status else "❌"
            print(f"  {status_icon} {step.replace('_', ' ').title()}")
        
        print("\n📁 Estrutura do projeto:")
        print("  • src/api/          - API FastAPI")
        print("  • src/frontend/     - Interface Streamlit")
        print("  • src/models/       - Modelos ML")
        print("  • src/data/         - Conectores de dados")
        print("  • src/database/     - Configuração do banco")
        print("  • scripts/          - Scripts de inicialização")
        
        print("="*60)


# Função principal
async def main():
    """Função principal do setup."""
    setup = DevEnvironmentSetup()
    result = await setup.run_setup()
    setup.print_setup_summary(result)
    
    return 0 if result['success'] else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)