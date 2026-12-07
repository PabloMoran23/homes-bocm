# Riudecols: fuentes y captura

## Tablón oficial

- La sede de Riudecols identifica el Tauler electrònic gestionado por AOC para el ens `4312860009`: [ficha de la sede electrónica y certificados](https://seu-e.cat/ca/web/riudecols/estructura-i-certificats-digitals).
- Listado oficial: [e-TAULER de Riudecols](https://tauler.seu-e.cat/inici?idEns=4312860009). La ficha municipal señala este mismo servicio como tablón de anuncios y edictos. La web municipal también ofrece un apartado «Tauler d'edictes»: [Ajuntament de Riudecols](https://www.riudecols.cat/).
- El cliente público del e-TAULER sirve avisos mediante `https://tauler.seu-e.cat/api/edictes?ens=4312860009&locale=ca`. Se consultó sin filtro de asunto, categoría, estado o fechas, con `size=1000`; `totalPages=1`. La respuesta contiene tanto `ACTIU` como `HISTORIC`, por lo que incluye el archivo histórico visible.
- Las páginas de detalle (`/api/edictes/{id}`) y evidencia firmada (`/api/edictes/{id}/evidencia`) proporcionaron el expediente, nombre de archivo y referencia de documento público. Los enlaces de descarga temporales no se guardan; se conservan enlaces públicos estables de detalle, evidencia y documento.

## Captura local

Ejecución el **2026-12-06** mediante `municipio.anuncios_runner.update`, con `manifest._output_dir = evidence/`:

- Estado: `ok`, completo; 401 avisos únicos: 93 `ACTIU` y 308 `HISTORIC`.
- Páginas API visitadas: 1 de 1 (tamaño 1000); clics/páginas adicionales: 0. Sin fallo de página, cap ni duplicados.
- Fechas de publicación explícitas: 401/401, entre `2017-01-25` y `2026-11-23`. Fechas de fin explícitas: 289/401; las otras 112 quedan vacías.
- Categorías/clasificaciones originales: 401/401. El servicio no ofrece un campo separado de procedimiento. Expediente, archivo y referencia de adjunto obtenidos de la evidencia: 401/401.
- Evidencia local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. La captura se conserva sin clasificación editorial (`pendiente`).

La captura cubre el tablón oficial municipal y su archivo accesible. El BOP de Tarragona general y el perfil/plataforma de contratación son servicios distintos, no tablones municipales, y no forman parte de esta captura. Enlaces útiles: [BOP de Tarragona](https://www2.diputaciodetarragona.cat/temes/bopt) y [contractes, convenis i subvencions de la sede](https://seu-e.cat/ca/web/riudecols/govern-obert-i-transparencia/contractes-convenis-i-subvencions).

## Planeamiento

La transparencia municipal enlaza el [RPUC de la Generalitat](https://planejamenturbanisme.territori.gencat.cat/rpucportal/index.html) y el [Mapa Urbanístic de Catalunya](https://dtes.gencat.cat/muc-visor/AppJava/home.do?municipi=43128&set-locale=ca). Se verificó la consulta RPUC `https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica?municipi=43128&idioma=ca`: filtrando el resultado por municipio exacto y vigencia `SI`, devuelve dos instrumentos de Riudecols. La salida normal de proyectos se mantiene habilitada y contiene esos dos registros; el primero acredita fecha `2015-02-05`, el segundo no tiene fecha y se deja vacía. La fuente no aporta geometría en esta consulta. El antiguo enlace municipal `http://www.riudecols.altanet.org/poum/index.php` no resolvió durante la investigación; se usa el registro oficial RPUC.

Licencias y agenda se mantienen desactivadas porque no se verificó un registro público municipal para esas coberturas. No se asignan coordenadas ni jitter a geometrías ausentes.
