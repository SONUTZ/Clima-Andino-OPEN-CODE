from pathlib import Path
from io import BytesIO
from urllib.parse import urlparse,parse_qs
import unittest
import numpy as np
import pandas as pd
from frontend_datos import (importar_csv,tabla_celdas,filtrar_celdas,FRANJAS,INTENSIDADES,
                           mensaje_alertas,enlace_whatsapp,exportar_csv,estado_fuente)

APP=Path(__file__).resolve().parent

def fixture():
    static={'wrf_lats':np.linspace(-10.26,-8.40,70),'wrf_lons':np.linspace(-78.03,-77.10,35),'dem':np.full((70,35),1200.)}
    frame=pd.DataFrame({'id':[f'{t}_{r}_{c}' for t in ['2026010100','2026010103'] for r in range(70) for c in range(35)],
                        'RH':70.,'T':276.15,'U':1.,'V':-1.})
    frame.loc[0,'T']=270.15;frame.loc[2450,'T']=271.15
    return static,frame

class FrontendTests(unittest.TestCase):
    def test_csv_completo_y_orden(self):
        static,frame=fixture()
        bundle=importar_csv(frame.sample(frac=1,random_state=2).to_csv(index=False).encode(),static,score=.6)
        self.assertEqual(bundle['Y'].shape,(2,70,35,4));self.assertEqual(bundle['t'].tolist(),['2026010100','2026010103'])
        self.assertAlmostEqual(float(bundle['Y'][0,0,0,1]),270.15,places=4)
        self.assertFalse(bundle['report']['modelo_verificado'])

    def test_csv_incompleto_duplicado_y_unidades(self):
        static,frame=fixture()
        for bad in [frame.iloc[:-1],pd.concat([frame.iloc[:-1],frame.iloc[:1]]),frame.assign(T=-2),frame.assign(RH=120)]:
            with self.subTest():
                with self.assertRaises(ValueError):importar_csv(bad.to_csv(index=False).encode(),static)
        with self.assertRaises(ValueError):importar_csv(b'fecha,monto\n2024,25',static)

    def test_filtros_y_exportaciones_consistentes(self):
        static,frame=fixture();b=importar_csv(frame.to_csv(index=False).encode(),static)
        table=tabla_celdas(b['Y'],b['t'],b['lats'],b['lons'],b['dem'])
        self.assertEqual(len(table),2450);self.assertEqual(table.alerta.sum(),1)
        self.assertEqual(table.loc[0,'instantes_bajo_0'],2)
        selected=filtrar_celdas(table,[FRANJAS[0]],(1000,1400),INTENSIDADES)
        self.assertLess(len(selected),2450);self.assertGreater(len(selected),0)
        exported=pd.read_csv(BytesIO(exportar_csv(selected,b['report'],b['t'])))
        self.assertEqual(len(exported),len(selected));self.assertIn('tipo_reporte',exported)
        self.assertTrue(filtrar_celdas(table,[],(0,6000),INTENSIDADES).empty)

    def test_whatsapp_borrador_y_origen(self):
        static,frame=fixture();b=importar_csv(frame.to_csv(index=False).encode(),static)
        table=tabla_celdas(b['Y'],b['t'],b['lats'],b['lons'],b['dem'])
        msg=mensaje_alertas(table,b['report'],b['t'])
        self.assertIn('HISTÓRICO',msg);self.assertIn('modelo y score no verificados',msg)
        self.assertIn('F00-C00',msg)
        url=enlace_whatsapp(msg,'+51 999 123 456');parsed=urlparse(url)
        self.assertEqual(parsed.netloc,'wa.me');self.assertEqual(parsed.path,'/51999123456')
        self.assertEqual(parse_qs(parsed.query)['text'],[msg])
        with self.assertRaises(ValueError):enlace_whatsapp(msg,'javascript:alert(1)')
        self.assertEqual(estado_fuente({'origen':'demo_historica'},b['t']),'DEMO HISTÓRICA')

    def test_interfaz_portada_y_flujos(self):
        from streamlit.testing.v1 import AppTest
        at=AppTest.from_file(str(APP/'interfaz.py'),default_timeout=60).run()
        self.assertFalse(at.exception,[e.message for e in at.exception]);self.assertEqual(len(at.metric),0)
        next(b for b in at.button if b.label=='Explorar demo histórica').click().run()
        self.assertFalse(at.exception,[e.message for e in at.exception]);self.assertEqual(len(at.metric),4)
        self.assertEqual(at.metric[3].value,'2,450')
        next(r for r in at.radio if r.label=='Sección').set_value('Alertas y envío').run()
        self.assertFalse(at.exception,[e.message for e in at.exception])
        self.assertTrue(any('DEMO HISTÓRICA' in x.value for x in at.text_area))
        alert_select=next(m for m in at.multiselect if m.label.startswith('Celdas para compartir'))
        alert_select.set_value([alert_select.options[0]]).run()
        self.assertFalse(at.exception,[e.message for e in at.exception]);self.assertEqual(len(at.dataframe[0].value),1)
        static,frame=fixture();b=importar_csv(frame.to_csv(index=False).encode(),static)
        at.session_state['csv_bundle']=b;at.session_state['go_source']='CSV importado';at.run()
        self.assertFalse(at.exception,[e.message for e in at.exception]);self.assertEqual(at.metric[1].value,'1')
        next(r for r in at.radio if r.label=='Sección').set_value('Mapas').run()
        self.assertFalse(at.exception,[e.message for e in at.exception])
        next(m for m in at.multiselect if m.label=='Franja del dominio').set_value([]).run()
        self.assertFalse(at.exception,[e.message for e in at.exception]);self.assertEqual(len(at.metric),0)

if __name__=='__main__':unittest.main()
