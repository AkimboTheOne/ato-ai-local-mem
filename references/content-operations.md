# Operaciones de contenido

`SKILL.md` define ámbito y autoridad. Usa estas reglas para `content.py`; si Python no está disponible, aplica el mismo contrato manualmente y adquiere `wiki/.local-mem.lock`.

## Ubicación y nombres

| Contenido | Ruta relativa a `wiki/` | Plantilla |
| --- | --- | --- |
| Decisión, convención, lección o contexto | `20_domains/<id>/records/` | `templates/records/<tipo>.md` |
| Pendiente | `00_inbox/decisions-pending/` | `wiki/_templates/pending-decision.md` |
| Área, diario, exportación, recurso o mapa | `10_areas/`, `50_daily/`, `60_exports/`, `30_resources/`, `20_domains/<id>/resources/` o `_maps/` | Plantilla homónima en `wiki/_templates/` |
| Archivo | `40_archive/` | `wiki/_templates/archive.md` |

Los documentos nuevos incluyen `id`, `type`, `status`, `created`, `updated`, `summary`, `author` y `sources`; `summary` debe ser texto no vacío de hasta 500 caracteres. Los índices e instrucciones llevan metadatos de tipo y formato. Los documentos heredados siguen siendo legibles y no se migran automáticamente. `init-layout` agrega plantillas ausentes sin reemplazar archivos.

Nombra el contenido nuevo con minúsculas ASCII, dígitos y guiones simples. Dominios y carpetas: `^[a-z0-9]+(?:-[a-z0-9]+)*$` (ID de hasta 63 caracteres); Markdown: la misma forma con `.md`; registros: `YYYY-MM-DD--slug.md`; diarios: `YYYY-MM-DD.md`. Comprueba fechas reales y rechaza nombres reservados de Windows (`con`, `prn`, `aux`, `nul`, `com1`–`com9`, `lpt1`–`lpt9`) como nombres completos sin extensión. No renombres contenido heredado ni elementos estructurales. Una recomendación de renombrado no autoriza el cambio.

Los registros viven directamente en `records/`, usan la plantilla del tipo y deben estar completos. Crea dominios con `create-domain`; documenta y valida sus límites y metadata antes de registrar conocimiento. El routing permanece vacío (`routing.rules: []`).

## Operaciones

| Operación | Interfaz | Efecto y condición |
| --- | --- | --- |
| Plantilla | `content.py template --type <tipo>` | Imprime sin escribir; completa y revisa antes de crear. Tipos: `decision`, `convention`, `lesson`, `project-context`, `area`, `daily`, `pending-decision`, `export`, `resource`, `map`, `archive`. Si una plantilla local carece de metadata, la salida incorpora campos distribuidos faltantes sin editarla. |
| Leer | `content.py read --path <ruta>` | Acepta una ruta relativa interna a `wiki/`; falla si falta, sale del ámbito, no es regular o es un symlink. |
| Crear | `content.py create --path <ruta> --input <archivo>` | Destino ausente, contenido completo y sin marcadores. Al crear un registro activo, añade al índice un enlace con el ID como etiqueta y conserva el título en el documento. |
| Actualizar | `content.py update --path <ruta> --input <archivo>` | Envía el contenido completo; conserva identidad, procedencia y enlaces. En registros protege `id`, `status`, `created`, `author`, `sources`, `related`, `supersedes` y `superseded_by`; en propuestas heredadas protege `id`, `created`, `source` y `proposed_domain`. Los cambios de estado requieren el ciclo manual y actualizar índice y sucesión. |
| Reconstruir catálogo | `content.py reindex` | Regenera `_indexes/catalog.json` desde los documentos y dominios existentes y registra la operación. Úsalo después de editar Markdown manualmente o de cambiar estructura/rutas mediante otras operaciones. |
| Planear movimiento/retiro | `plan-move` / `plan-retire` | Solo lectura: informa origen, destino e inventario con SHA-256; no descubre ni valida referencias. `move` y `retire` no escriben. |
| Convertir Wikilinks | `plan-links` / `apply-links` | Genera y revisa un plan antes de aplicar las conversiones admitidas (ver abajo). |

Usa rutas relativas a `wiki/`. La CLI rechaza colisiones, rutas externas y symlinks; el parser de front matter admite claves, escalares y listas simples en bloque o formato JSON, no YAML general. `create`, `update` y `apply-links` regeneran el catálogo en la misma publicación transaccional que los documentos y el log. `create`, `update`, `reindex` y `apply-links` registran operación, fecha y ruta en `_indexes/action-log.md`.

### Movimiento y retiro

Antes de aplicar un plan, inspecciona referencias Markdown, metadata, índices, código y recursos: el inventario no las identifica. `plan-move` exige destino nuevo en la misma sección y no mueve registros de dominio. `plan-retire` propone `40_archive/` y conserva el nombre. Tras petición explícita, regenera el plan bajo el lock; si el inventario cambió o no puedes determinar todos los efectos, detente. Aplica manualmente contenido, enlaces, índice, sucesión y log, sin sobrescribir destinos; revisa resultado y ejecuta `check`.

### Curaduría de Wikilinks

`plan-links [--path <ruta>]` emite JSON con diff, huellas de archivos Markdown y enlaces no resueltos/no admitidos; el diff también va a `stderr`. Mantén el plan fuera de `wiki/` y revisa el diff completo. `apply-links --plan <archivo>` vuelve a analizar la wiki y falla si cambió el inventario, no coincide el plan o la wiki está bloqueada. Hace otra comprobación antes de publicar; no edites la wiki durante la aplicación.

Solo convierte destinos explícitos o nombres de nota únicos; convierte encabezados solo si la coincidencia es única y conserva alias visibles. Deja intactos destinos ausentes o ambiguos, alias sin destino único, encabezados repetidos, embeds, referencias a bloques y sintaxis no admitida, y los informa. Procesa el cuerpo fuera de código/comentarios; en front matter, solo cadenas y listas simples entrecomilladas de `sources`, `related`, `supersedes` y `superseded_by`; también enlaces reconocidos en `AGENTS.md` e `INDEX.md`. Excluye `.obsidian/` y `_indexes/action-log.md`. Si no hay conversiones aplicables, no escribe ni registra operación.

## Lock y fallos

`content.py`, `wiki.sh` y `wiki.ps1` adquieren de forma exclusiva `wiki/.local-mem.lock` antes de escribir; una segunda escritura falla. Las lecturas y `check` no bloquean y pueden observar una operación en curso. El lock indica operación, proceso, host y alcance; Python anota las rutas preparadas antes de publicar.

Las operaciones de varios archivos no son atómicas y otro proceso que ignore el lock puede escribir entre comprobaciones. Python libera el lock tras un error anterior a publicar o tras revertir completamente; los scripts Bash/PowerShell lo conservan ante error. Una interrupción o reversión incompleta puede dejarlo presente. No lo retires por antigüedad ni automáticamente.

Para recuperar, confirma en el host indicado que el proceso terminó; inspecciona lock, rutas y log; resuelve cualquier cambio parcial y ejecuta `check`. Solo entonces una persona autorizada elimina el lock. Si el plan no se puede leer, exige la misma revisión. En operaciones manuales adquiere el mismo lock mediante creación exclusiva (POSIX: `set -C` y crear el archivo; PowerShell: `FileMode.CreateNew`); consérvalo si falla o se interrumpe.
