# Preparación de release

Esta guía y los comandos de release se usan desde el clon fuente; no forman
parte de la instalación portable.

Clasifica el cambio sobre el diff completo frente al último release. `VERSION` identifica la skill; `WIKI_FORMAT`, el contrato de datos. Solo cambia el formato cuando cambia ese contrato. La política del proyecto aplica durante `0.x`: `major` para incompatibilidad pública, `minor` para capacidad pública compatible y `patch` para corrección, documentación, pruebas o refactor interno.

## Preflight

Desde la raíz, ejecuta `./scripts/release-check.sh --format json` (o `scripts/release-check.ps1`). Es de solo lectura y comprueba `VERSION`, `WIKI_FORMAT`, rama `main`, árbol limpio, tag `v<VERSION>` en `HEAD`, sincronización `main`/`origin/main` y `scripts/wiki.sh check`. El checker acepta `VERSION` como `MAJOR.MINOR.PATCH` numérico. Antes de crear el tag, los resultados `tag` y `head_tag` pueden quedar pendientes.

## Gate

1. Prepara el candidato en `codex/<scope>` y clasifica el diff.
2. Actualiza `VERSION` y repite validaciones.
3. Integra en `main` con árbol limpio y sincronizado con `origin/main`.
4. Crea el tag inmutable `v<VERSION>` sobre el commit integrado y repite el preflight.

El checker no crea commits, tags ni pushes. Esta guía describe el proceso, pero no autoriza por sí sola un release o tag; obtén la autorización humana correspondiente. La wiki ya forma parte de la skill instalada y no requiere actualización documental posterior al tag.
