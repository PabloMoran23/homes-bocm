# Oímbra — investigación de anuncios y planeamiento

## Cobertura de anuncios

Consulta pública, anónima y de solo lectura ejecutada el 2026-12-06. El adaptador une tres listas oficiales municipales, conserva las categorías/procedimientos disponibles y deduplica por IDs estables. El estado del capture local (`evidence/anuncios_state.json`) indica `complete: true`.

1. Tablón activo de la sede electrónica Gestiona: <https://oimbra.sedelectronica.gal/board/>. Consultado con el lector compartido Gestiona (incluye la mecánica Wicket «Mostrar más»). Se recorrió una página, 4 anuncios y 0 clics de paginación.
2. Archivo municipal «Taboleiro/Bandos Municipais»: <https://www.oimbra.gal/taboleiros-e-bandos-municipais/bandos/>. Se recorrieron las páginas 1–4, siguiendo los enlaces oficiales de paginación; 37 avisos con fechas expresas y categoría `bandos`.
   - <https://www.oimbra.gal/taboleiros-e-bandos-municipais/bandos/page/2/>
   - <https://www.oimbra.gal/taboleiros-e-bandos-municipais/bandos/page/3/>
   - <https://www.oimbra.gal/taboleiros-e-bandos-municipais/bandos/page/4/>
3. Página municipal «Programa Municipal Subvencións»: <https://www.oimbra.gal/programa-municipal-subvencions/>. Consultada como lista independiente; conserva los seis enlaces PDF publicados (Autónomos, Contratación, Festas Patronais, Libros e Material Escolar, ViveOímbra y Entidades Deportivas). La página no documenta fecha de publicación, por lo que queda vacía en esos registros.

El capture combinado contiene 47 avisos con 47 IDs únicos: 4 de la sede, 37 del archivo de bandos y 6 convocatorias enlazadas desde subvenciones. Se consultaron 6 páginas/listados en total (una página de la sede, cuatro de bandos y una de subvenciones); tres avances de página en el archivo. `truncated` es falso. Hay 41 fechas ISO expresas, entre `2021-02-11` y `2026-11-24`; la lista no expone fechas de fin. Los 4 registros de la sede conservan expediente, título, URL de previsualización, fecha, y cuando existe, descripción, categoría y procedimiento. Los bandos conservan título, fecha, categoría, URL de artículo y página de archivo. Los 6 PDF de subvenciones tienen URL de artículo/documento y categoría/procedimiento, sin fecha publicada en la página de índice. No se asignaron fechas no acreditadas.

## Planeamiento y otras fuentes

- La web municipal enlaza el inventario oficial SIOTUGA de Oímbra: <http://www.planeamentourbanistico.xunta.es/siotuga/inventario.php?inv=1&idconcello=32053>. El enlace redirige al inventario SIOTUGA público, pero una lectura directa devuelve el selector general de concellos sin seleccionar Oímbra ni exponer expedientes. El enlace destacado «Exposición pública da modificación puntual nº1 do PXOM» de la web municipal apunta a <https://www.oimbra.gal/pxom.html>, que respondió 404. No se verificó un feed de planeamiento recuperable y fiable; `proyectos.enabled: false` y las notas del manifest explican la cobertura.
- La página municipal enlaza el Perfil Contratante en <https://www.oimbra.es/perfil/>. Es un servicio de contratación separado, fuera del tablón municipal y no incorporado. El BOP general de Ourense <https://bop.depourense.es/portal/> también es una fuente provincial independiente; los avisos municipales que el Concello publica en su tablón sí quedan capturados desde las listas municipales.
- No se verificó un registro público de licencias municipales ni un calendario oficial de avisos; ambos quedan desactivados.

## Validación

- `python -m unittest municipio.test_oimbra`: 4 pruebas correctas (incluye un aviso no urbanístico, datos del tablón Gestiona y paginación de archivo).
- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: `status: ok`, 47 filas, 3 avances de página, `truncated: false`.
