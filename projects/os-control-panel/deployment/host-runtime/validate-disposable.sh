#!/bin/sh
set -eu

if [ "$#" -ne 2 ]; then
  printf '%s\n' "Usage: $0 <server-data-root> <authorization-id>" >&2
  exit 2
fi

server_data_root="${1%/}"
authorization_id="$2"
runtime_root="$server_data_root/deployment-console"
source_root="$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)"
fixture_root="$source_root/deployment/disposable-app"
deploy="$source_root/tools/ai_builder_deploy.py"
python="$runtime_root/venv/bin/python"

set -a
. "$runtime_root/config/runtime.env"
set +a
AI_BUILDER_OS_DEPLOYMENT_AUTHORIZATION_IDS="r122-disposable-app:deploy:$authorization_id"
export AI_BUILDER_OS_DEPLOYMENT_AUTHORIZATION_IDS

run_deploy() {
  manifest="$1"
  version="$2"
  commit="$3"
  "$python" "$deploy" --manifest "$manifest" --json deploy \
    --version "$version" --commit-sha "$commit" --authorization-id "$authorization_id"
}

"$python" "$deploy" --manifest "$fixture_root/deployment.yaml" --json preflight
run_deploy "$fixture_root/deployment.yaml" disposable-v1 synthetic-v1

curl -fsS -X POST http://127.0.0.1:8081/apps/r122-disposable/value \
  -H 'Content-Type: application/json' \
  --data '{"value":"r122-persistence-proof"}'
printf '\n'

run_deploy "$fixture_root/deployment.yaml" disposable-v2 synthetic-v2
persisted_value="$(curl -fsS http://127.0.0.1:8081/apps/r122-disposable/value)"
printf '%s\n' "$persisted_value" | "$python" -c 'import json,sys; payload=json.load(sys.stdin); assert payload["value"] == "r122-persistence-proof"'

build_id="$(printf '%s' 'r122-disposable-app:disposable-v2:synthetic-v2' | shasum -a 256 | cut -c1-16)"
docker restart "r122-disposable-app-candidate-$(printf '%s' "$build_id" | cut -c1-8)" >/dev/null
attempt=0
until curl -fsS http://127.0.0.1:8081/apps/r122-disposable/health >/dev/null 2>&1; do
  attempt=$((attempt + 1))
  if [ "$attempt" -ge 20 ]; then
    printf '%s\n' "Route did not recover after container restart." >&2
    exit 7
  fi
  sleep 1
done

if run_deploy "$fixture_root/deployment.broken-build.yaml" disposable-broken synthetic-build-failure; then
  printf '%s\n' "Broken build unexpectedly succeeded." >&2
  exit 8
fi
curl -fsS http://127.0.0.1:8081/apps/r122-disposable/health >/dev/null

FORCE_UNHEALTHY=1
export FORCE_UNHEALTHY
if run_deploy "$fixture_root/deployment.unhealthy.yaml" disposable-unhealthy synthetic-health-failure; then
  printf '%s\n' "Unhealthy candidate unexpectedly succeeded." >&2
  exit 9
fi
unset FORCE_UNHEALTHY
curl -fsS http://127.0.0.1:8081/apps/r122-disposable/health >/dev/null

FAIL_ROUTED_HEALTH=1
export FAIL_ROUTED_HEALTH
if run_deploy "$fixture_root/deployment.routed-failure.yaml" disposable-route-failure synthetic-route-failure; then
  printf '%s\n' "Post-promotion failure unexpectedly succeeded." >&2
  exit 10
fi
unset FAIL_ROUTED_HEALTH

status_payload="$("$python" "$deploy" --manifest "$fixture_root/deployment.yaml" --json status)"
printf '%s\n' "$status_payload" | "$python" -c 'import json,sys; payload=json.load(sys.stdin); assert payload["current"]["version"] == "disposable-v2"; assert payload["last_known_good"]["version"] == "disposable-v2"; assert payload["latest"]["status"] == "ROLLBACK_SUCCEEDED"'
curl -fsS http://127.0.0.1:8081/apps/r122-disposable/health >/dev/null
curl -fsS http://127.0.0.1:8081/apps/r122-disposable/value | "$python" -c 'import json,sys; payload=json.load(sys.stdin); assert payload["value"] == "r122-persistence-proof"'

"$python" "$deploy" --manifest "$fixture_root/deployment.yaml" --json history --limit 30
printf '%s\n' "R122_DISPOSABLE_VALIDATION_OK"
