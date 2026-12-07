"""Interfaz local del modelo de downscaling y candidatos de helada."""
from pathlib import Path
import json
import sys
from datetime import datetime,timezone
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

APP=Path(__file__).resolve().parent
ROOT=APP.parent
sys.path.insert(0,str(APP))
from modelo_activo import identidad_modelo
st.set_page_config(page_title='Clima Andino | Heladas',page_icon='🏔️',layout='wide')
st.markdown('''<style>
.stApp{background:#f3f6fa} .block-container{padding-top:2rem;max-width:1450px}
h1,h2,h3{color:#173348} [data-testid="stMetric"]{background:white;border:1px solid #dce5ed;border-radius:14px;padding:16px}
</style>''',unsafe_allow_html=True)
st.caption('HACKATHON IA PUCP · GFS + CNN + RIDGE · CORDILLERA BLANCA')
st.title('Clima Andino · Candidatos de helada')
st.write('Explora el pronóstico a 3 km y las horas de menor temperatura por ubicación.')
with st.sidebar:
    st.header('Pronóstico')
    mode=st.radio('Fuente',['Pronóstico descargado','Demo histórica'],index=0 if (APP/'salidas/actual/resumen.json').exists() else 1)
    hours=st.selectbox('Horas para actualizar',[24,48,72])
    if st.button('Actualizar GFS',type='primary',disabled=mode=='Demo histórica'):
        try:
            with st.spinner('Descargando GFS y ejecutando el modelo…'):
                import torch
                from gfs_forecast import get_gfs_forecast
                from ejemplo_producto import generar_producto, cargar_static
                torch.set_num_threads(4)
                start=pd.Timestamp.now(tz='UTC').floor('h')+pd.Timedelta(hours=1)
                X,t=get_gfs_forecast(forecast_hours=hours+1,cache_path=APP/'gfs_cache.npz')
                static=cargar_static()
                generar_producto(X,t,static,ROOT/'models/candidato_ensemble',APP/'salidas/actual',start,hours,'open_meteo_gfs_global')
            st.success('Pronóstico actualizado.')
        except Exception as exc:
            st.error('No se pudo actualizar. Se conserva el reporte disponible.')
            st.caption(str(exc))
    st.divider()
    st.caption('Ensamble CNN + Ridge del envío con puntuación pública 0,44521 comunicada por el equipo. El score no es precisión de alertas de helada.')

folder=APP/'salidas'/('demo' if mode=='Demo histórica' else 'actual')
try:
    report=json.loads((folder/'resumen.json').read_text(encoding='utf-8'))
    with np.load(folder/'pronostico_3km.npz',allow_pickle=False) as d:
        Y,t,lats,lons=d['Y'],d['times'],d['wrf_lats'],d['wrf_lons']
    cells=pd.read_csv(folder/'celdas.csv')
except (OSError,ValueError,KeyError) as exc:
    st.info('Todavía no hay resultados para esta fuente. Actualiza el GFS o genera la demo con el comando del proyecto.')
    st.stop()

identity=identidad_modelo()
if report.get('modelo_id')!=identity['model_id']:
    st.error('Este reporte pertenece a otra versión del modelo. Actualiza el GFS o regenera la demo antes de consultar el mapa.')
    st.stop()
st.caption('Modelo activo: CNN 50 % + Ridge 50 % · score público comunicado: 0,44521')
st.warning(report['limitacion'])
st.markdown(f"**Periodo en Perú:** {report['desde_lima']} → {report['hasta_lima']}")
if mode=='Demo histórica':
    st.info('Datos históricos de 2024 para probar el funcionamiento; no representan el clima actual.')
else:
    end=pd.to_datetime(str(t[-1]),format='%Y%m%d%H',utc=True)
    age=(datetime.now(timezone.utc)-datetime.fromisoformat(report['generado_utc'])).total_seconds()/3600
    if end<pd.Timestamp.now(tz='UTC') or age>6:
        st.error('Este reporte está vencido o tiene más de 6 horas. Actualiza el GFS antes de interpretarlo como un pronóstico vigente.')
    st.caption(f"Descarga/generación UTC: {report['generado_utc']} · horizonte de {len(t)} horas")
metrics=st.columns(4)
metrics[0].metric('Mínima del dominio',f"{report['temperatura_min_c']:.1f} °C")
metrics[1].metric('Celdas bajo 0 °C',f"{report['celdas_candidatas']} / 2.450")
metrics[2].metric('Proporción de celdas',f"{report['porcentaje_celdas_candidatas']:.2f} %")
metrics[3].metric('Horas analizadas',len(t))
st.caption('La proporción cuenta celdas; no mide probabilidad de helada, daño ni porcentaje exacto de superficie.')

map_tab,detail_tab,table_tab=st.tabs(['Mapa del pronóstico','Ubicación y horas','Datos y evidencia'])
with map_tab:
    variable=st.selectbox('Qué mostrar',['Temperatura mínima (°C)','Celdas bajo 0 °C','Humedad promedio (%)','Viento máximo (m/s)'])
    temp=Y[...,1]-273.15
    z={'Temperatura mínima (°C)':temp.min(axis=0),
       'Celdas bajo 0 °C':(temp.min(axis=0)<0).astype(int),
       'Humedad promedio (%)':Y[...,0].mean(axis=0),
       'Viento máximo (m/s)':np.hypot(Y[...,2],Y[...,3]).max(axis=0)}[variable]
    binary=variable=='Celdas bajo 0 °C'
    fig=go.Figure(go.Heatmap(x=lons,y=lats,z=z,colorscale=['#e1e8ef','#278bd5'] if binary else 'RdBu_r',
        colorbar={'title':'0 = no · 1 = sí' if binary else variable},
        hovertemplate='Latitud %{y:.4f}<br>Longitud %{x:.4f}<br>Valor %{z:.2f}<extra></extra>'))
    fig.update_layout(height=650,xaxis_title='Longitud',yaxis_title='Latitud',margin={'t':15,'b':30})
    fig.update_yaxes(scaleanchor='x',scaleratio=1)
    st.plotly_chart(fig,width='stretch')
    st.caption('Cada píxel es una celda de salida del modelo. La fila 0 está al sur. Consulta sus horas en la segunda pestaña.')

with detail_tab:
    a,b=st.columns(2)
    lat=a.number_input('Latitud',min_value=float(lats.min()),max_value=float(lats.max()),
        value=float(report['punto_mas_frio']['latitud']),format='%.5f',step=.001,key='lat_'+mode)
    lon=b.number_input('Longitud',min_value=float(lons.min()),max_value=float(lons.max()),
        value=float(report['punto_mas_frio']['longitud']),format='%.5f',step=.001,key='lon_'+mode)
    i,j=int(np.argmin(np.abs(lats-lat))),int(np.argmin(np.abs(lons-lon)))
    local=pd.to_datetime(t,format='%Y%m%d%H',utc=True).tz_convert('America/Lima')
    point=Y[:,i,j]
    k=int(np.argmin(point[:,1]))
    st.write(f'Celda más cercana: **{lats[i]:.5f}, {lons[j]:.5f}** · fila {i}, columna {j}. No es una medición puntual.')
    st.info(f'Mínima prevista: **{point[k,1]-273.15:.1f} °C** · {local[k].strftime("%d/%m/%Y %H:%M")} (Perú).')
    f=go.Figure(go.Scatter(x=local,y=point[:,1]-273.15,mode='lines+markers',name='Temperatura'))
    f.add_hline(y=0,line_dash='dash',line_color='red',annotation_text='Umbral 0 °C')
    f.update_layout(yaxis_title='Temperatura (°C)',xaxis_title='Hora de Perú',height=370)
    st.plotly_chart(f,width='stretch')
    hourly=pd.DataFrame({'hora_peru':local.strftime('%Y-%m-%d %H:%M'),'temperatura_c':point[:,1]-273.15,
        'humedad_pct':point[:,0],'viento_ms':np.hypot(point[:,2],point[:,3]),'bajo_0_c':point[:,1]<273.15})
    st.dataframe(hourly,hide_index=True,width='stretch')
    st.download_button('Descargar horas de esta celda',hourly.to_csv(index=False).encode('utf-8'),'ubicacion_horas.csv','text/csv')

with table_tab:
    only=st.checkbox('Mostrar solo celdas candidatas',value=True)
    view=cells[cells.candidato_helada] if only else cells
    st.dataframe(view.sort_values('temperatura_min_c'),hide_index=True,width='stretch')
    st.download_button('Descargar todas las celdas',(folder/'celdas.csv').read_bytes(),'celdas.csv','text/csv')
    st.download_button('Descargar resumen',(folder/'resumen.json').read_bytes(),'resumen.json','application/json')
    st.caption('Identidad del ensamble: '+report['modelo_id'])
    st.json(report['artefactos_sha256'])
