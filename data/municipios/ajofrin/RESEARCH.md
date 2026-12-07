# Ajofrín (45001): fuentes municipales

## Anuncios oficiales

- Tablón oficial en la sede electrónica Gestiona: <https://ajofrin.sedelectronica.es/board/>. El sitio municipal enlaza a esta sede desde su [portada](https://ajofrin.es/). La página de inicio de la sede, <https://ajofrin.sedelectronica.es/info.0>, expone un resumen del tablón; se comprobó que contiene los mismos tres documentos que `/board/`.
- Lectura en directo del 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` en `evidence/`: estado `ok`, **3 anuncios**, **0 clics de paginación**, `truncated: false`, `complete: true`. Se guardaron `anuncios.jsonl`, `anuncios_state.json` y capturas HTML de la portada de la sede, el tablón y un documento de muestra en ese directorio.
- La página del tablón no ofrece enlace «Mostrar más» ni una vista de archivo histórico. El lector compartido no aplicó filtros por categoría, fecha o palabras; recorrió las tres filas devueltas por la vista pública actual. El documento de muestra incluye «Descargar una copia» en la vista previa; la URL estable de vista previa se conserva en cada anuncio.

| Fecha de publicación | Título | Categoría original | Procedimiento original | Expediente | Fecha fin |
| --- | --- | --- | --- | --- | --- |
| 2026-12-03 | CERE-N1.EleccMunicipales.2027 (sep26) | Anuncios | Elecciones | 788/2026 | No indicada |
| 2026-10-02 | Cartel PAAE 2026 TO. Muévete. Fisioterapia | Empleo Público | Subvenciones Solicitadas a Otra Administración | 283/2026 | No indicada |
| 2026-09-09 | Cartel PAAE 2026 TO. Mantenimiento y conservación | Empleo Público | Subvenciones Solicitadas a Otra Administración | 283/2026 | No indicada |

Los datos originales completos, URLs e IDs `gestiona-*` están en `evidence/anuncios.jsonl`; las fechas están normalizadas a ISO-8601 y `clase` queda `pendiente` para clasificación posterior.

### Alcance y fuentes relacionadas

- El portal municipal conserva un enlace a la anterior sede <https://sedeajofrin.eadministracion.es>. Al comprobarlo en lectura pública, redirigió a `/Comun/Errores/wfrErrorGeneral.aspx`; su ruta `/Tablon` devuelve 404. No expone un tablón o archivo histórico verificable. La sede Gestiona enlazada actualmente desde el menú municipal sí respondió con HTTP 200.
- El menú de la sede incluye «Archivo», pero lleva al catálogo de trámites y ofrece «Solicitud de Consulta de Fondos del Archivo», no un archivo de anuncios.
- La [página municipal de ordenanzas](https://ajofrin.es/ordenanzas/) publica normativa. No se halló en ella otro tablón o boletín de anuncios que complemente la sede.
- El [Boletín Oficial de la Provincia de Toledo](https://bop.diputoledo.es/) es un boletín provincial general; no se encontró un archivo de ediciones dedicado exclusivamente a Ajofrín. No se incluye como fuente municipal. El [Perfil del Contratante municipal](https://ajofrin.es/perfil-del-contratante/) remite a contratación separada, fuera de este tablón.

**Límite histórico:** la captura completa cubre los anuncios actualmente expuestos por el tablón oficial. No se verificó un archivo público de anuncios ya retirados; el enlace a la sede anterior no permitió recuperarlo. Este límite no indica una página actual fallida ni afecta a `truncated: false` de la captura vigente.

## Planeamiento municipal

- Fuente oficial: [POM de Ajofrín](https://ajofrin.es/pom/). La página afirma que el Plan de Ordenación Municipal fue aprobado en 2014 y ofrece **80 documentos PDF** del plan. El adaptador publica un registro estable del POM y conserva los enlaces de todos los documentos.
- La fuente acredita solo el año 2014; no se asigna día ni fecha ISO inventada. El registro no incluye geometría. Es un documento municipal de planeamiento vigente, no un inventario comprobado de expedientes de desarrollo activos.
- La página municipal declara que su POM fue aprobado en 2014; su inventario documental ofrece memorias, normativa, información y planos de ordenación. No se verificó otra fuente oficial estructurada de proyectos urbanísticos vigentes.

## Configuración de cobertura

- `anuncios.enabled: true`, `anuncios.board_url` fijado al tablón Gestiona oficial.
- `proyectos.enabled: true` por el POM municipal publicado.
- `licencias.enabled: false`: no se verificó un registro público fiable de licencias concedidas.
- `schedule.enabled: false`; `geocode.jitter_missing: false`.
