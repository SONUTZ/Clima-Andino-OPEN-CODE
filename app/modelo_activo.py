"""Selección explícita del modelo activo y comprobación de sus artefactos."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent.parent
def identidad_modelo(models=None,verificar=True):
    manifest=json.loads((ROOT/'models/activo.json').read_text(encoding='utf-8'))
    package=ROOT/'models'/manifest['package']
    if models is not None and Path(models).resolve()!=package.resolve():
        raise ValueError('Usa el paquete activo de CNN + Ridge: '+str(package))
    if verificar:
        for name,expected in manifest['artifacts_sha256'].items():
            if hashlib.sha256((package/name).read_bytes()).hexdigest()!=expected:
                raise ValueError('El artefacto no coincide con el modelo activo: '+name)
    return manifest
def cargar_modelo(models=None):
    manifest=identidad_modelo(models)
    from modelo_ensemble import PredictorEnsemble
    return PredictorEnsemble(ROOT/'models'/manifest['package'])
