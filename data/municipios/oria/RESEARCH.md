# Oria — INE 04070

Verificación y captura pública: 2026-12-06. El resultado actual incluye seis
avisos del tablón electrónico, pero queda marcado parcial por el archivo
histórico oficial enlazado desde la web municipal, que rechaza la lectura
anónima.

## Fuentes de anuncios

- Tablón oficial de la sede Gestiona: <https://oria.sedelectronica.es/board/>.
  HTTP 200; el lector compartido `municipio.gestiona_board.read_board` recorrió
  una página y obtuvo seis filas. No encontró control «Mostrar más» en el HTML
  entregado (0 clics Wicket), y los seis avisos se incorporaron sin filtrar por
  tema. Los identificadores estables se forman con host de sede y UUID de
  documento. La URL de cada registro apunta al documento oficial
  `/preview-document/<UUID>`.
- Histórico del tablón del sitio municipal, alojado en la plataforma de la
  Diputación: <https://www.oria.es/Servicios/cmsdipro/index.nsf/tablon_view.xsp?p=Oria>.
  La URL oficial se descubre en la página de Tablón del Ayuntamiento
  (<https://www.oria.es/Servicios/cmsdipro/index.nsf/tablon_view.xsp?p=Oria>).
  La lectura con validación TLS falla por certificado/hostname; una comprobación
  diagnóstica con TLS sin validar recibe una página «Request Rejected», no el
  archivo. No se sortea el control de acceso. El adaptador intenta consultar
  este enlace y fija `truncated: true`; no afirma que el histórico esté cubierto.

## Captura viva

`municipio.anuncios_runner.update` escribió evidencia en
`/home/pablo/.local/state/homes-luna-municipios/jobs/oria/1/workspace/evidence/`:
seis avisos, `clicks: 0`, `complete: false`. Las fechas de publicación explícitas
van de 2025-12-10 a 2026-11-30; la fuente no expone fechas de fin en las filas
recogidas. Procedimientos originales: Procedimiento Genérico, Subvenciones
Solicitadas a Otra Administración, Concesión de Subvenciones y Autoliquidación.
Categorías originales: Anuncios y Ayudas y Subvenciones. Expedientes: 1283/2026,
99/2026, 185/2025, 457/2026 y 1345/2025. El expediente 457/2026 publica dos
documentos distintos, ambos conservados. Títulos, descripciones, URL de documento,
metadatos y fechas por aviso están en `evidence/anuncios.jsonl`; cada nueva fila
permanece `clase: pendiente`.

La captura confirma avisos diversos, como información pública, subvenciones y un
modelo de autoliquidación; no hay filtro de urbanismo. La página también enlaza
Perfil de contratante, pero no se incorporó el servicio de contratación separado.
El BOP general, BOJA, BOE y otros boletines provinciales/autonómicos son fuentes
distintas y no se consideraron tablones municipales.

## Planeamiento y otras salidas

No se verificó un feed municipal confiable de proyectos o planeamiento que
produzca registros concretos y trazables. La sede ofrece Portal de transparencia
y la página informativa de la Diputación documenta el acceso electrónico, pero
ninguna de las páginas verificadas expone un inventario municipal de actuaciones
urbanísticas. El buscador del MIVAU/Junta sirve de referencia de planeamiento
general, no de feed de proyectos municipales. Por eso `proyectos.enabled: false`;
no se sustituyen actuaciones por una ficha genérica ni se inventan fechas o
geometrías. Licencias y calendario quedan desactivados; `geocode.jitter_missing`
es false.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_oria` — 2 pruebas correctas.
- Prueba determinista de un aviso de empleo con categoría y fecha explícitas.
- Prueba determinista de recorrido de tres registros en varias páginas Wicket,
  deduplicación por documento y fin de paginación.
- Captura en vivo mediante `anuncios_runner.update` con `manifest._output_dir`
  fijado a `evidence/`: seis filas y estado parcial por el archivo histórico.
