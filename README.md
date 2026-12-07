# Clima Andino · OPEN-CODE

Pronóstico local experimental para explorar candidatos de helada en la Cordillera Blanca. Convierte GFS Global (17 × 13) en mapas RH/T/U/V de aproximadamente 3 km (70 × 35) con un ensamble **50 % CNN + 50 % Ridge**. El técnico agrario puede consultar coordenadas, mínima prevista, hora de mayor frío y evidencia horaria.

**Equipo:** OPEN-CODE.  
**Integrantes:** Grasiani Rosillo Huaman; Jorge Ruben Rodriguez Sobrino.  
**Repositorio público:** [SONUTZ/Clima-Andino-OPEN-CODE](https://github.com/SONUTZ/Clima-Andino-OPEN-CODE).  
**Video pitch:** pendiente de grabar/publicar (máximo cinco minutos).

## Ejecutar el producto local

Python **3.12**. Desde esta carpeta:

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python -m streamlit run app/interfaz.py --server.port 8505
```

En Linux/macOS activa el entorno con `source .venv/bin/activate`. La interfaz estará en http://127.0.0.1:8505.

La carpeta final incluye la demo histórica de 2024 y los pesos. **Para abrir la demo o inferir con GFS actual no necesitas la data de entrenamiento**: relieve y coordenadas se cargan del preprocesamiento exportado. La primera instalación requiere Internet; la actualización GFS también. En la interfaz selecciona Pronóstico descargado y pulsa Actualizar GFS para obtener un reporte vigente. No confundir la demo con el clima actual. La fuente puede tener límites o errores de red; la aplicación conserva el reporte disponible y muestra su fecha.

También puedes ejecutar:

```bash
python app/ejemplo_producto.py --horas 24
```

Los resultados nuevos se guardan en `app/salidas/actual`: mapa PNG, cubo horario NPZ, tabla de 2.450 celdas y resumen JSON. El umbral es estrictamente < 0 °C. Cada consulta de ubicación usa la celda más cercana y no representa una medición en la parcela.

## Modelo y resultados

| Evaluación | CNN anterior | Ensamble activo |
|---|---:|---:|
| Score público comunicado por el usuario | 0,42789 | **0,44521** |
| Score local de selección | 0,3377929 | **0,3582118** |
| Precisión diaria de alertas frente a WRF | 90,18 % | 90,72 % |
| Sensibilidad diaria frente a WRF | 69,99 % | 73,34 % |

Las métricas locales son exploratorias: el periodo se usó para seleccionar el modelo. El score público no es porcentaje de alertas correctas. El privado está pendiente. En evaluación horaria la sensibilidad del ensamble baja ligeramente; se informa esa compensación en el reporte.

Tiempo medido del ensamble: 0.109 s de mediana para 24 horas en CPU/4 hilos, tras calentamiento y sin red/carga/gráficos. Ver `outputs/benchmark_entrega.json`.

## Reproducir el entrenamiento y el envío

1. Obtén de la competencia oficial `train.npz`, `test.npz`, `static.npz` y `sample_submission.csv` y colócalos en `data/`. No se incluyen ni se publican en GitHub.
2. Abre `train/submission_notebook.ipynb` en Kaggle o Colab con GPU, adjunta los datos oficiales y ejecuta todas las celdas. En VS Code local selecciona el kernel del entorno Python 3.12 con las dependencias instaladas.
3. La última celda de Kaggle escribe `/kaggle/working/submission.csv` y `submission_mejorado.csv`. Primero reconstruye la CNN de 25 épocas y después Ridge y el ensamble. Todos los módulos necesarios para generar el CSV están incluidos en el notebook; no depende de rutas de este equipo.
4. El archivo **`submission.csv`** que acompaña esta entrega es el envío mejorado de 646.800 filas, con hash `b2e1d13c358893ad4aa17678b4e0062bf687556190ec3419f84664b7be46ab62`. Es el contenido asociado al score 0,44521 comunicado por el usuario. Es el CSV, no el notebook, el que se envía al evaluador de Kaggle.

La CNN se entrena antes del 16/06/2024; se seleccionó la época 21. Ridge usa alpha 1.000 elegido con un corte anterior; el peso 50/50 se eligió en junio 16–30. Toda normalización y climatología usa solo el bloque de entrenamiento. Los huecos temporales se manejan por fecha, no por posición. No se emplearon etiquetas de test ni entradas de Open-Meteo para ajustar el modelo.

El notebook final se ejecutó de principio a fin en un kernel limpio y una carpeta aislada, usando únicamente los datos oficiales y las dependencias ya instaladas. Las diez celdas finalizaron sin errores e incluyeron las 25 épocas de entrenamiento, Ridge, selección de mezcla, exportación y recarga. Consulta `VALIDACION_NOTEBOOK.md` y `outputs/validacion_notebook_completa.json` para resultados, comparación con el envío previo y límites. No se afirma una instalación nueva de dependencias ni una nueva ejecución en Kaggle/Colab.

## Archivos principales

- `REPORTE_PRODUCTO.md`: seis respuestas para el jurado, resultados y límites.
- `train/submission_notebook.ipynb`: notebook final CNN + Ridge con el nombre requerido.
- `models/candidato_ensemble/`: CNN, preprocesamiento, Ridge y configuración; `models/activo.json` identifica el paquete y sus hashes. Cada archivo es menor de 100 MB.
- `app/interfaz.py`: Streamlit; `app/ejemplo_producto.py`: motor de mapas; `app/modelo_activo.py`: comprobación del paquete activo.
- `outputs/evaluacion_alertas/REPORTE_ALERTAS.md`: matrices, métricas, mapas de errores y comparación con CNN/climatología.
- `outputs/evaluacion_alertas/RESUMEN_PITCH.md`: resultados para el pitch.
- `GUION_VIDEO.md`: recorrido propuesto para una demo de menos de cinco minutos.
- `PENDIENTES_ENTREGA.md`: enlaces y trámites aún pendientes.

## Verificación

```bash
python app/test_producto.py
python app/test_evaluar_alertas.py
```

Son once pruebas controladas de unidades, caché, horas, métricas y días de Perú, sin red ni datos oficiales. La regresión adicional `app/test_ensemble_integrado.py` requiere los datos oficiales y reportes actual/demo generados; compara con el CSV y utiliza tolerancia 0,0006 frente a los tres decimales exportados. El procedimiento y sus límites están documentados en la evidencia incluida.

Para volver a evaluar alertas, con `data/train.npz` disponible:

```bash
python app/evaluar_alertas.py
```

## Límites y fuentes

Producto experimental de temperatura del aire a 2 m; no prueba daño agrícola ni sustituye avisos oficiales. No hay validación independiente con estaciones, agricultores o técnicos, ni por plazo de pronóstico. Los reportes señalan su periodo y la versión del modelo y bloquean resultados de otra versión. El score de julio–agosto de 2024 no demuestra desempeño operativo en diciembre de 2026.

Datos y reglas: competencia Hackathon IA PUCP 2026 y documentación oficial entregada al equipo. Pronóstico del producto: [GFS de Open-Meteo](https://open-meteo.com/en/docs/gfs-api). Se preserva la atribución de la plantilla de DSC PUCP × Grupo IA-PUCP en `ORIGEN_PLANTILLA.md`. Las bases prevalecen ante cualquier discrepancia.

## Integridad y publicación

El ZIP incluye `submission.csv`; el repositorio Git lo omite por ser un archivo generado. Se puede regenerar con el notebook. Verifica el ZIP extraído con `python VERIFICAR_ENTREGA.py`; en el clon del repositorio usa `python VERIFICAR_ENTREGA.py --sin-submission`. Los hashes corresponden a esta versión de entrega: si reentrenas o modificas archivos, conserva otra versión y vuelve a verificar/promover el modelo antes de usarlo como activo. No basta copiar pesos nuevos sobre los existentes porque el control de integridad los bloqueará.

## Nueva interfaz de exploración

Portada con paisaje andino, fuentes en la barra izquierda y carga de CSV externos. El resumen general incluye gráficos estadísticos y filtros sincronizados con mapas, consultas de ubicación y alertas. Las alertas se descargan como CSV/TXT y pueden compartirse mediante un borrador de WhatsApp. Consulta `FRONTEND.md` para formatos, pasos y límites. Importar un CSV no cambia el modelo activo.
