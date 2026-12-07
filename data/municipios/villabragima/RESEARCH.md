# Villabrágima — fuentes y captura

## Tablón municipal

- Fuente oficial consultada: [Tablón de anuncios de la sede electrónica](https://villabragima.sedelectronica.es/board/), plataforma Gestiona en `villabragima.sedelectronica.es`.
- La sede enlaza este tablón desde la navegación pública y la portada. El tablón publica avisos municipales, con categorías y procedimientos originales. El lector compartido Gestiona recorre todas las páginas con «Mostrar más» cuando está presente; en esta captura no había control de paginación.
- Captura en directo mediante `municipio.anuncios_runner.update`: 4 anuncios, 0 clics de paginación, `truncated=false` y `complete=true`. Los cuatro avisos visibles son convocatorias de subvenciones y una convocatoria del Pleno; se conservaron todas las categorías, sin filtros.
- Fechas de publicación expresas: 2026-12-04 (dos avisos), 2026-11-30 y 2026-10-27. No se mostró fecha de fin. Los registros incluyen expediente, título, procedimiento, categoría y URL pública `preview-document` cuando constaban; el tablón no publicó descripciones ni documentos adjuntos separados en las filas visibles.
- La página pública consultada no ofrecía archivo histórico, filtro de anuncios cerrados ni otro listado municipal de avisos. Por ello la cobertura es completa para los avisos activos que expone el tablón, no para anuncios retirados que la sede no presenta. La sede enlaza además [Perfil de contratante](https://villabragima.sedelectronica.es/contractor-profile-list), servicio separado que no se incorpora como tablón municipal.
- Evidencia local: `evidence/board_page_1.html`, `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Planeamiento y proyectos

- Fuente oficial de planeamiento: [Archivo de Planeamiento Urbanístico y Ordenación del Territorio de Castilla y León (PLAU)](https://servicios.jcyl.es/PlanPublica/default_plau.do). Se consultó el [índice provincial de Valladolid](https://servicios.jcyl.es/PlanPublica/lmuni_plau.do?provincia=47) y el [listado municipal de Villabrágima, INE 47197](https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&pager.sortname=fPublicacion&pager.sortindex=-3&provincia=47&municipio=197). PLAU requiere iniciar una sesión pública desde el índice provincial; el adaptador sigue ese flujo de solo lectura.
- Se activó «Mostrar históricos» (`bIncluirHist=S`) además de «Todos los documentos»: la lista devolvió 10 documentos con fechas explícitas de publicación y acuerdo, categorías/instrumentos originales, títulos y enlaces disponibles al índice documental y al listado de ficheros. Fechas de publicación: 1996-10-24, 1999-11-12, 2007-02-23, 2011-03-07, 2014-01-28, 2016-03-08, 2016-12-13, 2019-09-27, 2019-10-22 y 2020-08-17. La fuente registra planeamiento (PU) y gestión urbanística (GU), incluidas NUM, NS, PE y PN, y marca los dos documentos más antiguos como históricos.
- Se conserva la salida de esta lectura en `evidence/proyectos.jsonl` y la página fuente en `evidence/plau_villabragima.html`. Los registros son inventario documental, sin geometría asociada ni estado de ejecución; `publication_ready` queda en `false`.
- La referencia nacional oficial [Base de datos de planeamiento general municipal](https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/planeamiento-urbanistico/2024_06_27_castilla-leon.pdf) también identifica para INE 47197 las Normas Subsidiarias de 2007. PLAU aporta la lista municipal más detallada, por lo que `proyectos.enabled=true`.

## Cobertura excluida

No se captura el BOP general de Valladolid ni plataformas de contratación independientes: no son tablones municipales dedicados. No se encontró un registro municipal público y fiable de licencias concedidas. Licencias y agenda quedan desactivadas; `geocode.jitter_missing=false`.
