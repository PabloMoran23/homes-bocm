# Casalarreina — fuentes y cobertura

## Tablón municipal

- Fuente oficial consultada: [Tablón de anuncios de la sede electrónica](https://casalarreina.sedelectronica.es/board/), plataforma Gestiona. La [portada de la sede](https://casalarreina.sedelectronica.es/info.0) también enlaza el tablón. Configurado con el lector compartido `municipio.gestiona_board`; el lector sigue el botón «Mostrar más» de Wicket cuando está presente, deduplica por ID estable y señala páginas fallidas o límites como captura truncada.
- Captura en vivo: 2026-12-06. Página del tablón leída: 1; anuncios: 1; páginas adicionales/clics: 0; `truncated: false`, `complete: true`. La respuesta mostró un único anuncio y no mostró control de paginación.
- Metadatos de la fuente para el aviso: fecha de publicación 2026-11-04, título «ANUNCIO DE APROBACION INICIAL», expediente 293/2026, procedimiento «Aprobación o Modificación de Ordenanza Fiscal Reguladora», categoría original «Ordenanzas y reglamentos», descripción «ORDENANZA MUNICIPAL REGULADORA DEL USO MANTENIMIENTO Y MEJORA DE LOS CAMINOS RURALES» y enlace al documento en la sede. El pipeline lo deja como `pendiente` para clasificación posterior.
- Evidencia preservada: `evidence/casalarreina_board_2026-12-06.html`, `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- No se encontró una opción de archivo histórico en la página del tablón ni una paginación visible en la respuesta capturada. La página municipal [casalarreina.es](https://www.casalarreina.es/) ofrece noticias y enlaza la sede, pero no se presenta como tablón oficial de edictos ni como archivo del tablón. La portada indexada de la sede ha mostrado noticias de tablón anteriores, aunque su contenido varía respecto a la tabla viva capturada; por ello queda registrada como página de entrada, no como una fuente paralela confirmada ni como archivo. La lectura directa de `info.0` en esta captura redirigió en bucle; el tablón en `/board/` sí respondió correctamente.
- El [Boletín Oficial de La Rioja](https://web.larioja.org/bor-portada/) publica anuncios provinciales y puede ser útil para localizar publicaciones legales, pero no es un espejo dedicado al tablón municipal. No se incorpora como feed, de acuerdo con el alcance del adaptador.

## Planeamiento y otros feeds

- El Gobierno de La Rioja ofrece un [Sistema de Información Urbanística (SIU)](https://siu.larioja.org/mapa_municipio.php?cod_ine=042) con una vista específica de Casalarreina. La página enumera el Plan General Municipal, seis modificaciones puntuales, una ficha interpretativa y el Plan Parcial del Sector R-4 (9 títulos en total). El propio visor advierte que la información no tiene validez jurídica y que los expedientes definitivamente aprobados deben consultarse en el Ayuntamiento. `proyectos.enabled: true` conserva esos títulos como inventario y los marca `publication_ready: false`, sin fechas ni geometría inferidas. La fuente fue accesible por el visor web; el acceso HTTP directo desde el entorno de captura devolvió 403, por lo que la cobertura de proyectos es parcial: se registran los títulos visibles, no se descargan ni verifican individualmente sus documentos. El boletín general no se usa como feed de proyectos.
- Licencias y agenda de obras deshabilitadas: no se verificó un registro público fiable de licencias ni un calendario oficial de ejecución. No se infieren fechas ni coordenadas.

## Validación

- `python -m unittest municipio.test_casalarreina`: 2 pruebas correctas. Una cubre un aviso de empleo (no urbanismo) y los metadatos de origen; otra verifica la unión de avisos de dos páginas mediante el lector compartido.
- `municipio.anuncios_runner.update` ejecutado con `_output_dir=evidence/`: `status=ok`, 1 aviso, 0 clics, captura completa.
