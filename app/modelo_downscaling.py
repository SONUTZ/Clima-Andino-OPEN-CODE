"""Inferencia del baseline; utiliza exactamente los artefactos del notebook."""
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from torch import nn
import torch.nn.functional as F


def ventanas(X, times):
    X = np.asarray(X, dtype=np.float32)
    ts = pd.to_datetime(np.asarray(times).astype(str), format='%Y%m%d%H')
    if X.shape != (len(ts), 17, 13, 4) or not len(ts) or not np.isfinite(X).all():
        raise ValueError('Se requieren entradas finitas (N,17,13,4), con N > 0.')
    if not ts.is_unique or not ts.is_monotonic_increasing:
        raise ValueError('Las horas deben ser únicas y estar ordenadas.')
    pos = {t:i for i,t in enumerate(ts)}
    return np.stack([np.stack([X[pos.get(t-pd.Timedelta(hours=lag),i)]
                    for lag in [2,1,0]]) for i,t in enumerate(ts)])


class Net(nn.Module):
    def __init__(self, grid, dem, w=64):
        super().__init__()
        self.register_buffer('grid', torch.as_tensor(grid), persistent=False)
        self.register_buffer('dem', torch.as_tensor(dem), persistent=False)
        self.enc=nn.Sequential(nn.Conv2d(14,w,3,padding=1),nn.GELU(),nn.Conv2d(w,w,3,padding=1),nn.GELU())
        self.static=nn.Parameter(torch.zeros(1,8,70,35))
        self.dec=nn.Sequential(nn.Conv2d(w+9,w,3,padding=1),nn.GELU(),nn.Conv2d(w,w,3,padding=1),nn.GELU(),nn.Conv2d(w,4,1))

    def forward(self,x,h):
        b=x.shape[0]
        x=x.permute(0,1,4,2,3).reshape(b,12,17,13)
        ang=2*np.pi*h/24
        hh=torch.stack([torch.sin(ang),torch.cos(ang)],1)[...,None,None].expand(b,2,17,13)
        f=self.enc(torch.cat([x,hh],1))
        f=F.grid_sample(f,self.grid.expand(b,-1,-1,-1),align_corners=True)
        f=torch.cat([f,self.dem.expand(b,-1,-1,-1),self.static.expand(b,-1,-1,-1)],1)
        return self.dec(f).permute(0,2,3,1)


class Predictor:
    def __init__(self, models=None):
        models=Path(models) if models else Path(__file__).resolve().parent.parent/'models'
        with np.load(models/'preprocesamiento.npz',allow_pickle=False) as d:
            self.p={k:d[k] for k in d.files}
        self.model=Net(self.p['grid'],self.p['dem_normalizado'])
        self.model.load_state_dict(torch.load(models/'modelo.pt',map_location='cpu',weights_only=True))
        self.model.eval()

    def predecir(self,X,times,batch_size=64,clip_rh=True):
        if not isinstance(batch_size,int) or batch_size<1: raise ValueError('batch_size debe ser positivo.')
        W=ventanas(X,times)
        hours=np.array([int(str(t)[-2:]) for t in times])
        out=[]
        with torch.inference_mode():
            for s in range(0,len(W),batch_size):
                x=torch.as_tensor((W[s:s+batch_size]-self.p['mu_x'])/self.p['sd_x'],dtype=torch.float32)
                h=torch.as_tensor(hours[s:s+batch_size],dtype=torch.float32)
                anom=self.model(x,h).numpy()
                out.append(self.p['clim'][hours[s:s+batch_size]]+anom*self.p['anom_sd'])
        result = np.concatenate(out)
        if clip_rh:
            result[...,0] = np.clip(result[...,0],0,100)
        return result
