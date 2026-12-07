"""Clima Andino: portada, resumen, pronóstico, importación y alertas compartibles."""
from pathlib import Path
import sys,json,base64
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

APP=Path(__file__).resolve().parent;ROOT=APP.parent
sys.path.insert(0,str(APP))
from modelo_activo import identidad_modelo
from frontend_datos import (FRANJAS,INTENSIDADES,validar_cubo,importar_csv,tabla_celdas,
    filtrar_celdas,estado_fuente,mensaje_alertas,enlace_whatsapp,exportar_csv)

st.set_page_config(page_title='Clima Andino · OPEN-CODE',page_icon='🏔️',layout='wide',initial_sidebar_state='expanded')
COLORS=['#123f36','#cc6339','#d79646','#8bbaae']
px.defaults.template='plotly_white'
st.markdown('''<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');
:root{--pine:#123f36;--muted:#61736e;--cream:#f5f6f1}
.stApp{background:var(--cream);color:#16382f;font-family:'DM Sans',system-ui,sans-serif}
.block-container{padding-top:1.6rem;padding-bottom:3rem;max-width:1500px}
h1,h2,h3{font-family:'Manrope',system-ui,sans-serif!important;color:#16382f;letter-spacing:-.04em}
h1{font-size:2.2rem!important}h2{font-size:1.5rem!important}
[data-testid="stSidebar"]{background:#eaf0e9;border-right:1px solid #d8e1d7}
[data-testid="stMetric"]{background:#fff;border:1px solid #e1e7dd;border-radius:16px;padding:18px 20px}
[data-testid="stMetricValue"]{font-family:'Manrope',sans-serif;color:#123f36}
button[kind="primary"]{background:#154b3e!important;border-color:#154b3e!important;border-radius:10px!important}
button[kind="secondary"]{border-radius:10px!important}
[data-testid="stPlotlyChart"]{background:white;border-radius:16px;overflow:hidden;border:1px solid #e4e9e0}
[data-testid="stDataFrame"]{border-radius:12px;overflow:hidden}
.brand{font-weight:800;letter-spacing:-.04em;font-size:22px;color:#153e33}.brand small{font-size:11px;letter-spacing:.15em;color:#6e8178;font-weight:600}
.eyebrow{font-size:11px;letter-spacing:.18em;font-weight:700;color:#628174;text-transform:uppercase}
.chip{display:inline-block;padding:6px 11px;border:1px solid #ccddd0;border-radius:30px;color:#416c59;background:#edf4eb;font-size:12px}
.intro-card{padding:24px;border:1px solid #dce5d8;border-radius:18px;background:white;min-height:170px}
.intro-card b{display:block;color:#1b4e3e;font-size:18px;margin:10px 0}.intro-card p{color:#67796f;font-size:14px;line-height:1.65;margin:0}
.mast{display:flex;justify-content:space-between;align-items:center;margin-bottom:24px;gap:15px}
.hero{border-radius:25px;padding:40px 52px 32px;min-height:360px;background-position:center 25%;background-size:cover;color:white;box-shadow:0 18px 44px #183e2914;margin-bottom:20px}
.hero .overline{letter-spacing:.2em;font-size:11px;font-weight:700;color:#d7e8b8}.hero h1{font-family:'Manrope',sans-serif!important;color:white;font-size:clamp(36px,4.5vw,61px)!important;line-height:1.1;letter-spacing:-.055em;max-width:680px;margin:18px 0 22px}.hero p{max-width:480px;font-size:16px;color:#e1e8df;line-height:1.7}
.hero .tag{margin-top:27px;font-size:12px;color:#d6e3d1}.home-footer{display:flex;justify-content:space-between;gap:10px;color:#738477;font-size:12px;margin-top:30px;border-top:1px solid #dce4d7;padding-top:20px}
@media(max-width:700px){.hero{padding:30px 24px;min-height:380px}.hero p{font-size:14px}.mast{margin-bottom:18px}.block-container{padding-top:1rem}.intro-card{min-height:140px}}
</style>''',unsafe_allow_html=True)

@st.cache_data
def hero_base64():return base64.b64encode((APP/'assets/clima_andino_hero.png').read_bytes()).decode()

def portada():
    st.markdown('<style>[data-testid="stSidebar"]{display:none}[data-testid="stSidebarCollapsedControl"]{display:none}</style>',unsafe_allow_html=True)
    st.markdown('<div class="mast"><div class="brand">◈ Clima Andino <small> / OPEN-CODE</small></div><span class="chip">Cordillera Blanca · Perú</span></div>',unsafe_allow_html=True)
    st.markdown(f'''<div class="hero" style="background-image:linear-gradient(90deg,rgba(4,27,24,.84),rgba(8,32,28,.33) 61%,rgba(8,32,28,.04)),url(data:image/png;base64,{hero_base64()})">
        <div class="overline">UNA MIRADA LOCAL AL CLIMA DE MONTAÑA</div>
        <h1>El clima andino,<br>en perspectiva.</h1>
        <p>Explora el frío, encuentra las horas de menor temperatura y comparte información que ayude a mirar cada ubicación con más contexto.</p>
        <div class="tag">Mapas a 3 km &nbsp; · &nbsp; Evidencia por ubicación &nbsp; · &nbsp; Alertas para compartir</div></div>''',unsafe_allow_html=True)
    a,b,c=st.columns([1.2,1,2.3])
    if a.button('Ingresar al pronóstico →',type='primary',width='stretch'):
        st.session_state.pagina='pronostico';st.rerun()
    if b.button('Explorar demo histórica',width='stretch'):
        st.session_state.pagina='pronostico';st.session_state.go_source='Demo histórica';st.rerun()
    c.caption('La portada es ilustrativa. Los mapas del pronóstico se calculan con datos y el modelo.')
    st.markdown('<div style="height:22px"></div>',unsafe_allow_html=True)
    for col,title,body,label in zip(st.columns(3),['Del panorama a la ubicación','Comprende lo que cambia','Comparte con contexto'],
        ['Consulta mapas de temperatura, humedad y viento con detalle por celda.','Filtra el periodo, la elevación y la franja del dominio para explorar los resultados.','Prioriza los descensos bajo cero y prepara un resumen para WhatsApp o un archivo CSV.'],['01 / EXPLORAR','02 / ENTENDER','03 / COMUNICAR']):
        col.markdown(f'<div class="intro-card"><span class="eyebrow">{label}</span><b>{title}</b><p>{body}</p></div>',unsafe_allow_html=True)
    st.markdown('<div class="home-footer"><span>OPEN-CODE · Grasiani Rosillo Huaman / Jorge Ruben Rodriguez Sobrino</span><span>Pronóstico experimental · Hackathon IA PUCP 2026</span></div>',unsafe_allow_html=True)

def estilo_figura(fig,height=340):
    fig.update_layout(height=height,font={'family':'DM Sans, sans-serif','color':'#355348'},
        paper_bgcolor='white',plot_bgcolor='white',margin={'t':30,'b':35,'l':30,'r':25},
        legend={'orientation':'h','y':-0.2},colorway=COLORS)
    return fig

def mostrar_tabla(frame):
    labels={'celda':'Celda','franja':'Franja','intensidad':'Rango de mínima',
        'hora_minima_peru':'Hora de mínima · Perú','primer_descenso_peru':'Primer descenso · Perú',
        'instantes_bajo_0':'Instantes bajo 0 °C','fila':'Fila','columna':'Columna',
        'hora_peru':'Hora · Perú','alerta':'Bajo 0 °C','bajo_0_c':'Bajo 0 °C'}
    numeric={'minima_c':('Mínima (°C)','%.1f'),'latitud':('Latitud','%.4f'),
        'longitud':('Longitud','%.4f'),'elevacion_m':('Elevación (m)','%.0f'),
        'humedad_media_pct':('Humedad media (%)','%.1f'),'viento_max_ms':('Viento máximo (m/s)','%.1f'),
        'temperatura_c':('Temperatura (°C)','%.1f'),'humedad_pct':('Humedad (%)','%.1f'),
        'viento_ms':('Viento (m/s)','%.1f')}
    config={key:st.column_config.NumberColumn(title,format=fmt) for key,(title,fmt) in numeric.items() if key in frame}
    config.update({key:title for key,title in labels.items() if key in frame})
    st.dataframe(frame,hide_index=True,width='stretch',column_config=config)


def carga_local(mode,identity):
    folder=APP/'salidas'/('demo' if mode=='Demo histórica' else 'actual')
    report=json.loads((folder/'resumen.json').read_text(encoding='utf-8'))
    if report.get('modelo_id')!=identity['model_id']:raise ValueError('El reporte pertenece a otra versión. Actualiza el GFS o regenera la demo.')
    with np.load(folder/'pronostico_3km.npz',allow_pickle=False) as d:Y,t,lats,lons=d['Y'],d['times'],d['wrf_lats'],d['wrf_lons']
    with np.load(ROOT/'models'/identity['package']/'preprocesamiento.npz',allow_pickle=False) as d:dem=d['dem']
    validar_cubo(Y,t,lats,lons)
    return dict(Y=Y,t=t,lats=lats,lons=lons,dem=dem,report=report)

def sidebar(identity):
    with st.sidebar:
        st.markdown('<div class="brand">◈ Clima Andino</div><span class="eyebrow">CENTRO DE PRONÓSTICO</span>',unsafe_allow_html=True)
        if st.button('← Volver al inicio',width='stretch'):
            st.session_state.pagina='inicio';st.rerun()
        st.divider()
        options=['Pronóstico descargado','Demo histórica']
        if 'csv_bundle' in st.session_state:options.append('CSV importado')
        if 'go_source' in st.session_state:st.session_state.fuente=st.session_state.pop('go_source')
        if st.session_state.get('fuente') not in options:
            st.session_state.fuente=options[0] if (APP/'salidas/actual/resumen.json').exists() else options[1]
        mode=st.radio('Fuente',options,key='fuente')
        horizon=st.selectbox('Horizonte de actualización',[24,48,72],format_func=lambda n:f'{n} horas')
        if st.button('↻ Actualizar pronóstico GFS',type='primary',width='stretch',disabled=mode!='Pronóstico descargado'):
            try:
                with st.spinner('Descargando GFS y calculando el pronóstico…'):
                    import torch
                    from gfs_forecast import get_gfs_forecast
                    from ejemplo_producto import generar_producto,cargar_static
                    torch.set_num_threads(4)
                    start=pd.Timestamp.now(tz='UTC').floor('h')+pd.Timedelta(hours=1)
                    X,t=get_gfs_forecast(forecast_hours=horizon+1,cache_path=APP/'gfs_cache.npz')
                    generar_producto(X,t,cargar_static(),ROOT/'models'/identity['package'],APP/'salidas/actual',start,horizon,'open_meteo_gfs_global')
                st.success('Pronóstico actualizado.')
            except Exception as exc:st.error('No se pudo actualizar: '+str(exc))
        with st.expander('Actualizar datos · importar CSV'):
            st.caption('Visualiza las predicciones de otro envío o reporte. Formato: id,RH,T,U,V; temperatura en K y grilla oficial completa.')
            uploaded=st.file_uploader('Nuevo CSV de predicciones',type=['csv'])
            name=st.text_input('Nombre del reporte',value='Nuevo reporte')
            score=st.number_input('Score declarado (opcional)',min_value=0.,max_value=1.,value=None,step=.00001,format='%.5f')
            if st.button('Cargar y visualizar CSV',width='stretch'):
                if uploaded is None:st.error('Selecciona un CSV.')
                else:
                    try:
                        from ejemplo_producto import cargar_static
                        st.session_state.csv_bundle=importar_csv(uploaded.getvalue(),cargar_static(),name,score)
                        st.session_state.go_source='CSV importado';st.rerun()
                    except (ValueError,OSError,KeyError) as exc:st.error(str(exc))
            st.caption('Un CSV actualiza los datos que ves, no el motor. Para generar pronósticos con un modelo mejor se necesitan sus pesos y preprocesamiento verificados.')
            st.caption('El score del CSV lo declara quien lo carga; no se verifica en Kaggle. Máximo 50 MB y 384 instantes completos.')
            example='id,RH,T,U,V\n2026010100_0_0,75,271.15,1,-1\n'
            st.download_button('Ver estructura del CSV',example,'estructura_csv.csv','text/csv',help='Solo muestra la estructura; un archivo válido requiere 2.450 celdas por instante.')
        st.divider()
        st.caption('Modelo para actualizar GFS')
        st.write('**CNN + Ridge · 50 / 50**')
        st.caption(f"Score público comunicado: {identity['public_score']:.5f}. No es precisión de alertas.")
    return mode

if st.session_state.get('pagina','inicio')=='inicio':
    portada();st.stop()
st.markdown('<style>[data-testid="stSidebar"]{display:block}</style>',unsafe_allow_html=True)
try:identity=identidad_modelo()
except (OSError,ValueError,KeyError) as exc:st.error('No se pudo validar el modelo activo: '+str(exc));st.stop()
mode=sidebar(identity)
try:bundle=st.session_state.csv_bundle if mode=='CSV importado' else carga_local(mode,identity)
except (OSError,KeyError) as exc:
    st.info('No hay un reporte disponible para esta fuente. Actualiza el GFS o selecciona Demo histórica.');st.caption(str(exc));st.stop()
except ValueError as exc:st.error(str(exc));st.stop()
Y,t,lats,lons,dem,report=[bundle[k] for k in ['Y','t','lats','lons','dem','report']]
status=estado_fuente(report,t)
st.markdown('<span class="eyebrow">EXPLORACIÓN DEL PRONÓSTICO</span>',unsafe_allow_html=True)
left,right=st.columns([3,1])
left.title('Una mirada al frío de la montaña')
right.caption('FUENTE SELECCIONADA');right.write('**'+mode+'**')
dates=pd.to_datetime(t,format='%Y%m%d%H',utc=True).tz_convert('America/Lima')
st.caption(f'{dates[0]:%d/%m/%Y %H:%M} → {dates[-1]:%d/%m/%Y %H:%M} · hora de Perú · {len(t)} instantes disponibles')
if mode=='CSV importado':
    st.warning('CSV externo: modelo y score no verificados. Se visualiza en la grilla oficial; el motor GFS activo no cambia.')
    st.caption(f"Reporte: {report.get('nombre_csv','')} · score declarado: {report.get('score_declarado')}")
if status!='PRONÓSTICO DESCARGADO':st.info(status+' · revisa el periodo antes de compartir.')
with st.expander('Alcance y limitaciones del pronóstico'):
    st.write(report.get('limitacion','Pronóstico experimental.'))
    st.write('Temperatura del aire a 2 m; no es daño al cultivo ni probabilidad calibrada. Contrasta con información local y avisos oficiales. Las franjas son divisiones visuales del dominio, no distritos.')

with st.expander('Filtros del análisis',expanded=True):
    a,b,c=st.columns([1.3,1,1.4])
    franjas=a.multiselect('Franja del dominio',FRANJAS,default=FRANJAS,key='f_fr_'+mode)
    low=int(np.floor(dem.min()/100)*100);high=max(low+100,int(np.ceil(dem.max()/100)*100))
    altitude=b.slider('Elevación (m)',low,high,(low,high),step=100,key='f_alt_'+mode)
    levels=c.multiselect('Mínima prevista',INTENSIDADES,default=INTENSIDADES,key='f_lvl_'+mode)
    if len(t)>1:
        window=st.select_slider('Ventana de análisis · hora de Perú',options=list(range(len(t))),value=(0,len(t)-1),
            format_func=lambda i:dates[i].strftime('%d/%m/%Y %H:%M'),key='f_time_'+mode+'_'+str(t[0])+'_'+str(t[-1]))
    else:window=(0,0)
Yw=Y[window[0]:window[1]+1];tw=t[window[0]:window[1]+1];dw=dates[window[0]:window[1]+1]
table=tabla_celdas(Yw,tw,lats,lons,dem)
filtered=filtrar_celdas(table,franjas,altitude,levels)
if filtered.empty:st.info('No hay celdas con esos filtros. Amplía la selección para continuar.');st.stop()
positions=filtered.fila.to_numpy()*35+filtered.columna.to_numpy()
selected_Y=Yw.reshape(len(tw),2450,4)[:,positions]
alerts=filtered[filtered.alerta].sort_values(['minima_c','instantes_bajo_0'],ascending=[True,False])
cols=st.columns(4)
cols[0].metric('Mínima en la selección',f'{filtered.minima_c.min():.1f} °C')
cols[1].metric('Celdas bajo 0 °C',f'{len(alerts):,}')
cols[2].metric('Proporción de la selección',f'{len(alerts)/len(filtered)*100:.1f} %')
cols[3].metric('Celdas analizadas',f'{len(filtered):,}')
st.caption(f'Filtros activos · {len(filtered):,} de 2.450 celdas · {len(tw)} instantes. La proporción cuenta celdas; no es probabilidad ni porcentaje exacto de superficie.')
section=st.radio('Sección',['Resumen general','Mapas','Ubicación y horas','Alertas y envío','Evidencia'],horizontal=True,label_visibility='collapsed',key='seccion')

if section=='Resumen general':
    st.subheader('El panorama de tu selección')
    a,b=st.columns([1.25,1])
    trend=pd.DataFrame({'Hora de Perú':dw.strftime('%Y-%m-%d %H:%M'),'Celdas bajo 0 °C':(selected_Y[...,1]<273.15).sum(axis=1)})
    fig=px.area(trend,x='Hora de Perú',y='Celdas bajo 0 °C',color_discrete_sequence=['#25765d'])
    a.plotly_chart(estilo_figura(fig),width='stretch')
    counts=filtered.groupby('intensidad',observed=True).size().reindex(INTENSIDADES,fill_value=0)
    fig=go.Figure(go.Pie(labels=counts.index,values=counts.values,hole=.68,marker_colors=['#963f3d','#cc6339','#d79646','#a6c5b8'],textinfo='percent',sort=False))
    b.plotly_chart(estilo_figura(fig),width='stretch')
    c,d=st.columns(2)
    fig=px.histogram(filtered,x='minima_c',nbins=30,color_discrete_sequence=['#25765d'],labels={'minima_c':'Mínima prevista (°C)'})
    fig.add_vline(x=0,line_dash='dash',line_color='#c26743');fig.update_yaxes(title='Celdas')
    c.plotly_chart(estilo_figura(fig),width='stretch')
    groups=filtered.groupby('franja',observed=True).agg(celdas=('celda','size'),alertas=('alerta','sum')).reindex(FRANJAS).dropna()
    groups['porcentaje']=100*groups.alertas/groups.celdas
    fig=px.bar(groups.reset_index(),x='franja',y='porcentaje',text='alertas',color_discrete_sequence=['#d08b45'],
        labels={'franja':'Franja','porcentaje':'Celdas bajo 0 °C (%)'},hover_data=['celdas','alertas'])
    fig.update_yaxes(range=[0,105]);d.plotly_chart(estilo_figura(fig),width='stretch')
    st.caption('La serie cuenta instantes disponibles, sin interpolar horas faltantes. Las barras muestran el porcentaje y el número de alertas dentro de cada franja filtrada.')
    st.markdown('**Ubicaciones con menor temperatura prevista**')
    mostrar_tabla(alerts[['celda','franja','minima_c','hora_minima_peru','latitud','longitud']].head(8))

elif section=='Mapas':
    a,b=st.columns([1,2])
    variable=a.selectbox('Variable',['Temperatura mínima (°C)','Celdas bajo 0 °C','Humedad promedio (%)','Viento máximo (m/s)'])
    values={'Temperatura mínima (°C)':'minima_c','Celdas bajo 0 °C':'alerta','Humedad promedio (%)':'humedad_media_pct','Viento máximo (m/s)':'viento_max_ms'}
    z=np.full((70,35),np.nan)
    z[filtered.fila,filtered.columna]=filtered[values[variable]].to_numpy(dtype=float)
    binary=values[variable]=='alerta'
    fig=go.Figure(go.Heatmap(x=lons,y=lats,z=z,colorscale=['#dce7df','#b55a40'] if binary else 'RdBu_r',
        colorbar={'title':variable},hovertemplate='Lat %{y:.4f}<br>Lon %{x:.4f}<br>Valor %{z:.2f}<extra></extra>'))
    fig.update_yaxes(scaleanchor='x',scaleratio=1);fig.update_xaxes(title='Longitud');fig.update_yaxes(title='Latitud')
    a.write('Los filtros se aplican al mapa. Las zonas sin selección quedan vacías; cada píxel conserva la celda real del modelo.')
    b.plotly_chart(estilo_figura(fig,650),width='stretch')
    if mode!='CSV importado' and (APP/'salidas'/('demo' if mode=='Demo histórica' else 'actual')/'alerta_heladas.png').exists():
        p=APP/'salidas'/('demo' if mode=='Demo histórica' else 'actual')/'alerta_heladas.png'
        st.download_button('Descargar mapa del reporte completo',p.read_bytes(),'mapa_reporte_completo.png','image/png',help='Corresponde al periodo completo del archivo; los filtros actuales se aplican al mapa interactivo.')

elif section=='Ubicación y horas':
    st.subheader('La evidencia de una ubicación')
    choice=st.selectbox('Celda dentro de los filtros',filtered.celda.tolist(),format_func=lambda cell:cell)
    row=filtered[filtered.celda==choice].iloc[0]
    st.write(f"**{choice}** · latitud {row.latitud:.5f}, longitud {row.longitud:.5f} · elevación {row.elevacion_m:.0f} m")
    coords=st.columns(2)
    lat=coords[0].number_input('Consultar latitud',float(lats.min()),float(lats.max()),float(row.latitud),format='%.5f',key='detail_lat_'+choice)
    lon=coords[1].number_input('Consultar longitud',float(lons.min()),float(lons.max()),float(row.longitud),format='%.5f',key='detail_lon_'+choice)
    distances=(filtered.latitud-lat)**2+(filtered.longitud-lon)**2
    nearest=filtered.loc[distances.idxmin()];i,j=int(nearest.fila),int(nearest.columna)
    point=Yw[:,i,j];k=int(point[:,1].argmin())
    st.caption(f'Celda filtrada más cercana: {nearest.celda}, {nearest.latitud:.5f}, {nearest.longitud:.5f}. No es una medición puntual.')
    st.info(f'Mínima prevista: {point[k,1]-273.15:.1f} °C · {dw[k]:%d/%m/%Y %H:%M} (Perú).')
    fig=go.Figure(go.Scatter(x=dw.strftime('%Y-%m-%d %H:%M'),y=point[:,1]-273.15,mode='lines+markers',line_color='#1f7258',name='Temperatura'))
    fig.add_hline(y=0,line_dash='dash',line_color='#bd6746',annotation_text='0 °C')
    fig.update_yaxes(title='Temperatura (°C)');fig.update_xaxes(title='Hora de Perú')
    st.plotly_chart(estilo_figura(fig,350),width='stretch')
    hourly=pd.DataFrame({'hora_peru':dw.strftime('%Y-%m-%d %H:%M'),'temperatura_c':point[:,1]-273.15,
        'humedad_pct':point[:,0],'viento_ms':np.hypot(point[:,2],point[:,3]),'bajo_0_c':point[:,1]<273.15})
    mostrar_tabla(hourly)
    st.download_button('Descargar serie de esta ubicación',hourly.to_csv(index=False).encode('utf-8-sig'),'ubicacion_horas.csv','text/csv')

elif section=='Alertas y envío':
    st.subheader('Prioriza las ubicaciones bajo cero')
    st.caption('Orden: menor temperatura y luego más instantes bajo 0 °C. Los rangos de intensidad son descriptivos; no representan daño por cultivo.')
    if alerts.empty:st.success('No hay celdas bajo 0 °C en esta selección.')
    else:
        selected=st.multiselect('Celdas para compartir (vacío = todas las alertas filtradas)',alerts.celda.tolist())
        send=alerts[alerts.celda.isin(selected)] if selected else alerts
        columns=['celda','intensidad','minima_c','hora_minima_peru','primer_descenso_peru','instantes_bajo_0','franja','elevacion_m','latitud','longitud']
        mostrar_tabla(send[columns])
        st.caption(f'{len(send)} celdas para exportar. Los instantes no equivalen a una duración si el CSV no es horario.')
        message=mensaje_alertas(send,report,tw)
        left,right=st.columns([1.4,1])
        with left:
            st.markdown('**Resumen para compartir**');st.text_area('Vista previa del mensaje',message,height=265,disabled=True)
        with right:
            st.markdown('**Compartir y descargar**')
            phone=st.text_input('WhatsApp destinatario (opcional)',placeholder='+51 9XXXXXXXX',help='Incluye el código de país. Sin teléfono, WhatsApp permite elegir el contacto.')
            try:st.link_button('Abrir WhatsApp con el resumen ↗',enlace_whatsapp(message,phone),width='stretch',type='primary')
            except ValueError as exc:st.error(str(exc))
            st.caption('Se abre un mensaje preparado. Revisa el destinatario y pulsa Enviar en WhatsApp. Para enviar la tabla, descarga el CSV y adjúntalo en el chat.')
            st.download_button('Descargar alertas seleccionadas · CSV',exportar_csv(send,report,tw),'alertas_heladas.csv','text/csv',width='stretch')
            st.download_button('Descargar resumen · TXT',message.encode('utf-8'),'resumen_heladas.txt','text/plain',width='stretch')
    st.download_button('Descargar todas las celdas filtradas',exportar_csv(filtered,report,tw),'celdas_filtradas.csv','text/csv')

else:
    st.subheader('Datos que respaldan el reporte')
    mostrar_tabla(filtered.sort_values('minima_c'))
    st.download_button('Descargar datos filtrados',exportar_csv(filtered,report,tw),'datos_filtrados.csv','text/csv')
    with st.expander('Origen, periodo e identidad del reporte'):
        st.json(report)
    path=ROOT/'outputs/evaluacion_alertas'
    if mode=='CSV importado':st.info('La evaluación siguiente corresponde al ensamble activo, no al CSV importado.')
    if (path/'metricas.json').exists():
        evaluation=json.loads((path/'metricas.json').read_text(encoding='utf-8'))
        if evaluation.get('model_id')==identity['model_id']:
            st.markdown('**Evaluación retrospectiva del ensamble activo**')
            st.caption('Exploratoria frente a WRF. No es evaluación independiente ni desempeño observado de las ubicaciones filtradas.')
            for name in ['matrices_confusion.png','comparacion_modelos.png']:
                if (path/name).exists():st.image(str(path/name),width='stretch')
            if (path/'metricas_alertas.csv').exists():st.dataframe(pd.read_csv(path/'metricas_alertas.csv'),hide_index=True,width='stretch')
st.divider();st.caption('OPEN-CODE · Pronóstico experimental · La información compartida conserva su periodo y tipo de fuente.')
