# Nueva interfaz web de Clima Andino

La carpeta `web/` incorpora la versión Next.js preparada para Vercel. Incluye portada, resumen general, mapas por celda, búsqueda de ubicación, series horarias, importación CSV y alertas exportables con borrador de WhatsApp.

La interfaz Streamlit existente permanece disponible en `app/interfaz.py`. El entrenamiento, notebook y artefactos meteorológicos no se modifican.

## Abrir localmente

```bash
cd web
npm ci
npm run dev
```

Dirección: http://127.0.0.1:8515. Para la versión compilada ejecuta `npm run build` y `npm start`. La copia local puede incluir `out/`; `INICIAR_WEB.cmd` abre el servidor de esa compilación.

## Desplegar

En Vercel importa este repositorio, selecciona la rama que contiene la interfaz y configura **Root Directory = `web`**, **Framework = Next.js**, instalación `npm ci` y compilación `npm run build`. No uses la raíz Python como directorio de la aplicación web.

Los detalles, formatos, pruebas y límites están en [`web/README.md`](web/README.md). El código y la configuración por sí solos no confirman publicación: el despliegue requiere la cuenta de Vercel conectada y verificar su URL.

## Alcance

Esta fase consume reportes ya calculados y predicciones CSV importadas en el navegador. Se exportaron las dos salidas existentes sin modificar sus valores. Sus fechas y la condición histórica se muestran explícitamente.

La actualización automática GFS desde la web queda pendiente de alojar y conectar el servicio Python. Importar CSV actualiza los datos visualizados y no los pesos del modelo ni la puntuación de Kaggle. La información sigue siendo experimental y no reemplaza avisos oficiales.

Se aprobaron 13 pruebas de datos, dos del worker CSV, compilación optimizada y comprobaciones HTTP. La revisión visual y el recorrido integral de interacción en navegador siguen pendientes porque el acceso al navegador del equipo no estaba disponible durante esta sesión.
