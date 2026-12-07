"""Verifica integridad de la entrega con la biblioteca estándar de Python."""
from pathlib import Path
import argparse,hashlib,json
parser=argparse.ArgumentParser()
parser.add_argument('--sin-submission',action='store_true',help='Para el repositorio Git, que omite el CSV generado.')
args=parser.parse_args()
root=Path(__file__).resolve().parent
manifest=json.loads((root/'MANIFEST_SHA256.json').read_text(encoding='utf-8'))
errors=[];checked=0
for name,expected in manifest.items():
    if args.sin_submission and name=='submission.csv':continue
    path=root/name
    if not path.is_file():errors.append('Falta: '+name);continue
    if hashlib.sha256(path.read_bytes()).hexdigest()!=expected:errors.append('Hash diferente: '+name)
    checked+=1
if errors:
    print('\n'.join(errors));raise SystemExit(1)
print('Integridad correcta:',checked,'archivos verificados.')
