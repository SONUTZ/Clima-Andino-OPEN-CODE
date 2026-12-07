"""Experimento reproducible con datos oficiales; nunca escribe el envío vigente."""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','4')
from pathlib import Path
import glob,json,time,hashlib
import numpy as np
import pandas as pd

def find(name):
    hits=glob.glob('/kaggle/input/**/'+name,recursive=True)+glob.glob('data/'+name)+glob.glob('../data/'+name)
    if not hits:raise FileNotFoundError(name)
    return Path(hits[0]).resolve()

DATA=find('train.npz').parent
ROOT=Path('/kaggle/working') if Path('/kaggle/working').is_dir() else DATA.parent
OUT=ROOT/'outputs/experimento_ridge';OUT.mkdir(parents=True,exist_ok=True)
started=time.time()
d=np.load(DATA/'train.npz');X,Y,t=d['X'],d['Y'],d['times'].astype(str)
test=np.load(DATA/'test.npz');Xt,tt=test['X'],test['times'].astype(str)
VARS=['RH','T','U','V']

def features(X,t):
    dates=pd.to_datetime(t,format='%Y%m%d%H')
    pos={v:i for i,v in enumerate(dates)}
    means=X.mean(axis=(1,2))
    lag=[]
    for h in [1,2]:
        idx=[pos.get(v-pd.Timedelta(hours=h),i) for i,v in enumerate(dates)]
        lag.append(means[idx])
    hour=dates.hour.to_numpy();day=dates.dayofyear.to_numpy()
    calendar=np.stack([np.sin(2*np.pi*hour/24),np.cos(2*np.pi*hour/24),
                       np.sin(2*np.pi*day/366),np.cos(2*np.pi*day/366)],axis=1)
    return np.concatenate([X.reshape(len(X),-1),*lag,calendar],axis=1).astype(np.float32)

F=features(X,t);Ft=features(Xt,tt)
hours=np.array([int(v[-2:]) for v in t])
ht=np.array([int(v[-2:]) for v in tt])

def fit_basis(mask):
    climate=np.stack([Y[mask & (hours==h)].mean(axis=0) for h in range(24)])
    mu=F[mask].mean(axis=0);sd=np.maximum(F[mask].std(axis=0),1e-5)
    x=(F[mask]-mu)/sd
    y=(Y[mask]-climate[hours[mask]]).reshape(mask.sum(),-1)
    ymean=y.mean(axis=0);y=y-ymean
    eig,Q=np.linalg.eigh((x.T@x).astype(np.float64))
    eig=np.maximum(eig,0).astype(np.float32);Q=Q.astype(np.float32)
    cross=Q.T@(x.T@y)
    return dict(climate=climate,mu=mu,sd=sd,Q=Q,eig=eig,cross=cross,ymean=ymean)

def predict(b,F,h,alpha):
    z=((F-b['mu'])/b['sd'])@b['Q']
    y=z@(b['cross']/(b['eig'][:,None]+alpha))+b['ymean']
    y=y.reshape(len(F),70,35,4)+b['climate'][h]
    y[...,0]=np.clip(y[...,0],0,100)
    return y

def score(pred,truth,ref):
    rmse=np.sqrt(((pred-truth)**2).mean(axis=(0,1,2)))
    return float(1-(rmse/ref).mean()),rmse

alphas=[10.,100.,1000.,10000.,100000.]
results=[]
for fold,cut,end in [('interna','2024060100','2024061600'),('externa','2024061600','2024070100')]:
    train=t<cut;val=(t>=cut)&(t<end)
    b=fit_basis(train)
    ref=np.sqrt(((Y[val]-b['climate'][hours[val]])**2).mean(axis=(0,1,2)))
    for alpha in alphas:
        pred=predict(b,F[val],hours[val],alpha)
        s,rmse=score(pred,Y[val],ref)
        row={'fold':fold,'alpha':alpha,'score':s,'train_hours':int(train.sum()),'validation_hours':int(val.sum()),
             **{f'rmse_{v}':float(rmse[k]) for k,v in enumerate(VARS)}}
        results.append(row)
        pd.DataFrame(results).to_csv(OUT/'comparaciones.csv',index=False)
        print(json.dumps(row),flush=True)
    if fold=='interna':
        selected=max([r for r in results if r['fold']=='interna'],key=lambda r:r['score'])['alpha']
        print('Alpha elegido SOLO con validación interna:',selected,flush=True)

# Se informa el resultado externo del alpha elegido en el periodo anterior.
chosen=next(r for r in results if r['fold']=='externa' and r['alpha']==selected)
outer_pred=predict(b,F[val],hours[val],selected)
np.savez_compressed(OUT/'validacion_ridge.npz',pred=outer_pred,times=t[val])
test_pred=predict(b,Ft,ht,selected)
weights=b['Q']@(b['cross']/(b['eig'][:,None]+selected))
np.savez_compressed(OUT/'modelo_ridge.npz',weights=weights,mu=b['mu'],sd=b['sd'],
                    climate=b['climate'],ymean=b['ymean'],alpha=np.array(selected))
sample=pd.read_csv(DATA/'sample_submission.csv');parts=sample.id.str.split('_',expand=True)
positions={v:i for i,v in enumerate(tt)}
idx=parts[0].map(positions)
assert idx.notna().all()
r=parts[1].astype(int).to_numpy();c=parts[2].astype(int).to_numpy()
sub=pd.DataFrame(np.round(test_pred[idx.to_numpy(),r,c],3),columns=VARS)
sub.insert(0,'id',sample.id)
assert len(sub)==646800 and sub.id.equals(sample.id) and np.isfinite(sub[VARS]).all().all()
assert sub.RH.between(0,100).all()
sub.to_csv(OUT/'submission_ridge.csv',index=False)
metadata={'method':'Ridge multisalida sobre GFS actual, medias de dos horas previas y ciclos calendario; residuo de climatología por hora',
    'selection':'Alpha elegido en junio 1-15, evaluado después en junio 16-30; sin etiquetas de test',
    'selected_alpha':selected,'validation':chosen,'seconds':time.time()-started,
    'baseline_local':0.33779293298721313,'public_score_new':None,
    'numpy':np.__version__,'pandas':pd.__version__,
    'data_sha256':{n:hashlib.sha256((DATA/n).read_bytes()).hexdigest() for n in ['train.npz','test.npz','static.npz','sample_submission.csv']}}
(OUT/'metricas.json').write_text(json.dumps(metadata,indent=2,ensure_ascii=False),encoding='utf-8')
print('EXPERIMENTO_TERMINADO',json.dumps(metadata,ensure_ascii=False),flush=True)
