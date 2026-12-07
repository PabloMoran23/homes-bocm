# Benissanet: fuentes municipales

Revisión y captura efectuadas el 6 de diciembre de 2026. La captura local quedó en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Tablón y avisos

- Fuente principal: [e-TAULER AOC de Benissanet](https://tauler.seu-e.cat/inici?idEns=4302650006). La web municipal enlaza este tablón en “Tauler d’anuncis” y vuelve a enlazarlo como “E-TAULER”. La vista está servida por una aplicación pública; su API expone el registro paginado, el detalle, las clasificaciones, los documentos y las diligencias.
- El lector consulta el registro sin filtro por tema o estado, sigue todas las páginas declaradas y solicita el detalle de cada edicto. Conserva los avisos activos, históricos y los que el propio API etiqueta `NO_VISIBLE`, las fechas explícitas, descripción, clasificaciones de origen y referencias a los documentos públicos.
- Captura observada: **251 avisos únicos**; 27 páginas consultadas (26 páginas con resultados y una página final vacía; `clicks: 26`). El listado publicó fechas entre **2018-11-08** y **2026-10-07**; 249 avisos tenían fecha de retirada. Se capturaron 248 avisos etiquetados `HISTORIC`, 2 `ACTIU` y 1 `NO_VISIBLE`. La clasificación temática de origen más frecuente fue `varis` (197), seguida de `Pressupostos` (20), `Ordenances i reglaments` (15), `Personal` (5), `Registre de la propietat` (2) y `Contractació` (1); 11 no ofrecían categoría temática. 250 detalles incluían documentos o diligencias adjuntos.
- **Cobertura parcial señalada por el propio estado de captura:** la API anunció `totalEdictes: 261`, pero las páginas disponibles devolvieron 251 edictos únicos. Por ello `anuncios_state.json` registra `complete: false` y el lector devuelve `truncated: true`; no se presenta la captura como completa. La evidencia local guarda los 251 resultados devueltos para conservar lo recuperado.
- El enlace municipal legado [Tauler d’Anuncis](https://www.benissanet.cat/ajuntament/informacio/tauler-danuncis/) resolvió a un error crítico de WordPress (HTTP 500), sin listado legible. Se verificó el enlace alternativo oficial E-TAULER descrito arriba. La página municipal [Ebandos](https://www.benissanet.cat/ebandos/) está publicada, pero en la revisión solo contenía su título y no un listado de avisos. Estos dos puntos no permiten recuperar avisos adicionales.
- El [perfil del contractant municipal](https://www.benissanet.cat/ajuntament/informacio/perfil-del-contractant/) y las plataformas de contratación enlazadas son útiles para consultar procedimientos, pero son una fuente separada y no se incorporan a esta captura. No se usa el BOPT general: no es un tablón municipal dedicado.

## Planeamiento / proyectos

- Fuente verificada: [inventario POUM municipal](https://www.benissanet.cat/poum/), cuyo listado fecha cada instrumento y enlaza su expediente en el [Registre de Planejament Urbanístic de Catalunya](http://ptop.gencat.cat/rpucportal/). El parser obtuvo **15 instrumentos** fechados entre **2004-10-19** y **2018-11-16**, con sus enlaces de expediente; el plan general aparece también publicado en la web municipal como documentación del POUM.
- `proyectos.enabled` permanece activo para conservar este inventario oficial. Los registros son referencias documentales, no proyectos con coordenadas: no se inventan geometrías ni se marcan como publicación lista.
- No se verificó un registro público de licencias concedidas, por lo que `licencias.enabled` queda desactivado. `schedule.enabled` queda desactivado porque no se encontró un feed municipal oficial de ejecución programada.

## Cobertura y lector

`municipio.adapters.benissanet:BenissanetAyuntamientoAdapter` implementa el lector del contrato `BoardResult`, consulta la API pública del tablón dedicado y deduplica por el ID estable del edicto. Los anuncios nuevos quedan pendientes de clasificación por el pipeline común. La prueba local cubre un aviso de empleo (no urbanismo), deduplicación, paginación y extracción del inventario de planeamiento.
