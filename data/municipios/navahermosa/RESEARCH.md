# Navahermosa — INE 45109

Investigación y captura verificadas el 5 de diciembre de 2026. La captura usa
solo lectura pública y el lector Gestiona compartido.

## Tablón oficial y alcance

- **Tablón municipal activo:** <https://navahermosa.sedelectronica.es/board/>.
  La portada oficial del ayuntamiento, <https://navahermosa.es/>, enlaza su
  “TABLÓN DE ANUNCIOS MUNICIPAL” a esta sede. La tabla ofrece “Mostrar más”
  mediante Wicket; el lector mantiene la sesión y recorre todas las páginas,
  sin filtrar por materia, categoría ni fecha.
- **Página municipal de Bandos:**
  <https://navahermosa.es/ayuntamiento/gobierno/bandos/>. Es una página
  informativa sin listado ni archivo de bandos. Su botón “Acceder” apunta a
  <https://navahermosa.sedelectronica.es/board/974e6d5e-f59b-11de-b600-00237da12c6a/>;
  esa ruta oficial respondió HTTP 200, pero no mostró filas ni controles de
  paginación. No constituye una segunda lista accesible.
- La portada, el enlace de bandos y la página de perfil del contratante enlazan
  el tablón de la sede. No se encontró otro tablero municipal o archivo de
  edictos accesible. No se encontró una gaceta municipal separada.
- El BOP de Toledo es un boletín provincial general; no se incorporó como feed
  municipal. La página municipal de ordenanzas enlaza publicaciones del BOP
  concretas, pero no es un archivo de avisos y edictos. Del mismo modo, el
  servicio general de contratación no se añade como fuente: no es un tablón
  municipal ni un archivo oficial dedicado exclusivamente a Navahermosa.

## Captura y campos

Ejecución requerida de `municipio.anuncios_runner.update` con
`manifest._output_dir = evidence/`:

- Estado `ok`, **38 avisos**, `clicks: 3`, `truncated: false`, `complete: true`.
- Se visitó la portada `/board/` y se realizaron tres llamadas AJAX “Mostrar
  más” en la sesión Wicket; son cuatro respuestas de listado en total. El
  inventario terminó sin botón “Mostrar más”.
- Identificadores Gestiona estables y únicos basados en el host de la sede y el
  UUID de cada documento.
- Cada fila expone título, expediente, procedimiento, categoría, descripción,
  fecha de publicación y enlace oficial `preview-document` cuando están
  presentes. La fecha más antigua mostrada fue **2025-12-04** y la más reciente
  **2026-12-01**. El listado no muestra fecha de fin.
- Recuento de categorías disponibles: Empleo Público 35, Anuncios 2 y
  Ordenanzas y reglamentos 1. Se capturaron todas las categorías devueltas por
  la tabla. El enlace `preview-document` permite consultar el documento; la
  página individual ofrece una descarga y una previsualización PDF con URL
  generada por sesión, pero el listado no expone una URL de adjunto estable.
  Se conserva el enlace de previsualización oficial en cada aviso.
- No había vacíos de página, cap, repetición ni error intermedio. El límite
  general del lector es 60 llamadas de paginación y no se alcanzó.

Evidencia local de la lectura: `evidence/anuncios.jsonl`,
`evidence/anuncios_state.json`, `evidence/source-capture.json` y las respuestas
HTML `evidence/gestiona-page-01.html` a `gestiona-page-04.html`. Se guardaron
también páginas oficiales de portada, bandos, urbanismo, la ruta heredada y una
previsualización de aviso en `evidence/`.

## Urbanismo y otras coberturas

La página municipal <https://navahermosa.es/ayuntamiento/gobierno/normas-de-urbanismo/>
publica Normas Subsidiarias, planos rústico y urbano, un extracto de modificación
puntual y un enlace a “Urb. Rio Cedena”. Es un inventario de documentos de
ordenación, no un registro fiable y actualizado de proyectos o expedientes
municipales en curso: no aporta estados ni fechas por proyecto. Por ello
`proyectos.enabled: false`; la captura de anuncios sigue incluyendo los avisos
urbanísticos que aparezcan en el tablón. Licencias y calendario también quedan
desactivados porque no se verificó una fuente pública fiable para ellos.
No se inventan fechas ni coordenadas.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_navahermosa -v`:
  correcto (1 test).
- La prueba sintética pasa por varias páginas y conserva avisos de empleo,
  contratación y otra categoría; valida el número de llamadas, el fin de
  paginación y las fechas explícitas.
- Captura local en vivo con `anuncios_runner.update`: 38 registros, 3 llamadas
  de paginación, completa y sin truncar.
