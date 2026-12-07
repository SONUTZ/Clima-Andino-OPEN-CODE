# Evaluación exploratoria de alertas de helada

**Referencia: WRF, no observaciones reales. El periodo ya se usó para seleccionar el modelo.**

Se evalúa el ensamble activo CNN 50 % + Ridge 50 %, score público comunicado 0,44521.
Alerta = temperatura del aire estrictamente menor que 0 °C; exactamente 0 °C no activa alerta.
No se modificaron pesos, umbral ni archivos de submission.

## Periodo y unidades

- UTC: 2024061600 a 2024063023; 336 horas y 2.450 celdas.
- Evaluación horaria: 823,200 pares celda-hora.
- Evaluación diaria: 12 días completos de Perú (00:00–23:00 UTC-5), 29,400 pares celda-día.
- Días completos: 2024-06-16 a 2024-06-29. Se excluyeron 4 días parciales o incompletos; ver `dias_excluidos.csv`.
- Por día, hay alerta cuando la mínima diaria es < 0 °C. Un acierto diario puede tener un horario equivocado: por eso se informa también el resultado horario.

## Resultados del ensamble

| Medida | Celda-hora | Celda-día |
|---|---:|---:|
| Aciertos de helada | 18,733 | 3,128 |
| Falsas alarmas | 3,217 | 320 |
| Heladas omitidas | 13,497 | 1,137 |
| Sin helada correctamente | 787,753 | 24,815 |
| Precisión | 85.34 % | 90.72 % |
| Sensibilidad | 58.12 % | 73.34 % |
| F1 | 69.15 % | 81.11 % |
| Tasa de falsos positivos | 0.41 % | 1.27 % |

Precisión = TP/(TP+FP): de las alertas emitidas, cuántas coincide WRF.
Sensibilidad = TP/(TP+FN): de las heladas de referencia, cuántas detecta el modelo.
Tasa de falsos positivos = FP/(FP+TN), distinta de la fracción de alertas falsas FP/(TP+FP).
F1 combina precisión y sensibilidad; un cociente sin denominador se registra como no definido.

## Comparación con la CNN anterior

En los días completos, el ensamble detecta 3,128 celdas-día con helada frente a 2,985 de la CNN. Sus falsas alarmas pasan de 325 a 320 y las omisiones de 1,280 a 1,137. La sensibilidad diaria pasa de 69.99 % a 73.34 %.

Por hora, la precisión pasa de 83.50 % a 85.34 %, mientras la sensibilidad pasa de 58.41 % a 58.12 %. Una mejora del score global no significa mejorar todos los tipos de alerta. No se cambió el umbral para compensar estas diferencias.

## Temperatura cerca de cero

Para las 101,397 parejas cuya temperatura WRF está entre -2 y 2 °C:
- MAE: 0.794 °C.
- RMSE: 1.045 °C.
- Sesgo medio: 0.599 °C (positivo significa más cálido que WRF).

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
