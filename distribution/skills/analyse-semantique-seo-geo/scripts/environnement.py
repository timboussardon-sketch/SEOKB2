"""Diagnostic local des dépendances facultatives. Aucun téléchargement."""
from pathlib import Path
import importlib.util
import os
import shutil
import subprocess
import sys

def runtime():
    base = Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
    default = base/'bin/node'
    node = os.getenv('CODEX_PRIMARY_RUNTIME_NODE') or (str(default) if default.is_file() else shutil.which('node'))
    modules = Path(os.getenv('CODEX_PRIMARY_RUNTIME_NODE_MODULES') or base/'node_modules').expanduser().resolve()
    if not node or not shutil.which(node):
        raise RuntimeError('Node introuvable. Configurer CODEX_PRIMARY_RUNTIME_NODE.')
    if not (modules/'@oai/artifact-tool').is_dir():
        raise RuntimeError('Moteur de tableurs absent. Configurer CODEX_PRIMARY_RUNTIME_NODE_MODULES ou utiliser cosinus.py pour le calcul seul.')
    return node, modules

def launch(script, folder, *args):
    node, modules = runtime()
    source = Path(__file__).with_name(script)
    if os.name == 'nt':
        subprocess.run(['cmd','/d','/c','mklink','/J',str(folder/'node_modules'),str(modules)],check=True)
    else:
        (folder/'node_modules').symlink_to(modules,target_is_directory=True)
    runner=folder/'run.mjs'
    runner.write_bytes(source.read_bytes())
    subprocess.run([node,runner,*args],cwd=folder,check=True)

if __name__=='__main__':
    missing=[p for p in ('numpy','scipy','sklearn','openpyxl') if importlib.util.find_spec(p) is None]
    if sys.version_info<(3,11): missing.append('Python 3.11+')
    if missing: print('Dépendances absentes : '+', '.join(missing))
    try: runtime()
    except RuntimeError as error: sys.exit(str(error))
    if missing: sys.exit(1)
    print('Python, dépendances scientifiques, Node et moteur de tableurs détectés. Accès Google à vérifier séparément.')
