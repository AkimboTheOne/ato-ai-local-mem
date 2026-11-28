# Migración manual de `vault/` a `wiki/`

Usa este procedimiento solo para una instalación anterior de `local-mem` que todavía guarda su memoria en `vault/`. La versión actual consulta solo `wiki/`; el formato interno `3` no cambia con este traslado.

## Preparar

1. Detén la skill y cualquier escritor de esa instalación.
2. Si existe `vault/.local-mem.lock`, sigue la recuperación de la versión antigua; no lo retires mientras su proceso siga activo.
3. Respalda la instalación y `vault/` por separado.
4. Con la versión antigua, ejecuta `./scripts/vault.sh check`. Resuelve los errores antes de continuar.

## Trasladar y validar

- Si `wiki/` no existe, renombra `vault/` a `wiki/` completa; conserva archivos ocultos y estructura, sin convertir ni reorganizar contenido.
- Si `wiki/` ya existe, no la reemplaces: compara ambas y combina manualmente lo que decida conservar una persona. Ante colisión, preserva ambas versiones hasta resolverla.
- No uses este procedimiento para combinar `mem/vault/` de las instalaciones consumidoras retiradas; consulta [el archivo histórico](../doc/history/README.md).
- La skill no migra automáticamente. Tras el traslado, ejecuta `./scripts/wiki.sh check` o `./scripts/wiki.ps1 check`, y revisa instrucciones, índices y documentos necesarios. Conserva los respaldos hasta confirmar el resultado.
