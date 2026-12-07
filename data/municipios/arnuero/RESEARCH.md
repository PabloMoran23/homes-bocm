# Arnuero: fuentes y captura municipal

## Tablón oficial

- Tablón municipal vigente: <https://arnuero.sedelectronica.es/board/>.
- Página de inicio de la sede, que enlaza el tablón: <https://arnuero.sedelectronica.es/info.0>.
- Réplica municipal o tablón dedicado adicional: no se localizó otro durante la revisión de la web municipal y la sede.
- Archivo público: la página y el HTML público revisados exponen los anuncios vigentes y el control «Mostrar más», pero no un filtro, enlace ni lista de archivo/histórico. No se halló un endpoint público de archivo. Por eso la captura es el tablón expuesto actualmente; la sede no ofreció una lista histórica adicional que se pudiera recorrer.

El manifest usa el lector común de Gestiona con `anuncios.enabled: true` y la URL oficial. El lector conserva todos los anuncios sin filtrar categorías ni fechas, y sigue la llamada Wicket «Mostrar más» con la sesión pública. El recorrido vivo terminó sin truncamiento.

## Captura de evidencia

Ejecución local mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`:

- Estado: `ok`; 11 anuncios; 1 llamada «Mostrar más»; `truncated: false`; `complete: true`.
- Páginas/solicitudes: `https://arnuero.sedelectronica.es/board/` y una petición AJAX de continuación al host oficial `arnuero.sedelectronica.es` (dos solicitudes en total).
- Todos los 11 registros tienen fecha de publicación documentada por la sede. Fechas ISO observadas: 2024-12-19, 2026-04-15, 2026-09-25, 2026-11-12, 2026-11-14, 2026-11-18, 2026-11-19 y 2026-11-29.
- Categorías originales: Anuncios (7), Ayudas y Subvenciones (2), Presupuesto (1), Urbanismo (1).
- Los 11 registros contienen título, expediente, procedimiento, categoría, descripción, fecha, ID de documento, URL absoluta de previsualización y sede de origen. Se conserva `clase: pendiente` para clasificación posterior.
- La muestra incluye categorías no urbanísticas como Presupuesto, Ayudas y Subvenciones y Anuncios. El anuncio de planeamiento «ANUNCIO BOC 12.11.2026 APROB. INICIAL E.D. ESPECIAL SUNCQ04. CB ORTIZ SAN EMETERIO(446-2026)» también se capturó en la categoría original Urbanismo.
- Evidencia local: `evidence/anuncios.jsonl`, `evidence/anuncios_state.json` y copia del HTML inicial `evidence/board_initial.html`.

La captura representa la lista vigente expuesta en la fecha de ejecución, no un archivo histórico. No se encontraron avisos sin fecha en esta lectura. No se incorporó el BOC general ni un servicio separado de contratación: son fuentes externas al tablón municipal y la sede no presentó un espejo municipal de archivo que requiriera incluirlos.

## Planeamiento y proyectos

- Página institucional del PGOU: <https://www.ayuntamientoarnuero.org/ordenacion-territorio/pgou/>. Describe el PGOU aprobado definitivamente en 2013 y ofrece documentación de consulta enlazada desde la sede (memorias, normativa, catálogo y cartografía).
- Página institucional de ordenación territorial: <https://www.ayuntamientoarnuero.org/ordenacion-territorio/>.
- Plan Especial de Isla: <https://www.ayuntamientoarnuero.org/ordenacion-territorio/plan-especial-isla/>.

Estas páginas permiten consultar instrumentos e información de planeamiento, pero en la revisión no se encontró un inventario municipal actualizado de expedientes/proyectos ni una lista dinámica fiable de actuaciones que se pueda capturar como feed de proyectos. Por esa razón `proyectos.enabled` queda en `false`; las publicaciones municipales concretas de planeamiento siguen entrando desde el tablón de anuncios. El PGOU existente no se trata como un expediente nuevo ni se le asigna una fecha no publicada en la página.

Licencias y schedule permanecen desactivados. No se asignan coordenadas.
