# Pals — INE 17124

Verificación en vivo: 6 de diciembre de 2026. La captura usa acceso público de
solo lectura. No se usaron cuentas, formularios de envío ni cambios en el portal.

## Tablón de anuncios

El sitio municipal enlaza **Tauler d'edictes** desde su [página de información
municipal](https://www.pals.cat/ca/l-ajuntament/informacio-municipal/) y desde la
[portada](https://www.pals.cat/ca/) al tablón oficial de la sede Gestiona:
<https://pals.eadministracio.cat/board/>. HTTP 200; el HTML identifica «Tauler
d'anuncis» y la sede como esPublico Gestiona. Se configura `anuncios.enabled:
true` y esa URL para que `municipio.gestiona_board.read_board` recoja todos los
tipos sin filtros.

El tablón mostró 9 filas y no presentó control «Mostrar más», paginación ni un
enlace de archivo histórico. El lector hizo 0 clics AJAX y finalizó con
`truncated: false`. Las 9 publicaciones tenían expediente, procedimiento,
categoría, descripción, URL de documento y fecha de publicación; ninguna fila
mostró fecha final. Las fechas publicadas abarcan **2026-10-08 a 2026-12-03**.
Se capturaron categorías variadas: urbanismo, órganos de gobierno, presupuesto,
anuncios, ocupación pública, edictos y ordenanzas. Se conserva la categoría y el
procedimiento tal como los publica la sede. Una convocatoria de JGL y una
publicación de masa salarial prueban que se conservan también avisos ajenos al
urbanismo.

Resultado real de `municipio.anuncios_runner.update`: **9 anuncios**, estado
`complete: true`, todos en `clase: pendiente`. El HTML fuente y los ficheros de
captura están en `evidence/pals-board.html`, `evidence/anuncios.jsonl` y
`evidence/anuncios_state.json`. No se encontró una lista histórica pública
separada en el tablón revisado. La sede ofrece búsqueda, pero no se identificó
una ruta pública de archivo accesible que amplíe el listado expuesto.

El portal de transparencia de la sede enlazado desde la web municipal muestra
las carpetas **8.1 Planejament urbanístic (31)** y **8.6 Projectes en exposició
pública (15)**: <https://pals.eadministracio.cat/transparency/ddb531e1-f01e-4b87-8545-6e60e0600167/>.
Son inventarios de documentos de transparencia, no otro tablón de anuncios ni
una hemeroteca de edictos. La carpeta de POUM enlaza documentos de exposición
pública y se usa como referencia del feed de proyectos; sus archivos no se
convierten en anuncios adicionales. La navegación del 8.6 requiere interacción
Wicket y una petición anónima directa no devolvió filas; no se trata como una
fuente de anuncios inaccesible ni se infieren publicaciones a partir del conteo.

## Planeamiento / proyectos

La página municipal [Planejament en tramitació](https://www.pals.cat/ca/arees/urbanisme-planejament-i-habitatge/planejament-en-tramitacio/)
es un feed nominal y vigente de expedientes, distinto del tablón. HTTP 200; se
extrajeron **2 instrumentos**: POUM, expediente **1265/2025**, y Plan especial
urbanístico del catálogo de masías y casas rurales, expediente **487/2022**.
Ambos indican aprobación inicial del pleno el **2025-11-27** y enlazan **16** y
**7** documentos oficiales respectivamente. La fecha es la aprobación inicial
publicada en el texto, no una fecha de publicación inferida. El portal de
transparencia [POUM](https://pals.eadministracio.cat/transparency/df5d436c-dfe9-46bb-9144-ee538b2d6e87/)
corrobora el hito del POUM. La salida local está en `evidence/proyectos.jsonl`;
se guardó la página fuente en `evidence/pals-planning.html`.

No se halló geometría enlazada por expediente en estas fuentes. No se crean
coordenadas; `publication_ready` queda falso. Licencias y calendario se dejan
desactivados y `geocode.jitter_missing` queda falso.

El [Planejament general vigent](https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/49734)
es un enlace municipal al RPUC catalán y es útil para consultar el instrumento
vigente, pero no se verificó como feed de proyectos con geometría municipal
asociable; por ello no se añade como registros de actuación. El BOP de Girona
general y el perfil independiente de contratación son fuentes provinciales o
de contratación, respectivamente, y quedan fuera del tablón municipal según el
alcance de esta captura.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_pals` — 3 pruebas correctas. Cubren un aviso no urbanístico, recorrido de dos páginas con unión y fechas, y los dos expedientes de planeamiento.
- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir = evidence/`: 9 avisos, 0 clics, sin truncamiento.
- Captura en vivo del feed municipal de planeamiento: 2 proyectos, fechas explícitas y 23 enlaces documentales.
