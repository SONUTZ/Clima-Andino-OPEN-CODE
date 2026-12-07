"""Pruebas de la integración sin llamadas externas."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from datetime import datetime,timezone
import numpy as np
import pandas as pd
import gfs_forecast as gfs
from modelo_downscaling import ventanas
from ejemplo_producto import alerta_heladas,a_hora_lima,seleccionar_horas,validar_grilla

class ProductoTests(unittest.TestCase):
    def test_ventanas_horas_faltantes_y_primeras(self):
        X=np.stack([np.full((17,13,4),i,dtype=np.float32) for i in range(3)])
        t=np.array(['2026010100','2026010101','2026010103'])
        w,_=gfs.make_windows(X,t)
        np.testing.assert_array_equal(w,ventanas(X,t))
        np.testing.assert_array_equal(w[:, :,0,0,0],[[0,0,0],[1,0,1],[1,2,2]])
        with self.assertRaises(ValueError):gfs.make_windows(X,t,k=4)

    def test_umbral_hora_y_orientation(self):
        Y=np.zeros((2,70,35,4),np.float32);Y[...,1]=274.15
        Y[0,0,0,1]=273.15;Y[1,69,34,1]=272.15
        minimum,t,alert=alerta_heladas(Y,['2026010100','2026010101'])
        self.assertFalse(alert[0,0]);self.assertTrue(alert[69,34])
        self.assertEqual(t[69,34],'2026010101')
        self.assertEqual(a_hora_lima('2026010101'),'2025-12-31 20:00 -05:00')
        with self.assertRaises(ValueError):alerta_heladas(Y[:0],[])

    def test_cobertura_sin_pasado(self):
        t=['2026010100','2026010101','2026010102','2026010103']
        np.testing.assert_array_equal(seleccionar_horas(t,pd.Timestamp('2026-01-01T02:00Z'),2),[False,False,True,True])
        with self.assertRaises(ValueError):seleccionar_horas(t,pd.Timestamp('2026-01-01T03:00Z'),2)

    def test_grilla_ajena_rechazada(self):
        d={'wrf_lats':np.arange(70),'wrf_lons':np.arange(35),'dem':np.zeros((70,35))}
        validar_grilla(d,d)
        with self.assertRaises(ValueError):validar_grilla({**d,'dem':d['dem']+1},d)

    @staticmethod
    def response(n,forecast_hours=2,past_hours=2,misalign=False):
        now=pd.Timestamp.now(tz='UTC').floor('h')
        t=pd.date_range(now-pd.Timedelta(hours=past_hours),periods=past_hours+forecast_hours,freq='h').strftime('%Y-%m-%dT%H:00').tolist()
        response=[]
        for i in range(n):
            response.append({'utc_offset_seconds':0,'hourly_units':{'temperature_2m':'°C','relative_humidity_2m':'%','wind_speed_10m':'m/s'},
               'hourly':{'time':t.copy(),'temperature_2m':[10.]*len(t),'relative_humidity_2m':[50.]*len(t),
                         'wind_speed_10m':[2.]*len(t),'wind_direction_10m':[90.]*len(t)}})
        if misalign:response[-1]['hourly']['time'][-1]='2099-01-01T00:00'
        return response

    def test_conversion_cache_y_parametros(self):
        def fetch(lats,lons,past,hours,*args):return self.response(len(lats),hours,past)
        with tempfile.TemporaryDirectory() as d,patch.object(gfs,'_fetch_chunk',side_effect=fetch) as mock:
            path=Path(d)/'cache.npz'
            X,t=gfs.get_gfs_forecast(forecast_hours=2,cache_path=path)
            self.assertEqual(X.shape,(4,17,13,4));self.assertEqual(mock.call_count,5)
            np.testing.assert_allclose(X[0,0,0],[50,283.15,-2,0],atol=1e-5)
            Y,_=gfs.get_gfs_forecast(forecast_hours=2,cache_path=path)
            self.assertEqual(mock.call_count,5);np.testing.assert_array_equal(X,Y)
            gfs.get_gfs_forecast(forecast_hours=3,cache_path=path)
            self.assertEqual(mock.call_count,10)

    def test_cache_corrompida_y_horas_desalineadas(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'cache.npz';path.write_bytes(b'no es NPZ')
            with patch.object(gfs,'_fetch_chunk',side_effect=lambda a,b,p,h,*args:self.response(len(a),h,p)):
                X,t=gfs.get_gfs_forecast(forecast_hours=2,cache_path=path)
                self.assertEqual(len(t),4)
        with patch.object(gfs,'_fetch_chunk',side_effect=lambda a,b,p,h,*args:self.response(len(a),h,p,True)):
            with self.assertRaises(ValueError):gfs.get_gfs_forecast(forecast_hours=2)

if __name__=='__main__':unittest.main()
