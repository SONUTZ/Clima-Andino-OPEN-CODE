# Interfaz Clima Andino

Actualización local: 6 de diciembre de 2026 (Perú).

## Recorrido

1. La portada muestra una ilustración del paisaje andino. Pulsa **Ingresar al pronóstico** para consultar el reporte descargado, o **Explorar demo histórica** para un ejemplo de 2024.
2. La barra izquierda mantiene **Pronóstico descargado** y **Demo histórica**. **Actualizar pronóstico GFS** descarga las entradas y recalcula con el ensamble activo, con horizonte de 24, 48 o 72 horas. Necesita Internet. Revisa siempre el periodo del reporte.
3. En **Actualizar datos · importar CSV**, selecciona un archivo, indica un nombre y opcionalmente su score declarado. Pulsa **Cargar y visualizar CSV**. Aparece la fuente **CSV importado**, disponible durante esa sesión. No se sobrescriben las fuentes originales.
4. Los filtros de franja, elevación, rango de mínima y ventana temporal se aplican a los indicadores, gráficos, mapas, tablas y exportaciones. Las franjas Sur/Centro/Norte dividen la latitud del dominio: no son distritos.
5. En **Alertas y envío**, selecciona celdas o deja el selector vacío para incluir todas las alertas filtradas. Descarga CSV/TXT o abre el borrador de WhatsApp. El envío lo confirma la persona en WhatsApp; para adjuntar la tabla, descarga y adjunta el CSV.

## Qué muestra cada sección

| Sección | Contenido |
|---|---|
| Resumen general | Mínima, celdas bajo cero y proporción dentro de la selección; evolución temporal, rangos de mínima, histograma y porcentajes por franja. |
| Mapas | Temperatura mínima, celdas bajo cero, humedad promedio y viento máximo; la selección conserva las celdas reales. |
| Ubicación y horas | Consulta de coordenadas, celda filtrada más cercana, serie temporal, datos horarios y descarga. |
| Alertas y envío | Ranking por menor mínima y más instantes bajo cero, evidencia, selección y archivos compartibles. |
| Evidencia | Datos filtrados, identidad del reporte y evaluación retrospectiva del modelo activo. |

Las fechas visibles usan America/Lima (UTC−5). La temperatura se presenta en °C; las entradas CSV usan Kelvin. El viento mostrado es la magnitud sqrt(U²+V²). Los conteos de instantes no se interpretan como duración si faltan horas. El porcentaje es una proporción de celdas seleccionadas, no probabilidad ni superficie exacta. Los rangos térmicos son descriptivos y no indican daño por cultivo.

## CSV admitido

Columnas requeridas: `id,RH,T,U,V`. Ejemplo de identificador: `2024070100_0_0` (fecha UTC, fila, columna). Cada instante debe incluir **2.450 combinaciones únicas**, filas 0–69 y columnas 0–34. El orden de las filas puede variar; fila 0 corresponde al sur del dominio oficial, columna 0 al oeste. Se requieren las mismas coordenadas y orientación de la competencia.

Se admiten 1–384 instantes completos y hasta 50 MB. Se rechazan fechas/celdas duplicadas, grillas incompletas, valores faltantes, humedad fuera de 0–100 %, temperatura fuera de 150–350 K y componentes de viento mayores de 200 m/s en valor absoluto. El archivo descargable **Ver estructura del CSV** es solo una muestra de columnas, no una grilla completa.

**Cargar un CSV actualiza la visualización, no los pesos del modelo.** Su score es declarado y su procedencia no se verifica en Kaggle. Para que futuras descargas GFS usen otro modelo, se necesitan sus artefactos y preprocesamiento, validarlos y promoverlos en el registro activo. La evaluación WRF incluida corresponde al ensamble activo y no se atribuye a un CSV externo.

Los CSV exportados usan UTF-8 con BOM y conservan tipo de reporte, periodo y coordenadas. Un CSV de alertas descargado es un resumen: no tiene el formato requerido para importarlo como predicciones.

## Archivos y comprobaciones

- `app/interfaz.py`: navegación, componentes y gráficos Streamlit/Plotly.
- `app/frontend_datos.py`: validación, agregación, filtros, archivos y enlace WhatsApp.
- `app/assets/clima_andino_hero.png`: imagen ilustrativa generada con la herramienta integrada, modo built-in. Prompt completo en `app/assets/PROCEDENCIA_PORTADA.md`.
- `.streamlit/config.toml`: paleta de la aplicación. Las extensiones del navegador pueden modificar su apariencia.
- `app/test_frontend.py`: cinco pruebas de importación, errores, filtros/exportación, borrador de WhatsApp y navegación.
- `outputs/verificacion_frontend_csv.json`: comprobación del envío completo de 646.800 filas y de la conservación del modelo.

La regresión completa local pasó 20 pruebas (motor, métricas, ensamble e interfaz). La importación del CSV completo reconstruyó 264 × 70 × 35 × 4 valores sin diferencias. No se enviaron mensajes durante las pruebas. No se declara una nueva validación meteorológica ni un cambio del score público.

Esta versión de la interfaz forma parte del repositorio SONUTZ/Clima-Andino-OPEN-CODE. El CSV del envío se distribuye en el ZIP local y se omite de Git; los archivos meteorológicos oficiales no se incluyen. El historial de Git identifica la versión publicada.

Mecanismo de enlace: [documentación oficial de WhatsApp Click to Chat](https://faq.whatsapp.com/5913398998672934/). El enlace prepara texto; no adjunta automáticamente el CSV.
