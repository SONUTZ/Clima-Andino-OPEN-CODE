ENSEMBLE_RUNTIME = '"""Carga el candidato CNN + Ridge usando los mismos artefactos de su submission."""\nfrom pathlib import Path\nimport json\nimport numpy as np\nimport pandas as pd\nfrom modelo_downscaling import Predictor\n\ndef features(X,times):\n    dates=pd.to_datetime(times,format=\'%Y%m%d%H\');pos={v:i for i,v in enumerate(dates)}\n    means=X.mean(axis=(1,2));lag=[]\n    for delay in [1,2]:lag.append(means[[pos.get(v-pd.Timedelta(hours=delay),i) for i,v in enumerate(dates)]])\n    hour=dates.hour.to_numpy();day=dates.dayofyear.to_numpy()\n    calendar=np.stack([np.sin(2*np.pi*hour/24),np.cos(2*np.pi*hour/24),np.sin(2*np.pi*day/366),np.cos(2*np.pi*day/366)],axis=1)\n    return np.concatenate([X.reshape(len(X),-1),*lag,calendar],axis=1).astype(np.float32)\n\nclass PredictorEnsemble:\n    def __init__(self,models):\n        models=Path(models)\n        self.cnn=Predictor(models)\n        self.config=json.loads((models/\'ensemble.json\').read_text(encoding=\'utf-8\'))\n        self.w=float(self.config[\'ridge_weight\'])\n        if not 0<=self.w<=1:raise ValueError(\'Peso de ensamble inválido\')\n        with np.load(models/\'modelo_ridge.npz\',allow_pickle=False) as d:self.p={k:d[k] for k in d.files}\n\n    def predecir(self,X,times):\n        X=np.asarray(X,dtype=np.float32)\n        cnn=self.cnn.predecir(X,times)\n        h=np.array([int(str(t)[-2:]) for t in times])\n        p=self.p\n        ridge=((features(X,times)-p[\'mu\'])/p[\'sd\'])@p[\'weights\']+p[\'ymean\']\n        ridge=ridge.reshape(len(X),70,35,4)+p[\'climate\'][h]\n        ridge[...,0]=np.clip(ridge[...,0],0,100)\n        return (1-self.w)*cnn+self.w*ridge\n'
"""Compara mezclas con el mismo periodo; selección exploratoria, no test independiente."""
from pathlib import Path
import sys,json,hashlib,time
import numpy as np
import pandas as pd
import torch
import glob

def find(name):
    hits=glob.glob('/kaggle/input/**/'+name,recursive=True)+glob.glob('data/'+name)+glob.glob('../data/'+name)
    if not hits:raise FileNotFoundError(name)
    return Path(hits[0]).resolve()

DATA=find('train.npz').parent
ROOT=Path('/kaggle/working') if Path('/kaggle/working').is_dir() else DATA.parent
OUT=ROOT/'outputs/experimento_ridge'
sys.path.insert(0,str(ROOT/'app'))
from modelo_downscaling import Predictor
torch.set_num_threads(4)
model=Predictor(ROOT/'models')
tr=np.load(DATA/'train.npz');t=tr['times'].astype(str);mask=t>='2024061600'
start=max(0,int(np.flatnonzero(mask)[0])-2)
cnn=model.predecir(tr['X'][start:],t[start:])[mask[start:]]
with np.load(OUT/'validacion_ridge.npz') as d:ridge=d['pred'];assert np.array_equal(d['times'],t[mask])
y=tr['Y'][mask];h=np.array([int(v[-2:]) for v in t[mask]])
ref=np.sqrt(((y-model.p['clim'][h])**2).mean(axis=(0,1,2)))
results=[]
for w in [0.,.25,.5,.75,1.]:
    pred=(1-w)*cnn+w*ridge
    rmse=np.sqrt(((pred-y)**2).mean(axis=(0,1,2)))
    row={'ridge_weight':w,'score':float(1-(rmse/ref).mean()),**{f'rmse_{v}':float(rmse[k]) for k,v in enumerate(['RH','T','U','V'])}}
    results.append(row);print(json.dumps(row),flush=True)
pd.DataFrame(results).to_csv(OUT/'comparacion_ensemble.csv',index=False)
best=max(results,key=lambda r:r['score']);w=best['ridge_weight']
assert best['score']>results[0]['score']+1e-5,'No hay mejora suficiente para generar candidato.'
# La comparación final se usa para elegir mezcla: se reporta como selección exploratoria.
te=np.load(DATA/'test.npz');tt=te['times'].astype(str)
cnn_test=model.predecir(te['X'],tt)
# Reconstruye la rama Ridge desde el artefacto exportado, no desde el CSV redondeado.
def ridge_features(X,times):
    dates=pd.to_datetime(times,format='%Y%m%d%H');pos={v:i for i,v in enumerate(dates)}
    means=X.mean(axis=(1,2));lag=[]
    for delay in [1,2]:lag.append(means[[pos.get(v-pd.Timedelta(hours=delay),i) for i,v in enumerate(dates)]])
    hour=dates.hour.to_numpy();day=dates.dayofyear.to_numpy()
    calendar=np.stack([np.sin(2*np.pi*hour/24),np.cos(2*np.pi*hour/24),np.sin(2*np.pi*day/366),np.cos(2*np.pi*day/366)],axis=1)
    return np.concatenate([X.reshape(len(X),-1),*lag,calendar],axis=1).astype(np.float32)
with np.load(OUT/'modelo_ridge.npz') as d:p={k:d[k] for k in d.files}
rh=((ridge_features(te['X'],tt)-p['mu'])/p['sd'])@p['weights']+p['ymean']
rh=rh.reshape(len(tt),70,35,4)+p['climate'][np.array([int(v[-2:]) for v in tt])]
rh[...,0]=np.clip(rh[...,0],0,100)
pred=(1-w)*cnn_test+w*rh
sample=pd.read_csv(DATA/'sample_submission.csv');parts=sample.id.str.split('_',expand=True)
idx=parts[0].map({v:i for i,v in enumerate(tt)})
assert idx.notna().all()
sub=pd.DataFrame(np.round(pred[idx.to_numpy(),parts[1].astype(int),parts[2].astype(int)],3),columns=['RH','T','U','V'])
sub.insert(0,'id',sample.id)
assert sub.id.equals(sample.id) and sub.id.is_unique and len(sub)==646800
assert np.isfinite(sub.iloc[:,1:]).all().all() and sub.RH.between(0,100).all()
sub.to_csv(OUT/'submission_ensemble.csv',index=False)
config={'ridge_weight':w,'cnn_weight':1-w,'validation':best,
        'baseline_validation':results[0], 'public_score_candidate':None,
        'selection':'Pesos elegidos en validación junio 16-30; mejora exploratoria, no evaluación independiente.',
        'training':'Ambas ramas entrenadas solo con horas anteriores a junio 16; alpha Ridge seleccionado en junio 1-15.',
        'submission_sha256':hashlib.sha256((OUT/'submission_ensemble.csv').read_bytes()).hexdigest(),
        'cnn_sha256':hashlib.sha256((ROOT/'models/modelo.pt').read_bytes()).hexdigest(),
        'ridge_sha256':hashlib.sha256((OUT/'modelo_ridge.npz').read_bytes()).hexdigest()}
(OUT/'ensemble.json').write_text(json.dumps(config,indent=2,ensure_ascii=False),encoding='utf-8')
print('CANDIDATO_GENERADO',json.dumps(config,ensure_ascii=False),flush=True)

import shutil
package=ROOT/'models/candidato_ensemble';package.mkdir(parents=True,exist_ok=True)
for name in ['modelo.pt','preprocesamiento.npz']:
    shutil.copy2(ROOT/'models'/name,package/name)
for name in ['modelo_ridge.npz','ensemble.json']:
    shutil.copy2(OUT/name,package/name)
(ROOT/'app/modelo_ensemble.py').write_text(ENSEMBLE_RUNTIME,encoding='utf-8')
namespace={'__file__':str(ROOT/'app/modelo_ensemble.py')}
exec(compile(ENSEMBLE_RUNTIME,'modelo_ensemble.py','exec'),namespace)
loaded=namespace['PredictorEnsemble'](package).predecir(te['X'],tt)
assert np.array_equal(loaded,pred),'La recarga no coincide con el candidato'
loaded_values=np.round(loaded[idx.to_numpy(),parts[1].astype(int),parts[2].astype(int)],3)
assert np.array_equal(loaded_values,sub[['RH','T','U','V']].to_numpy())
shutil.copy2(OUT/'submission_ensemble.csv',ROOT/'submission_mejorado.csv')
if ROOT==Path('/kaggle/working'):
    shutil.copy2(OUT/'submission_ensemble.csv',ROOT/'submission.csv')
print('Candidato final:',ROOT/'submission_mejorado.csv')
print('Recarga de las dos ramas verificada en las 792 horas de prueba.')
