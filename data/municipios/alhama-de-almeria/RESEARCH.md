# Alhama de Almería — INE 04011

Investigación y captura: 7 de diciembre de 2026.

## Fuentes oficiales consultadas

- Tablón municipal vigente, alojado por la Red Provincial de Diputación de Almería: [vista por entidad y categoría](https://www.dipalme.org/Servicios/Tablon/Tablon.nsf/VporEntidadCategoria?OpenView&Count=5000&ExpandView&RestrictToCategory=Ayuntamiento+de+Alhama+de+Almeria). La plataforma identifica a Alhama de Almería como una de las entidades adheridas, describe las fichas del tablón y publica las URLs de consulta y de histórico en [su guía oficial](https://www.dipalme.org/Servicios/cmsdipro/index.nsf/informacion.xsp?documentId=5B4D5ACCE8847FA4C1256CEC002F04FB&p=dipalme).
- Vista municipal de anuncios archivados, documentada por la misma guía: [archivo por entidad](https://www.dipalme.org/Servicios/Tablon/tablonarchivado.nsf/VporEntidadCategoria?OpenView&Count=5000&RestrictToCategory=Ayuntamiento+de+Alhama+de+Almeria).
- Vista de la sede municipal para Planeamiento Urbanístico: [listado de categoría](https://www.alhamadealmeria.es/Servicios/cmsdipro/index.nsf/tablon_view_entidad_rol_categoria2.xsp?cat2=Planeamiento+Urban%C3%ADstico&p=AlhamadeAlmeria). La lectura automatizada de esta vista y del archivo histórico recibió una página de verificación humana/CAPTCHA; no se usó como sustituto de la vista pública Domino.
- La página municipal de Perfil del Contratante enlaza perfiles en la Plataforma de Contratación del Sector Público. Se deja como enlace útil, fuera del alcance del tablón municipal: [perfil del contratante municipal](https://www.xn--alhamadealmera-dmb.es/Servicios/cmsdipro/index.nsf/tablon_view_perfil.xsp?p=AlhamadeAlmeria). El BOP general de Almería tampoco se incorpora.

## Método y cobertura del tablón

El adaptador lee la vista pública `VporEntidadCategoria` de la entidad completa, expandida y sin filtros temáticos ni temporales. Sigue `Next`, abre la ficha pública de cada anuncio y recoge categoría, subcategoría, texto de ficha, fecha explícita, nombre de archivo y enlace del anexo. Los IDs se derivan del identificador Domino del documento y permanecen estables entre lecturas.

La captura real con `municipio.anuncios_runner.update` escribió `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`, usando `manifest._output_dir = evidence/`. Resultado: **212 avisos únicos** recuperados de la vista actual; **212/212** fichas tenían fecha explícita de publicación, entre **2008-04-16** y **2026-10-06**; **206/212** exponían adjunto descargable con nombre y URL. Se conservan las categorías municipales originales (14 categorías principales, incluyendo Alcaldía, Audiencia de Información Pública, Contratación, Economía y Hacienda, Empleo Público, Expropiaciones, Normas, Personal, Pleno y Subvenciones y Ayudas). Los campos de expediente quedaron vacíos cuando la ficha no los identificó explícitamente.

Páginas consultadas durante el listado: vista expandida inicial y el enlace `Start=14.10.1`. La segunda respuesta solo presentó el grupo «SUBVENCIONES 2024», devolvió un enlace `Next` a sí misma y no añadió nuevos documentos. El lector conserva los 212 registros recuperados y marca `truncated=true` ante este ciclo. Además, el endpoint oficial de archivo respondió HTTP 200 con una pregunta de verificación humana y sin contenido de anuncios. El histórico no se considera leído ni completo; `anuncios_state.complete` queda `false`. La verificación humana también impidió leer directamente la vista CMS de Planeamiento Urbanístico. El tablón vigente sí entregó anuncios de empleo, normas, subvenciones, contratación, plenos y demás materias; no se filtra la captura por categoría.

## Planeamiento y resto de salidas

El inventario de proyectos se mantiene habilitado porque la vista oficial municipal vigente contiene documentos identificables de planeamiento: dos anuncios con títulos explícitos sobre la adaptación parcial de las NN.SS./PGOU. Se escribieron en `evidence/proyectos.jsonl` con `publication_ready: false`, sin geometría ni fechas inferidas. Esto es un inventario de documentos publicados, no una afirmación de ejecución o vigencia del planeamiento. La vista dedicada CMS se enlaza arriba, pero su respuesta CAPTCHA impidió verificar si añade otros documentos.

Licencias desactivadas: no se verificó un registro público fiable de licencias concedidas. Agenda desactivada; `geocode.jitter_missing=false`. No se consultaron el BOP provincial general ni el servicio de contratación independiente como fuentes del tablón.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_alhama_de_almeria -v`: **3 tests correctos**, incluidos un anuncio no urbanístico y paginación con más de una página.
