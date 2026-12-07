# Sinarcas: fuentes oficiales y cobertura

## Tablón municipal

- Tablón completo de la sede electrónica (Gestiona): <https://sinarcas.sedelectronica.es/board/>
- Página principal de la sede, que enlaza el tablón: <https://sinarcas.sedelectronica.es/info.0>
- Sede electrónica: <https://sinarcas.sedelectronica.es/>

La lectura pública del 6 de diciembre de 2026 terminó correctamente con **7 avisos, 0 clics de paginación y `truncated=false`**. La página ofrece una única lista vigente con siete filas y no muestra control «Mostrar más», archivo histórico ni enlace a anuncios caducados. Se guardó la página de inicio, el tablón y las páginas de vista previa y sus PDF en `evidence/`.

Los siete registros tienen fecha de publicación, expediente, procedimiento, categoría original, descripción, URL de vista previa e identificador de documento. El rango de fechas publicado es **2026-03-09 a 2026-11-24**. La sede no publica fecha de fin en estas filas. Se conservaron los títulos y categorías tal como los expone Gestiona; la canalización deja las siete capturas con `clase: pendiente`.

Categorías observadas: Empleo Público (5), Presupuesto (1) y Anuncios (1). Esto describe los datos capturados, no es un filtro. El listado incluye tanto empleo como asuntos presupuestarios y no selecciona por categoría.

Cada URL estable `preview-document/<UUID>` abre la vista oficial del documento. La vista contiene un PDF incrustado con URL temporal asociada a la sesión. La URL PDF consultada sin sesión devolvió HTTP 403; después de abrir primero la sede y la vista previa en una sesión pública anónima, los siete PDF se descargaron correctamente. Los enlaces estables de vista previa se guardan en la captura; los HTML y PDF consultados se conservaron como evidencia local.

## Otras páginas y cobertura

- El Portal de Transparencia de la sede está en <https://sinarcas.sedelectronica.es/transparency>. Expone categorías de documentación, incluida «7. URBANISMO, OBRAS PÚBLICAS Y MEDIO AMBIENTE» (57 documentos). Es un índice documental de transparencia, no otra lista ni archivo de anuncios; se revisó su página pública y se conservó una copia en `evidence/sede-transparency.html`.
- La web municipal <https://www.sinarcas.es/> agotó el tiempo de conexión en el intento de lectura directa. Se comprobó como alternativa la sede electrónica oficial, que responde y enlaza el tablón.
- «Sinarcas Informa» en Bandomovil, <https://www.bandomovil.com/web.php?municipio=sinarcas&pag=0>, es un archivo mixto de noticias, eventos y comunicaciones generales. Se comprobó la primera página y se guardó localmente. No se encontró allí un tablón de edictos o una réplica dedicada del tablón de la sede, por lo que no se incorpora como segunda fuente de avisos formales.
- El perfil de contratante enlazado desde la sede conduce a la Plataforma de Contratación del Sector Público (<https://contrataciondelestado.es/>). Es un servicio de contratación separado, fuera del alcance del tablón municipal.
- El Boletín Oficial de la Provincia de Valencia es una publicación provincial general (<https://bop.dival.es/bop>). No se incorpora como fuente municipal ni se declara incompleto el tablón por no replicar su contenido. Sus edictos útiles se pueden consultar en el propio boletín.

No se halló un archivo histórico del tablón municipal. La captura completa se refiere a la lista vigente expuesta por la sede durante la lectura; no afirma cobertura retrospectiva de anuncios retirados.

## Planeamiento y salida normal de proyectos

El registro oficial de MIVAU [Base de datos de planeamiento general municipal, Comunitat Valenciana](https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/planeamiento-urbanistico/Comunidad%20Valenciana.pdf) identifica Sinarcas (código 46232) con **Normas Subsidiarias, año 2001**. La tabla indica actualización a **2025-05-31**. Es una fuente oficial verificable de planeamiento general, así que `proyectos.enabled` permanece activado y el adaptador emite esa ficha, sin inventar fecha de publicación ni geometría.

La Generalitat también mantiene el conjunto [Planeamiento urbanístico de la Comunitat Valenciana: Clasificación urbanística](https://dadesobertes.gva.es/es/dataset/planeamiento-urbanistico-de-la-comunitat-valenciana-clasificacion-urbanistica), elaborado a partir de planeamiento aprobado por las Comisiones Territoriales. Es una referencia cartográfica informativa, no un registro municipal de avisos. No se ha supuesto que la ficha de planeamiento general incluya todos los expedientes o modificaciones posteriores.

La captura de anuncios es independiente de esta salida de proyectos. No se encontró un registro público de licencias concedidas, por eso `licencias.enabled=false`; la agenda municipal no se captura (`schedule.enabled=false`).

## Evidencia local

- `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: captura realizada mediante `municipio.anuncios_runner.update` con `manifest._output_dir` en `evidence/`; estado completo, siete filas.
- `evidence/sede-home.html`, `evidence/sede-board.html`, `evidence/sede-transparency.html`: páginas públicas conservadas.
- `evidence/documentos-tablero/<UUID>.html` y `evidence/documentos-tablero/pdf/<UUID>.pdf`: vistas previas y PDF oficiales de las siete filas.
- `evidence/municipal-information-page-0.html`: página pública revisada de Sinarcas Informa.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_sinarcas` pasa. La prueba recorre dos páginas simuladas del lector Gestiona e incluye un aviso de Empleo Público para demostrar que se conservan asuntos no urbanísticos y la paginación.
