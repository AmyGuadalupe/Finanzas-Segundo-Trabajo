# Instrucciones de uso y publicación

## Documentos incorporados desde GitHub
El catálogo actual apunta al commit `12448ca`. Contiene 30 fichas de cuatro documentos, cuatro productos principales con PDF y ZIP y enlaces a las tres carpetas. No existe un ZIP general de proyectos publicado: se enlaza la carpeta 2. Si un artículo no permite redistribución, retire sus enlaces de descarga y use su DOI o enlace editorial y estado `no_distribuible`. El catálogo no constituye una auditoría de licencias.

## Actualizar el repositorio sin tocar la investigación
Para esta actualización, extraiga el parche en la raíz del repositorio, conservando la ruta `dashboard/`. Reemplace solo los archivos contenidos en el parche. No modifique `codigo/`, `datos_crudos/`, `datos_procesados/`, `salidas/` ni `documentos/`. No cree una carpeta `dashboard/dashboard/`. La ruta de ejecución sigue siendo `dashboard/app.py`. Conserve la versión publicada hasta aprobar esta, y cambie la rama de publicación solo después de la aprobación.

## Comprobar la aplicación tras publicar
1. Abra el enlace público y confirme que carga la portada sin errores.
2. Entre a la sección 01 y pruebe las siete tarjetas, el retorno al menú y la biblioteca de pósteres.
3. Entre a la sección 02, mueva la línea de tiempo y cambie tipo, moneda y administradora.
4. En la pestaña Descargas, descargue el XLSX y ábralo en Excel; luego el CSV para Excel; verifique que no haya archivos vacíos.
5. Prepare un gráfico en PNG; si falla, avise para revisar Kaleido.
6. En Transparencia, recalcule los hashes.
7. Revise la vista móvil.
