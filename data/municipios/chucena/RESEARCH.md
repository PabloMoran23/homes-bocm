# Chucena: fuentes oficiales y cobertura

## Anuncios

- Fuente principal: [Tablón de anuncios de la Sede Electrónica de Chucena](https://chucena.sedelectronica.es/board/) (`https://chucena.sedelectronica.es/board/`), sede Gestiona. El manifest activa `anuncios.enabled` y fija esta URL; `municipio.gestiona_board.read_board` es el lector compartido.
- Vista adicional revisada: [inicio de la Sede Electrónica](https://chucena.sedelectronica.es/), que redirige a `https://chucena.sedelectronica.es/info.0` y muestra el bloque «Tablón de anuncios» con «Más publicaciones». El lector compartido obtuvo sus cuatro filas siguiendo una llamada AJAX. Los cuatro UUID de documento coinciden con los del tablón dedicado; se trata de una vista duplicada, no de otra fuente.
- Captura en vivo del 2026-12-06 mediante `municipio.anuncios_runner.update`: **4 anuncios**, 0 clics en `/board/`, `truncated=false`, estado `complete=true`. La vista de inicio necesita 1 clic y también termina completa con 4 documentos. Los cuatro anuncios llevan la categoría original `Anuncios`; la clase editorial queda `pendiente`.
- Fechas de publicación expresas en el tablón: 2026-11-20 (acta de selección de personal), 2026-07-24 (dos ordenanzas) y 2026-07-01 (anuncio de cobranza del IAE). Expedientes disponibles: 953/2026, 301/2026, 761/2026 y 842/2026. Se conservan título, descripción, procedimiento, categoría, UUID y enlace oficial de previsualización en `evidence/anuncios.jsonl`.
- Las páginas públicas consultadas no expusieron un archivo histórico separado ni páginas anteriores al conjunto vigente. La captura completa se refiere al tablón vigente accesible en la fecha de consulta. No se halló una réplica municipal dedicada en la Diputación. El [BOP general de Huelva](https://www.diphuelva.es/) y el perfil de contratante son servicios distintos, no tablones municipales dedicados, por lo que no se incorporan ni se consideran huecos de este alcance.

## Planeamiento

- La página municipal de [Urbanismo](https://www.chucena.es/es/servicios/urbanismo/) indica que el avance del nuevo PGOU está en elaboración final, pero no ofrece un listado público de expedientes de planeamiento en curso.
- El [portal municipal de transparencia](https://www.chucena.es/es/gobierno-abierto/portal-transparencia/resultados-de-transparencia/Esta-publicado-el-Plan-General-de-Ordenacion-Urbana-PGOU-y-los-mapas-y-planos-que-lo-detallan.-00043/) enlaza el documento **PGOU_ADAPTACION NNSS_LOUA** ([PDF oficial](https://www.chucena.es/export/sites/chucena/es/gobierno-abierto/portal-transparencia/.galleries/TRANSPARENCIA-EN-MATERIAS-DE-URBANISMO-OBRAS-PUBLICAS-Y-MEDIOAMBIENTE/PLANES-DE-ORDENACION-URBANA-Y-CONVENIOS-URBANISTICOS/PLAN-GENERAL-DE-ORDENACION-URBANA-PGOU/PGOU_ADAPTACION-NNSS_LOUA.pdf)). El adaptador publica ese único documento como inventario del plan municipal; no asigna fecha ni geometría porque la fuente no las acredita en la ficha.
- No se encontró un feed municipal de expedientes de planeamiento en curso ni un registro fiable adicional; la salida de proyectos se limita al documento oficial enlazado y no representa el avance del nuevo PGOU.

## Evidencia y limitaciones

Las respuestas HTML de la sede, su vista de inicio y las dos páginas municipales de urbanismo/transparencia, junto con `anuncios.jsonl`, `anuncios_state.json` y `proyectos.jsonl`, se guardaron bajo `evidence/`. Las páginas de `www.chucena.es` respondieron públicamente, pero la cadena de su certificado TLS no valida en el entorno de captura. Por ello, la configuración `portal.config.verify_ssl: false` se limita al adaptador del portal municipal, que comprueba que la respuesta siga en el host oficial; el lector de la sede conserva su acceso HTTPS normal.
