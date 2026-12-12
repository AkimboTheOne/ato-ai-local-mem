# ato-ai-local-mem

Este repositorio mantiene el código fuente de la skill `local-mem` y la
documentación del proyecto. La memoria activa de una instalación se guarda en
la raíz seleccionada por su alcance: junto a la skill o bajo el proyecto. En
este repositorio, `wiki/` contiene únicamente la estructura base vacía y sus
reglas generales.

## Documentación

- [Índice de documentación](doc/README.md)
- [Proyecto](doc/project/README.md)
- [Memoria y layout base](doc/memory/README.md)
- [Skill e instalación](doc/skill/README.md)
- [Guía de instalación y uso](doc/skill/installation.md)

Los registros que antes estaban en `wiki/` se conservan como historia en
[`doc/memory/history/`](doc/memory/history/). No forman parte de la memoria
activa ni se incluyen como datos iniciales de una instalación.

## Instalación

Clona el repositorio y ejecuta el asistente desde el clon. Requiere Python 3.11
o posterior:

```sh
git clone git@github.com:AkimboTheOne/ato-ai-local-mem.git
cd ato-ai-local-mem
./local-mem.sh
```

En PowerShell ejecuta `.\local-mem.ps1`. El menú permite instalar o actualizar;
el asistente solicita la ruta del proyecto y, opcionalmente, un directorio padre
de skills. Las rutas relativas de ese directorio se resuelven desde el proyecto
anfitrión; las absolutas se conservan. Después muestra el plan y pide
confirmación antes de aplicar. Por defecto instala en
`.agents/skills/local-mem` del proyecto anfitrión.
El asistente instala con el alcance predeterminado `skill`. Para elegir `project`
usa la instalación directa por CLI descrita abajo.

## Modelos de memoria

Ambos alcances usan el mismo formato de wiki, requieren una petición humana
explícita para escribir y solo operan sobre la raíz que define la instalación.
No admiten seleccionar una ruta arbitraria de wiki.

| | `skill` | `project` |
| --- | --- | --- |
| Propiedad y ubicación | La instalación de `local-mem`; `wiki/` junto al `SKILL.md`. | El proyecto; `<proyecto>/.local-mem/wiki/`. |
| Selección | Predeterminado. Los manifiestos anteriores sin `memory_scope` siguen en este modo. | Optativo; se instala con `--memory-scope project`. |
| Resolución | La instalación fija su wiki; las operaciones no necesitan raíz del proyecto. | Cada operación requiere `--project-root` o `-ProjectRoot` en PowerShell. Las llamadas con la misma raíz comparten wiki; los proyectos quedan aislados. |
| Actualización | La wiki acompaña a esa instalación. | `.local-mem/project-manifest.json` registra el baseline de los archivos del modelo. Los cambios locales en archivos administrados detienen la actualización; el contenido no administrado se conserva. |

Elige `skill` si quieres contexto aislado para una instalación concreta, incluso
si la skill vive fuera del proyecto. Elige `project` si varias solicitudes de
`local-mem` para el mismo proyecto deben consultar la misma memoria, aunque la
skill esté instalada en otro directorio.

```sh
# Instalar con el modo predeterminado skill
python3 scripts/install.py /ruta/al/proyecto --apply

# Instalar con memoria compartida del proyecto
python3 scripts/install.py /ruta/al/proyecto --memory-scope project --apply
python3 /ruta/a/local-mem/scripts/search.py "criterio" --project-root /ruta/al/proyecto
```

La migración guiada disponible va de `skill` a `project`; requiere que el
destino esté ausente y confirmación antes de aplicar. El retorno automático no
está implementado. Ningún modo documenta automáticamente los archivos fuente:
las operaciones de memoria no escriben documentación sin petición explícita.

También puedes invocar directamente `scripts/install.py` o `scripts/update.py`
con Python. Consulta la [guía completa](doc/skill/installation.md) para los
detalles de actualización y traslado de una wiki anterior.

Si actualizas una instalación que aún guarda su memoria en `vault/`, sigue la
[guía de migración manual](references/legacy-wiki-migration.md). La skill no
consulta ni traslada esa ruta automáticamente.
