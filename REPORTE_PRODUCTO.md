# Reporte del producto · OPEN-CODE

**Producto:** Clima Andino · Candidatos de helada.  
**Integrantes:** Grasiani Rosillo Huaman; Jorge Ruben Rodriguez Sobrino.  
**Aplicativo:** ejecución local; instrucciones en README.  
**Repositorio público:** [SONUTZ/Clima-Andino-OPEN-CODE](https://github.com/SONUTZ/Clima-Andino-OPEN-CODE).  
**Video pitch:** pendiente de grabar, publicar y registrar URL.

## 1. ¿Qué modelo o arquitectura usamos?

Usamos un ensamble de 50 % CNN y 50 % Ridge multisalida, entrenado solo con los datos oficiales. La CNN procesa el GFS de t−2, t−1 y t, codificación cíclica de hora, relieve y un mapa estático aprendido; interpola sus representaciones a la grilla WRF y estima anomalías respecto de la climatología por hora. Se entrenó 25 épocas con MSE de anomalías normalizadas y se seleccionó la época 21. Ridge aprende anomalías por celda a partir del campo GFS actual, medias de dos horas anteriores y ciclos de hora/día del año, con regularización L2. Su alpha 1.000 se eligió con una validación temporal anterior (1–15 de junio). Cada rama conserva sus propias estadísticas de entrenamiento y limita humedad relativa a 0–100 % antes de promediar las salidas.

El ajuste final utiliza 2.599 horas anteriores al 16/06/2024. Se comparó en las 336 horas disponibles desde ese corte hasta el 30/06/2024; allí se eligió el peso 50/50. No usamos división aleatoria ni etiquetas de test. La validación final se reutilizó para selección, por lo que sus métricas son exploratorias y no constituyen una evaluación independiente. La salida tiene 70 × 35 celdas de aproximadamente 3 km, en el orden RH (%), T (K), U y V (m/s).

| Elemento | Resultado |
|---|---|
| Arquitectura | CNN + Ridge multisalida, mezcla 50/50 |
| Parámetros | 143,956 en CNN; 8,780,800 coeficientes y 9,800 interceptos Ridge; más estadísticas y climatologías exportadas |
| Tamaño del paquete del modelo | 35.24 MB; cada archivo es menor de 100 MB |
| Score público | **0,44521**, comunicado por el usuario para el CSV mejorado; score privado pendiente |
| Score local de selección | **0,3582118**; CNN anterior: 0,3377929 |
| Inferencia de 24 horas | Mediana **0.109 s**, tres repeticiones tras calentamiento; sin red, carga ni gráficos |
| Carga del modelo | 0.422 s en la medición local |
| Hardware medido | AMD64 Family 23 Model 160 Stepping 0, AuthenticAMD; 8 procesadores lógicos, inferencia con 4 hilos CPU; Python 3.12.14, PyTorch 2.5.1+cpu |

## 2. ¿Para quién es y qué problema le resuelve?

El usuario objetivo propuesto es un técnico agrario que asesora a agricultores en el dominio de la Cordillera Blanca. Necesita decidir qué ubicaciones revisar y en qué horas contrastar un posible episodio frío. Una cifra regional del pronóstico global puede ocultar diferencias entre valles y zonas elevadas; la aplicación permite consultar la celda de aproximadamente 3 km más cercana a una coordenada y revisar la temperatura horaria y su mínima.

El producto ayuda a priorizar verificación local y consulta de avisos oficiales antes de decidir acciones de protección. No caracteriza parcelas, cultivos ni daño: una temperatura del aire bajo 0 °C es una señal meteorológica, no prueba de pérdidas agrícolas. El usuario objetivo es una hipótesis de diseño; todavía no se ha realizado una validación con agricultores o técnicos.

## 3. ¿Cuál es la propuesta de valor?

Convertir el GFS global en información local consultable: mínima prevista, hora de mayor frío, ubicación y evidencia horaria, con un mismo flujo de modelo a interfaz. La aplicación produce mapas de cuatro variables, candidatos bajo 0 °C y exportaciones por celda; permite explorar un periodo de 24, 48 o 72 horas sin descargar nuevamente datos en cada consulta.

La inferencia de 24 horas se midió en 0.109 s de mediana en CPU, excluyendo red/carga/gráficos. En 12 días locales completos de validación, frente a WRF, la precisión diaria fue 90,72 % y la sensibilidad 73,34 % (3.128 aciertos, 320 falsas alarmas y 1.137 omisiones, por celda-día). Son evidencias retrospectivas exploratorias; no se ha medido ahorro económico, reducción de pérdidas ni desempeño con estaciones reales.

## 4. ¿Por qué es diferente a algo usual?

El modelo de la competencia está dentro del recorrido funcional: el mismo paquete de CNN, Ridge y preprocesamiento del envío ganador calcula los valores que dibuja la interfaz. No se sustituye por una interpolación visual ni por una respuesta genérica. El usuario puede revisar la serie de una celda y descargar sus datos para entender el motivo de una señal.

El producto incorpora trazabilidad: verifica hashes de las dos ramas y su configuración, guarda una identidad de modelo por reporte y bloquea resultados de otra versión. Distingue la demo histórica de un pronóstico descargado y señala reportes vencidos. La evaluación informa tanto falsas alarmas como omisiones y diferencia el score de downscaling de la calidad de alertas. Esta es una diferenciación de la implementación, no una comparación de mercado validada con usuarios.

## 5. ¿Cómo usa el producto la salida del modelo?

Open-Meteo entrega GFS Global en una grilla de 17 × 13, UTC, con temperatura a 2 m, humedad y viento a 10 m. El descargador valida puntos, horas y unidades; transforma °C a K y velocidad/dirección de viento a U/V. Usa caché con comprobación de antigüedad, parámetros y cobertura. Construye el contexto temporal con las mismas políticas del entrenamiento: si falta una hora previa, repite t. Las horas previas alimentan el modelo, pero no se incluyen como horas futuras en el reporte.

El ensamble genera RH/T/U/V en 70 × 35 celdas, fila 0 al sur; selecciona el horizonte futuro completo y calcula mínima y hora por celda. La interfaz presenta mapas, serie horaria de la coordenada más cercana y exportaciones CSV/JSON. Los relojes se muestran en Perú (UTC−5). El relieve y las coordenadas necesarios para inferir están incluidos en el preprocesamiento del modelo, sin exigir los datos de entrenamiento al usuario del producto. No se usan LLMs ni se reentrena con el GFS descargado.

## 6. Limitaciones y próximos pasos

La referencia de aprendizaje y evaluación es WRF, no estaciones. El test de Kaggle corresponde a julio–agosto de 2024 y el entrenamiento a febrero–junio; la operación en otras estaciones/años aún no está validada. La evaluación de alertas reutiliza el bloque final de selección, cuenta celdas y horas correlacionadas y no estima desempeño independiente ni por plazo de emisión. Aunque las alertas diarias mejoran frente a la CNN, la sensibilidad horaria baja de 58,41 % a 58,12 %. Cerca de 0 °C, el MAE horario fue 0,794 °C y el sesgo +0,599 °C. Los errores pueden cambiar la decisión de alerta en el umbral.

El próximo trabajo es validar con observaciones, evaluar nuevos cortes temporales y plazos de anticipación, estudiar incertidumbre y sesgos por relieve, y contrastar la utilidad con técnicos y agricultores. Las recomendaciones por cultivo y cualquier alerta operacional requieren esa validación. El repositorio ya está publicado; antes de cerrar la entrega administrativa falta publicar el video de máximo cinco minutos y registrar su enlace; también debe completarse la selección final de submissions en Kaggle conforme a las bases.
