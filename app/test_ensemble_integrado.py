"""Regresión del ensamble activo y de la interfaz; sin llamadas de red."""
from pathlib import Path
import json,hashlib,unittest
from unittest.mock import patch
import numpy as np
import pandas as pd
import torch
from modelo_activo import cargar_modelo,identidad_modelo
from ejemplo_producto import predecir

ROOT=Path(__file__).resolve().parent.parent
torch.set_num_threads(4)

class EnsembleIntegradoTests(unittest.TestCase):
    def test_coincide_con_todo_el_submission(self):
        d=np.load(ROOT/'data/test.npz');t=d['times'].astype(str)
        Y=predecir(d['X'],t)
        sub=pd.read_csv(ROOT/'submission.csv')
        parts=sub.id.str.split('_',expand=True)
        idx=parts[0].map({v:i for i,v in enumerate(t)}).to_numpy()
        raw=Y[idx,parts[1].astype(int),parts[2].astype(int)]
        target=sub[['RH','T','U','V']].to_numpy(dtype=np.float64)
        # El CSV tiene tres decimales: 0,0005 de cuantizaci?n m?s 0,0001
        # de margen para variaciones BLAS/float32 entre ejecuciones.
        np.testing.assert_allclose(raw,target,rtol=0,atol=0.0006)
        audit={'rows':len(sub),'prediction_values':raw.size,
               'max_abs_difference_from_export':float(np.max(np.abs(raw-target))),
               'absolute_tolerance':0.0006,
               'rounded_values_differing':int(np.sum(np.round(raw,3)!=target.astype(np.float32))),
               'model_id':identidad_modelo()['model_id'],
               'reason':'CSV redondeado a tres decimales; comparaci?n contra valores float32 sin redondear.'}
        (ROOT/'outputs/verificacion_ensemble_activo.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
        self.assertTrue(((Y[...,0]>=0)&(Y[...,0]<=100)).all())
        identity=identidad_modelo()
        self.assertEqual(hashlib.sha256((ROOT/'submission.csv').read_bytes()).hexdigest(),identity['submission_sha256'])

    def test_artefacto_alterado_se_rechaza(self):
        original=Path.read_bytes
        def read(p):return b'invalid' if p.name=='modelo_ridge.npz' else original(p)
        with patch.object(Path,'read_bytes',read):
            with self.assertRaisesRegex(ValueError,'modelo_ridge'):cargar_modelo()

    def test_demo_y_reportes_usan_ambas_ramas(self):
        identity=identidad_modelo()
        for mode in ['actual','demo']:
            folder=ROOT/'app/salidas'/mode
            report=json.loads((folder/'resumen.json').read_text(encoding='utf-8'))
            self.assertEqual(report['modelo_id'],identity['model_id'])
            self.assertEqual(report['artefactos_sha256'],identity['artifacts_sha256'])
            self.assertEqual(report['score_publico'],.44521)
            with np.load(folder/'pronostico_3km.npz') as d:Y=d['Y']
            cells=pd.read_csv(folder/'celdas.csv')
            self.assertEqual(Y.shape,(24,70,35,4))
            self.assertEqual(int(cells.candidato_helada.sum()),report['celdas_candidatas'])
        d=np.load(ROOT/'data/test.npz')
        expected=predecir(d['X'][:24],d['times'][:24])
        with np.load(ROOT/'app/salidas/demo/pronostico_3km.npz') as saved:
            np.testing.assert_array_equal(expected,saved['Y'])

    def test_interfaz_y_rechazo_de_version_vieja(self):
        from streamlit.testing.v1 import AppTest
        at=AppTest.from_file(str(ROOT/'app/interfaz.py'),default_timeout=60).run()
        self.assertFalse(at.exception,[e.message for e in at.exception])
        next(b for b in at.button if b.label=='Ingresar al pronóstico →').click().run()
        self.assertFalse(at.exception,[e.message for e in at.exception])
        self.assertEqual(len(at.metric),4)
        next(r for r in at.radio if r.label=='Fuente').set_value('Demo histórica').run()
        self.assertFalse(at.exception,[e.message for e in at.exception])
        report=json.loads((ROOT/'app/salidas/demo/resumen.json').read_text(encoding='utf-8'))
        self.assertEqual(at.metric[1].value,f"{report['celdas_candidatas']:,}")
        with patch('modelo_activo.identidad_modelo',return_value={**identidad_modelo(),'model_id':'otra_version'}):
            blocked=AppTest.from_file(str(ROOT/'app/interfaz.py'),default_timeout=60).run()
            next(b for b in blocked.button if b.label=='Ingresar al pronóstico →').click().run()
            self.assertFalse(blocked.exception)
            self.assertEqual(len(blocked.metric),0)
            self.assertTrue(any('otra versión' in e.value for e in blocked.error))

if __name__=='__main__':unittest.main()
