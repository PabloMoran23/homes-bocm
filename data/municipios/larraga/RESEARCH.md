# Larraga: fuentes y cobertura

## Tablón oficial

- El sitio municipal enlaza «Tablón de anuncios» y «Publicaciones oficiales» a la sede electrónica de Larraga: https://www.larraga.es/ y https://larraga.sedelectronica.es/.
- Fuente configurada: tablón Gestiona https://larraga.sedelectronica.es/board/. La página se identificó como «Sede Electrónica de Larraga - Tablón de anuncios» y respondió públicamente con HTTP 200.
- La captura se hizo el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `_output_dir` en `evidence/`. Resultado: 6 anuncios, 0 clics de paginación, `truncated=false` y `complete=true`; salida preservada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- Se recorrió la lista pública completa. Los seis registros tenían título, expediente, procedimiento, categoría original (`Anuncios`), descripción, fecha de publicación y enlace `preview-document` de la sede. Las fechas publicadas observadas fueron 2026-11-27, 2026-11-03, 2026-10-22 y 2026-10-06 (esta última en tres avisos). No se mostró fecha de fin ni un enlace de adjunto separado en las filas; se conserva el enlace oficial al documento.
- Hay contenido de materias distintas del urbanismo: por ejemplo, «LARRAGA E142000-00018-2026» (Recaudación en Vía de Apremio, publicación 2026-11-27), convocatorias y actas del pleno, y «PUBLICACION BON APROB. DEFINITIVA» (Padrón Fiscal, 2026-10-22). Se capturan todas las filas, sin filtro temático.
- Prueba local determinista: `python -m unittest municipio.test_larraga` pasó (2 tests). La prueba de lector simula dos páginas para verificar la paginación y la conservación de un aviso fiscal no urbanístico. La lectura real del 2026-12-06 tenía una sola página.

## Otras páginas y cobertura

- Página de inicio revisada: https://larraga.sedelectronica.es/info.0. Incluye la entrada «Archivo» dentro de los accesos por área. Al seguirla públicamente, la sede devolvió «Identificación electrónica» en lugar de una lista o archivo de anuncios; no fue posible leer esa sección sin autenticación. La página pública del tablón no ofrece paginación adicional en la lectura capturada. Esta es la limitación conocida de cobertura: los registros históricos detrás de identificación no se incorporan.
- El sitio municipal tiene páginas de noticias y acuerdos municipales, pero no se verificó que sean listados oficiales de anuncios distintos del tablón: https://www.larraga.es/noticias/ y https://www.larraga.es/acuerdos-municipales/. No se usaron como sustituto del tablón.
- No se encontró un inventario municipal independiente y fiable de expedientes de planeamiento; por eso `proyectos.enabled=false`. Los avisos urbanísticos que se publiquen en el tablón oficial sí entran en la captura general.
- El Boletín Oficial de Navarra es un boletín provincial general (https://bon.navarra.es/). El Portal de Contratación de Navarra (https://portalcontratacion.navarra.es/es/) es el servicio oficial de licitaciones de ámbito foral. Son enlaces útiles para búsquedas externas, pero no forman parte de esta captura municipal ni son necesarios para declarar completo el tablón dedicado de Larraga.

## Configuración

Se usa el lector compartido Gestiona (`anuncios.enabled=true`, `anuncios.board_url=https://larraga.sedelectronica.es/board/`). Identidad: INE 31142, Navarra, comunidad autónoma `navarra`. Licencias, agenda y jitter de geocodificación están desactivados.
