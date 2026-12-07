import unittest
import numpy as np
import pandas as pd
from evaluar_alertas import counts,metrics,daily_minima,error_stats

class EvaluacionTests(unittest.TestCase):
    def test_confusion_y_denominadores(self):
        c=counts([True,True,False,False],[True,False,True,False])
        self.assertEqual(c,dict(TP=1,FP=1,FN=1,TN=1))
        m=metrics(c)
        for k in ['precision','sensibilidad','f1','tasa_falsos_positivos','fraccion_alertas_falsas']:
            self.assertEqual(m[k],.5)
        self.assertEqual(m['N'],4)
        with self.assertRaises(ValueError):counts([True],[True,False])

    def test_sin_eventos_no_inventa_precision(self):
        m=metrics(counts([False]*3,[False]*3))
        self.assertIsNone(m['precision']);self.assertIsNone(m['sensibilidad']);self.assertIsNone(m['f1'])
        self.assertEqual(m['tasa_falsos_positivos'],0)

    def test_umbral_estricto(self):
        temp=np.array([-1.,0.,1.])
        c=counts(temp<0,np.array([-1.,-1.,1.])<0)
        self.assertEqual(c,dict(TP=1,FP=0,FN=1,TN=1))

    def test_dias_completos_peru_y_huecos(self):
        t=pd.date_range('2024-01-01T05:00Z',periods=48,freq='h').strftime('%Y%m%d%H').to_numpy()
        x=np.arange(48).reshape(48,1,1)
        result,days,excluded=daily_minima({'WRF':x,'modelo':x+1},t)
        self.assertEqual(days,['2024-01-01','2024-01-02']);self.assertFalse(excluded)
        np.testing.assert_array_equal(result['WRF'][:,0,0],[0,24])
        np.testing.assert_array_equal(result['modelo'][:,0,0],[1,25])
        keep=np.arange(48)!=25
        result,days,excluded=daily_minima({'WRF':x[keep]},t[keep])
        self.assertEqual(days,['2024-01-01']);self.assertEqual(excluded[0]['horas_disponibles'],23)

    def test_error_condicionado_por_referencia(self):
        ref=np.array([-1,0,5]);pred=np.array([1,2,10])
        self.assertEqual(error_stats(pred,ref,np.abs(ref)<=2),dict(N=2,mae_c=2,rmse_c=2,sesgo_c=2))
        empty=error_stats(pred,ref,np.zeros(3,bool))
        self.assertEqual(empty['N'],0);self.assertIsNone(empty['rmse_c'])

if __name__=='__main__':unittest.main()
