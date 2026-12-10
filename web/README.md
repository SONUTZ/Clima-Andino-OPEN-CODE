# Clima Andino: interfaz Next.js para Vercel

Interfaz independiente del motor meteorológico Python. La portada y el panel permiten consultar los reportes existentes, importar predicciones CSV y preparar alertas para compartir. El entrenamiento, el notebook y los pesos del modelo se conservan en el proyecto original.

## Ejecutar

Requiere Node.js 20.9 o posterior (probado con 22.16.0) y npm.

```bash
cd web
npm ci
npm run dev
```

Abre http://127.0.0.1:8515. Para comprobar la versión optimizada:

```bash
npm run build
npm start
```

El proyecto exporta un sitio estático en `out/`. `npm start` sirve esa carpeta con el servidor local de Node.js, enlazado a 127.0.0.1. También puede desplegarse en Vercel. En la copia local que incluye `out/`, puedes ejecutar `INICIAR_WEB.cmd`.

## Publicar en Vercel

1. Importa el repositorio `SONUTZ/Clima-Andino-OPEN-CODE` en tu cuenta de Vercel.
2. Selecciona la rama que contiene esta interfaz (`feat/interfaz-vercel`, mientras se revisa; `main` cuando se integre).
3. Configura **Root Directory: `web`**. El proyecto principal contiene Python; la raíz del despliegue debe ser la subcarpeta web.
4. Framework: **Next.js**. Instalación: `npm ci`. Compilación: `npm run build`. Conserva la detección de salida de Next.js; `output: 'export'` genera `out/`.
5. Despliega y verifica portada, `/pronostico/`, cambios de fuente e importación de CSV. La interfaz no necesita claves de API ni variables secretas para esta primera fase.

`vercel.json` ya declara el framework y los comandos. Esta configuración no confirma que exista un despliegue: hace falta una cuenta de Vercel conectada y verificar el resultado de publicación.

## Pantallas y acciones

- Portada con paisaje ilustrativo existente, presentación y acceso a pronóstico o demo.
- Resumen con mínima, conteo bajo cero, total de celdas y humedad media; curvas temporales, distribución y conteos por franja.
- Mapas de mínima, humedad media y viento máximo con relieve DEM, coordenadas, selección y ampliación. Cada color corresponde a una celda real; no se suavizan ni inventan valores.
- Búsqueda de ubicación, celda filtrada más cercana y evidencia horaria descargable.
- Alertas ordenadas por mínima y cantidad de instantes bajo cero, búsqueda, selección, paginación y CSV.
- Mensaje revisable para WhatsApp y TXT. La persona confirma el envío; la tabla CSV se adjunta manualmente.
- Evidencia de fuente, periodo, firma de integridad, modelo y filtros, descargable en JSON.

Los filtros de franja, elevación, mínima y ventana temporal afectan indicadores, mapas, gráficos y exportaciones. Las franjas son divisiones por latitud del dominio, no distritos. Los porcentajes cuentan celdas, no probabilidad ni superficie exacta. Los instantes bajo cero no se convierten en duración si faltan horas.

## Datos existentes y CSV

`public/data/` contiene la grilla y dos reportes exportados del producto Python. Los binarios `.f32` conservan exactamente los `float32` de origen, en orden `[tiempo, fila, columna, RH/T/U/V]`, little endian. El navegador comprueba su SHA-256 y sus valores al cargarlos. `exportacion.json` registra la igualdad con los cubos originales.

El reporte descargado tiene su periodo original visible y se etiqueta como histórico cuando termina. No se presenta la demo de 2024 como clima actual.

Para exportar reportes nuevos ya generados por el motor:

```bash
# Desde la raíz del proyecto, con numpy disponible:
python tools/exportar_web.py
# Luego, desde web/:
npm run build
```

El exportador no ejecuta el modelo, no consulta GFS y no cambia sus artefactos. Puede recibir `--source RUTA` para tomar las salidas de otra copia del mismo proyecto.

La importación de CSV admite UTF-8, encabezado `id,RH,T,U,V`, 1–384 instantes completos y hasta 50 MB. Cada instante debe tener las 2.450 combinaciones únicas de filas 0–69 y columnas 0–34. El id es `YYYYMMDDHH_fila_columna`, en UTC. T se expresa en Kelvin, RH en %, U/V en m/s. Se comprueban duplicados, fechas reales, grilla completa, valores finitos y rangos físicos admitidos.

El parser se ejecuta en un Web Worker y almacena los datos numéricos en arreglos tipados. El archivo no se sube a un servidor y permanece en memoria durante la sesión. Un fallo conserva la fuente anterior. Un score importado es declarado y no se comprueba en Kaggle. Importar un CSV no cambia los pesos ni el modelo usado para inferencia futura.

## Alcance de esta fase

Esta web consulta reportes ya calculados e importados. **La actualización GFS automática todavía utiliza el producto Python original.** Para ofrecerla desde la web falta alojar y conectar el servicio Python de descarga/inferencia con almacenamiento persistente y control de ejecución. La interfaz informa esta limitación y no muestra un botón que simule una actualización real.

Vercel aloja esta presentación y sus reportes exportados; no se ejecutan aquí entrenamiento ni inferencia CNN/Ridge. El cambio de interfaz no modifica la puntuación pública.

## Comprobaciones

```bash
npm test
node tests/worker.test.mjs
npm run build
```

Las pruebas cubren firmas y conteos originales, fechas y zona horaria, periodos históricos, importación desordenada, duplicados, grilla incompleta, unidades, BOM y comillas CSV, coherencia de filtros, series horarias, selección vacía, mensajes, protección de fórmulas y una carga de 646.800 filas. Los dos casos del worker ejecutan el módulo real del parser en un hilo separado y verifican transferencia y rechazo de errores.

La compilación optimizada se verificó y ambas rutas respondieron HTTP 200. La revisión visual en navegador no pudo completarse en la sesión de desarrollo por falta de acceso al navegador del equipo. Esa comprobación sigue pendiente; no se declara una prueba integral de interacción.

La imagen de portada conserva su procedencia en `public/images/PROCEDENCIA.md` y es ilustrativa. No es una imagen observada ni un resultado del modelo.
