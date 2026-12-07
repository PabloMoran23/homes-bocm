# Guijo de Galisteo: fuentes de publicaciones municipales

## Captura oficial

- Tablón de anuncios de la sede electrónica municipal (Gestiona): <https://guijodegalisteo.sedelectronica.es/board/>.
- Inicio de la sede: <https://guijodegalisteo.sedelectronica.es/>. La raíz redirigía en bucle al consultarla durante esta revisión; la URL directa `/board/` sí respondió con el tablón.
- El lector compartido `municipio.gestiona_board.read_board` recorrió la primera página y un clic «Mostrar más». Captura de 2026-12-06: 17 avisos, 1 clic, `truncated=false` y `complete=true`; la paginación terminó según la respuesta de Gestiona.
- La captura es inclusiva. Categorías originales: `Ayudas y Subvenciones` (11) y `Anuncios` (6). Procedimientos: `Concesión de Subvenciones` (9), `Subvenciones Solicitadas a Otra Administración` (5), `Licencias Urbanísticas` (2) y `Procedimiento Genérico` (1). No se filtraron anuncios urbanísticos ni de otra materia.
- Metadatos en los 17 registros: título, URL oficial del documento, expediente, descripción, categoría, procedimiento y fecha de publicación. La fecha de fin no aparece en los 17. Fechas de publicación expresas encontradas: 2024-12-04; 2025-11-06, 2025-12-16 y 2025-12-30; 2026-01-30, 2026-02-04, 2026-04-10, 2026-04-22, 2026-05-22, 2026-05-26, 2026-08-26, 2026-08-27, 2026-09-29, 2026-10-27, 2026-11-05 y 2026-11-20.
- No se encontró una ruta de archivo histórico separada en la sede; el tablón accesible corresponde a avisos expuestos. El área «Tablón de anuncios» de la sede está cubierta por este listado. La portada web municipal devolvió HTTP 403 en la consulta directa, y no se verificó un espejo oficial adicional.
- El DOE y el BOP de Cáceres publican también anuncios relacionados con el municipio. Sus buscadores/ediciones son gacetas generales, no un tablón municipal dedicado; no se incorporan como fuentes de captura de este adaptador. La sede municipal ya es la fuente directa del tablón. Enlaces útiles: <https://doe.juntaex.es/> y <https://bop.dip-caceres.es/>.

## Planeamiento y proyectos

- SITEX, el sistema oficial de información territorial y urbanística de Extremadura, mantiene ficha del instrumento «Normas Subsidiarias, modificación 006» de Guijo de Galisteo, estado vigente: <https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/39884>. El registro incluye trámites y documentos, pero no se verificó una interfaz pública que exponga un inventario completo y actualizable de proyectos municipales ni un feed fiable apropiado para la salida ordinaria de proyectos. Por ello `proyectos.enabled=false`; la ficha SITEX es una referencia de planeamiento, no se mezcla con la captura de anuncios.
- El DOE conserva publicaciones del Registro de Instrumentos de Planeamiento Urbanístico, por ejemplo la Modificación puntual n.º 5 de las Normas Subsidiarias, publicada el 2022-03-16: <https://doe.juntaex.es/pdfs/doe/2022/520o/520o.pdf#page=71>. Sirve como referencia oficial y archivo de gaceta, no como feed municipal completo.
- `licencias.enabled=false`, `schedule.enabled=false` y `geocode.jitter_missing=false`. No se registraron coordenadas.

## Verificación

- `python -m unittest municipio.test_guijo_de_galisteo`: 2 pruebas correctas. Incluye un aviso no urbanístico y paginación con unión de registros.
- Captura local ejecutada mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`. Resultado: 17 registros y estado completo, en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
