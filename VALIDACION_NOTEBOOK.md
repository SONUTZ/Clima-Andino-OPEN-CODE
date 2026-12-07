# Validación completa del notebook final

Ejecución iniciada (UTC): 2026-12-07T03:07:48.107029+00:00. Realizada localmente en CPU con cuatro hilos, en un kernel limpio y una carpeta que inicialmente solo contenía el notebook y las cuatro bases oficiales. No se copiaron checkpoints, módulos del producto ni resultados previos a esa carpeta.

| Comprobación | Resultado |
|---|---|
| Celdas de código ejecutadas secuencialmente | 10 de 10 |
| Errores de celdas | 0 |
| Épocas entrenadas desde cero | 25 |
| Mejor época CNN | 21 |
| Alpha Ridge elegido | 1000.0 |
| Peso Ridge / CNN | 0.5 / 0.5 |
| Score local de selección | 0.3582118 |
| Filas del CSV | 646,800 |
| Columnas | id, RH, T, U, V |
| IDs únicos y mismo orden oficial | Sí |
| Valores finitos y humedad 0–100 % | Sí |
| submission.csv y submission_mejorado.csv idénticos | Sí |
| CSV idéntico byte por byte al envío previo | Sí |
| Valores de pesos/preprocesamiento iguales al paquete activo | Sí |
| Modelo activo y CSV previos preservados | Sí |
| Tiempo total | 21.92 minutos |

SHA256 del CSV generado: `b2e1d13c358893ad4aa17678b4e0062bf687556190ec3419f84664b7be46ab62`.

La verificación completa está en `outputs/validacion_notebook_completa.json`; el notebook conserva las salidas de las diez celdas. Se corrigió el cierre del notebook para que tanto en ejecución local como en Kaggle el archivo `submission.csv` contenga el ensamble final. Antes, en ejecución local ese nombre conservaba la predicción CNN inicial.

El CSV generado coincide con el archivo asociado al score público 0,44521 comunicado por el usuario. Esta ejecución comprueba reproducibilidad local; no es una nueva evaluación pública ni una nueva medición meteorológica.

Se utilizaron las dependencias ya instaladas; no se comprobó una instalación limpia ni una ejecución nueva en Kaggle/Colab. El video, la selección final en Kaggle y el formulario oficial siguen pendientes.
