# Tremp — investigación de fuentes

## Anuncios oficiales

El Ayuntamiento enlaza su **Tauler d'edictes** desde [Tauler d'edictes](https://www.ajuntamentdetremp.cat/tramits/tauler-dedictes). La [sede de Tremp en seu-e.cat](https://seu-e.cat/ca/web/ajuntamentdetremp) lleva al mismo tablón en el servicio oficial e-Tauler de la AOC. El identificador de ente del servicio es `2523470005`.

Fuentes consultadas:

- [Página municipal del tablón](https://www.ajuntamentdetremp.cat/tramits/tauler-dedictes)
- [Referencia del tablón en la sede electrónica](https://seu-e.cat/ca/web/ajuntamentdetremp/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis)
- [Tablón e-Tauler oficial](https://tauler.seu.cat/inici.do?idens=2523470005), aplicación actual en [tauler.seu-e.cat](https://tauler.seu-e.cat/inici?idEns=2523470005)
- API pública utilizada por la aplicación: `https://tauler.seu-e.cat/api/edictes` (POST JSON, paginación con `page`/`size`, lista no filtrada por materia).

La aplicación ofrece dos estados consultables: activos (`state=1`) e históricos (`state=2`). Se recorrieron todas las páginas que anunció el servicio, sin filtros por materia, categoría o fecha: 30 avisos activos en 1 página y 2.765 históricos en 28 páginas, 2.795 filas en total. El lector produjo **2.795 avisos**, con 2.795 IDs y documentos únicos; la lectura local quedó `complete: true`, sin páginas fallidas ni límite alcanzado. El rango de fecha de publicación documentada es **2017-01-13 a 2026-12-04**. La lista entregó título, descripción y clasificaciones originales para los 2.795; dio fecha de publicación en los 2.795 y fecha de retirada en 2.785. Hay una referencia con formato de expediente en el título o descripción de 2.575. Las fechas se normalizan a ISO; las que faltan permanecen vacías. Cada aviso conserva su URL pública individual del e-Tauler, donde se muestran los documentos y adjuntos asociados. La respuesta del índice no contiene URLs de archivo directas, así que no se inventan.

Se incluyen anuncios de todas las materias, por ejemplo personal, contratación, licencias y urbanismo. El perfil de contratante catalán y el BOP de Lleida son servicios separados y no se tratan como tablones municipales adicionales; no hay una brecha de cobertura por excluirlos. La página municipal de **Avisos / Pregons** es un canal de actualidad distinto, no el tablón de edictos, y no se mezcló con publicaciones oficiales.

## Planeamiento

El Ayuntamiento enlaza al [Registre de Planejament Urbanístic de Catalunya (RPUC)](https://www.ajuntamentdetremp.cat/tramits/informacio-urbanistica/planejament-urbanistic), que declara que publica los instrumentos de planeamiento vigentes. Se usa el registro oficial de la Generalitat, no el tablón, con el filtro municipal INE `25234` y consulta de detalle por registro.

- [Visor RPUC](https://dtes.gencat.cat/rpucportal/#/inici)
- [Búsqueda pública RPUC por el INE de Tremp](https://ptop.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&tema=&comarcaSel=&municipiSel=25234&fromPage=load) (redirecciona al visor actual)
- API pública de consulta: `https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica` y `/detall`

La captura verificable del 2026-12-07 devolvió 20 registros aplicables a la consulta municipal, en una página, y consultó sus 20 detalles. Todos aparecen con `vigencia=SI` en el índice. Los detalles proporcionaron 1.511 enlaces oficiales a documentos. En 13 registros se documentó fecha de aprobación y en 16 fecha de publicación; las aprobaciones documentadas van de **2004-06-02 a 2025-07-04**. Las fechas ausentes no se completan. El registro incluye instrumentos municipales y documentos de ámbito territorial que devuelve junto con la consulta de Tremp. No se asigna geometría; se deja `publication_ready: false`.

## Verificación local

La captura de anuncios se ejecutó mediante `municipio.anuncios_runner.update` con `manifest._output_dir` en `evidence/`. Los resultados son `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; el inventario de planeamiento independiente se conservó en `evidence/proyectos.jsonl`. Las pruebas deterministas se ejecutan con:

```text
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_tremp
```
