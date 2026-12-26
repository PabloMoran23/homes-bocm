# Benicarló, Vinaròs, Benijófar — investigación portal ayuntamiento

**Entrada de cola compuesta:** tres municipios de la Comunitat Valenciana (Castellón + Alicante).  
**Slug:** `benicarlo-vinaros-benijofar`  
**Boletín:** DOGV (`dogv`, 1 entrada agregada en histórico)

| Municipio | Provincia | INE | Web | Sede |
|-----------|-----------|-----|-----|------|
| Benicarló | Castellón | 12018 | https://www.benicarlo.org | https://benicarlo.sedipualba.es |
| Vinaròs | Castellón | 12138 | https://www.vinaros.es | https://vinaros.sedelectronica.es |
| Benijófar | Alicante | 03012 | https://www.benijofar.es | https://benijofar.sedelectronica.es |

## URLs base y páginas semilla

### Benicarló

| Fuente | URL | Estado |
|--------|-----|--------|
| Web corporativa | https://www.benicarlo.org | **Operativa** — PHP propietario (no Drupal) |
| Sede electrónica | https://benicarlo.sedipualba.es | **Operativa** — sedipualba/Diputación Albacete |
| Tablón de anuncios | https://benicarlo.sedipualba.es/tablondeanuncios/default.aspx | Filtro «Urbanisme» (id=427). Accesible desde la red local en la comprobación del 25/11/2026 |
| RSS tablón | https://benicarlo.sedipualba.es/tablondeanuncios/tablon_rss.aspx | Accesible desde la red local. La comprobación en GitHub Actions agotó el tiempo de espera |
| Información pública municipal | https://www.benicarlo.org/urb/purb-inf-pub.php · https://www.benicarlo.org/urb/purb-iu-ip.php | Documentación oficial de planeamiento y urbanismo |
| Sede espublico | https://benicarlo.sedelectronica.es/board | **Indeterminada** — página de selección de sede (no usar) |

### Vinaròs

| Fuente | URL | Estado |
|--------|-----|--------|
| Web corporativa | https://www.vinaros.es | **Operativa** — Drupal 8 |
| Sede electrónica | https://vinaros.sedelectronica.es | **Operativa** — espublico gestiona |
| Tablón de anuncios | https://vinaros.sedelectronica.es/board | **Operativa** — categoría «Actuacions Urbanístiques» |
| Urbanismo (visor) | https://urbanisme.vinaros.es | **Operativa** — Drupal 8 subdominio |
| Planeamiento municipal | https://urbanisme.vinaros.es/es/planeamiento-urbanistico-municipal | ZIP de planeamiento |

### Benijófar

| Fuente | URL | Estado |
|--------|-----|--------|
| Web corporativa | https://www.benijofar.es | **Operativa** — WordPress + GeneratePress |
| Sede electrónica | https://benijofar.sedelectronica.es | **Operativa** — espublico gestiona |
| Tablón de anuncios | https://benijofar.sedelectronica.es/board | **Operativa** — categorías «Planeamiento General» / «Urbanismo» |
| Tablón web (WP) | https://www.benijofar.es/category/noticias/tablon/feed/ | RSS con anuncios municipales |

## Cómo se listan expedientes

- **Benicarló:** tablón sedipualba con tabla HTML + RSS (`anuncio.aspx?id=`). Categoría Urbanisme en filtro. Sin visor urbanístico municipal público enlazado.
- **Vinaròs:** tablón espublico (tabla Wicket, `preview-document/{uuid}`) + subdominio `urbanisme.vinaros.es` con documentación PGOU en ZIP.
- **Benijófar:** tablón espublico + noticias WP categoría «Tablón». Expedientes de planeamiento en categoría «Planeamiento General».

Cuando falla el RSS de Sedipualb@, el refresco conserva los edictos de Benicarló ya recogidos y actualiza las fuentes de urbanismo y planeamiento accesibles, además de los tablones de Vinaròs y Benijófar. El resultado queda marcado como `partial` con la fuente que falta. Las páginas de urbanismo de Benicarló cubren una parte de los edictos.

Si el tablón espublico de Vinaròs o Benijófar, el RSS o las páginas semilla de Benijófar agotan el timeout o cortan TLS, el adapter omite esa fuente y conserva el inventario ICV, las semillas de Benicarló y Vinaròs y el RSS de Benicarló.

## Licencias de obra

- No hay dataset histórico público con coordenadas en ninguno de los tres municipios.
- Concesiones aparecen como edictos en tablón cuando se publican.
- Adapter incluye páginas informativas de trámites (catálogo sede) por municipio.

## Geometría / visor

- **geometry_status:** `partial`
- **Fuentes:**
  - ICV WFS `InventarioSuSuz` + `Planeamiento.Zonificacion`: `https://terramapas.icv.gva.es/0702_Planeamiento` (`outputFormat=GML3`, `srsName=EPSG:4326`). Filtro cliente por `cod_ine_mun` (12018, 12138, 03012).
  - Visor GVA: `https://visor.gva.es/visor/?capas=spaicv0702_inventario_su_suz`
  - Vinaròs: `urbanisme.vinaros.es` publica ZIP de planeamiento sin API GIS enlazable a expedientes.
- **Estrategia:** descargar ámbitos SU/SUZ del inventario regional por INE; emparejar por código sector/UE en títulos de tablón cuando sea posible.
- **Limitaciones:**
  - Inventario regional informativo (sin enlace directo expediente-tabla).
  - Benicarló: `www.benicarlo.es` no resuelve; usar `benicarlo.org`.
  - Tablones espublico: solo primera página HTML (sin paginación AJAX).
  - PGOU/ZIP sin georreferencia embebida en metadatos del tablón.

## Adapter implementado

- `municipio.adapters.benicarlo_vinaros_benijofar:BenicarloVinarosBenijofarAyuntamientoAdapter`
- Fuentes por municipio: sedipualba RSS (Benicarló) / espublico board (Vinaròs, Benijófar) + ICV WFS + semillas web (urbanisme.vinaros.es, WP tablón Benijófar).
