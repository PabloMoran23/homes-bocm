# Portbou — investigación de fuentes

## Cobertura de anuncios

- **Fuente primaria capturada:** e-TAULER del Consorci AOC, dedicado al Ajuntament de Portbou (código de ente `1713870005`). La sede-e municipal enlaza directamente a `https://tauler.seu.cat/inici.do?idens=1713870005`, que redirige al sitio oficial actual `https://tauler.seu-e.cat/inici?idEns=1713870005`.
- **Lectura:** API pública de consulta `https://tauler.seu-e.cat/api/edictes?ens=1713870005&locale=ca&page=N&size=25&sort=dataPublicacioEfectiva%2Cdesc`. La respuesta confirma el total y expone anuncios vigentes e históricos (`amagarHistoric=false` en el registro del ente). Se consultan todas las páginas y el detalle público de cada edicto; se guardan las respuestas originales bajo `evidence/` durante la captura.
- **Campos:** título, descripción, ID del edicto, fechas de publicación y retirada, etiquetas de estado, clasificaciones originales (materia/procedencia/tipo documental), número de expediente y nombre de archivo cuando aparecen en la evidencia firmada, documentos y adjuntos enlazados. Los documentos se enlazan mediante el endpoint público estable del AOC; la URL firmada temporal que devuelve al abrirlo no se almacena como enlace permanente.
- **Captura local (2026-12-06):** ver `evidence/anuncios.jsonl`, `evidence/anuncios_state.json`, `evidence/etauler_pages/`, `evidence/etauler_details.jsonl` y `evidence/etauler_evidencias.jsonl`. El total visible fue 299 anuncios en 12 páginas de 25 (la última, 24), con 299 respuestas de detalle y 299 evidencias firmadas guardadas. Se conserva todo el archivo, no solo el tablón vigente. La captura contiene 299 títulos, descripciones, fechas de publicación, expedientes, nombres de archivo y enlaces a documentos; 297 fechas de retirada; 293 categorías de materia y 284 tipos de documento/procedimientos originales. Fechas de publicación observadas: 2018-09-18 a 2026-12-04. El estado del runner queda `complete: false` por la otra lista municipal no accesible.
- **Otra lista oficial expuesta:** `https://portbou.cat/tramits/tauler-danuncis/` es una página municipal separada que publica enlaces a documentos (la copia indexada mostró, entre otros, un anuncio de concesión y un convenio urbanístico). El host municipal rechazó la conexión durante la lectura directa (`Connection refused`); el contenido de esa lista no se pudo cotejar elemento a elemento con e-TAULER. Por ello la captura queda marcada parcial (`truncated: true`). El e-TAULER AOC anterior es la alternativa oficial legible para el tablón electrónico, pero no se afirma que sustituya cada enlace de la página municipal.
- **Archivo:** e-TAULER declara `amagarHistoric: false` y entrega anuncios con la etiqueta `HISTORIC`; se pagina el total completo. No se descubrió una página de archivo municipal separada accesible.
- **Feeds excluidos de la captura:** el BOP de Girona general y el perfil independiente de contratación no son tablones ni archivos municipales dedicados. La sede-e municipal enlaza ambos como servicios separados. Se citan aquí para orientar futuras consultas: [BOP Girona](https://ddgi.cat/bop) y [Perfil del contractant](https://contractaciopublica.gencat.cat/).

## Planeamiento y otros datos

- No se encontró un feed municipal fiable de planeamiento/proyectos; por eso `proyectos.enabled: false`. Las referencias a planeamiento publicadas en el e-TAULER se mantienen como anuncios y no se convierten en geometrías ni proyectos.
- `licencias.enabled: false`, `schedule.enabled: false` y `geocode.jitter_missing: false` según el alcance de esta integración.

## Referencias oficiales

- [Seu electrònica de Portbou](https://seu-e.cat/ca/web/portbou)
- [Tauler d'edictes i anuncis municipal en e-TAULER](https://tauler.seu-e.cat/inici?idEns=1713870005)
- [Página municipal “Tauler d’anuncis”](https://portbou.cat/tramits/tauler-danuncis/)
- [Página municipal e-TAULER](https://portbou.cat/tramits/e-tauler/)
- [Mapa web municipal: Tauler d'edictes i anuncis](https://seu-e.cat/ca/web/portbou/mapa-web)
