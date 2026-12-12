# Operaciones de la wiki

Los scripts actúan sobre la wiki determinada por el manifiesto de instalación: `wiki/` junto a la skill, o `<project-root>/.local-mem/wiki/` en modo `project`. En ese modo todas las interfaces requieren `--project-root` (`-ProjectRoot` en PowerShell). No aceptan `--source`, `--target`, `--wiki` ni otra ruta arbitraria. Para reglas de autoridad consulta `SKILL.md`; para el contrato y formato, [instance-contract.md](instance-contract.md).

## Diagnóstico, layout y dominios

```sh
./scripts/wiki.sh check
./scripts/wiki.sh init-layout
./scripts/wiki.sh create-domain --id arquitectura --title Arquitectura
```

En modo `project`, añade `--project-root /ruta/al/proyecto` a cada comando.

PowerShell: `scripts/wiki.ps1 check`, `init-layout` y `create-domain -Id arquitectura -Title Arquitectura`. En modo `project`, añade `-ProjectRoot C:\ruta\al\proyecto`.

`check` es de solo lectura: valida layout, el esquema de `_indexes/catalog.json` e identidad de dominios, pero no repara. `init-layout` agrega solo elementos ausentes. Si crea un catálogo vacío, avisa que una wiki con documentos existentes necesita `python scripts/content.py reindex` antes de buscar. `create-domain`, `migration-plan` y `migration-apply` también avisan cuando modifican dominios o documentos: ejecuta `python3 scripts/content.py reindex` (Bash) o `python scripts/content.py reindex` (PowerShell) después de esas operaciones y antes de buscar. `create-domain` crea un paquete nuevo bajo `20_domains/<id>/` y falla si existe. Todas las escrituras requieren petición explícita y no sobrescriben. El dominio nuevo empieza con `routing.rules: []`; completa propósito, límites, vocabulario y fuentes antes de registrar conocimiento. Aplica las reglas de nombres de [content-operations.md](content-operations.md).

## Registros raíz heredados

`migration-plan` inspecciona Markdown en el antiguo `records/` de la wiki y escribe propuestas revisables en `00_inbox/decisions-pending/`; no mueve ni clasifica registros. Requiere petición explícita porque crea documentos.

```sh
./scripts/wiki.sh migration-plan
./scripts/wiki.sh migration-apply --domain arquitectura --record 2026-10-25--decision.md
```

`migration-apply` mueve un solo registro al dominio elegido y lo registra en `_indexes/action-log.md`; revierte el movimiento si no puede anotar la operación. La persona elige el dominio cuando no es inequívoco. Ninguno de los comandos migra `mem/vault/` ni instalaciones antiguas con `vault/`; para estas últimas, sigue [legacy-wiki-migration.md](legacy-wiki-migration.md).

Cada registro conserva front matter, evidencia, enlaces y sucesión. Los cambios estructurales requieren revisión explícita; no hay routing automático.

Para leer o cambiar documentos, usar plantillas, planear retiro/movimiento, convertir Wikilinks o recuperar un lock, sigue [content-operations.md](content-operations.md). Las escrituras de los scripts usan el lock compartido; `check` y lecturas no lo adquieren.
