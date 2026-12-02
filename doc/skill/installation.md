# ato-ai-local-mem (local-mem)

Esta guía explica la instalación y el uso de `local-mem`, un Módulo Local de Memoria documental
Markdown, legible por personas y versionable. La skill consulta únicamente la
`wiki/` junto a su propio `SKILL.md`; cada instalación mantiene un ámbito
separado aunque otras copias estén disponibles para otros plugins o agentes.

En el repositorio fuente, `wiki/` es solo el layout base vacío. La
documentación y el historial del proyecto viven en `doc/` y no se copian como
datos de una instancia.

## Instalación

Con Python 3.11 o posterior, clona el repositorio y ejecuta el instalador desde
ese clon. La persona actualiza el clon cuando desee usar otra versión:

```sh
git clone git@github.com:AkimboTheOne/ato-ai-local-mem.git
python3 ato-ai-local-mem/scripts/install.py /ruta/al/proyecto
python3 ato-ai-local-mem/scripts/install.py /ruta/al/proyecto --apply
```

El clon fuente puede tener cualquier nombre. En Windows usa `py -3`. El destino predeterminado es
`<proyecto>/.agents/skills/local-mem`; `--skills-dir <directorio>` selecciona
otro directorio padre. El anfitrión debe descubrir la skill en ese directorio.
El primer comando muestra el plan; `--apply` lo vuelve a generar y pide
confirmación. El instalador exige que el destino no exista.

La primera instalación crea `wiki/` desde `wiki-model/`.
La copia incluye `SKILL.md`, `VERSION`, `WIKI_FORMAT`, `agents/openai.yaml`,
las referencias operativas —incluido
[`references/capabilities.json`](../../references/capabilities.json), que resume
las interfaces CLI portables—, las plantillas y los scripts
`content.py`, `search.py`, `wiki.sh` y `wiki.ps1`. La lista explícita se mantiene
en `PORTABLE_FILES` de `scripts/install.py`. Los instaladores, validadores y
herramientas de release se ejecutan desde el clon fuente.

## Actualización

Actualiza primero el clon fuente a la versión deseada. Después usa el
actualizador con el mismo proyecto y `--skills-dir`, si se indicó al instalar:

```sh
python3 ato-ai-local-mem/scripts/update.py /ruta/al/proyecto
python3 ato-ai-local-mem/scripts/update.py /ruta/al/proyecto --apply
```

El primer comando muestra el plan y el segundo solicita confirmación. El
actualizador exige una instalación existente con manifiesto. En actualizaciones se
agregan archivos del modelo que falten; las diferencias de archivos existentes
se muestran para revisión y no se sustituyen. El manifiesto
`.local-mem-install.json` registra los archivos de la skill administrados y
sus huellas. Si se modificaron o falta el manifiesto, el actualizador se detiene
y requiere revisión. El catálogo portable de capacidades se incorpora al
manifiesto y se agrega a instalaciones anteriores que aún no lo tengan; una
colisión con un archivo local no administrado detiene la actualización. Para
`WIKI_FORMAT` 3→4 prepara una migración explícita,
muestra los documentos con metadata parcial y archiva el índice anterior; otros
cambios de formato requieren migración manual. No actualiza
un clon Git anidado ni adopta instalaciones anteriores automáticamente.
Las huellas del formato actual normalizan finales CRLF a LF; el actualizador
también reconoce conversiones de finales de línea en manifiestos anteriores.
Otros cambios de contenido siguen deteniendo la actualización.
Los archivos administrados que ya no se distribuyen se incluyen en el plan de
retiro y solo se retiran si coinciden con las huellas del manifiesto anterior.
El inventario `wiki-model-files.txt` determina los archivos que se distribuyen;
al incorporar un artefacto al modelo, actualiza también ese inventario. Una
interrupción durante la publicación puede dejar una copia anterior en un
directorio `.local-mem-install-*` junto al destino para recuperación manual.
La actualización adquiere el lock de la wiki antes de copiarla y lo mantiene
durante la publicación. Si queda un lock o falla la restauración, inspecciona
la instalación y el respaldo antes de retirar el lock manualmente, según
[operaciones de contenido](../../references/content-operations.md#lock-y-fallos).

### Trasladar una instalación anterior

Respalda primero la instalación anterior completa, incluida su `wiki/`. Comprueba
que su `WIKI_FORMAT` coincide con el de la nueva versión y ejecuta el diagnóstico
de la instalación anterior. Si aún usa `vault/` o el formato difiere, sigue la
guía de migración correspondiente antes de continuar. No ejecutes estos pasos
si la wiki está bloqueada o el diagnóstico falla.

Instala una copia nueva en otro directorio padre usando `--skills-dir`. Con la
skill detenida, reemplaza manualmente la wiki recién creada por una copia de la
wiki respaldada y ejecuta `scripts/wiki.sh check` o `scripts/wiki.ps1 check`
desde la copia nueva. Revisa los cambios en el Git anfitrión y conserva el
respaldo hasta confirmar el resultado. A partir de entonces usa `update.py` con
el directorio padre elegido. Nunca copies el directorio `.git` anterior.

La wiki instalada está destinada a versionarse con el proyecto. Comprueba las
reglas Git del anfitrión: si `.agents/` está ignorado, será necesario configurar
su inclusión. El modelo incluye `wiki/.gitignore` para excluir
`/.local-mem.lock`. Si una wiki anterior ya tiene un `.gitignore` distinto,
revisa y añade esa regla manualmente; el actualizador no lo reemplaza. Git no
deja de seguir un lock que ya estuviera rastreado por añadir la regla. El
instalador no cambia el `.gitignore` del proyecto anfitrión. En este repositorio las
reglas de exclusión de datos de prueba no protegen archivos ya rastreados; usa
copias temporales para pruebas que escriban. La lectura de memoria no autoriza
escrituras; crear o modificar contenido requiere una petición humana explícita.

## Wiki

El formato `4` organiza la memoria con `wiki/AGENTS.md`, el catálogo JSON,
índices de dominio, mapas y
dominios `20_domains/<id>/`. Cada dominio es una unidad Markdown con metadata,
índice, registros y recursos. El contrato completo está en
[instance-contract.md](../../references/instance-contract.md).
Si actualizas una instalación que aún guarda su memoria en `vault/`, sigue la
[guía de migración manual](../../references/legacy-wiki-migration.md). La skill nueva
no consulta ni traslada esa ruta automáticamente. La ubicación histórica
retirada `mem/vault/` tampoco se reconoce como una raíz activa.

Para revisar o administrar la estructura de la única wiki:

```sh
./scripts/wiki.sh check
./scripts/wiki.sh create-domain --id arquitectura --title Arquitectura
```

PowerShell ofrece los mismos comandos con `scripts/wiki.ps1`. Los comandos
operan siempre en `wiki/` junto a esta skill y no admiten otra ruta.

## Desarrollo y validación

La validación de metadatos usa PyYAML únicamente como dependencia de desarrollo.
Con Python 3.11 o posterior, prepara el entorno una vez por clon:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python scripts/validate-skill.py
```

En Windows usa `py -3 -m venv .venv` y sustituye `.venv/bin/python` por
`.venv\Scripts\python.exe` en los dos comandos siguientes. Si se elimina el
entorno, vuelve a crearlo e instalar las dependencias. El validador es una
copia de desarrollo de `skill-creator`; CI ejecuta el mismo comando sobre una
copia temporal llamada `local-mem`.

## Versiones y publicación

Desde el clon fuente, `VERSION` identifica la versión del skill y `WIKI_FORMAT` la del layout de
datos. Son independientes. El gate de integración clasifica SemVer sobre el
diff final; la guía de publicación está en
[release-readiness.md](../../references/release-readiness.md).

## Límites

La skill no implementa RAG operativo, embeddings, bases vectoriales,
sincronización, fusión de memorias ni ejecución en segundo plano. Los diseños
retirados de integración se conservan fuera del paquete en
[el historial documental](../history/README.md#integrations).

### Operaciones de contenido

La skill orienta la consulta y los cambios explícitos sobre su wiki. Los flujos, las plantillas recomendadas y el asistente Python se describen en [operaciones de contenido](../../references/content-operations.md).
