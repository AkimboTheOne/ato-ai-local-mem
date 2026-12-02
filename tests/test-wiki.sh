#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd -P)
TEMP_ROOT=$(mktemp -d)
trap 'rm -rf "$TEMP_ROOT"' EXIT
INSTALL=$TEMP_ROOT/installed-skill
mkdir -p "$INSTALL"
cp "$ROOT/SKILL.md" "$ROOT/VERSION" "$ROOT/WIKI_FORMAT" "$INSTALL/"
cp -R "$ROOT/scripts" "$ROOT/templates" "$INSTALL/"
cp -R "$ROOT/wiki-model" "$INSTALL/wiki"

check_output=$("$ROOT/scripts/wiki.sh" check)
printf '%s\n' "$check_output" | grep -F 'wiki.state: valid' >/dev/null
cp "$INSTALL/wiki/_indexes/catalog.json" "$TEMP_ROOT/catalog.json.saved"
printf '%s\n' '{invalid' > "$INSTALL/wiki/_indexes/catalog.json"
if "$INSTALL/scripts/wiki.sh" check >/dev/null 2>&1; then exit 1; fi
mv "$TEMP_ROOT/catalog.json.saved" "$INSTALL/wiki/_indexes/catalog.json"
cp "$INSTALL/wiki/_indexes/catalog.json" "$TEMP_ROOT/catalog.json.saved"
printf '%s\n' '{"schema_version":1,"documents":{},"domains":{}}' > "$INSTALL/wiki/_indexes/catalog.json"
if "$INSTALL/scripts/wiki.sh" check >/dev/null 2>&1; then exit 1; fi
mv "$TEMP_ROOT/catalog.json.saved" "$INSTALL/wiki/_indexes/catalog.json"
check_output=$(cd "$TEMP_ROOT" && "$INSTALL/scripts/wiki.sh" check)
printf '%s\n' "$check_output" | grep -F 'wiki.state: valid' >/dev/null

if "$INSTALL/scripts/wiki.sh" check --target "$TEMP_ROOT" >/dev/null 2>&1; then exit 1; fi
if "$INSTALL/scripts/wiki.sh" check --source >/dev/null 2>&1; then exit 1; fi

(cd "$INSTALL" && ./scripts/wiki.sh create-domain --id isolated --title 'Isolated Skill')
[ -f "$INSTALL/wiki/20_domains/isolated/domain.yml" ]
[ ! -e "$ROOT/wiki/20_domains/isolated" ]
(cd "$INSTALL" && ./scripts/wiki.sh check)

printf '%s\n' '---' 'id: sample' 'type: lesson' 'status: active' 'created: 2026-12-01' 'updated: 2026-12-01' 'summary: reindex-warning-sentinel' 'sources: []' '---' '# Sample' > "$INSTALL/wiki/10_areas/sample.md"
rm "$INSTALL/wiki/_indexes/catalog.json"
init_output=$(cd "$INSTALL" && ./scripts/wiki.sh init-layout 2>&1)
printf '%s\n' "$init_output" | grep -F 'content.py reindex' >/dev/null
(cd "$INSTALL" && python3 scripts/content.py reindex >/dev/null)
search_output=$(cd "$INSTALL" && python3 scripts/search.py reindex-warning-sentinel)
printf '%s\n' "$search_output" | grep -F '10_areas/sample.md' >/dev/null
(cd "$INSTALL" && ./scripts/wiki.sh init-layout)
[ ! -e "$INSTALL/wiki/99_runtime" ]

mkdir -p "$INSTALL/wiki/records"
printf '%s\n' '---' 'id: legacy' 'type: resource' 'status: active' 'created: 2026-12-01' 'updated: 2026-12-01' 'summary: legacy-record-search-sentinel' 'author: human' 'sources: []' '---' '# Legacy' > "$INSTALL/wiki/records/legacy.md"
migration_output=$(cd "$INSTALL" && ./scripts/wiki.sh migration-plan 2>&1)
printf '%s\n' "$migration_output" | grep -F 'content.py reindex' >/dev/null
grep -F 'summary:' "$INSTALL/wiki/00_inbox/decisions-pending/legacy.md" >/dev/null
(cd "$INSTALL" && python3 scripts/content.py reindex >/dev/null)
proposal_search=$(cd "$INSTALL" && python3 scripts/search.py 'propuesta pendiente de revisión')
printf '%s\n' "$proposal_search" | grep -F '00_inbox/decisions-pending/legacy.md' >/dev/null
apply_output=$(cd "$INSTALL" && ./scripts/wiki.sh migration-apply --domain isolated --record legacy.md 2>&1)
printf '%s\n' "$apply_output" | grep -F 'content.py reindex' >/dev/null
(cd "$INSTALL" && python3 scripts/content.py reindex >/dev/null)
moved_search=$(cd "$INSTALL" && python3 scripts/search.py legacy-record-search-sentinel)
printf '%s\n' "$moved_search" | grep -F '20_domains/isolated/records/legacy.md' >/dev/null

CR=$(printf '\r')
if (cd "$INSTALL" && ./scripts/wiki.sh create-domain --id invalid-cr --title "Invalid${CR}Title" >/dev/null 2>&1); then exit 1; fi
[ ! -e "$INSTALL/wiki/20_domains/invalid-cr" ]
rm -f "$INSTALL/wiki/.local-mem.lock"
LF='
'
if (cd "$INSTALL" && ./scripts/wiki.sh create-domain --id invalid-lf --title "Invalid${LF}Title" >/dev/null 2>&1); then exit 1; fi
[ ! -e "$INSTALL/wiki/20_domains/invalid-lf" ]
rm -f "$INSTALL/wiki/.local-mem.lock"

OUTSIDE=$TEMP_ROOT/outside-domains
mkdir -p "$OUTSIDE"
mv "$INSTALL/wiki/20_domains" "$INSTALL/wiki/20_domains.local"
ln -s "$OUTSIDE" "$INSTALL/wiki/20_domains"
if (cd "$INSTALL" && ./scripts/wiki.sh check >/dev/null 2>&1); then exit 1; fi
if (cd "$INSTALL" && ./scripts/wiki.sh create-domain --id escaped >/dev/null 2>&1); then exit 1; fi
[ ! -e "$OUTSIDE/escaped" ]
rm "$INSTALL/wiki/20_domains"
mv "$INSTALL/wiki/20_domains.local" "$INSTALL/wiki/20_domains"

OUTSIDE_FILE=$TEMP_ROOT/outside.md
printf '%s\n' '# Fuera de la wiki' > "$OUTSIDE_FILE"
ln -s "$OUTSIDE_FILE" "$INSTALL/wiki/20_domains/isolated/records/external.md"
if (cd "$INSTALL" && ./scripts/wiki.sh check >/dev/null 2>&1); then exit 1; fi
rm "$INSTALL/wiki/20_domains/isolated/records/external.md"
 (cd "$INSTALL" && ./scripts/wiki.sh check)

cp "$INSTALL/WIKI_FORMAT" "$TEMP_ROOT/WIKI_FORMAT.saved"
printf '%s\n' 99 > "$INSTALL/WIKI_FORMAT"
if "$INSTALL/scripts/wiki.sh" check >/dev/null 2>&1; then exit 1; fi
mv "$TEMP_ROOT/WIKI_FORMAT.saved" "$INSTALL/WIKI_FORMAT"
(cd "$INSTALL" && ./scripts/wiki.sh check)

printf '%s\n' 'pruebas de wiki raíz única superadas'
