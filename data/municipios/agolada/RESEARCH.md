# Agolada: fuentes y captura

## Anuncios municipales

- Tablón oficial de la sede electrónica: <https://agolada.sedelectronica.gal/board/>. La sede identifica el sitio como la sede electrónica de Agolada y enlaza el tablón desde su navegación pública.
- Página de entrada de la sede: <https://agolada.sedelectronica.gal/info.0>. Su bloque «Taboleiro de anuncios» muestra avisos recientes y el control «Máis publicacións», que lleva al tablón completo.
- Captura en vivo realizada el 2026-12-06 mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`. Resultado: 8 avisos, 1 página consultada, 0 clics/páginas adicionales, `truncated=false`, `complete=true`. HTML fuente conservado en `evidence/agolada-board-2026-12-06.html`; filas normalizadas en `evidence/anuncios.jsonl` y estado en `evidence/anuncios_state.json`.
- Los 8 avisos traen título/documento, expediente, procedimiento, categoría, descripción, URL de documento y fecha de publicación. La fecha de publicación está disponible en 8/8 filas; el tablón no ofrece fecha final. Las fechas documentadas abarcan 2025-07-31 a 2026-12-04. Categorías originales: Anuncios (3), Emprego Público (3) y Orzamento (2). Se conservaron también procedimientos y categorías tal como aparecen, sin filtrado.
- La tabla `/board/` no ofreció enlace de continuación, paginador ni archivo separado en la captura. El listado incluye documentos desde 2025 y los anuncios accesibles actualmente; no se afirma cobertura de avisos retirados que la sede ya no expone. No se halló un archivo histórico público separado en la navegación del tablón.
- La sede enlaza además el Perfil de contratante, pero es una plataforma de contratación separada y no forma parte del tablón municipal. El BOPPO general de Pontevedra es otro canal provincial y queda fuera de esta captura por no ser un archivo dedicado a Agolada. Enlaces útiles: <https://agolada.sedelectronica.gal/> y <https://boppo.depo.gal/>.
- El portal municipal <https://agolada.es/actualidade/novas> publica noticias municipales, pero no se identificó allí un segundo tablón o archivo oficial de anuncios separado; las convocatorias citan el tablón de la sede como lugar formal de publicación. No se incorporaron noticias generales como si fueran avisos del tablón.

## Planeamiento / proyectos

- Feed documental oficial: SIOTUGA, Xunta de Galicia. Documento municipal publicado: <https://siotuga.xunta.gal/siotuga/documentos/urbanismo/AGOLADA/documents/6036no001.pdf>.
- El PDF es una modificación puntual de las Normas Subsidiarias de planeamiento de Agolada. El documento está fechado en octubre de 1990 y menciona las Normas Subsidiarias aprobadas el 1987-05-14 y publicadas en BOP el 1987-08-04. No se asignó fecha ISO al proyecto: las diligencias manuscritas de aprobación del escaneo son parcialmente ilegibles y contradictorias. No se capturaron coordenadas ni geometría.
- La ruta de índice de SIOTUGA <https://siotuga.xunta.gal/siotuga/documentos/urbanismo/AGOLADA/> devolvió HTTP 403 en la consulta directa. El documento oficial se verificó mediante su URL directa, por lo que `proyectos.enabled` permanece activo y el adaptador emite el registro verificable. Cobertura parcial: el índice bloqueado impide asegurar que este sea el único expediente o instrumento publicado para Agolada.

## Otras fuentes

- `licencias.enabled: false`: no se verificó un registro público fiable de licencias concedidas.
- `schedule.enabled: false`: no se encontró un calendario oficial de sesiones publicadas que requiera captura.
- El código INE es `36020`, la provincia es Pontevedra y la comunidad autónoma es Galicia.
