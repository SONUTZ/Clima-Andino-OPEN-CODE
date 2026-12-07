# Texto de apoyo para el pitch

Evaluamos las alertas del ensamble frente a WRF en el periodo final de validación. En 12 días completos de Perú, la precisión diaria fue 90,72 % y la sensibilidad 73,34 %: 3.128 aciertos, 320 falsas alarmas y 1.137 omisiones, sobre 29.400 pares celda-día. Frente a la CNN anterior, detectó 143 casos adicionales y generó cinco falsas alarmas menos.

La precisión horaria fue 85,34 % y la sensibilidad 58,12 %. El ensamble mejora la precisión por hora, pero pierde ligeramente sensibilidad frente a la CNN. Cerca de cero, el error absoluto medio horario fue 0,794 °C y el sesgo fue +0,599 °C.

Estos resultados son exploratorios: WRF es una simulación, el periodo ya se usó para selección y las celdas/horas están correlacionadas. Todavía falta validación independiente con observaciones reales y por plazo de anticipación. El score público 0,44521 no es el porcentaje de alertas correctas.
