# Casar de Cáceres: fuentes oficiales y cobertura

## Tablón municipal

- Fuente capturada: [tablón oficial Gestiona](https://casardecaceres.sedelectronica.es/board/).
- Página de presentación de la sede, con el tablón y el botón «Más publicaciones»: [inicio de la sede](https://casardecaceres.sedelectronica.es/info.0). La sede enlaza al tablón; no se encontró un segundo tablón municipal ni un archivo público de anuncios retirados.
- Lectura en vivo con el lector compartido `municipio.gestiona_board.read_board`: página inicial y tres peticiones Wicket encadenadas de «Mostrar más». Resultado: 37 avisos, `truncated=false`; el estado guardado marca `complete=true`. Los identificadores y URL de previsualización oficiales se guardan en `evidence/anuncios.jsonl`.
- Categorías originales: Anuncios (15), Ayudas y Subvenciones (12), Empleo Público (9), Ordenanzas y reglamentos (1). Se capturaron todas las categorías sin filtrar. Los 37 registros aportaron título, expediente, categoría, procedimiento, descripción y fecha de publicación; las fechas van de 2025-05-08 a 2026-12-04. La fuente no dio fecha fin en ninguno. Las URL de cada documento apuntan a su previsualización oficial (`/preview-document/{id}`); allí se muestra el documento electrónico.
- Los anuncios antiguos que ya no están publicados en el tablón activo no pueden recuperarse de un archivo municipal porque no se encontró uno expuesto. Es una limitación histórica, no una paginación incompleta del tablón actual.

El [Boletín Oficial de la Provincia de Cáceres](https://bop.dip-caceres.es/) y el [Diario Oficial de Extremadura](https://doe.juntaex.es/) son enlaces útiles para verificar publicaciones que sus normas exigen publicar en boletín. No se agregan como feeds: son boletines generales y no un tablón municipal dedicado. No se encontró una réplica municipal del tablón alojada por la Diputación.

## Planeamiento

- Registro oficial verificado: [SITEX, Plan General Municipal de Casar de Cáceres](https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/37115); documento refundido enlazado desde el registro: [PGM](https://sitex.juntaex.es/SITEX/ptofiguras/viewrefundido/287).
- SITEX identifica el plan como vigente y expone 12 trámites fechados entre 2017-06-13 y 2024-03-11. El registro se emite como un proyecto en `evidence/proyectos.jsonl`, con sus hitos originales y sin geometría inferida. No se encontró un feed municipal verificado adicional de modificaciones o actuaciones urbanísticas, por lo que la cobertura es del PGM registrado y sus hitos, no un inventario de cada licencia o actuación.

## Captura de revisión

- Fecha de captura: 2026-12-07.
- Feeds consultados: tablón Gestiona y registro SITEX del PGM.
- Páginas recorridas: tablón `/board/` más tres respuestas de paginación Wicket; una ficha SITEX del PGM y el enlace oficial al documento refundido.
- Resultado: 37 anuncios completos, cero anuncios omitidos por límite o fallo; 1 registro de planeamiento con 12 trámites. Licencias y calendario desactivados; geocodificación de coordenadas ausentes sin jitter.
