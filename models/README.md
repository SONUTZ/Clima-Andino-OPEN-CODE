# Modelo activo CNN + Ridge

Los cuatro archivos de `candidato_ensemble/` contienen la CNN, su preprocesamiento, los coeficientes/estadísticas Ridge y la mezcla 50/50. `activo.json` registra sus hashes y el CSV asociado al score público 0,44521 comunicado por el equipo. Todos los archivos pesan menos de 100 MB y están incluidos en Git normal.

El producto usa `app/modelo_activo.py` y comprueba su integridad antes de inferir. El relieve necesario está dentro del preprocesamiento; no se requieren los datos oficiales para iniciar la demo o consultar GFS actual. Reentrenar exige registrar de nuevo la identidad del paquete antes de promoverlo.
