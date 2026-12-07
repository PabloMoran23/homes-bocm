# Vila-rodona: fuentes de anuncios y planeamiento

Consulta realizada el 2026-12-06 mediante lectura pública anónima.

## Tablón municipal

- Fuente principal: [Tauler d'anuncis de la Seu Electrònica](https://vila-rodona.eadministracio.cat/board/), software esPublico Gestiona. El portal enlaza al mismo tablón desde [la portada oficial](https://vila-rodona.eadministracio.cat/info.0).
- La vista inicial indica **Mostrant: Tots** y contiene la tabla oficial con columnas Documento, Expediente, Procedimiento, Categoría, Descripción y Fecha de Publicación. El selector adicional ofrece Ajudes i Subvencions, Anuncis, Edictes, Ocupació pública, Ordenances i reglaments, Òrgans de govern, Pressupost y Urbanisme. La captura usa “Tots” para no filtrar por ninguna de ellas.
- En la lectura del 2026-12-06 se recorrió una página del índice y las cuatro páginas de vista previa de documento/PDF: cinco páginas públicas en total. No había paginador ni control de archivo en el índice. La portada solo repite tres avisos recientes del tablón; no es una lista independiente. La captura deduplicada produjo 4 anuncios y `complete: true`, sin clics de paginación ni fallos.
- Los cuatro registros disponibles son de categoría original `Anuncis`; todos conservan procedimiento, expediente, descripción y URL PDF pública. Fechas de publicación registradas: 2026-11-23, 2026-11-20, 2026-10-28 y 2025-03-28. Los detalles están en `evidence/anuncios.jsonl` y el estado de la lectura en `evidence/anuncios_state.json`.
- La sede municipal antigua enlaza [Edictes](https://www.vila-rodona.cat/seu-electronica/edictes), pero no expone en esa página otra lista de anuncios ni un archivo consultable. La portada enlaza al tablón actual. No se encontró un archivo histórico público separado; la captura cubre la totalidad de la lista expuesta, no publicaciones retiradas del tablón.
- [e-BOP](https://www.vila-rodona.cat/seu-electronica/e-bop) enlaza al [Butlletí Oficial de la Província de Tarragona](https://www.diputaciodetarragona.cat/ebop/), que es el boletín provincial general, no un espejo municipal dedicado. No se incorpora como feed del municipio. La sede también enlaza el [Perfil del contractant de la Generalitat](https://contractaciopublica.gencat.cat/ecofin_pscp/AppJava/cap.pscp?reqCode=viewDetail&keyword=Ajuntament+de+Vila-rodona&idCap=23292751&ambit=), servicio general de contratación independiente del tablón, también fuera de esta captura.

## Planeamiento

- La página municipal de [Urbanisme / POUM](https://www.vila-rodona.cat/urbanisme/poum) informa que el POUM fue aprobado definitivamente por la Comissió d'Urbanisme de Tarragona el 2018-09-20 y ofrece la normativa PDF. Su enlace “Document complert” abre el expediente [2012/049321/T del RPUC](https://planejamenturbanisme.territori.gencat.cat/rpucportal/index.html#/consulta/cercaPublic?reqCode=veureExpedient&codiPublic=2012/049321/T).
- La ficha de [Planejament urbanístic en la transparencia municipal](https://seu-e.cat/ca/web/vila-rodona/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic) enlaza el buscador del [RPUC de Catalunya por código INE 43170](https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&municipiSel=43170) y el MUC. El RPUC es el registro oficial de instrumentos de planeamiento; la página municipal POUM es la ficha verificada usada para el registro normal de proyectos.
- Cobertura de proyectos: registro POUM vigente y documento normativo enlazado. No se derivan expedientes de obra ni geometrías individuales; no se verificó un inventario municipal completo de actuaciones urbanísticas.

## Límites

La captura incluye los avisos que actualmente muestra el tablón público y los adjuntos PDF expuestos en las vistas de documento. El portal no ofrece un archivo de avisos retirados dentro del tablón consultado. No se filtra por tema, fecha o categoría. El BOP general y la contratación independiente se documentan como enlaces útiles, pero no se consideran feeds del tablón municipal.
