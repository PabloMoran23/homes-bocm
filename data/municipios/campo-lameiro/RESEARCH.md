# Campo Lameiro — investigación de fuentes

## Tablón municipal

- Fuente capturada: [Taboleiro de anuncios de la sede electrónica](https://campolameiro.sedelectronica.gal/board/).
- Sede oficial: [inicio](https://campolameiro.sedelectronica.gal/info.0), cuyo enlace «Taboleiro de anuncios» apunta a `/board`. La identidad municipal y esa sede constan también en [FEGAMP](https://www.fegamp.gal/concello/campo-lameiro-o).
- Plataforma Gestiona (`sedelectronica.gal`): se usa el lector compartido `municipio.gestiona_board`; el manifest fija `anuncios.enabled: true` y la URL oficial.
- El listado de portada muestra tres elementos recientes; la ruta `/board/` expone el listado completo visible. La lectura real del 2026-12-06 devolvió 7 anuncios en la página inicial, 0 clics de paginación y `truncated: false`. No se halló un enlace a archivo histórico, paginación adicional ni otro tablón municipal público en la sede. La cobertura se limita a lo que la sede expone en ese listado público.
- Captura: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Siete registros, todos conservados sin filtro; todos marcados `pendiente` por el pipeline. Fechas de publicación expresas: 2025-02-03 (1), 2026-11-05 (1), 2026-11-13 (1), 2026-11-18 (2), 2026-12-01 (1) y 2026-12-03 (1). Rango observado: 2025-02-03 a 2026-12-03. No se mostró fecha de fin en ninguno.
- Los registros traen identificador UUID del documento, expediente, título, categoría y procedimiento originales, descripción y enlace absoluto a la vista oficial del documento. No se añadió fecha no publicada.
- Pruebas deterministas: `python -m unittest municipio.test_campo_lameiro`; cubre un anuncio de empleo (no urbanismo), conservación de metadatos/URL y lectura de una segunda página.

## Fuentes próximas que no forman parte del tablón

- La sede ofrece [Perfil de contratante](https://campolameiro.sedelectronica.gal/contractor-profile-list), un servicio separado de contratación, y la provincia publica el [BOPPO general](https://boppo.depo.gal/). No se incluyen: no se encontró un tablón municipal dedicado o archivo municipal del BOPPO alojado por la Diputación; el BOPPO general y la contratación independiente quedan fuera del alcance de esta captura.
- La web municipal expone [Urbanismo](https://campolameiro.org/urbanismo/) y [Ordenanzas](https://campolameiro.org/ordenanzas/), pero son páginas informativas/documentales y no un segundo tablón o inventario completo de anuncios.

## Planeamiento y proyectos

- La web municipal publica información genérica de urbanismo, pero no se verificó un feed municipal vigente, completo y operativo de publicaciones de planeamiento.
- La Xunta mantiene [planes sometidos a evaluación ambiental](https://medioambiente.xunta.gal/en-curso), con expedientes históricos y registros relativos a Campo Lameiro. Es un registro de evaluación ambiental, no un inventario municipal completo de avisos y publicaciones urbanísticas; por eso `proyectos.enabled: false`. No se generan proyectos desde esa fuente parcial.
- La [ficha de evaluación ambiental del PXOM](https://medioambiente.xunta.gal/en-curso?_aaeRunning_WAR_aae__spage=%2Fportlet_action%2Faae%2FdetalleProxecto%3Fid%3D1324) acredita un trámite de plan, pero no demuestra un feed vigente completo de publicaciones. La [ficha urbanística provincial](https://www.depo.gal/documents/37861/14521313/INFORME_MUNICIPAL_Campo_Lameiro.pdf) refiere un PXOM aprobado en 1996 y en tramitación; se conserva como contexto, no como feed de anuncios.

## Cobertura

No se observó fallo de lectura ni truncamiento en la captura en vivo. La sede expone públicamente solo la lista visible actual; no se encontró un archivo histórico independiente en la sede. La captura no pretende sustituir el BOPPO general, el perfil de contratante independiente ni el registro ambiental de la Xunta.
