# Búsqueda local

Usa `scripts/search.py` para localizar evidencia en la wiki seleccionada por la instalación. En modo `skill` consulta la `wiki/` adyacente; en modo `project` requiere `--project-root` y consulta `<project-root>/.local-mem/wiki/`. Por defecto consulta `_indexes/catalog.json` para filtrar candidatos por título, resumen y propiedades del front matter. El resultado no reemplaza la lectura de los documentos seleccionados.

```sh
python3 scripts/search.py 'decisión de arquitectura'
python3 scripts/search.py 'decisi[oó]n.*arquitectura' --mode regex --domain project-context
python3 scripts/search.py 'organizar memoria local' --mode language --limit 10
python3 scripts/search.py 'routing' --scope indexes
python3 scripts/search.py 'criterio del cuerpo' --scope content
python3 scripts/search.py 'criterio del cuerpo' --project-root /ruta/al/proyecto
```

- `text`: frase literal, sin distinguir mayúsculas ni tildes.
- `regex`: expresión regular de Python, sin distinguir mayúsculas.
- `language`: coincidencia léxica por términos normalizados; ordena por términos distintos y no interpreta intención, sinónimos ni similitud semántica.
- `--scope catalog|content|indexes|headers`: el catálogo JSON (default); Markdown/YAML de toda la wiki; solo `INDEX.md` y `_indexes/`; o front matter, encabezados y YAML.
- `--domain`: limita al dominio indicado. En el catálogo, solo devuelve documentos bajo `20_domains/<id>/`.
- `--limit`: 1–100 documentos; default 20.

Los resultados del catálogo incluyen ruta, título, resumen, el resto de las propiedades del front matter y los nombres de los campos coincidentes. Los resultados de `content`, `indexes` y `headers` incluyen rutas, puntuación y hasta cinco líneas numeradas por documento. En `text` y `regex`, la puntuación del catálogo cuenta campos coincidentes; en `language`, cuenta términos consultados distintos. Ninguna puntuación representa confianza.

La búsqueda es de solo lectura. `content.py create`, `update` y `apply-links` mantienen el catálogo en la misma publicación. Ejecuta `python3 scripts/content.py reindex` tras ediciones manuales y después de `wiki.sh`/`wiki.ps1 create-domain`, `migration-plan` o `migration-apply`; esas operaciones avisan si modificaron el conjunto de dominios o documentos. En PowerShell sobre Windows, usa `python` en lugar de `python3`. Los documentos heredados pueden aparecer sin metadata o resumen. El alcance `content` conserva la búsqueda exhaustiva del cuerpo. No hay red, embeddings, búsqueda semántica ni routing automático. Una consulta vacía, regex inválida, dominio/archivo ilegible, catálogo inválido o symlink detiene la búsqueda con error.
