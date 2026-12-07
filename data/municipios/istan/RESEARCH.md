# Istán: cobertura de anuncios oficiales

## Fuentes incluidas

- Tablón municipal oficial, alojado por la Diputación Provincial de Málaga: <https://sede.malaga.es/istan/tablon-de-anuncios/>. La sede identifica expresamente al Ayuntamiento de Istán y presenta el listado bajo el título «Tablón de Anuncios». Es la fuente capturada por el adaptador.
- Página de origen de la sede: <https://sede.malaga.es/istan/>.

La web municipal apunta a la sede electrónica, al tablón y al perfil del contratante. El perfil enlaza a contratación pública y no es una réplica del tablón; se deja fuera. El BOP de Málaga y el BOJA son boletines generales: se dejan fuera del capture municipal, aunque publican algunos anuncios de Istán. Referencia de un anuncio del BOJA que confirma que las bases íntegras se exponen en el tablón de la sede: <https://www.juntadeandalucia.es/boja/2026/116/90>.

## Lectura y resultado

Captura en vivo realizada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`. El lector hizo GET público de la lista, sin autenticación ni escrituras. La respuesta fue HTTP 200 y ofreció una fila. No hubo enlaces de siguiente página, paginador ni archivo histórico en la página examinada; por tanto se visitó una página (cero transiciones) y el estado del runner fue `complete: true`, `truncated: false`, `rows: 1`.

El registro publicado es «TASA BASURA», unidad tramitadora «Hacienda», descripción «Edicto exposición público y anuncio de cobranza Tasa basura», con fecha de tablón 2026-11-16 y expediente/ID visible `12031319_48605272_SPT_28079_SINFEFPT_83002`. El aviso no es de urbanismo y se conserva como `pendiente` para clasificación posterior. La página provee una acción «Ver» para consultar los documentos asociados; el listado no incluye enlaces de descarga estáticos, así que el registro no inventa URL de adjunto. No se halló fecha de fin ni categoría/procedimiento publicados en la fila.

La evidencia de la respuesta HTML está en `evidence/istan-tablon-page-1.html`; el runner produjo `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. El adaptador sigue enlaces oficiales de página siguiente cuando existen, detecta ciclos y marca truncamiento ante fallos HTTP o respuestas no reconocibles.

## Planeamiento y otros feeds

La Junta de Andalucía ofrece consulta oficial de planeamiento: <https://ws132.juntadeandalucia.es/situadifusion/pages/search.jsf>. Se encontró una resolución ambiental sobre el Plan Parcial del sector SURS-EC3 de Istán: <https://www.juntadeandalucia.es/medioambiente/daepu/resolucions/47220>. Es una fuente autonómica de resoluciones ambientales, no un feed fiable de expedientes municipales completo y actualizado; por eso `proyectos.enabled` queda en `false`. No se verificó un registro público de licencias ni un calendario municipal de ejecuciones.
