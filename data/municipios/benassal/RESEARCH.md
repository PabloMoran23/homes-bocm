# Benassal — INE 12026

Verificación y captura pública de 2026-12-06. Las publicaciones nuevas quedan
marcadas `pendiente` para clasificación posterior.

## Fuentes de anuncios

- [Tablón oficial de la Sede Electrónica de Benassal](https://benassal.sedelectronica.es/board/) — HTTP 200. Es un tablón esPublico Gestiona. Se configura el lector compartido, sin filtros por materia, categoría ni fecha. En la lectura del 2026-12-06 se recorrió una página (0 clics «Mostrar más»), con 1 aviso; `truncated: false` y `complete: true`.
- [Inicio de la sede](https://benassal.sedelectronica.es/info.0) — HTTP 200. Su resumen del tablón enlaza el mismo aviso y no presenta una segunda lista.
- [Portal de transparencia](https://benassal.sedelectronica.es/transparency/) — HTTP 200. Expone categorías de documentos públicos, incluida normativa, ayudas, contratación, urbanismo y empleo, y enlaza el tablón oficial. Sus categorías son información de transparencia, no un archivo/listado de anuncios; no se extrajeron como avisos.
- No se encontró un archivo histórico público ni otro tablón o boletín municipal dedicado en las páginas oficiales revisadas. El tablón consultado presenta los avisos expuestos actualmente. El BOP de Castellón y el DOGV son boletines generales; no son mirrors municipales dedicados. La sede enlaza el [Perfil de contratante de la Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/wps/portal/plataforma/perfil_contratante/lista_perfiles), un servicio separado, fuera del alcance de captura del tablón. Estos enlaces se consignan como recursos de consulta, no como fuentes omitidas del tablón municipal.

## Captura y metadatos

Captura en vivo mediante `municipio.anuncios_runner.update`, con el directorio de
salida dirigido a `evidence/`. Resultado: 1 aviso, 1 página, sin truncamiento.
Registro capturado:

- [Documento oficial](https://benassal.sedelectronica.es/preview-document/2caeda37-8dd2-44fd-9bbc-092c488c8b02): «Edicto inicio exp. notarial de dominio para inmatriculación de finca no inscrita, sita en calle Loreto».
- Fecha de publicación expresamente mostrada: `2026-11-27`.
- Expediente: `627/2026`; categoría original: `Anuncios`; procedimiento: `Certificados o Informes`.
- Descripción publicada: «Edicto inicio exp. notarial de dominio para inmatriculación de finca no inscrita, sita en calle Loreto.» El documento del aviso se muestra en el preview oficial. Para acceder al PDF fue necesario reutilizar la cookie pública de la sesión del preview; se conservó como evidencia.

Evidencias locales: `evidence/anuncios.jsonl`, `evidence/anuncios_state.json`,
`evidence/benassal-board-source.html`, `evidence/benassal-home-source.html`,
`evidence/benassal-transparency-index-source.html`,
`evidence/benassal-notice-preview-source.html` y
`evidence/benassal-notice-document.pdf`.

## Planeamiento, licencias y alcance

No se verificó un inventario o feed municipal fiable de proyectos de planeamiento
que sustente el flujo normal de proyectos, por lo que `proyectos.enabled: false`.
Las publicaciones de planeamiento que aparezcan en el tablón se capturan allí
como avisos. La sede ofrece trámites para solicitar informes urbanísticos y
licencias, pero no un registro público verificado de licencias concedidas;
`licencias.enabled: false`. `schedule.enabled: false`; no se habilita geocodificación
ni se inventan coordenadas.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_benassal`
ejecutó 2 pruebas correctamente. Cubren un aviso no urbanístico con los metadatos
originales y la paginación del lector compartido ante una segunda página.
