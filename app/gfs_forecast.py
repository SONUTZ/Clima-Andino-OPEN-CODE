"""GFS público para el producto; nunca se usa para entrenar o enviar a Kaggle."""
import json
import logging
import os
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
import numpy as np
import requests

API='https://api.open-meteo.com/v1/forecast'
API_HIST='https://historical-forecast-api.open-meteo.com/v1/forecast'
HOURLY='temperature_2m,relative_humidity_2m,wind_speed_10m,wind_direction_10m'
LATS=np.round(np.arange(-7.25,-11.25001,-.25),2)
LONS=np.round(np.arange(-79.,-75.99999,.25),2)
VARS=['RH','T','U','V']

def _fetch_chunk(lats,lons,past_hours,forecast_hours,start_date=None,end_date=None,retries=3):
    params={'latitude':','.join(map(str,lats)),'longitude':','.join(map(str,lons)),
            'hourly':HOURLY,'models':'gfs_global','wind_speed_unit':'ms',
            'temperature_unit':'celsius','timezone':'GMT'}
    if start_date:
        params.update(start_date=start_date,end_date=end_date or start_date)
    else:
        params.update(past_hours=past_hours,forecast_hours=forecast_hours)
    for attempt in range(retries):
        try:
            r=requests.get(API_HIST if start_date else API,params=params,timeout=60)
            if r.status_code==429 or r.status_code>=500:
                if attempt+1<retries:
                    time.sleep(min(30,5*(attempt+1)));continue
            r.raise_for_status()
            js=r.json()
            if isinstance(js,dict) and js.get('error'):raise ValueError(js.get('reason','Error API'))
            return js if isinstance(js,list) else [js]
        except (requests.Timeout,requests.ConnectionError):
            if attempt+1==retries:raise
            time.sleep(2*(attempt+1))
    raise RuntimeError('No se pudo obtener el GFS.')

def _valid_arrays(X,times):
    import pandas as pd
    ts=pd.to_datetime(times,format='%Y%m%d%H')
    if X.shape!=(len(times),17,13,4) or not len(times) or not np.isfinite(X).all():
        raise ValueError('GFS vacío, no finito o con dimensiones incorrectas.')
    if not ts.is_unique or not ts.is_monotonic_increasing:
        raise ValueError('Horas GFS desordenadas o duplicadas.')

def get_gfs_forecast(forecast_hours=48,past_hours=2,start_date=None,end_date=None,
                     chunk=50,cache_path=None,cache_max_age_h=1.):
    if not 1<=forecast_hours<=384 or past_hours<2 or not 1<=chunk<=50:
        raise ValueError('Horizonte 1..384, pasado >=2 y chunk 1..50 requeridos.')
    if end_date and not start_date:raise ValueError('end_date requiere start_date.')
    signature=json.dumps({'version':2,'model':'gfs_global','hours':forecast_hours,
                          'past':past_hours,'lats':LATS.tolist(),'lons':LONS.tolist()},sort_keys=True)
    now=datetime.now(timezone.utc).replace(minute=0,second=0,microsecond=0)
    if cache_path and not start_date and Path(cache_path).exists():
        try:
            age=(time.time()-Path(cache_path).stat().st_mtime)/3600
            with np.load(cache_path,allow_pickle=False) as d:
                X,t=d['X'],d['times']
                valid_signature=str(d['signature'])==signature
            _valid_arrays(X,t)
            # Una caché fresca puede haber cruzado la hora: verificar cobertura también.
            needed=[(now+timedelta(hours=h)).strftime('%Y%m%d%H') for h in range(-past_hours,forecast_hours)]
            if valid_signature and 0<=age<cache_max_age_h and set(needed)<=set(t):
                logging.info('GFS desde caché %s',cache_path);return X,t
        except (OSError,ValueError,KeyError):
            logging.warning('Caché inválida; se descargará nuevamente.')
    pts=[(a,b) for a in LATS for b in LONS]
    series=[];times=None
    for i in range(0,len(pts),chunk):
        sub=pts[i:i+chunk]
        logging.info('Descargando puntos %s..%s de 221',i+1,i+len(sub))
        js=_fetch_chunk([a for a,b in sub],[b for a,b in sub],past_hours,forecast_hours,start_date,end_date)
        if len(js)!=len(sub):raise ValueError('La API devolvió un número incompleto de puntos.')
        for j in js:
            h=j['hourly'];u=j['hourly_units']
            if j.get('utc_offset_seconds')!=0:raise ValueError('La API no devolvió UTC.')
            if u['temperature_2m']!='°C' or u['wind_speed_10m']!='m/s' or u['relative_humidity_2m']!='%':
                raise ValueError('Unidades inesperadas en Open-Meteo.')
            if times is None:times=h['time']
            if h['time']!=times:raise ValueError('Puntos GFS con horas no alineadas.')
            ws=np.array(h['wind_speed_10m'],dtype=float)
            wd=np.deg2rad(np.array(h['wind_direction_10m'],dtype=float))
            series.append(np.stack([np.array(h['relative_humidity_2m'],dtype=float),
                np.array(h['temperature_2m'],dtype=float)+273.15,-ws*np.sin(wd),-ws*np.cos(wd)],axis=-1))
    X=np.stack(series,axis=1).reshape(-1,17,13,4).astype(np.float32)
    t=np.array([s.replace('-','').replace('T','')[:10] for s in times])
    ok=np.isfinite(X).all(axis=(1,2,3))
    if not ok.all():logging.warning('Se descartaron %s horas incompletas.',int((~ok).sum()))
    X,t=X[ok],t[ok];_valid_arrays(X,t)
    if cache_path and not start_date:
        path=Path(cache_path);path.parent.mkdir(parents=True,exist_ok=True)
        temp=path.with_suffix('.tmp')
        with temp.open('wb') as f:np.savez_compressed(f,X=X,times=t,signature=np.array(signature))
        os.replace(temp,path)
    return X,t

def make_windows(X,times,k=3):
    """Misma política que entrenamiento: búsqueda por hora; si falta, se repite t."""
    if k!=3:raise ValueError('El checkpoint requiere exactamente tres horas.')
    from modelo_downscaling import ventanas
    return ventanas(X,times),times
