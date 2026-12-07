"""Carga el candidato CNN + Ridge usando los mismos artefactos de su submission."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from modelo_downscaling import Predictor

def features(X,times):
    dates=pd.to_datetime(times,format='%Y%m%d%H');pos={v:i for i,v in enumerate(dates)}
    means=X.mean(axis=(1,2));lag=[]
    for delay in [1,2]:lag.append(means[[pos.get(v-pd.Timedelta(hours=delay),i) for i,v in enumerate(dates)]])
    hour=dates.hour.to_numpy();day=dates.dayofyear.to_numpy()
    calendar=np.stack([np.sin(2*np.pi*hour/24),np.cos(2*np.pi*hour/24),np.sin(2*np.pi*day/366),np.cos(2*np.pi*day/366)],axis=1)
    return np.concatenate([X.reshape(len(X),-1),*lag,calendar],axis=1).astype(np.float32)

class PredictorEnsemble:
    def __init__(self,models):
        models=Path(models)
        self.cnn=Predictor(models)
        self.config=json.loads((models/'ensemble.json').read_text(encoding='utf-8'))
        self.w=float(self.config['ridge_weight'])
        if not 0<=self.w<=1:raise ValueError('Peso de ensamble inválido')
        with np.load(models/'modelo_ridge.npz',allow_pickle=False) as d:self.p={k:d[k] for k in d.files}

    def predecir(self,X,times):
        X=np.asarray(X,dtype=np.float32)
        cnn=self.cnn.predecir(X,times)
        h=np.array([int(str(t)[-2:]) for t in times])
        p=self.p
        ridge=((features(X,times)-p['mu'])/p['sd'])@p['weights']+p['ymean']
        ridge=ridge.reshape(len(X),70,35,4)+p['climate'][h]
        ridge[...,0]=np.clip(ridge[...,0],0,100)
        return (1-self.w)*cnn+self.w*ridge
