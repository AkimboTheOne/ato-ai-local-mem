# Búsqueda local

Usa `scripts/search.py` para localizar evidencia en la `wiki/` adyacente. Sin `--domain`, busca en toda la wiki; con él, limita al dominio indicado.

```sh
python3 scripts/search.py 'decisión de arquitectura' --mode text
python3 scripts/search.py 'decisi[oó]n.*arquitectura' --mode regex --domain project-context
python3 scripts/search.py 'organizar memoria local' --mode language
python3 scripts/search.py 'routing' --scope indexes
```

- `text`: frase literal por línea, sin distinguir mayúsculas ni tildes.
- `regex`: expresión regular de Python por línea, sin distinguir mayúsculas.
- `language`: coincidencia léxica por términos normalizados; ordena por términos distintos, no interpreta intención, sinónimos ni similitud semántica.
- `--scope content|indexes|headers`: Markdown/YAML; solo `INDEX.md` y `_indexes/`; o front matter, encabezados y YAML. Default: `content`.
- `--limit`: 1–100 documentos; default 20.

Devuelve JSON con ruta relativa, puntuación y hasta cinco líneas numeradas por documento. En `text` y `regex`, la puntuación cuenta líneas coincidentes; en `language`, cuenta términos consultados distintos encontrados. No representa confianza. Sin resultados devuelve una lista vacía. Consulta vacía, regex inválida, dominio/archivo ilegible o symlink detienen la búsqueda con error.

La búsqueda es de solo lectura: inspecciona archivos al ejecutarse, sin red, índices ni caché. No habilita routing ni escritura automática.
