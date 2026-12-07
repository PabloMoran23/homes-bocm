# Ullastrell: fuentes y captura

## Fuentes oficiales comprobadas

- Tablón municipal actual (Gestiona): https://ullastrell.eadministracio.cat/board/
- Portal de sede electrónica, que muestra el anuncio destacado: https://ullastrell.eadministracio.cat/info.0
- Página municipal del tablón: https://www.ullastrell.cat/ajuntament/informacio-oficial-transparencia/tauler-danuncis
- Convocatorias de personal y acceso al mismo tablón: https://www.ullastrell.cat/ajuntament/informacio-oficial-transparencia/convocatoria-de-personal
- Antiguo e-Tauler enlazado desde la web municipal: https://tauler.seu.cat/inici.do?idens=829000000 (redirige a https://tauler.seu-e.cat/inici?idEns=829000000; el destino es una aplicación de una página, no se verificó un archivo público legible). La web municipal indica que los anuncios anteriores a 2015 se consulten en CIDO; no se trata de la fuente del tablón vigente.
- Normativa urbanística municipal: https://www.ullastrell.cat/ajuntament/informacio-oficial-transparencia/normativa/normativa-urbanistica

El portal municipal identifica el e-Tauler como canal de edictos y enlaza su acceso. La página de convocatorias remite también al tablero electrónico para publicaciones activas, mientras que los archivos CIDO se refieren a convocatorias. El tablón Gestiona es el lector actual y se lee íntegramente con el lector compartido, sin filtros por materia. Se incluye el BOP de Barcelona solo como enlace de contexto: no se captura el BOP general ni el servicio de contratación separado.

No se verificó un feed municipal fiable de proyectos de planeamiento. La página de normativa urbanística es documentación normativa, no un registro integral de proyectos o expedientes. Por ello `proyectos.enabled` y `schedule.enabled` están desactivados. `licencias.enabled` también está desactivado por ausencia de un registro público fiable de licencias concedidas.

## Captura en vivo

Lectura de solo consulta a `https://ullastrell.eadministracio.cat/board/`, realizada con `municipio.anuncios_runner.update` y `manifest._output_dir` apuntando a `evidence/`.

- Estado: correcta, completa; cero páginas adicionales (el tablero no presentó control de paginación en esta lectura).
- Filas capturadas: 1. No hubo duplicados.
- Anuncio: “Anunci d'aprovació provisional en el BOP”. Categoría original `Anuncis`; procedimiento `Aprovació o Modificació d'Ordenança Fiscal Reguladora`; expediente `763/2026`.
- Descripción publicada: “ANUNCI D’EXPOSICIÓ PUBLICA, EMÈS PER L’AJUNTAMENT D’ULLASTRELL, DELS ACORDS PROVISIONALS DE MODIFICACIÓ DE LES ORDENANCES FISCALS REGULADORES DELS TRIBUTS MUNICIPALS PER L’ANY 2027”.
- Fecha de publicación explícita: 2026-10-26. No se publicó fecha final.
- Documento público: https://ullastrell.eadministracio.cat/preview-document/4a3407b9-a4d8-4c14-97c0-860b887a355e
- Metadatos de fila: URL de origen y de documento, identificador estable derivado de sede y documento, título, descripción, expediente, procedimiento, categoría y fecha de publicación.
- Cobertura parcial: captura de lo actualmente expuesto en el tablón. El destino del antiguo e-Tauler redirige a una aplicación cliente y no se validó un archivo descargable; los anuncios históricos previos a 2015 se remiten externamente a CIDO. El resultado actual no está vacío ni es inaccesible.

## Evidencia y validación

Los archivos `anuncios.jsonl` y `anuncios_state.json` de la ejecución están en el directorio de evidencia del lote. La prueba local verifica la conservación de un anuncio de empleo (no urbanismo) y una lectura con segunda página mediante respuestas deterministas.
