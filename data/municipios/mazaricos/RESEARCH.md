# Mazaricos: investigación del tablón y planeamiento

## Fuentes oficiales revisadas

- [Tablón municipal en castellano](https://sede.mazaricos.gal/sxc/es/informacion/tablon/): listado oficial de la sede electrónica del Concello, alojada en la plataforma de administración electrónica de la Deputación da Coruña.
- [Tablón municipal en galego](https://sede.mazaricos.gal/sxc/gl/informacion/tablon/): variante lingüística del mismo tablón; expone los mismos dos números de página y publicaciones, no una colección separada.
- La sede enlaza desde su [portal de transparencia, sección Planes y Programas](https://sede.mazaricos.gal/sxc/es/portal_transparencia/Institucional_Organizativa/Planes_y_Programas/Planes_Programas.html) el Plan General al portal oficial de planeamiento de la Xunta. El tablón publica además el Plan Especial de Infraestruturas e Dotacións AERÓDROMO DA FERVENZA; la [ficha del Registro de Ordenación del Territorio y Planeamiento Urbanístico de la Xunta](https://territorioeurbanismo.xunta.gal/es/territorio-y-urbanismo/registro-de-ordenacion-del-territorio-y-urbanismo/buscador?page=25&sort=DESC) identifica el PEID de Mazaricos como ROTPG/P/7/2024. El anuncio municipal es el registro de proyecto conservado por el adaptador.
- La portada oficial incluye enlaces al [BOP da Coruña](https://bop.dacoruna.gal/) y al perfil del contratante. Son servicios provinciales generales o de contratación y quedan fuera de esta captura municipal; se dejan como referencias útiles, sin considerar su omisión una carencia del tablón.

## Captura y cobertura

Captura pública y de solo lectura el 2026-12-07 con `municipio.anuncios_runner.update`; el manifest de ejecución apuntó `_output_dir` a `evidence/`. El lector `adapter` visitó el listado raíz y la página de archivo `https://sede.mazaricos.gal/sxc/es/informacion/tablon/index.html?page=2`, y luego las 18 páginas de detalle vinculadas. El listado ofrece también `?page=1`, que devuelve la primera página; se deduplicó con la raíz. Resultado: 18 avisos únicos, 20 páginas HTTP solicitadas contando listados y detalles, `truncated=false`, estado completo. La página 1 muestra 10 avisos y la página 2 muestra 8. Se recorrieron todas las páginas numeradas expuestas; no se aplicaron filtros por asunto, categoría o fecha.

Los 18 avisos tienen fecha de publicación documentada (rango 2013-10-17 a 2026-11-25). Cinco incluyen expediente y se extrajeron 21 enlaces de adjuntos en total. Se conservaron título, URL oficial del detalle, departamento/categoría mostrado por la sede, descripción disponible, expediente y adjuntos. La sede no expone un campo de procedimiento distinto en estas fichas. Los avisos antiguos sin expediente permanecen en la unión. Las fechas se normalizaron a ISO 8601; no se infirieron fechas ausentes.

La captura incluye todas las publicaciones de ambas páginas del tablón, también empleo, licitación, transparencia, biomasa, subvenciones y planeamiento. La cronología visible comienza en 2013; no se encontró otro archivo oficial municipal de anuncios enlazado desde la sede. No se afirma cobertura de publicaciones anteriores a las que expone el archivo público ni de anuncios retirados que ya no aparezcan. La variante en galego es la misma lista, no se sumó dos veces.

El detalle de planeamiento publicado el 2023-12-15 es «Plan Especial de Infraestruturas e Dotacións AERÓDROMO DA FERVENZA», expediente `2022/U035/000001`, con seis documentos enlazados. Se escribe aparte en el flujo `proyectos`, con `publication_ready=false` y sin geometría. Es un inventario de publicaciones de planeamiento identificadas en el tablón, no un catálogo completo del planeamiento vigente; el portal de transparencia enlaza también el instrumento general de la Xunta. No hay fechas de ejecución ni coordenadas verificadas. Licencias y calendario se mantienen desactivados.

## Evidencia local y salida

- Captura normalizada: `evidence/anuncios.jsonl` (18 avisos, todos `clase=pendiente`) y `evidence/anuncios_state.json` (`complete=true`, `rows=18`, `clicks=20`).
- HTML de origen conservado en `evidence/source_html/`: las dos páginas de listado y las 18 páginas de detalle. Los enlaces a documentos se mantienen como URLs públicas absolutas en cada registro. El inventario de planeamiento separado se escribió en `evidence/proyectos.jsonl` (1 registro).
- Adapter y pruebas: `municipio/adapters/mazaricos.py` y `municipio/test_mazaricos.py`.

Prueba ejecutada con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_mazaricos`: 5 pruebas OK, incluida la paginación y un aviso no urbanístico.
