# Llombai: fuentes y captura

## Tablón municipal

Fuente principal: [Tablón de anuncios de la Seu Electrònica de Llombai](https://llombai.sedelectronica.es/board/), plataforma Gestiona en el dominio oficial del ayuntamiento. El manifest fija esta URL y activa `municipio.gestiona_board`, que mantiene la sesión y recorre el control “Mostrar más” cuando exista. No se filtra por tema, categoría ni fecha. Los identificadores son los de documento de Gestiona con el host en el hash, estables entre lecturas.

También se revisaron la [página municipal de Transparència](https://llombai.es/transparencia/) y su sección [Instàncies, ordenances i edictes](https://llombai.es/transparencia/instancies-ordenances-i-edictes/). Esta última ofrece modelos y formularios (instancia general, solicitudes y trámites), no publicaciones/edictos, por lo que no se trata como otro feed. La portada municipal enlaza a la misma Seu Electrònica. No se encontró un archivo de avisos separado en el portal municipal. El [BOP de València](https://bop.dival.es/) es un boletín provincial general; queda fuera del alcance de la captura municipal y puede servir como enlace de contexto para publicaciones municipales.

## Captura local

Lectura real con `municipio.anuncios_runner.update`, cargando el manifest de Llombai y estableciendo `manifest._output_dir` a `evidence/`:

- Resultado: `status=ok`, 7 avisos, 0 clics de paginación, `truncated=false`, estado `complete=true`.
- Páginas visitadas: `https://llombai.sedelectronica.es/board/` (una página; el tablón no mostró “Mostrar más”). No se produjo fallo ni límite.
- Metadatos de los 7 registros: identificador estable, UUID del documento, enlace absoluto al documento/preview, título, expediente, procedimiento, categoría, descripción y fecha explícita de publicación. Ningún registro mostró fecha de fin ni adjuntos como campos independientes.
- Categorías originales: Pressupost (2), Òrgans de govern (1), Ocupació pública (2), Anuncis (1), Ordenances i reglaments (1).
- Fechas explícitas de publicación disponibles: 2026-12-04 (2), 2026-12-03 (1), 2026-11-17 (2), 2026-11-03 (2). El runner marca los siete como `pendiente` para clasificación posterior.
- Ejemplos capturados incluyen dos modificaciones presupuestarias, una convocatoria de pleno, resultados de una bolsa de auxiliar administrativo, aprobación inicial del plan local de quemas y modificación de ordenanza fiscal del IBI; no se excluyeron categorías no urbanísticas.
- Evidencia conservada: `evidence/anuncios.jsonl`, `evidence/anuncios_state.json` y respuesta HTML original `evidence/llombai_board.html`.

La cobertura es la lista pública que la plataforma municipal presenta como tablón activo en la lectura. No se afirma que la página exponga un histórico más allá de lo mostrado actualmente; no se encontró un archivo público independiente durante la revisión. El resultado actual no está bloqueado ni truncado.

## Planeamiento y otras fuentes

El [documento de consulta previa del Ayuntamiento](https://llombai.es/wp-content/uploads/2020/10/consulta_publica_previa.pdf) identifica las Normas Subsidiarias como planeamiento municipal vigente y describe el inicio de revisión del Plan General. La Generalitat Valenciana mantiene información del [Registro Autonómico de Instrumentos de Planeamiento Urbanístico (REPLA)](https://sede.gva.es/es/detall-tramit?id_proc=20054); esa página documenta el procedimiento de inscripción, pero no ofrece en la fuente verificada un inventario descargable y consultable de expedientes de Llombai. Por ello no se habilita un feed separado de proyectos (`proyectos.enabled=false`) ni se confunde el tablón de anuncios con un inventario de planeamiento. La referencia estatal [Base de datos de planeamiento general municipal](https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/planeamiento-urbanistico/Comunidad%20Valenciana.pdf) registra las Normas Subsidiarias de Llombai de 1982, como contexto, no como feed incremental.

No se verificó un registro público fiable de licencias concedidas (`licencias.enabled=false`). El calendario municipal queda desactivado; no se usa coordenada ni se aplica jitter (`geocode.jitter_missing=false`).

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_llombai` pasa dos pruebas deterministas: conserva un aviso de empleo (no urbanismo) y recorre una segunda página del lector compartido sin duplicar registros.
