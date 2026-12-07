# Caminomorisco

## Anuncios

- Fuentes capturadas:
  - [Tablón de anuncios de la Sede Electrónica de Caminomorisco](https://caminomorisco.sedelectronica.es/board/), servido por Gestiona y enlazado desde la [página oficial de la sede](https://caminomorisco.sedelectronica.es/info.0).
  - [Caminomorisco Informa / Bando Móvil](https://bandomovil.com/caminomorisco), enlazado desde la sede como “Bando Móvil”. Su archivo público está paginado en `https://bandomovil.com/web.php?municipio=caminomorisco&pag=N`.
- La captura local del 2026-12-06 leyó una página del tablón Gestiona (2 avisos, sin control «Mostrar más») y las 66 páginas no vacías de Bando Móvil, además de la página 67, que confirmó el final del archivo. Devolvió 1.626 avisos únicos: 2 de Gestiona y 1.624 de Bando Móvil. Ambos lectores terminaron sin truncamiento (`evidence/anuncios_state.json`, `clicks: 66` avances de paginación, `complete: true`).
- Los 1.626 avisos tienen fecha, entre 2016-05-04 y 2026-11-18, normalizada a ISO. Se conserva la categoría original de Bando Móvil: Cultura (737), Info General (706), Sanidad (92), Educación (39), Deporte (24), Medio Ambiente (16), Empleo (6), Servicios Sociales (3), Ayudas y Subvenciones (2) y Urbanismo (1). Los dos avisos de Gestiona pertenecen a Ayudas y Subvenciones.
- Los registros de Gestiona conservan título oficial, expediente, procedimiento, categoría, descripción, fecha de publicación y URL de previsualización, cuando los expone la fuente. Los registros de Bando Móvil conservan el ID original, la URL del aviso, fecha, categoría, descripción del listado y enlaces de adjuntos/imágenes expuestos en las tarjetas. Algunas tarjetas acortan la descripción; cada una incluye el enlace a su aviso completo. Una tarjeta antigua no tiene título y conserva como tal el texto publicado en su cuerpo.
- La sede también enlaza el [Perfil del contratante](https://contrataciondelestado.es/wps/portal/plataforma), un servicio de contratación independiente que no se incluye en esta captura. El [BOP de Cáceres](https://bop.dip-caceres.es/) es un boletín provincial general, no un archivo municipal dedicado ni un tablón municipal, por lo que queda fuera de alcance. La sede enlaza también el DOE y BOE generales.

## Planeamiento / proyectos

- Fuente: [ficha oficial de planeamiento de Caminomorisco en SITEX](https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/36325), registro de la Junta de Extremadura. La ficha identifica como vigente el **Proyecto de Delimitación de Suelo Urbano: Pedanía de Caminomorisco** (referencia PDSU).
- La ficha documenta aprobación definitiva el 1986-01-24 y publicación definitiva en BOP el 1986-02-05. Se listan la [Memoria justificativa](https://sitex.juntaex.es/SITEX/ptofiguras/downloaddocumento/1100) y la [Memoria informativa](https://sitex.juntaex.es/SITEX/ptofiguras/downloaddocumento/1629).
- El feed de proyectos conserva el instrumento vigente por separado de los anuncios. SITEX es un registro de instrumentos, no un listado municipal de proyectos urbanísticos en trámite; no se ha verificado un feed fiable de proyectos activos ni geometría asociada. No se infieren coordenadas.

## Cobertura

- Licencias y calendario: desactivados; no se verificó un registro público fiable de licencias concedidas ni una programación municipal publicable.
- El tablón Gestiona expone los avisos vigentes, no un archivo de retirados. La cobertura histórica procede del archivo público Bando Móvil enlazado desde la sede.
