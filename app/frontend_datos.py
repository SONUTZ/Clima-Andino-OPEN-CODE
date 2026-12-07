"""Datos y exportaciones de la interfaz; no cambia ni entrena modelos."""
from io import BytesIO
from urllib.parse import quote
from datetime import datetime,timezone
import re,hashlib
import numpy as np
import pandas as pd

FRANJAS=['Sur del dominio','Centro del dominio','Norte del dominio']
INTENSIDADES=['Bajo -5 °C','De -5 a -2 °C','De -2 a 0 °C','Sin descenso bajo 0 °C']

def validar_cubo(Y,t,lats,lons):
    Y=np.asarray(Y);t=np.asarray(t).astype(str)
    dates=pd.to_datetime(t,format='%Y%m%d%H',utc=True,errors='raise')
    if Y.shape!=(len(t),70,35,4) or not 1<=len(t)<=384:raise ValueError('Se requiere un cubo de 1–384 instantes y 70 × 35 × 4 variables.')
    if not dates.is_unique or not dates.is_monotonic_increasing:raise ValueError('Las fechas deben ser únicas y estar ordenadas.')
    if not np.isfinite(Y).all() or not np.isfinite(lats).all() or not np.isfinite(lons).all():raise ValueError('Hay datos faltantes o no finitos.')
    if np.shape(lats)!=(70,) or np.shape(lons)!=(35,) or not (np.diff(lats)>0).all() or not (np.diff(lons)>0).all():raise ValueError('La grilla debe estar orientada sur → norte y oeste → este.')
    if ((Y[...,0]<0)|(Y[...,0]>100)).any():raise ValueError('La humedad debe estar entre 0 y 100 %.')
    if ((Y[...,1]<150)|(Y[...,1]>350)).any():raise ValueError('La temperatura debe estar en Kelvin y entre 150 y 350 K.')
    if (np.abs(Y[...,2:])>200).any():raise ValueError('Revisa el viento en m/s; excede el rango admitido.')
    return Y,t

def importar_csv(content,static,nombre='CSV importado',score=None):
    if len(content)>50*1024*1024:raise ValueError('El CSV supera el máximo de 50 MB.')
    # El límite impide leer una tabla arbitrariamente grande antes de validar las claves.
    frame=pd.read_csv(BytesIO(content),encoding='utf-8-sig',nrows=384*2450+1)
    required=['id','RH','T','U','V']
    if not set(required)<=set(frame):raise ValueError('Formato requerido: id,RH,T,U,V. El id debe ser YYYYMMDDHH_fila_columna.')
    if frame.empty or len(frame)>384*2450:raise ValueError('El archivo está vacío o excede 384 instantes.')
    ids=frame['id'].astype(str).str.extract(r'^(\d{10})_(\d{1,2})_(\d{1,2})$')
    if ids.isna().any().any():raise ValueError('Hay identificadores inválidos. Usa YYYYMMDDHH_fila_columna.')
    times=ids[0];rows=ids[1].astype(int);cols=ids[2].astype(int)
    if not rows.between(0,69).all() or not cols.between(0,34).all():raise ValueError('Las filas deben ser 0–69 y las columnas 0–34.')
    keys=pd.DataFrame({'t':times,'r':rows,'c':cols})
    if keys.duplicated().any():raise ValueError('Hay celdas/fechas duplicadas.')
    t=np.sort(times.unique()).astype(str)
    if len(t)>384 or not (keys.groupby('t').size()==2450).all():raise ValueError('Cada instante debe contener las 2.450 celdas completas.')
    values=frame[['RH','T','U','V']].apply(pd.to_numeric,errors='coerce').to_numpy(dtype=np.float32)
    Y=np.empty((len(t),70,35,4),dtype=np.float32)
    ti=times.map({v:i for i,v in enumerate(t)}).to_numpy()
    Y[ti,rows.to_numpy(),cols.to_numpy()]=values
    validar_cubo(Y,t,static['wrf_lats'],static['wrf_lons'])
    if score is not None and (not np.isfinite(score) or not 0<=score<=1):raise ValueError('El score declarado debe estar entre 0 y 1.')
    report={'origen':'csv_importado','nombre_csv':str(nombre)[:80],'score_declarado':score,
            'csv_sha256':hashlib.sha256(content).hexdigest(),'modelo_verificado':False,
            'generado_utc':datetime.now(timezone.utc).isoformat(),
            'limitacion':'CSV externo: se asume la grilla oficial; no demuestra qué modelo generó las predicciones ni verifica el score declarado.'}
    return {'Y':Y,'t':t,'lats':static['wrf_lats'],'lons':static['wrf_lons'],'dem':static['dem'],'report':report}

def tabla_celdas(Y,t,lats,lons,dem):
    lat,lon=np.meshgrid(lats,lons,indexing='ij');r,c=np.indices((70,35))
    temp=Y[...,1]-273.15;minimum=temp.min(axis=0);idx=temp.argmin(axis=0)
    dates=pd.to_datetime(t,format='%Y%m%d%H',utc=True).tz_convert('America/Lima')
    hours=dates.strftime('%Y-%m-%d %H:%M').to_numpy()
    first=(temp<0).argmax(axis=0);any_cold=(temp<0).any(axis=0)
    thresholds=np.linspace(float(lats.min()),float(lats.max()),4)
    bands=np.minimum(np.searchsorted(thresholds,lat,side='right')-1,2)
    levels=np.select([minimum< -5,minimum< -2,minimum<0],INTENSIDADES[:3],default=INTENSIDADES[3])
    return pd.DataFrame({'celda':[f'F{i:02d}-C{j:02d}' for i,j in zip(r.ravel(),c.ravel())],
        'fila':r.ravel(),'columna':c.ravel(),'latitud':lat.ravel(),'longitud':lon.ravel(),
        'elevacion_m':np.asarray(dem).ravel(),'franja':np.array(FRANJAS)[bands.ravel()],
        'minima_c':minimum.ravel(),'hora_minima_peru':hours[idx.ravel()],
        'instantes_bajo_0':(temp<0).sum(axis=0).ravel(),'primer_descenso_peru':np.where(any_cold.ravel(),hours[first.ravel()],''),
        'humedad_media_pct':Y[...,0].mean(axis=0).ravel(),
        'viento_max_ms':np.hypot(Y[...,2],Y[...,3]).max(axis=0).ravel(),
        'intensidad':levels.ravel(),'alerta':any_cold.ravel()})

def filtrar_celdas(table,franjas,altitud,intensidades):
    return table[table.franja.isin(franjas)&table.elevacion_m.between(*altitud)&table.intensidad.isin(intensidades)].copy()

def estado_fuente(report,t,now=None):
    dates=pd.to_datetime(t,format='%Y%m%d%H',utc=True)
    now=pd.Timestamp(now) if now is not None else pd.Timestamp.now(tz='UTC')
    if now.tzinfo is None:now=now.tz_localize('UTC')
    if report.get('origen')=='demo_historica':return 'DEMO HISTÓRICA'
    if dates[-1]<now:return 'HISTÓRICO / PERIODO FINALIZADO'
    if report.get('origen')=='csv_importado':return 'CSV EXTERNO · MODELO NO VERIFICADO'
    generated=pd.Timestamp(report['generado_utc'])
    if generated.tzinfo is None:generated=generated.tz_localize('UTC')
    if (now-generated).total_seconds()>6*3600:return 'REPORTE DESACTUALIZADO'
    return 'PRONÓSTICO DESCARGADO'

def mensaje_alertas(table,report,t):
    selected=table[table.alerta].sort_values(['minima_c','instantes_bajo_0'],ascending=[True,False])
    dates=pd.to_datetime(t,format='%Y%m%d%H',utc=True).tz_convert('America/Lima')
    lines=['CLIMA ANDINO | OPEN-CODE',estado_fuente(report,t),
           f"Periodo Perú: {dates[0]:%d/%m/%Y %H:%M} a {dates[-1]:%d/%m/%Y %H:%M}",
           f'Celdas seleccionadas bajo 0 °C: {len(selected)}']
    for _,row in selected.head(5).iterrows():
        lines.append(f"{row.celda}: {row.minima_c:.1f} °C, {row.hora_minima_peru}; lat {row.latitud:.4f}, lon {row.longitud:.4f}")
    if len(selected)>5:lines.append('Se muestran las 5 mínimas más bajas. El CSV contiene toda la selección.')
    if report.get('origen')=='csv_importado':lines.append('CSV externo; modelo y score no verificados.')
    lines.append('Señal experimental de temperatura del aire. No prueba daño al cultivo; contrastar con información local y avisos oficiales.')
    return '\n'.join(lines)

def enlace_whatsapp(message,phone=''):
    phone=phone.strip()
    if phone:
        if not re.fullmatch(r'\+?[1-9][0-9 ()-]{7,23}',phone):raise ValueError('Usa un teléfono internacional, solo dígitos y prefijo de país.')
        phone=re.sub(r'\D','',phone)
        if not 8<=len(phone)<=15:raise ValueError('El teléfono internacional debe tener 8–15 dígitos.')
    return 'https://wa.me/'+phone+'?text='+quote(message,safe='')

def exportar_csv(table,report,t):
    result=table.copy()
    result['tipo_reporte']=estado_fuente(report,t)
    dates=pd.to_datetime(t,format='%Y%m%d%H',utc=True).tz_convert('America/Lima')
    result['periodo_desde_peru']=dates[0].isoformat();result['periodo_hasta_peru']=dates[-1].isoformat()
    return result.to_csv(index=False).encode('utf-8-sig')
