# Proyecto

`ato-ai-local-mem` es el repositorio fuente de la skill Agent Skills
`local-mem`. Mantiene sus instrucciones portables, herramientas de desarrollo,
plantillas, contratos y validaciones.

La documentación propia del repositorio vive en `doc/`. La carpeta `wiki/`
solo conserva el layout base vacío que acompaña a la skill al instalarla; no
es el archivo de decisiones ni el historial de este proyecto.

## Ámbitos

- `SKILL.md`, `references/`, `scripts/` y `templates/` definen y soportan la
  skill.
- `doc/` explica el proyecto, la memoria y la skill para sus mantenedores.
- `doc/history/` conserva diseños retirados que no son interfaces activas.
- `wiki/` aporta carpetas, índices, plantillas y reglas generales como punto
  de partida para una instalación.
- `doc/memory/history/` conserva los datos de contexto que anteriormente se
  guardaban en la wiki del repositorio.

La integración con otras superficies anfitrionas permanece histórica; el
repositorio ofrece instalación y actualización explícitas desde un clon local; no hay sincronización en segundo plano.

## Skills y ámbitos

`local-mem`, definida en [`SKILL.md`](../../SKILL.md), es la skill portable
del producto. En cada instalación administra solo la `wiki/` adyacente a su
propio `SKILL.md`. La `wiki/` de este repositorio es únicamente su layout base
vacío.

`project-doc`, definida en
[`project-doc/SKILL.md`](../../.agents/skills/project-doc/SKILL.md),
es una ayuda local para mantener `doc/`. No administra `wiki/` ni forma parte
del paquete portable de `local-mem`.

Las ayudas para preparar PRs, revisar cambios y publicar releases también son
skills locales, fuera del paquete portable. Sus alcances se describen en la
[documentación de skills](../skill/README.md#skills-locales-de-mantenimiento).

Cada skill mantiene su SemVer por separado: `VERSION` en la raíz corresponde
a `local-mem` y cada skill local tiene su propio archivo `VERSION`.
`WIKI_FORMAT` versiona únicamente el layout de memoria y no se deriva de esas
versiones.
