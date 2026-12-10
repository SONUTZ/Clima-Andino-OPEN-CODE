"""Exporta pronósticos existentes a la web; no descarga datos ni ejecuta el modelo."""
from pathlib import Path
import argparse,hashlib,json
import numpy as np

def exportar(source,output):
    identity=json.loads((source/'models/activo.json').read_text(encoding='utf-8'))
    package=identity['package']
    with np.load(source/'models'/package/'preprocesamiento.npz',allow_pickle=False) as static:
        grid={'lats':static['wrf_lats'].tolist(),'lons':static['wrf_lons'].tolist(),'dem':static['dem'].ravel().tolist()}
    assert len(grid['lats'])==70 and len(grid['lons'])==35 and len(grid['dem'])==2450
    output.mkdir(parents=True,exist_ok=True)
    (output/'grid.json').write_text(json.dumps(grid,separators=(',',':')),encoding='utf-8')
    manifest={}
    for mode in ['actual','demo']:
        folder=source/'app/salidas'/mode
        report=json.loads((folder/'resumen.json').read_text(encoding='utf-8'))
        with np.load(folder/'pronostico_3km.npz',allow_pickle=False) as data:
            values=np.asarray(data['Y'],dtype='<f4');times=data['times'].astype(str).tolist()
            assert values.shape==(len(times),70,35,4)
            assert np.isfinite(values).all()
            assert np.array_equal(data['wrf_lats'],grid['lats']) and np.array_equal(data['wrf_lons'],grid['lons'])
        report.update(times=times,binary=f'{mode}.f32',binary_sha256=hashlib.sha256(values.tobytes()).hexdigest(),shape=list(values.shape),dtype='float32-le',export_source='Pronóstico existente del motor Python; exportación sin recalcular.')
        (output/f'{mode}.json').write_text(json.dumps(report,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
        (output/f'{mode}.f32').write_bytes(values.tobytes())
        # Verificar que la exportación reconstruye exactamente las predicciones originales.
        reconstructed=np.frombuffer((output/f'{mode}.f32').read_bytes(),dtype='<f4').reshape(values.shape)
        assert np.array_equal(values,reconstructed)
        manifest[mode]={'shape':list(values.shape),'sha256':report['binary_sha256'],'equal_to_source':True}
    (output/'exportacion.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    return manifest

if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]
    parser=argparse.ArgumentParser();parser.add_argument('--source',type=Path,default=root);parser.add_argument('--output',type=Path,default=root/'web/public/data');args=parser.parse_args()
    print(json.dumps(exportar(args.source,args.output)))
