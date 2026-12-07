# Guion de video · OPEN-CODE · Clima Andino

Duración objetivo: 4 min 30 s; máximo permitido por la guía: cinco minutos. Equipo: Grasiani Rosillo Huaman y Jorge Ruben Rodriguez Sobrino. Repartan la presentación según prefieran. No presentar resultados de demo como observaciones actuales.

## 0:00–0:30 · Usuario y decisión

“Somos OPEN-CODE. Presentamos Clima Andino, un prototipo para que un técnico agrario consulte posibles episodios fríos en la Cordillera Blanca. El usuario necesita revisar dónde y cuándo podría bajar la temperatura, antes de contrastar información local y decidir acciones de protección.”

## 0:30–1:00 · Modelo real

Mostrar el esquema GFS → CNN + Ridge → 70 × 35 celdas → interfaz.

“Nuestro ensamble combina una CNN con relieve y contexto temporal y una regresión Ridge por celda. Solo entrenamos con los datos oficiales. La salida tiene humedad, temperatura y viento a aproximadamente 3 km. El envío pasó de 0,42789 a 0,44521 público. Esa cifra no es el porcentaje de alertas correctas.”

## 1:00–2:30 · Demo de la aplicación

Abrir la interfaz. Si hay Internet, actualizar GFS antes de grabar y mostrar la fecha real; si se usa la demo, decir explícitamente que es histórica de 2024. No esperar la descarga durante la grabación.

Mostrar el mapa de mínima, luego las celdas bajo 0 °C. En Ubicación y horas, ingresar una coordenada dentro del dominio, explicar que se consulta la celda más cercana y leer mínima/hora de Perú que aparezcan realmente. Mostrar el gráfico horario y descargar un CSV. No inventar nombres de parcelas, daños ni localidades que el sistema no identifica.

“La señal se activa bajo 0 °C. Aquí se puede revisar la serie que la respalda. No es una probabilidad ni un diagnóstico de daño al cultivo.”

## 2:30–3:30 · Evidencia y errores

Mostrar las matrices del reporte.

“Evaluamos frente a WRF en el periodo de validación. En 12 días completos, la precisión diaria fue 90,72 % y la sensibilidad 73,34 %. Hubo 3.128 aciertos, 320 falsas alarmas y 1.137 omisiones por celda-día. El ensamble detectó 143 casos diarios más que la CNN con cinco falsas alarmas menos. Por hora mejora la precisión, pero pierde ligeramente sensibilidad. No ocultamos esa compensación.”

## 3:30–4:10 · Límites y trazabilidad

“La referencia es WRF, no estaciones. El periodo ya se usó para seleccionar modelos; la evaluación es exploratoria. Falta validar nuevas estaciones, periodos y utilidad con usuarios. Cada reporte identifica los hashes de ambas ramas y la aplicación bloquea resultados de otra versión.”

Mostrar brevemente el identificador del ensamble y la estructura del repositorio.

## 4:10–4:30 · Cierre

“Entregamos código, notebook reproducible, pesos, interfaz local y evaluación de alertas. El siguiente paso es contrastar con observaciones y técnicos agrarios para medir su utilidad fuera de la competencia.”

Antes de publicar: comprobar que el video muestra el modelo 50/50, la fecha de datos y ambas limitaciones; audio legible, enlaces públicos y duración menor de cinco minutos.
