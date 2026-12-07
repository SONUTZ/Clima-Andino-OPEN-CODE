"""Evaluación exploratoria de alertas, sin modificar pesos, umbral ni submissions."""
from pathlib import Path
import argparse,hashlib,json,sys
import numpy as np
import pandas as pd

APP=Path(__file__).resolve().parent
ROOT=APP.parent
sys.path.insert(0,str(APP))

def counts(predicted,reference,axis=None):
    p,r=np.asarray(predicted,bool),np.asarray(reference,bool)
    if p.shape!=r.shape:raise ValueError('Las dimensiones no coinciden.')
    return {'TP':np.sum(p&r,axis=axis),'FP':np.sum(p&~r,axis=axis),
            'FN':np.sum(~p&r,axis=axis),'TN':np.sum(~p&~r,axis=axis)}

def metrics(c):
    t,f,n,z=[int(c[k]) for k in ['TP','FP','FN','TN']]
    def div(a,b):return a/b if b else None
    return dict(TP=t,FP=f,FN=n,TN=z,N=t+f+n+z,precision=div(t,t+f),
        sensibilidad=div(t,t+n),f1=div(2*t,2*t+f+n),tasa_falsos_positivos=div(f,f+z),
        fraccion_alertas_falsas=div(f,t+f),prevalencia=div(t+n,t+f+n+z))

def daily_minima(arrays,times):
    """Días de Perú con exactamente las 24 horas consecutivas; excluye bordes/huecos."""
    dates=pd.to_datetime(times,format='%Y%m%d%H',utc=True).tz_convert('America/Lima')
    accepted=[];excluded=[];grouped={k:[] for k in arrays}
    for day in sorted(set(dates.strftime('%Y-%m-%d'))):
        idx=np.flatnonzero(dates.strftime('%Y-%m-%d')==day)
        complete=len(idx)==24 and np.array_equal(dates[idx].hour.to_numpy(),np.arange(24))
        if complete:
            accepted.append(day)
            for k,a in arrays.items():grouped[k].append(a[idx].min(axis=0))
        else:excluded.append({'fecha_peru':day,'horas_disponibles':len(idx)})
    return {k:np.stack(v) if v else np.empty((0,)+a.shape[1:]) for (k,v),a in zip(grouped.items(),arrays.values())},accepted,excluded

def error_stats(pred,ref,mask=None):
    error=np.asarray(pred,dtype=np.float64)-np.asarray(ref,dtype=np.float64)
    if mask is not None:error=error[mask]
    return {'N':int(error.size),'mae_c':float(np.abs(error).mean()) if error.size else None,
            'rmse_c':float(np.sqrt(np.mean(error**2))) if error.size else None,
            'sesgo_c':float(error.mean()) if error.size else None}

def run(output):
    import torch
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from modelo_activo import cargar_modelo,identidad_modelo
    torch.set_num_threads(4)
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    identity=identidad_modelo();model=cargar_modelo()
    with np.load(ROOT/'data/train.npz',allow_pickle=False) as d:
        X,Y,t=d['X'],d['Y'],d['times'].astype(str)
    mask=t>='2024061600';start=max(0,int(np.flatnonzero(mask)[0])-2)
    reference=Y[mask,...,1]-273.15
    pred=model.predecir(X[start:],t[start:])[mask[start:],...,1]-273.15
    cnn=model.cnn.predecir(X[start:],t[start:])[mask[start:],...,1]-273.15
    h=np.array([int(v[-2:]) for v in t[mask]])
    clim=model.cnn.p['clim'][h,...,1]-273.15
    times=t[mask]
    assert np.isfinite(reference).all() and np.isfinite(pred).all()
    arrays={'WRF':reference,'Climatologia':clim,'CNN':cnn,'Ensamble':pred}
    daily,days,excluded=daily_minima(arrays,times)
    if not days:raise ValueError('No hay días completos para la evaluación diaria.')
    rows=[]
    for scale,truth,methods in [('celda_hora',reference,arrays),('celda_dia',daily['WRF'],daily)]:
        for name,p in methods.items():
            if name=='WRF':continue
            rows.append({'unidad':scale,'modelo':name,**metrics(counts(p<0,truth<0))})
    comparison=pd.DataFrame(rows);comparison.to_csv(output/'metricas_alertas.csv',index=False)
    error_rows=[]
    for scale,truth,methods in [('celda_hora',reference,arrays),('minima_celda_dia',daily['WRF'],daily)]:
        for name,p in methods.items():
            if name=='WRF':continue
            for label,m in [('todas',None),('WRF_entre_menos_2_y_2_C',np.abs(truth)<=2),('WRF_entre_menos_1_y_1_C',np.abs(truth)<=1)]:
                error_rows.append({'unidad':scale,'modelo':name,'grupo':label,**error_stats(p,truth,m)})
    errors=pd.DataFrame(error_rows);errors.to_csv(output/'errores_temperatura.csv',index=False)
    # Bandas fijadas antes del análisis: no se optimiza el umbral de alerta.
    band_rows=[]
    for lo,hi in [(-np.inf,-5),(-5,-2),(-2,0),(0,2),(2,5),(5,np.inf)]:
        m=(reference>=lo)&(reference<hi)
        band_rows.append({'wrf_desde_c':lo if np.isfinite(lo) else '-inf','wrf_hasta_c':hi if np.isfinite(hi) else 'inf',
                         **error_stats(pred,reference,m),**metrics(counts(pred[m]<0,reference[m]<0))})
    pd.DataFrame(band_rows).to_csv(output/'errores_por_banda.csv',index=False)
    daily_rows=[]
    for i,day in enumerate(days):
        for name in ['Climatologia','CNN','Ensamble']:
            daily_rows.append({'fecha_peru':day,'modelo':name,**metrics(counts(daily[name][i]<0,daily['WRF'][i]<0)),
                               **{f'temperatura_{k}':v for k,v in error_stats(daily[name][i],daily['WRF'][i]).items()}})
    pd.DataFrame(daily_rows).to_csv(output/'resultados_por_dia.csv',index=False)
    pd.DataFrame(excluded).to_csv(output/'dias_excluidos.csv',index=False)
    lats,lons=model.cnn.p['wrf_lats'],model.cnn.p['wrf_lons']
    lat,lon=np.meshgrid(lats,lons,indexing='ij');ri,ci=np.indices(lat.shape)
    cell_stats=counts(pred<0,reference<0,axis=0)
    cell_table=pd.DataFrame({'fila':ri.ravel(),'columna':ci.ravel(),'latitud':lat.ravel(),'longitud':lon.ravel(),
         **{k:v.ravel() for k,v in cell_stats.items()},'mae_c':np.abs(pred-reference).mean(axis=0).ravel(),
         'sesgo_c':(pred-reference).mean(axis=0).ravel()})
    for field,num,denom in [('sensibilidad','TP',cell_table.TP+cell_table.FN),('precision','TP',cell_table.TP+cell_table.FP),
                            ('tasa_fp','FP',cell_table.FP+cell_table.TN)]:
        cell_table[field]=cell_table[num]/denom.replace(0,np.nan)
    cell_table.to_csv(output/'evaluacion_por_celda.csv',index=False)
    assert len(cell_table)==2450 and int(sum(cell_table[k].sum() for k in cell_stats))==reference.size
    hourly=metrics(counts(pred<0,reference<0));daymet=metrics(counts(daily['Ensamble']<0,daily['WRF']<0))
    assert hourly['N']==len(times)*2450 and daymet['N']==len(days)*2450
    near=error_stats(pred,reference,np.abs(reference)<=2)

    # Confusión: filas = referencia; columnas = predicción. Color por fila, texto con conteos.
    fig,axes=plt.subplots(1,2,figsize=(11,4.7),layout='constrained')
    for ax,m,title in zip(axes,[hourly,daymet],['Por celda y hora','Por celda y día completo (Perú)']):
        matrix=np.array([[m['TN'],m['FP']],[m['FN'],m['TP']]])
        ratio=matrix/np.maximum(matrix.sum(axis=1,keepdims=True),1)
        ax.imshow(ratio,vmin=0,vmax=1,cmap='Blues')
        for (i,j),n in np.ndenumerate(matrix):
            ax.text(j,i,f'{n:,}\n{ratio[i,j]:.1%} de la fila',ha='center',va='center',color='white' if ratio[i,j]>.55 else '#142f42')
        ax.set(xticks=[0,1],yticks=[0,1],xticklabels=['Sin helada','Helada'],yticklabels=['Sin helada','Helada'],
               xlabel='Predicción del ensamble',ylabel='Referencia WRF',title=title)
    fig.suptitle('Alertas < 0 °C · validación exploratoria',fontsize=14)
    fig.savefig(output/'matrices_confusion.png',dpi=220);plt.close(fig)

    fig,axes=plt.subplots(1,2,figsize=(11,4.5),layout='constrained')
    for ax,unit,title in zip(axes,['celda_hora','celda_dia'],['Por hora','Por día completo']):
        data=comparison[comparison.unidad==unit].set_index('modelo')
        x=np.arange(len(data))
        ax.bar(x-.18,data.precision,width=.35,label='Precisión')
        ax.bar(x+.18,data.sensibilidad,width=.35,label='Sensibilidad')
        ax.set(xticks=x,xticklabels=data.index,ylim=(0,1),title=title,ylabel='Proporción');ax.legend(loc='upper center',bbox_to_anchor=(.5,-.10),ncol=2)
        ax.grid(axis='y',alpha=.2)
    fig.suptitle('Alertas frente a WRF: precisión y sensibilidad')
    fig.savefig(output/'comparacion_modelos.png',dpi=220);plt.close(fig)

    fig,axes=plt.subplots(1,2,figsize=(11,6),layout='constrained')
    for ax,key,title in zip(axes,['FP','FN'],['Falsas alarmas por celda (horas)','Heladas omitidas por celda (horas)']):
        im=ax.pcolormesh(lons,lats,cell_stats[key],shading='nearest',cmap='magma')
        ax.set(xlabel='Longitud',ylabel='Latitud',title=title,aspect='equal');fig.colorbar(im,ax=ax,shrink=.7,label='Número de horas')
    fig.suptitle('Distribución de errores del ensamble · frente a WRF')
    fig.savefig(output/'mapa_errores.png',dpi=220);plt.close(fig)

    fig,axes=plt.subplots(1,2,figsize=(11,4.5),layout='constrained')
    window=np.abs(reference)<=2
    im=axes[0].hist2d(reference[window],pred[window],bins=50,cmap='Blues')
    axes[0].plot([-2,2],[-2,2],'--',color='black');axes[0].axhline(0,color='red',alpha=.6);axes[0].axvline(0,color='red',alpha=.6)
    axes[0].set(xlabel='WRF (°C)',ylabel='Ensamble (°C)',title='Referencia entre -2 y 2 °C')
    fig.colorbar(im[3],ax=axes[0],label='Pares celda-hora')
    axes[1].hist((pred-reference)[window],bins=60,color='#277e9b')
    axes[1].axvline(0,color='black',linestyle='--');axes[1].set(xlabel='Ensamble - WRF (°C)',ylabel='Pares celda-hora',title='Error cerca del umbral')
    fig.savefig(output/'temperatura_cerca_cero.png',dpi=220);plt.close(fig)

    metadata={'exploratory':True,'reference':'WRF; no observaciones de campo','threshold_c':0.,'operator':'<',
        'period_utc':[str(times[0]),str(times[-1])],'validation_hours':len(times),'complete_days_peru':days,
        'excluded_days':excluded,'hourly':hourly,'daily':daymet,'near_zero_reference_2C':near,
        'model_id':identity['model_id'],'artifacts_sha256':identity['artifacts_sha256'],
        'train_npz_sha256':hashlib.sha256((ROOT/'data/train.npz').read_bytes()).hexdigest(),
        'limitations':['Periodo reutilizado para seleccionar checkpoint y mezcla; no evaluación independiente.',
             'Celdas y horas correlacionadas; los conteos no son observaciones independientes.',
             'Días completos locales, no ventanas móviles ni evaluación por plazo de emisión del pronóstico.',
             'Temperatura del aire bajo 0 °C no demuestra daño agrícola ni helada observada.']}
    (output/'metricas.json').write_text(json.dumps(metadata,indent=2,ensure_ascii=False),encoding='utf-8')
    def pct(x):return f'{100*x:.2f} %' if x is not None else 'No definido'
    def n(x):return f'{x:,}'
    rows_md='\n'.join(f"| {label} | {n(hourly[key])} | {n(daymet[key])} |" for label,key in
                     [('Aciertos de helada','TP'),('Falsas alarmas','FP'),('Heladas omitidas','FN'),('Sin helada correctamente','TN')])
    rows_md+='\n'+'\n'.join(f"| {label} | {pct(hourly[key])} | {pct(daymet[key])} |" for label,key in
                     [('Precisión','precision'),('Sensibilidad','sensibilidad'),('F1','f1'),('Tasa de falsos positivos','tasa_falsos_positivos')])
    cnn_day=comparison[(comparison.unidad=='celda_dia')&(comparison.modelo=='CNN')].iloc[0]
    cnn_hour=comparison[(comparison.unidad=='celda_hora')&(comparison.modelo=='CNN')].iloc[0]
    report=f'''# Evaluación exploratoria de alertas de helada

**Referencia: WRF, no observaciones reales. El periodo ya se usó para seleccionar el modelo.**

Se evalúa el ensamble activo CNN 50 % + Ridge 50 %, score público comunicado 0,44521.
Alerta = temperatura del aire estrictamente menor que 0 °C; exactamente 0 °C no activa alerta.
No se modificaron pesos, umbral ni archivos de submission.

## Periodo y unidades

- UTC: {times[0]} a {times[-1]}; {len(times)} horas y 2.450 celdas.
- Evaluación horaria: {n(hourly['N'])} pares celda-hora.
- Evaluación diaria: {len(days)} días completos de Perú (00:00–23:00 UTC-5), {n(daymet['N'])} pares celda-día.
- Días completos: {days[0]} a {days[-1]}. Se excluyeron {len(excluded)} días parciales o incompletos; ver `dias_excluidos.csv`.
- Por día, hay alerta cuando la mínima diaria es < 0 °C. Un acierto diario puede tener un horario equivocado: por eso se informa también el resultado horario.

## Resultados del ensamble

| Medida | Celda-hora | Celda-día |
|---|---:|---:|
{rows_md}

Precisión = TP/(TP+FP): de las alertas emitidas, cuántas coincide WRF.
Sensibilidad = TP/(TP+FN): de las heladas de referencia, cuántas detecta el modelo.
Tasa de falsos positivos = FP/(FP+TN), distinta de la fracción de alertas falsas FP/(TP+FP).
F1 combina precisión y sensibilidad; un cociente sin denominador se registra como no definido.

## Comparación con la CNN anterior

En los días completos, el ensamble detecta {daymet['TP']:,} celdas-día con helada frente a {int(cnn_day['TP']):,} de la CNN. Sus falsas alarmas pasan de {int(cnn_day['FP']):,} a {daymet['FP']:,} y las omisiones de {int(cnn_day['FN']):,} a {daymet['FN']:,}. La sensibilidad diaria pasa de {pct(cnn_day['sensibilidad'])} a {pct(daymet['sensibilidad'])}.

Por hora, la precisión pasa de {pct(cnn_hour['precision'])} a {pct(hourly['precision'])}, mientras la sensibilidad pasa de {pct(cnn_hour['sensibilidad'])} a {pct(hourly['sensibilidad'])}. Una mejora del score global no significa mejorar todos los tipos de alerta. No se cambió el umbral para compensar estas diferencias.

## Temperatura cerca de cero

Para las {n(near['N'])} parejas cuya temperatura WRF está entre -2 y 2 °C:
- MAE: {near['mae_c']:.3f} °C.
- RMSE: {near['rmse_c']:.3f} °C.
- Sesgo medio: {near['sesgo_c']:.3f} °C (positivo significa más cálido que WRF).

`errores_temperatura.csv` compara también CNN y climatología, en todas las temperaturas y en las bandas ±1 y ±2 °C. `metricas_alertas.csv` permite comprobar si la mejora global del ensamble se refleja en alertas, sin asumirlo por el score de Kaggle.

## Gráficos y tablas

![Confusión](matrices_confusion.png)
![Comparación de modelos](comparacion_modelos.png)
![Ubicación de errores](mapa_errores.png)
![Temperatura cerca de cero](temperatura_cerca_cero.png)

- `evaluacion_por_celda.csv`: coordenadas, aciertos, errores, MAE, sesgo, precisión y sensibilidad por celda. Las tasas sin casos quedan vacías.
- `resultados_por_dia.csv`: resultados de cada día completo y modelo.
- `errores_por_banda.csv`: errores del ensamble por rango de temperatura WRF.
- `metricas.json`: resultados, identidad de modelo, huellas de datos y límites.

## Qué se puede afirmar

Esta es una evaluación retrospectiva contra WRF de los mapas y mínimos diarios, útil para describir fortalezas y errores de la demo. No mide falsos positivos frente a estaciones meteorológicas, daño a cultivos, probabilidad calibrada, ni capacidad de anticipación por plazo de pronóstico. Tampoco prueba generalización estacional ni constituye validación independiente; celdas y horas están correlacionadas.

Para el pitch: mostrar ambos tipos de error y especificar que la referencia es WRF. No presentar el score público de 0,44521 como porcentaje de alertas correctas.

## Reproducir

Desde la raíz, con las dependencias del proyecto instaladas:

```bash
python app/evaluar_alertas.py
```

Usa solo `data/train.npz` y el paquete activo; no consulta Open-Meteo ni usa etiquetas de test.
'''
    (output/'REPORTE_ALERTAS.md').write_text(report,encoding='utf-8')
    print(json.dumps(metadata,indent=2,ensure_ascii=False))
    print('Reporte:',output/'REPORTE_ALERTAS.md')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--salida',type=Path,default=ROOT/'outputs/evaluacion_alertas')
    run(parser.parse_args().salida)
