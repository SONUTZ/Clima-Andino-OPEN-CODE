"""GFS -> checkpoint de Kaggle -> mapas y candidatos de helada. Sin reentrenar."""
import argparse
import hashlib
import json
import logging
from datetime import datetime,timedelta,timezone
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from gfs_forecast import get_gfs_forecast
from modelo_activo import cargar_modelo, identidad_modelo

APP=Path(__file__).resolve().parent
RAIZ=APP.parent
LIMA=timezone(timedelta(hours=-5))
LIMITACION='Pronóstico experimental; temperatura del aire a 2 m. No equivale a daño en cultivo ni reemplaza avisos oficiales. Modelo entrenado con WRF de febrero-junio de 2024; desempeño en otras estaciones sin validar.'

def cargar_static(path=None):
    """El relieve y las coordenadas forman parte del preprocesamiento exportado."""
    if path is None:
        identity=identidad_modelo()
        path=RAIZ/'models'/identity['package']/'preprocesamiento.npz'
    with np.load(path,allow_pickle=False) as d:
        return {k:d[k] for k in ['dem','wrf_lats','wrf_lons']}

def a_hora_lima(t_utc):
    return datetime.strptime(str(t_utc),'%Y%m%d%H').replace(tzinfo=timezone.utc).astimezone(LIMA).strftime('%Y-%m-%d %H:00 -05:00')

def predecir(X,times,models=None):
    """Entradas físicas (N,17,13,4), fila 0 norte. Salida (N,70,35,4), fila 0 sur."""
    return cargar_modelo(models).predecir(X,times)

def alerta_heladas(Y,times,umbral_c=0.):
    if Y.shape!=(len(times),70,35,4) or not len(times) or not np.isfinite(Y).all():
        raise ValueError('Salida vacía o inválida para generar alertas.')
    if not np.isfinite(umbral_c):raise ValueError('El umbral debe ser finito.')
    T=Y[...,1]-273.15
    return T.min(axis=0),np.asarray(times)[T.argmin(axis=0)],T.min(axis=0)<umbral_c

def seleccionar_horas(times,inicio,horas):
    expected=pd.date_range(inicio,periods=horas,freq='h')
    requested=expected.strftime('%Y%m%d%H').to_numpy()
    if not set(requested)<=set(times):raise ValueError('El GFS no cubre todas las horas solicitadas; no se emite un reporte parcial.')
    return np.isin(times,requested)

def validar_grilla(static,prepro):
    for k in ['wrf_lats','wrf_lons','dem']:
        if static[k].shape!=prepro[k].shape or not np.allclose(static[k],prepro[k],atol=1e-5,rtol=0):
            raise ValueError('La grilla/relieve no coincide con el checkpoint: '+k)

def guardar_mapa(tmin,helada,static,titulo,ruta):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch
    lats,lons=static['wrf_lats'],static['wrf_lons']
    fig,ax=plt.subplots(1,2,figsize=(11,7),layout='constrained')
    im=ax[0].pcolormesh(lons,lats,tmin,shading='nearest',cmap='coolwarm')
    fig.colorbar(im,ax=ax[0],shrink=.7,label='°C')
    ax[0].set_title('Temperatura mínima prevista')
    ax[1].pcolormesh(lons,lats,static['dem'],shading='nearest',cmap='gray')
    ax[1].pcolormesh(lons,lats,np.ma.masked_where(~helada,np.ones_like(tmin)),
                     shading='nearest',cmap=matplotlib.colors.ListedColormap(['#298dec']),vmin=0,vmax=1,alpha=.65)
    ax[1].legend(handles=[Patch(color='#298dec',label='Bajo el umbral')],loc='lower left')
    ax[1].set_title('Celdas candidatas sobre el relieve')
    for a in ax:a.set(xlabel='Longitud',ylabel='Latitud',aspect='equal')
    fig.suptitle(titulo,fontsize=11)
    fig.savefig(ruta,dpi=140);plt.close(fig)

def generar_producto(X,times,static,models,salida,inicio,horas,origen,umbral=0.):
    identity=identidad_modelo(models)
    predictor=cargar_modelo(models);validar_grilla(static,predictor.cnn.p)
    # Construir contexto con TODO el GFS antes de seleccionar el horizonte futuro.
    Y=predictor.predecir(X,times)
    selected=seleccionar_horas(times,inicio,horas)
    Y=Y[selected];t=np.asarray(times)[selected]
    tmin,hora_min,helada=alerta_heladas(Y,t,umbral)
    salida=Path(salida);salida.mkdir(parents=True,exist_ok=True)
    lat,lon=np.meshgrid(static['wrf_lats'],static['wrf_lons'],indexing='ij')
    row,col=np.indices(tmin.shape)
    table=pd.DataFrame({'fila':row.ravel(),'columna':col.ravel(),'latitud':lat.ravel(),
        'longitud':lon.ravel(),'elevacion_m':static['dem'].ravel(),'temperatura_min_c':tmin.ravel(),
        'hora_min_utc':hora_min.ravel(),'hora_min_lima':[a_hora_lima(h) for h in hora_min.ravel()],
        'candidato_helada':helada.ravel()})
    table.to_csv(salida/'celdas.csv',index=False)
    np.savez_compressed(salida/'pronostico_3km.npz',Y=Y,times=t,wrf_lats=static['wrf_lats'],wrf_lons=static['wrf_lons'])
    i,j=np.unravel_index(tmin.argmin(),tmin.shape)
    summary={'origen':origen,'generado_utc':datetime.now(timezone.utc).isoformat(),
        'desde_utc':str(t[0]),'hasta_utc':str(t[-1]),'desde_lima':a_hora_lima(t[0]),'hasta_lima':a_hora_lima(t[-1]),
        'horas':len(t),'umbral_c':umbral,'celdas':2450,'celdas_candidatas':int(helada.sum()),
        'porcentaje_celdas_candidatas':float(helada.mean()*100),'temperatura_min_c':float(tmin[i,j]),
        'punto_mas_frio':{'latitud':float(lat[i,j]),'longitud':float(lon[i,j]),'hora_lima':a_hora_lima(hora_min[i,j])},
        'rh_min':float(Y[...,0].min()),'rh_max':float(Y[...,0].max()),
        'modelo_sha256':identity['artifacts_sha256']['modelo.pt'],
        'preprocesamiento_sha256':identity['artifacts_sha256']['preprocesamiento.npz'],
        'modelo_id':identity['model_id'],'modelo_familia':identity['family'],
        'artefactos_sha256':identity['artifacts_sha256'],'pesos_ensemble':identity['weights'],
        'score_publico':identity['public_score'],'fuente_score':identity['score_source'],
        'limitacion':LIMITACION}
    (salida/'resumen.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding='utf-8')
    titulo=f"{'DEMO HISTÓRICA' if origen=='demo_historica' else 'GFS + CNN + Ridge'} | {a_hora_lima(t[0])[:16]} a {a_hora_lima(t[-1])[:16]} (Lima)\nUmbral < {umbral:g} °C · pronóstico experimental"
    guardar_mapa(tmin,helada,static,titulo,salida/'alerta_heladas.png')
    print(json.dumps(summary,indent=2,ensure_ascii=False))
    return summary

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--static',type=Path,default=None,help='Relieve alternativo; por defecto usa el del modelo.')
    ap.add_argument('--models',type=Path,default=RAIZ/'models/candidato_ensemble')
    ap.add_argument('--salida',type=Path,default=APP/'salidas/actual')
    ap.add_argument('--horas',type=int,default=24)
    ap.add_argument('--umbral',type=float,default=0.)
    ap.add_argument('--entrada',type=Path,help='NPZ offline con X y times; se rotula demo histórica.')
    a=ap.parse_args()
    if not 1<=a.horas<=383:ap.error('horas debe estar entre 1 y 383')
    torch.set_num_threads(min(4,__import__('os').cpu_count() or 1))
    logging.basicConfig(level=logging.INFO,format='%(levelname)s: %(message)s')
    static=cargar_static(a.static)
    if a.entrada:
        with np.load(a.entrada,allow_pickle=False) as d:X,t=d['X'],d['times']
        # Limitar solo el contexto de la demo; la descarga real conserva sus dos horas previas.
        X,t=X[:a.horas],t[:a.horas]
        inicio=pd.to_datetime(str(t[0]),format='%Y%m%d%H',utc=True);origen='demo_historica'
    else:
        inicio=pd.Timestamp.now(tz='UTC').floor('h')+pd.Timedelta(hours=1)
        X,t=get_gfs_forecast(forecast_hours=a.horas+1,cache_path=APP/'gfs_cache.npz')
        origen='open_meteo_gfs_global'
    generar_producto(X,t,static,a.models,a.salida,inicio,a.horas,origen,a.umbral)

if __name__=='__main__':main()
