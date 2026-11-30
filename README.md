# ato-ai-local-mem

Este repositorio mantiene el código fuente de la skill `local-mem` y la
documentación del proyecto. La memoria real de una instalación se guarda en
`wiki/`; en este repositorio, `wiki/` contiene únicamente la estructura base
vacía y sus reglas generales.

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

También puedes invocar directamente `scripts/install.py` o `scripts/update.py`
con Python. Consulta la [guía completa](doc/skill/installation.md) para los
detalles de actualización y traslado de una wiki anterior.

Si actualizas una instalación que aún guarda su memoria en `vault/`, sigue la
[guía de migración manual](references/legacy-wiki-migration.md). La skill no
consulta ni traslada esa ruta automáticamente.
