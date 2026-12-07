# El Morell: fuentes oficiales y cobertura

## Tablón municipal

- Fuente capturada: [e-TAULER del Ajuntament del Morell](https://tauler.seu-e.cat/inici.do?idens=4309570005), servicio oficial de la AOC y enlazado desde la web municipal [Tauler d’anuncis](https://elmorell.cat/ajuntament/).
- API pública de listado: `https://tauler.seu-e.cat/api/edictes?page={n}&ens=4309570005&locale=ca`. La ficha de entidad indica `amagarHistoric: false`; la lista incluye los registros activos e históricos, sin filtro temático o por fecha. El adaptador recorre `totalPages` y deduplica por `id_edicte`.
- También se comprobó `https://elmorell.eadministracio.cat/board/`, pero devuelve «Pàgina deshabilitada». La ruta alternativa vigente y verificable es el e-TAULER enlazado desde el sitio municipal.
- Captura local de 2026-12-07: 143 páginas consultadas (página inicial más 142 páginas adicionales), 1.425 avisos, `truncated=false` y `complete=true`. Los 1.425 exponen título y descripción; todos contienen fecha de publicación documentada (2017-01-12 a 2026-12-04); 1.423 contienen fecha de retirada. Hay 541 avisos con procedimiento/subcategoría y categorías originales en los registros. Tags fuente: 1.396 históricos, 27 activos y 2 no visibles. Se preserva el enlace público a la ficha de cada aviso; los documentos adjuntos se muestran en esa ficha.
- Evidencia reproducible de la captura: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Otras publicaciones municipales

- El sitio municipal enlaza el [BOPT del Morell](https://www.dipta.cat/ebop/index.php?op=rcerca&vw=0&ebop_any=2023&dini=&mini=&dfi=&mfi=&index1=156&index2=210&index3=321&index4=&qua1=&n_exp=&num_bop=&cod_af=&order=0&n_rege=&neteja=0&ok=submit), un filtro/consulta municipal de anuncios insertados en el Butlletí Oficial de la Província de Tarragona. El BOPT es un boletín provincial independiente, no un espejo completo del tablón municipal; el enlace actual redirige al portal general del BOPT y no identifica una serie municipal completa consultable como archivo autónomo. Se registra como enlace útil, sin mezclar el boletín provincial general en la captura municipal.
- La sede [Seu-e del Morell](https://seu-e.cat/ca/web/elmorell/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) remite al mismo tablón e-TAULER. Las páginas de normativa, procesos selectivos, transparencia y perfil del contratante son páginas temáticas/documentales o servicios separados; no se tratan como tablones generales. El perfil del contratante y el BOPT pueden ser útiles para consultar esos canales específicos.

## Planeamiento y configuración

La Seu-e enlaza [Normativa Urbanística](https://seu-e.cat/ca/web/elmorell) como apartado de normativa. La revisión no verificó un feed oficial fiable de expedientes de planeamiento ni un inventario municipal de proyectos que permita una captura estructurada y estable; por eso `proyectos.enabled=false`. No se inventan coordenadas. Licencias y agenda quedan desactivadas y `geocode.jitter_missing=false`.
