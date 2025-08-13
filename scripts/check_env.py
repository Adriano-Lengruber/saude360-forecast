#!/usr/bin/env python3
# =============================================================================
# SAÚDE360 FORECAST - ENVIRONMENT CHECK SCRIPT
# =============================================================================

import os
import sys
import subprocess
import importlib
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import json
from datetime import datetime

def check_python_version() -> Tuple[bool, str]:
    """
    Verificar versão do Python.
    
    Returns:
        Tuple com (sucesso, mensagem)
    """
    version = sys.version_info
    version_str = f"{version.major}.{version.minor}.{version.micro}"
    
    if version.major == 3 and version.minor >= 8:
        return True, f"Python {version_str} ✅"
    else:
        return False, f"Python {version_str} ❌ (Requer 3.8+)"

def check_command_available(command: str) -> Tuple[bool, str]:
    """
    Verificar se um comando está disponível no sistema.
    
    Args:
        command: Nome do comando
        
    Returns:
        Tuple com (disponível, versão/erro)
    """
    try:
        result = subprocess.run(
            [command, '--version'],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode == 0:
            version = result.stdout.strip().split('\n')[0]
            return True, f"{command}: {version} ✅"
        else:
            return False, f"{command}: Erro ao obter versão ❌"
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False, f"{command}: Não encontrado ❌"
    except Exception as e:
        return False, f"{command}: Erro - {str(e)} ❌"

def check_python_packages(packages: List[str]) -> Dict[str, Tuple[bool, str]]:
    """
    Verificar se pacotes Python estão instalados.
    
    Args:
        packages: Lista de nomes de pacotes
        
    Returns:
        Dicionário com resultados
    """
    results = {}
    
    for package in packages:
        try:
            module = importlib.import_module(package)
            version = getattr(module, '__version__', 'Versão desconhecida')
            results[package] = (True, f"{package} {version} ✅")
        except ImportError:
            results[package] = (False, f"{package}: Não instalado ❌")
        except Exception as e:
            results[package] = (False, f"{package}: Erro - {str(e)} ❌")
    
    return results

def check_environment_variables(required_vars: List[str]) -> Dict[str, Tuple[bool, str]]:
    """
    Verificar variáveis de ambiente.
    
    Args:
        required_vars: Lista de variáveis obrigatórias
        
    Returns:
        Dicionário com resultados
    """
    results = {}
    
    for var in required_vars:
        value = os.getenv(var)
        if value:
            # Mascarar valores sensíveis
            if any(sensitive in var.lower() for sensitive in ['password', 'secret', 'key', 'token']):
                display_value = f"{'*' * min(len(value), 8)}"
            else:
                display_value = value[:50] + '...' if len(value) > 50 else value
            
            results[var] = (True, f"{var}: {display_value} ✅")
        else:
            results[var] = (False, f"{var}: Não definida ❌")
    
    return results

def check_directories(directories: List[str]) -> Dict[str, Tuple[bool, str]]:
    """
    Verificar se diretórios existem.
    
    Args:
        directories: Lista de caminhos de diretórios
        
    Returns:
        Dicionário com resultados
    """
    results = {}
    
    for directory in directories:
        path = Path(directory)
        if path.exists() and path.is_dir():
            # Contar arquivos no diretório
            try:
                file_count = len(list(path.iterdir()))
                results[directory] = (True, f"{directory}: Existe ({file_count} itens) ✅")
            except PermissionError:
                results[directory] = (True, f"{directory}: Existe (sem permissão para listar) ✅")
        else:
            results[directory] = (False, f"{directory}: Não existe ❌")
    
    return results

def check_files(files: List[str]) -> Dict[str, Tuple[bool, str]]:
    """
    Verificar se arquivos existem.
    
    Args:
        files: Lista de caminhos de arquivos
        
    Returns:
        Dicionário com resultados
    """
    results = {}
    
    for file_path in files:
        path = Path(file_path)
        if path.exists() and path.is_file():
            size = path.stat().st_size
            size_str = f"{size} bytes" if size < 1024 else f"{size/1024:.1f} KB"
            results[file_path] = (True, f"{file_path}: Existe ({size_str}) ✅")
        else:
            results[file_path] = (False, f"{file_path}: Não existe ❌")
    
    return results

def check_database_connection() -> Tuple[bool, str]:
    """
    Verificar conexão com banco de dados.
    
    Returns:
        Tuple com (sucesso, mensagem)
    """
    try:
        import psycopg2
        from urllib.parse import urlparse
        
        database_url = os.getenv('DATABASE_URL')
        if not database_url:
            return False, "DATABASE_URL não definida ❌"
        
        # Tentar conectar
        conn = psycopg2.connect(database_url)
        cursor = conn.cursor()
        cursor.execute('SELECT version();')
        version = cursor.fetchone()[0]
        cursor.close()
        conn.close()
        
        # Extrair versão do PostgreSQL
        pg_version = version.split()[1] if len(version.split()) > 1 else "Desconhecida"
        return True, f"PostgreSQL {pg_version} ✅"
        
    except ImportError:
        return False, "psycopg2 não instalado ❌"
    except Exception as e:
        return False, f"Erro de conexão: {str(e)} ❌"

def check_docker_services() -> Dict[str, Tuple[bool, str]]:
    """
    Verificar serviços Docker.
    
    Returns:
        Dicionário com resultados
    """
    results = {}
    
    # Verificar se Docker está rodando
    try:
        result = subprocess.run(
            ['docker', 'ps'],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode == 0:
            container_count = len(result.stdout.strip().split('\n')) - 1
            results['docker'] = (True, f"Docker rodando ({container_count} containers) ✅")
            
            # Verificar docker-compose
            if Path('docker-compose.yml').exists():
                try:
                    compose_result = subprocess.run(
                        ['docker-compose', 'ps'],
                        capture_output=True,
                        text=True,
                        timeout=10
                    )
                    if compose_result.returncode == 0:
                        services = [line for line in compose_result.stdout.split('\n') if line.strip() and not line.startswith('Name')]
                        results['docker-compose'] = (True, f"Docker Compose ({len(services)} serviços) ✅")
                    else:
                        results['docker-compose'] = (False, "Docker Compose com erro ❌")
                except Exception:
                    results['docker-compose'] = (False, "Docker Compose não disponível ❌")
            else:
                results['docker-compose'] = (False, "docker-compose.yml não encontrado ❌")
        else:
            results['docker'] = (False, "Docker não está rodando ❌")
    except Exception as e:
        results['docker'] = (False, f"Docker não disponível: {str(e)} ❌")
    
    return results

def generate_report(checks: Dict[str, Dict]) -> str:
    """
    Gerar relatório de verificação.
    
    Args:
        checks: Resultados das verificações
        
    Returns:
        Relatório formatado
    """
    report = []
    report.append("=" * 80)
    report.append("🔍 RELATÓRIO DE VERIFICAÇÃO DO AMBIENTE")
    report.append(f"📅 Data: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report.append("=" * 80)
    
    total_checks = 0
    passed_checks = 0
    
    for category, results in checks.items():
        report.append(f"\n📋 {category.upper()}:")
        report.append("-" * 40)
        
        if isinstance(results, dict):
            for item, (success, message) in results.items():
                report.append(f"  {message}")
                total_checks += 1
                if success:
                    passed_checks += 1
        else:
            # Para resultados simples (tuple)
            success, message = results
            report.append(f"  {message}")
            total_checks += 1
            if success:
                passed_checks += 1
    
    # Resumo
    report.append("\n" + "=" * 80)
    report.append("📊 RESUMO:")
    report.append(f"  ✅ Passou: {passed_checks}/{total_checks}")
    report.append(f"  ❌ Falhou: {total_checks - passed_checks}/{total_checks}")
    
    success_rate = (passed_checks / total_checks) * 100 if total_checks > 0 else 0
    report.append(f"  📈 Taxa de sucesso: {success_rate:.1f}%")
    
    if success_rate == 100:
        report.append("\n🎉 AMBIENTE TOTALMENTE CONFIGURADO!")
    elif success_rate >= 80:
        report.append("\n✅ AMBIENTE MAJORITARIAMENTE CONFIGURADO")
        report.append("   Alguns itens opcionais podem estar faltando")
    elif success_rate >= 60:
        report.append("\n⚠️  AMBIENTE PARCIALMENTE CONFIGURADO")
        report.append("   Alguns itens importantes precisam de atenção")
    else:
        report.append("\n❌ AMBIENTE PRECISA DE CONFIGURAÇÃO")
        report.append("   Muitos itens essenciais estão faltando")
    
    report.append("=" * 80)
    
    return "\n".join(report)

def save_report(report: str, filename: str = "environment_check.txt"):
    """
    Salvar relatório em arquivo.
    
    Args:
        report: Conteúdo do relatório
        filename: Nome do arquivo
    """
    try:
        logs_dir = Path('logs')
        logs_dir.mkdir(exist_ok=True)
        
        report_path = logs_dir / filename
        report_path.write_text(report, encoding='utf-8')
        print(f"\n💾 Relatório salvo em: {report_path}")
    except Exception as e:
        print(f"\n⚠️  Erro ao salvar relatório: {e}")

def main():
    """
    Função principal.
    """
    print("🔍 Verificando ambiente de desenvolvimento...\n")
    
    checks = {}
    
    # Verificar Python
    checks['python'] = check_python_version()
    
    # Verificar comandos do sistema
    system_commands = ['git', 'docker', 'docker-compose', 'make']
    command_results = {}
    for cmd in system_commands:
        command_results[cmd] = check_command_available(cmd)
    checks['comandos_sistema'] = command_results
    
    # Verificar pacotes Python essenciais
    essential_packages = [
        'fastapi', 'uvicorn', 'streamlit', 'sqlalchemy', 'alembic',
        'pandas', 'numpy', 'scikit-learn', 'prefect', 'mlflow',
        'psycopg2', 'pydantic', 'python-dotenv'
    ]
    checks['pacotes_python'] = check_python_packages(essential_packages)
    
    # Verificar variáveis de ambiente
    env_vars = [
        'DATABASE_URL', 'MLFLOW_TRACKING_URI', 'PREFECT_API_URL',
        'SECRET_KEY', 'ENVIRONMENT'
    ]
    checks['variaveis_ambiente'] = check_environment_variables(env_vars)
    
    # Verificar diretórios
    directories = [
        'src', 'tests', 'logs', 'data', 'models', 'artifacts',
        'src/api', 'src/ui', 'src/ml', 'scripts'
    ]
    checks['diretorios'] = check_directories(directories)
    
    # Verificar arquivos importantes
    files = [
        'requirements.txt', 'requirements-dev.txt', 'pyproject.toml',
        '.env', 'docker-compose.yml', 'Makefile'
    ]
    checks['arquivos'] = check_files(files)
    
    # Verificar banco de dados
    checks['banco_dados'] = check_database_connection()
    
    # Verificar Docker
    checks['docker'] = check_docker_services()
    
    # Gerar e exibir relatório
    report = generate_report(checks)
    print(report)
    
    # Salvar relatório
    save_report(report)
    
    # Retornar código de saída baseado no sucesso
    total_success = sum(
        1 for category_results in checks.values()
        for result in (category_results.values() if isinstance(category_results, dict) else [category_results])
        if result[0]
    )
    total_checks = sum(
        len(category_results) if isinstance(category_results, dict) else 1
        for category_results in checks.values()
    )
    
    success_rate = (total_success / total_checks) * 100 if total_checks > 0 else 0
    
    if success_rate < 60:
        sys.exit(1)  # Falha crítica
    else:
        sys.exit(0)  # Sucesso ou avisos menores

if __name__ == '__main__':
    main()