#!/usr/bin/env bash
# Smoke local: produção completa com mídia sintética e registros simulados, sem MCP nem custo.
set -euo pipefail
cd "$(dirname "$0")/../../.."
run_python() { if [[ -n "${PYTHON:-}" ]]; then "$PYTHON" "$@"; else uv run --project engine/scripts/python python "$@"; fi; }
vid() { run_python engine/scripts/python/vid.py "$@"; }
# Canal fixo de testes: production/test/ (prompt sintético criado na primeira vez e mantido); o episódio é removido no fim.
ep="smoke_$(date +%s)_$$"
id="test/$ep"
dir="production/test/episodes/$ep"
vid channel test  # esqueleto padrão do canal; não sobrescreve o que já existe
[[ -s production/test/brandings/branding.md ]] || printf '# Canal de testes\n\nCanal fixo dos testes locais do 7VID: mídia sintética, sem custo e sem publicação.\n' > production/test/brandings/branding.md
media="$(mktemp -d)"
cleanup() { rm -rf "$dir" "production/test/episodes/.$ep.lock" "$media"; }
trap cleanup EXIT
vid init "$id" --theme 'Exemplo demonstrativo' --audience 'Público geral' --purpose 'Demonstração técnica'
# Plano: o exemplo técnico dos testes, com a cotação sintética válida por uma hora e duração livre.
run_python -c '
import datetime, json, sys
target, fixture = sys.argv[1:]
d = json.load(open(fixture, encoding="utf8"))
d["quote"].update(source="Synthetic local test", expires_at=(datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=1)).isoformat())
d["brief"]["duration_seconds"] = None  # vinhetas do canal test (production/test/brandings/bookends/), quando existem, entram na duração
json.dump(d, open(target, "w", encoding="utf8"), ensure_ascii=False, indent=2)' "$dir/production.json" engine/scripts/python/tests/fixtures/production.json
# Imagens sintéticas entram pelo import, que confere o arquivo e cataloga em production.json.
for n in 001 002; do
  ffmpeg -hide_banner -loglevel error -f lavfi -i color=c=navy:s=1024x1024 -frames:v 1 -threads 1 "$media/scene_$n.png"
  vid import "$id" --file "$media/scene_$n.png" --path "assets/images/scene_$n.png" --source local
done
vid docs "$id"
vid approve-script "$id" --evidence 'Synthetic smoke test approval'
vid approve-budget "$id" --evidence 'Synthetic smoke test approval'
vid storyboard "$id"
vid approve-storyboard "$id" --evidence 'Synthetic smoke test approval'
vid render "$id"
vid verify "$id"
vid approve-quality "$id" --evidence 'Synthetic smoke test approval'
vid deliver "$id"
test ! -e "$dir/caches"
test "$(find "$dir/outputs" -type f | wc -l | tr -d ' ')" = 3
grep -q "\"delivery\"" "$dir/state.json"
# Revisão local: alterar somente a cor de um overlay, sem nova geração ou cotação.
run_python -c 'import json,sys; p=sys.argv[1]; d=json.load(open(p)); d["plan"]["overlays"][0]["color"]="#00FF00"; json.dump(d,open(p,"w"),ensure_ascii=False,indent=2)' "$dir/production.json"
vid render "$id"
vid approve-quality "$id" --evidence 'Synthetic local revision'
vid deliver "$id"
run_python -c 'import json,sys; s=json.load(open(sys.argv[1])); assert len(s["cost_history"])==1; assert s["cost_history"][0]["delivered"]; assert len(s["render_history"])==2; assert s["render_history"][-1]["included_revision"]' "$dir/state.json"
vid finalize "$id" --evidence 'Synthetic final closure'
test -z "$(find "$dir/assets" -type f)"
test "$(find "$dir/outputs" -type f | wc -l | tr -d ' ')" = 3
if vid render "$id"; then echo 'Closed production unexpectedly reopened' >&2; exit 1; fi
printf 'Local smoke test passed\n'
