# Villanueva del Arzobispo: fuentes municipales

## Anuncios

Captura ejecutada el **2026-12-07** mediante `municipio.anuncios_runner.update`, con `_output_dir=evidence/`.
La unión deduplicada tiene **731 avisos** y el estado indica `complete: true` y `truncated: false`.

Fuentes oficiales incluidas, sin filtros por tema, categoría ni fecha:

- [Tablón de la sede electrónica Gestiona](https://villanuevadelarzobispo.sedelectronica.es/board/): 7 avisos. Se leen los registros expuestos por el tablón compartido; se guardan título, URL de previsualización, identificador de documento, expediente, descripción, procedimiento, categoría y fecha de exposición cuando aparecen.
- [Archivo municipal de Tablón de anuncios](https://villanuevadelarzobispo.es/category/areas/tablon-de-anuncios/): 73 páginas visitadas (página inicial y 72 enlaces siguientes), 724 publicaciones únicas. El archivo anuncia 73 páginas y cada enlace de navegación se siguió hasta el final. Se conservan enlace de la publicación, fecha explícita, texto visible, enlaces de adjuntos y categorías disponibles.

El resultado vivo `evidence/anuncios.jsonl` contiene 731 filas (724 de la web municipal y 7 de Gestiona); `evidence/anuncios_state.json` registra `clicks: 72`, la URL del tablón y la lectura completa. Las fechas explícitas de publicación están presentes en 731 filas y van de **2019-04-08** a **2026-12-04**. Las 7 filas Gestiona incluyen expediente y procedimiento originales; la categoría está disponible en las 731. Se encontraron 671 publicaciones con adjuntos enlazados. Las nuevas capturas quedan con `clase: pendiente` para clasificación posterior.

No se incluyen el [BOP de Jaén](https://bop.dipujaen.es/) general ni el perfil/plataforma de contratación independiente: son feeds separados de la publicación municipal. El espejo de WordPress es un archivo oficial municipal dedicado al tablón y sí se incorpora.

## Planeamiento y proyectos

No se verificó un feed fiable, completo y estructurado de proyectos municipales, por lo que `proyectos.enabled` queda desactivado; no se generan proyectos desde un aviso aislado ni se asignan fechas inferidas. En la web oficial hay una página de [transparencia de urbanismo, obras públicas y medio ambiente](https://villanuevadelarzobispo.es/transparencia-en-materias-de-urbanismo-obras-publicas-y-medio-ambiente/), y la publicación de [consulta previa del Avance del Plan Básico de Ordenación Municipal](https://villanuevadelarzobispo.es/wp-content/uploads/2024/05/Documento-para-consulta-previa.pdf). Esos enlaces son útiles como documentos de planeamiento, pero no constituyen un inventario actual completo con expedientes y estados consultables. La Junta de Andalucía mantiene también [publicaciones de evaluación ambiental estratégica](https://www.juntadeandalucia.es/medioambiente/daepu/); no se identificó un feed de proyectos municipales completo en esas páginas durante esta revisión.

Licencias y agenda permanecen desactivadas; no se verificó un registro público fiable ni un calendario oficial para estas capturas. `geocode.jitter_missing` permanece en `false`.

## Validación

- `python -m unittest municipio.test_villanueva_del_arzobispo`: 2 pruebas correctas. Cubren un aviso no urbanístico, fecha ISO y paginación con unión de ambas fuentes.
- Captura real con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`, `update()` del runner y destino `evidence/`: `status: ok`, 731 filas, 72 páginas adicionales de archivo y sin truncamiento.
