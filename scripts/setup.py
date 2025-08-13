#!/usr/bin/env python3
# =============================================================================
# SAÚDE360 FORECAST - SETUP SCRIPT
# =============================================================================

import os
import sys
import subprocess
import shutil
from pathlib import Path
from typing import List, Optional
import argparse

def run_command(command: List[str], cwd: Optional[Path] = None) -> bool:
    """
    Executar comando e retornar sucesso/falha.
    
    Args:
        command: Lista com comando e argumentos
        cwd: Diretório de trabalho
        
    Returns:
        True se sucesso, False se falha
    """
    try:
        result = subprocess.run(
            command,
            cwd=cwd,
            check=True,
            capture_output=True,
            text=True
        )
        print(f"✅ {' '.join(command)}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {' '.join(command)}")
        print(f"   Erro: {e.stderr}")
        return False
    except FileNotFoundError:
        print(f"❌ Comando não encontrado: {command[0]}")
        return False

def check_python_version() -> bool:
    """
    Verificar se a versão do Python é adequada.
    
    Returns:
        True se versão adequada
    """
    version = sys.version_info
    if version.major == 3 and version.minor >= 8:
        print(f"✅ Python {version.major}.{version.minor}.{version.micro}")
        return True
    else:
        print(f"❌ Python {version.major}.{version.minor}.{version.micro} - Requer Python 3.8+")
        return False

def check_dependencies() -> bool:
    """
    Verificar se dependências do sistema estão disponíveis.
    
    Returns:
        True se todas as dependências estão disponíveis
    """
    print("\n🔍 Verificando dependências do sistema...")
    
    dependencies = {
        'git': ['git', '--version'],
        'docker': ['docker', '--version'],
        'docker-compose': ['docker-compose', '--version'],
        'make': ['make', '--version']
    }
    
    all_available = True
    
    for name, command in dependencies.items():
        if run_command(command):
            continue
        else:
            print(f"⚠️  {name} não está disponível (opcional para desenvolvimento básico)")
            if name in ['docker', 'docker-compose']:
                print("   Docker é necessário para execução completa do ambiente")
    
    return all_available

def create_directories() -> bool:
    """
    Criar diretórios necessários para o projeto.
    
    Returns:
        True se sucesso
    """
    print("\n📁 Criando diretórios...")
    
    directories = [
        'logs',
        'data/raw',
        'data/processed',
        'data/external',
        'models',
        'artifacts',
        'backups',
        'temp',
        'docs/_build',
        'tests/fixtures'
    ]
    
    project_root = Path.cwd()
    
    for directory in directories:
        dir_path = project_root / directory
        try:
            dir_path.mkdir(parents=True, exist_ok=True)
            print(f"✅ {directory}/")
        except Exception as e:
            print(f"❌ Erro ao criar {directory}/: {e}")
            return False
    
    return True

def setup_environment_file() -> bool:
    """
    Configurar arquivo de ambiente (.env).
    
    Returns:
        True se sucesso
    """
    print("\n🔧 Configurando arquivo de ambiente...")
    
    env_example = Path('.env.example')
    env_file = Path('.env')
    
    if not env_example.exists():
        print("❌ Arquivo .env.example não encontrado")
        return False
    
    if env_file.exists():
        print("⚠️  Arquivo .env já existe - mantendo configurações atuais")
        return True
    
    try:
        shutil.copy2(env_example, env_file)
        print("✅ Arquivo .env criado a partir do .env.example")
        print("⚠️  IMPORTANTE: Configure as variáveis no arquivo .env antes de executar a aplicação")
        return True
    except Exception as e:
        print(f"❌ Erro ao criar .env: {e}")
        return False

def install_python_dependencies(dev: bool = True) -> bool:
    """
    Instalar dependências Python.
    
    Args:
        dev: Se deve instalar dependências de desenvolvimento
        
    Returns:
        True se sucesso
    """
    print("\n📦 Instalando dependências Python...")
    
    # Atualizar pip
    if not run_command([sys.executable, '-m', 'pip', 'install', '--upgrade', 'pip']):
        return False
    
    # Instalar dependências de produção
    if not run_command([sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt']):
        print("❌ Falha ao instalar dependências de produção")
        return False
    
    # Instalar dependências de desenvolvimento
    if dev:
        requirements_dev = Path('requirements-dev.txt')
        if requirements_dev.exists():
            if not run_command([sys.executable, '-m', 'pip', 'install', '-r', 'requirements-dev.txt']):
                print("⚠️  Falha ao instalar dependências de desenvolvimento")
                return False
        else:
            print("⚠️  Arquivo requirements-dev.txt não encontrado")
    
    print("✅ Dependências Python instaladas")
    return True

def setup_git_hooks() -> bool:
    """
    Configurar git hooks para qualidade de código.
    
    Returns:
        True se sucesso
    """
    print("\n🪝 Configurando git hooks...")
    
    if not Path('.git').exists():
        print("⚠️  Repositório git não inicializado - pulando configuração de hooks")
        return True
    
    # Pre-commit hook
    pre_commit_hook = """
#!/bin/sh
# Pre-commit hook para verificar qualidade do código

echo "🔍 Executando verificações de qualidade..."

# Executar linting
echo "📝 Verificando formatação..."
black --check src/ tests/ || {
    echo "❌ Código não está formatado. Execute: make format"
    exit 1
}

# Verificar imports
echo "📋 Verificando imports..."
isort --check-only src/ tests/ || {
    echo "❌ Imports não estão organizados. Execute: make format"
    exit 1
}

# Executar testes rápidos
echo "🧪 Executando testes..."
pytest tests/ -x --tb=short || {
    echo "❌ Testes falharam"
    exit 1
}

echo "✅ Verificações concluídas com sucesso!"
"""
    
    try:
        hook_path = Path('.git/hooks/pre-commit')
        hook_path.write_text(pre_commit_hook)
        hook_path.chmod(0o755)
        print("✅ Git hook pre-commit configurado")
        return True
    except Exception as e:
        print(f"⚠️  Erro ao configurar git hooks: {e}")
        return True  # Não é crítico

def verify_installation() -> bool:
    """
    Verificar se a instalação foi bem-sucedida.
    
    Returns:
        True se instalação verificada
    """
    print("\n🔍 Verificando instalação...")
    
    # Verificar se consegue importar módulos principais
    test_imports = [
        'fastapi',
        'streamlit',
        'sqlalchemy',
        'pandas',
        'numpy',
        'scikit-learn',
        'prefect',
        'mlflow'
    ]
    
    failed_imports = []
    
    for module in test_imports:
        try:
            __import__(module)
            print(f"✅ {module}")
        except ImportError:
            print(f"❌ {module}")
            failed_imports.append(module)
    
    if failed_imports:
        print(f"\n❌ Falha ao importar: {', '.join(failed_imports)}")
        print("Execute: pip install -r requirements.txt")
        return False
    
    print("\n✅ Todos os módulos principais estão disponíveis")
    return True

def print_next_steps():
    """
    Imprimir próximos passos após setup.
    """
    print("\n" + "="*60)
    print("🎉 SETUP CONCLUÍDO COM SUCESSO!")
    print("="*60)
    print("\n📋 PRÓXIMOS PASSOS:")
    print("\n1. 🔧 Configure as variáveis no arquivo .env")
    print("   - DATABASE_URL (PostgreSQL)")
    print("   - MLFLOW_TRACKING_URI")
    print("   - PREFECT_API_URL")
    print("   - Outras configurações específicas")
    print("\n2. 🐳 Inicie os serviços com Docker:")
    print("   make docker-up")
    print("\n3. 🗄️  Execute as migrações do banco:")
    print("   make migrate")
    print("\n4. 🌱 Popule o banco com dados de exemplo:")
    print("   make seed-db")
    print("\n5. 🚀 Inicie a aplicação:")
    print("   make run-all  # API + UI")
    print("   # OU")
    print("   make run-api  # Apenas API")
    print("   make run-ui   # Apenas UI")
    print("\n6. 🧪 Execute os testes:")
    print("   make test")
    print("\n📚 COMANDOS ÚTEIS:")
    print("   make help     # Ver todos os comandos disponíveis")
    print("   make dev-status # Ver status do ambiente")
    print("   make logs     # Ver logs da aplicação")
    print("\n🌐 ACESSO:")
    print("   - API: http://localhost:8000")
    print("   - UI: http://localhost:8501")
    print("   - MLflow: http://localhost:5000")
    print("   - Docs API: http://localhost:8000/docs")
    print("\n" + "="*60)

def main():
    """
    Função principal do script de setup.
    """
    parser = argparse.ArgumentParser(
        description='Script de setup do Saúde360 Forecast',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        '--no-dev',
        action='store_true',
        help='Não instalar dependências de desenvolvimento'
    )
    parser.add_argument(
        '--skip-deps',
        action='store_true',
        help='Pular instalação de dependências Python'
    )
    parser.add_argument(
        '--skip-verify',
        action='store_true',
        help='Pular verificação da instalação'
    )
    
    args = parser.parse_args()
    
    print("🚀 SAÚDE360 FORECAST - SETUP")
    print("="*40)
    
    # Verificar versão do Python
    if not check_python_version():
        print("\n❌ Setup interrompido - versão do Python inadequada")
        sys.exit(1)
    
    # Verificar dependências do sistema
    check_dependencies()
    
    # Criar diretórios
    if not create_directories():
        print("\n❌ Setup interrompido - erro ao criar diretórios")
        sys.exit(1)
    
    # Configurar arquivo de ambiente
    if not setup_environment_file():
        print("\n❌ Setup interrompido - erro ao configurar .env")
        sys.exit(1)
    
    # Instalar dependências Python
    if not args.skip_deps:
        if not install_python_dependencies(dev=not args.no_dev):
            print("\n❌ Setup interrompido - erro ao instalar dependências")
            sys.exit(1)
    else:
        print("\n⏭️  Pulando instalação de dependências Python")
    
    # Configurar git hooks
    setup_git_hooks()
    
    # Verificar instalação
    if not args.skip_verify and not args.skip_deps:
        if not verify_installation():
            print("\n⚠️  Setup concluído com avisos - verifique as dependências")
        else:
            print_next_steps()
    else:
        print("\n⏭️  Pulando verificação da instalação")
        print_next_steps()

if __name__ == '__main__':
    main()