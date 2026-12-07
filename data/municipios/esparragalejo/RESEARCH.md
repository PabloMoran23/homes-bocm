# Esparragalejo — INE 06046

Verificación y captura en vivo: 2026-12-06. El resultado actual incluye **774 avisos deduplicados** y el estado del runner indica `complete: true`.

## Fuentes oficiales de anuncios

- [Archivo municipal de anuncios](https://esparragalejo.es/anuncios/) — archivo público del tipo de contenido municipal `anuncios`. El endpoint público de WordPress es [wp-json/wp/v2/anuncios](https://esparragalejo.es/wp-json/wp/v2/anuncios). La colección anunciaba 557 registros en 6 páginas; se recorrieron las 6, 100 por página como máximo. Cada entrada aporta título, URL canónica e instante de publicación del CMS; se conserva como `fecha_publicacion` su día ISO (2022-10-13 a 2026-12-04). La API publica además la relación oficial de adjuntos por entrada (`wp:attachment`); se conserva el endpoint de esa relación para lectura posterior.
- [Tablón virtual de la sede electrónica](https://sede.esparragalejo.es/portal/noEstatica.do?opc_id=268&pes_cod=-1&ent_id=19&idioma=1) — enlazado desde la sede como “TABLÓN DE ANUNCIOS”. El sitio obtiene públicamente el contenido mediante el endpoint JSON [tablonElectronico.do](https://sede.esparragalejo.es/sede/tablonElectronico.do?pes_cod=-1&ent_id=19&idioma=1), con un token CSRF de lectura pública. La respuesta observada contiene 37 expedientes y 477 documentos expuestos. Se conservan el título, fechas indicadas, expediente/código, tipo/procedimiento, identificador y enlaces oficiales de verificación documental.
- [Página principal municipal](https://esparragalejo.es/) enlaza el archivo de anuncios y muestra avisos destacados. No es una fuente adicional separada: esos avisos se deduplican con el archivo y la sede cuando coinciden por título normalizado y fecha.

La unión suma 557 entradas del archivo y 514 filas de la sede; 297 coincidencias se fusionaron por título y fecha, dejando 774 registros. Cada registro tiene ID con espacio de nombres estable (`esparragalejo-wp-*`, `esparragalejo-sede-exp-*` o `esparragalejo-sede-doc-*`). Todos los 774 tienen URL HTTP(S) absoluta y fecha de publicación documentada. En la unión quedaron disponibles 37 categorías/procedimientos originales, 37 referencias de expediente, 474 filas de documento con enlace de verificación y 557 relaciones de adjuntos del archivo municipal. Los anuncios nuevos quedan en `clase: pendiente`.

La sede electrónica responde con un certificado que no superó la validación TLS de este entorno. Se pudo leer sin autenticación una página pública y su POST JSON con el token que esa misma página publica; el lector usa esa excepción únicamente para la sede y conserva la validación TLS normal para la web municipal. El recorrido en vivo terminó sin errores de páginas ni topes. El feed RSS municipal no se recorrió aparte porque replica el mismo archivo y ofrece una vista menos completa.

## Alcance y fuentes relacionadas

La [página del BOP de Badajoz](https://www.dip-badajoz.es/bop/) es un boletín provincial general, no un tablón municipal dedicado, y queda fuera de esta captura. El Ayuntamiento señala que los expedientes nuevos de contratación se publican en la [Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/); es un servicio de contratación separado, también fuera del alcance. Se anotan como enlaces de consulta, sin marcar por ello incompleto el tablón municipal. Bandomóvil replica comunicados municipales, pero no se verificó como un tablón o boletín oficial municipal separado.

## Planeamiento y otras salidas

La Junta de Extremadura ofrece el visor oficial [SITEX — planeamiento urbanístico](https://sitex.juntaex.es/SITEX/planeamiento), y el municipio publica ocasionalmente documentos de modificaciones de las NNSS dentro del archivo general de anuncios. En esta revisión no se verificó una colección municipal estructurada de proyectos con endpoint estable, expedientes y geometrías descargables que pueda alimentar la salida normal de proyectos. Por ello `proyectos.enabled: false`; la captura de anuncios sigue incluyendo los avisos urbanísticos publicados en ambos tablones. No se inventan coordenadas. Licencias y calendario quedan desactivados y `geocode.jitter_missing: false`.

## Validación y evidencia

- `/home/pablo/.local/state/homes-luna-municipios/jobs/esparragalejo/1/workspace/evidence/anuncios.jsonl`: salida de la captura en vivo solicitada.
- `/home/pablo/.local/state/homes-luna-municipios/jobs/esparragalejo/1/workspace/evidence/anuncios_state.json`: `rows: 774`, `clicks: 8` (6 páginas REST, página de tablón y consulta JSON), `complete: true`.
- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_esparragalejo -v`: 3 pruebas correctas. Cubren un aviso no urbanístico, recorrido de dos páginas y metadatos/URL oficial del tablón de la sede.
