# Skills del repositorio

## `local-mem`

`local-mem` recupera y administra memoria Markdown local, explícita y
trazable. El manifiesto de instalación define su raíz de memoria: `wiki/`
adyacente en alcance `skill`, o `<project-root>/.local-mem/wiki/` en alcance
`project`, resuelta explícitamente por sus interfaces.

`skill` es el modo predeterminado y aísla la memoria por instalación;
`project` es optativo y comparte la wiki entre las solicitudes de `local-mem`
que reciben la misma raíz de proyecto. La [guía de instalación y uso](installation.md#modelos-de-instalación-y-operación)
describe los comandos, la actualización y los límites de migración.

En este repositorio, el `wiki/` incluido es un layout base vacío. La
documentación del producto está en `doc/`; los registros que antes se
confundían con memoria activa están en [`doc/memory/history/`](../memory/history/),
y los diseños retirados de instalación e integración, en
[`doc/history/`](../history/).

## Componentes

- `SKILL.md`: activación, límites, autoridad y precedencia.
- `references/`: contratos y guías portables que forman parte de la skill;
  [`capabilities.json`](../../references/capabilities.json) resume las CLI
  portables y enlaza sus contratos detallados en Markdown.
- `scripts/`: diagnóstico y operaciones locales de wiki; instalación y release
  se ejecutan desde el clon fuente.
- `templates/`: plantillas de registros y estructura de dominios.
- `wiki-model/`: modelo de estructura inicial para el instalador.
- `wiki/`: estructura base de desarrollo; una instalación usa su wiki adyacente en alcance `skill` o la wiki del proyecto en alcance `project`.

La [guía de instalación y uso](installation.md) define cómo preparar la
carpeta `local-mem` y qué componentes incluye.

## `project-doc`

La skill local [`project-doc`](../../.agents/skills/project-doc/SKILL.md)
ayuda a mantener la documentación del repositorio bajo `doc/`. No forma parte
del paquete portable `local-mem` y no opera sobre la memoria `wiki/`.

## `ato-ai-skill-governance`

La skill local [`ato-ai-skill-governance`](../../.codex/skills/ato-ai-skill-governance/SKILL.md)
gobierna el diseño y la revisión de skills y orienta cambios de arquitectura,
runtime, memoria y herramientas de este proyecto. No forma parte del paquete
portable `local-mem`.

## Skills locales de mantenimiento

Estas ayudas viven bajo `.agents/skills/` y no forman parte del paquete
portable de `local-mem`:

- [`local-pr-preparacion`](../../.agents/skills/local-pr-preparacion/SKILL.md):
  valida cambios y prepara su PR en GitHub.
- [`local-review-gobernado`](../../.agents/skills/local-review-gobernado/SKILL.md):
  revisa integralmente y en modo de solo lectura un PR identificado.
- [`local-review-parcial`](../../.agents/skills/local-review-parcial/SKILL.md):
  revisa de forma acotada un commit, archivos o aspecto solicitado.
- [`local-release-publicacion`](../../.agents/skills/local-release-publicacion/SKILL.md):
  valida y publica un tag y un GitHub Release después de integrar en `main`,
  con autorización humana explícita para las acciones remotas. Sigue la
  [guía de publicación](../../references/release-readiness.md).

Cada skill mantiene su archivo `VERSION` independiente. La estructura de
datos de `wiki/` se versiona aparte mediante `WIKI_FORMAT`.
