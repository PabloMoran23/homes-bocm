# Riotuerto — INE 39064

Verificación en vivo el 2026-12-06. La captura de anuncios devolvió 15 avisos
públicos y completa; la prueba local de paginación pasó. El inventario municipal
de planeamiento también respondió y produjo cuatro documentos, sin fechas ni
geometrías atribuidas.

## Fuentes oficiales y cobertura

- [Tablón de anuncios de la Sede Electrónica de Riotuerto](https://riotuerto.sedelectronica.es/board/)
  — HTTP 200. Es el tablón municipal Gestiona y la fuente de anuncios configurada
  en el manifest. La portada [Inicio](https://riotuerto.sedelectronica.es/info.0)
  repite avisos del tablón. La lista se recorre sin filtros de texto, tema,
  categoría o fecha mediante el lector compartido `municipio.gestiona_board`.
- La lista ofreció la página inicial y una respuesta Wicket de «Mostrar más»;
  el lector visitó dos páginas/respuestas en total (un clic), obtuvo 15 filas
  únicas y terminó con `truncated: false`. Las 15 tienen fecha de publicación
  explícita entre 2026-01-04 y 2026-12-03. Las filas publican título, categoría,
  procedimiento, expediente y descripción; cada una enlaza su documento oficial
  `/preview-document/<UUID>`. Las fechas se normalizan a ISO `YYYY-MM-DD`.
- El HTML consultado no ofrece enlace, filtro ni sección de archivo histórico del
  tablón. La portada no es un segundo listado: reproduce sus avisos. No se halló
  réplica municipal dedicada en otro portal. El BOC general es un boletín
  provincial de propósito general, y el perfil de contratante enlaza la
  plataforma independiente de contratación; ambos quedan fuera de esta captura.
- El ayuntamiento enlaza desde [Urbanismo](https://aytoriotuerto.es/urbanismo/)
  su [inventario de Planeamiento Urbanístico en Transparencia](https://riotuerto.sedelectronica.es/transparency/d2c44d7a-b4af-4809-b83b-f4a57e00d393/).
  Se verificó HTTP 200 y cuatro documentos: `DOCUMENTO AMBIENTAL E_ MODIF
  1_2017`, `MODIFICACIONES 1_2017_revisado`, `MODIFICACION 1_2017` y `PLAN
  ESPECIAL DE PROTECCIÓN Y REFORMA INTERIOR`. El inventario no publica fechas de
  aprobación/publicación ni geometría; esos campos no se inventan.
- La página municipal de [Normativa Urbanística](https://riotuerto.sedelectronica.es/transparency/477479b1-f5c2-4c19-a7e1-9b79ba4b4404/)
  expone además el catálogo de edificaciones en suelo rústico (13 elementos),
  que no es un feed de planeamiento ni un tablón de anuncios. El municipio
  también enlaza [Normativa Municipal](https://aytoriotuerto.es/normativa-municipal/)
  con proyectos en tramitación, ordenanzas y otras disposiciones. Estos listados
  de transparencia no son archivos anunciados del tablón; se mantienen fuera de
  la captura de anuncios. El inventario específico de Planeamiento sí se conserva
  como salida normal de proyectos.

## Captura y datos disponibles

- Lector: Gestiona compartido; `anuncios.enabled: true` y `anuncios.board_url`
  apunta al tablón oficial. El resultado en `evidence/anuncios.jsonl` contiene
  15 registros con clase inicial `pendiente`; categorías/procedimientos
  originales permanecen sin reclasificar.
- Páginas: tablón inicial más una página incremental Wicket; 15 registros,
  15 con fecha de publicación, 15 con documento UUID y enlace, 15 con categoría,
  procedimiento, expediente y descripción. No se identificaron fallos,
  duplicados ni límites de captura.
- Fechas de publicación observadas: 2026-01-04, 2026-01-15, 2026-03-24,
  2026-06-18, 2026-07-01, 2026-07-02, 2026-08-27, 2026-11-05, 2026-11-06,
  2026-11-10, 2026-11-19, 2026-11-24, 2026-11-26 y 2026-12-03.
- Categorías originales: Anuncios (12), Ayudas y Subvenciones (2), Presupuesto
  (1). Procedimientos: Convocatoria de El Pleno (5), Concesión de Subvenciones
  (3), Procedimiento Genérico (3), Calendario Fiscal (1), Modificaciones
  Presupuestarias (1), Certificados o Informes (1), Padrón Fiscal (1).
- Planeamiento: una consulta al inventario oficial, cuatro documentos. El
  manifest habilita `proyectos` para conservar estos registros sin fecha,
  coordenadas o geometría; `licencias` y `schedule` están desactivados y
  `geocode.jitter_missing` es false.

## Evidencia y validación

- `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` son la salida del
  `municipio.anuncios_runner.update` ejecutado con `manifest._output_dir` en
  `evidence/`. Estado: `complete: true`, 15 filas, un clic, sin truncamiento.
- `evidence/source_board.html` y `evidence/source_planning.html` conservan las
  respuestas públicas consultadas; `evidence/proyectos.jsonl` conserva el
  inventario de planeamiento extraído.
- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
  -m unittest municipio.test_riotuerto`: 2 pruebas aprobadas. Cubren extracción
  de inventario y lectura paginada con un aviso de empleo (no urbanismo), además
  de las fechas ISO, categoría y enlaces de documento.
