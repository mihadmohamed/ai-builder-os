#!/bin/sh
set -eu

if [ "$#" -ne 3 ]; then
  printf '%s\n' "Usage: $0 <server-data-root> <mac-mini-infrastructure-root> <launch-agents-dir>" >&2
  exit 2
fi

server_data_root="${1%/}"
infrastructure_root="${2%/}"
launch_agents_dir="${3%/}"
runtime_root="$server_data_root/deployment-console"
source_root="$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)"
console_root="$source_root/deployment-console"
release_id="$(date -u +%Y%m%dT%H%M%SZ)"
release_root="$runtime_root/releases/$release_id"
launch_agent="$launch_agents_dir/com.mihadmohamed.ai-builder-os.deployment-console.plist"

for required in "$infrastructure_root/compose.yaml" "$infrastructure_root/.env" "$console_root/dist/index.html"; do
  if [ ! -e "$required" ]; then
    printf 'Required installation input is missing: %s\n' "$required" >&2
    exit 3
  fi
done

mkdir -p "$release_root/app" "$release_root/tools" "$release_root/disposable-app"
mkdir -p "$runtime_root/bin" "$runtime_root/config" "$runtime_root/caddy/apps" "$runtime_root/logs" "$runtime_root/state"
mkdir -p "$launch_agents_dir"

cp -R "$source_root/src/deployment" "$release_root/app/deployment"
cp -R "$console_root/dist" "$release_root/dist"
cp "$source_root/tools/run_deployment_console.py" "$release_root/tools/run_deployment_console.py"
cp "$source_root/tools/ai_builder_deploy.py" "$release_root/tools/ai_builder_deploy.py"
cp "$source_root/deployment/disposable-app/app.py" "$release_root/disposable-app/app.py"
cp "$source_root/deployment/disposable-app/Dockerfile" "$release_root/disposable-app/Dockerfile"
cp "$source_root/deployment/disposable-app/deployment.yaml" "$release_root/disposable-app/deployment.yaml"

cp "$source_root/deployment/host-runtime/Caddyfile" "$runtime_root/config/Caddyfile"
cp "$source_root/deployment/host-runtime/compose.override.yaml" "$runtime_root/config/compose.override.yaml"
if [ ! -e "$runtime_root/caddy/apps/00-placeholder.caddy" ]; then
  cp "$source_root/deployment/host-runtime/00-placeholder.caddy" "$runtime_root/caddy/apps/00-placeholder.caddy"
fi

cp "$source_root/deployment/host-runtime/run-console.sh.template" "$runtime_root/bin/run-console.sh"
if [ -e "$launch_agent" ]; then
  cp "$launch_agent" "$launch_agent.previous-$release_id"
fi
cp "$source_root/deployment/host-runtime/com.mihadmohamed.ai-builder-os.deployment-console.plist.template" "$launch_agent"
cp "$source_root/deployment/host-runtime/runtime.env.template" "$runtime_root/config/runtime.env"
perl -0pi -e "s#__R122_RUNTIME_ROOT__#$runtime_root#g" "$runtime_root/bin/run-console.sh" "$launch_agent" "$runtime_root/config/runtime.env"
chmod 700 "$runtime_root/bin/run-console.sh"
chmod 600 "$launch_agent"
chmod 600 "$runtime_root/config/runtime.env"

if [ ! -x "$runtime_root/venv/bin/python" ]; then
  python3 -m venv "$runtime_root/venv"
fi
"$runtime_root/venv/bin/pip" install --disable-pip-version-check --no-input \
  fastapi==0.136.3 uvicorn==0.48.0 PyYAML==6.0.3

ln -sfn "$release_root" "$runtime_root/current"

launchctl bootout "gui/$(id -u)/com.mihadmohamed.ai-builder-os.deployment-console" >/dev/null 2>&1 || true
launchctl bootstrap "gui/$(id -u)" "$launch_agent"
launchctl kickstart -k "gui/$(id -u)/com.mihadmohamed.ai-builder-os.deployment-console"

console_ready=0
attempt=0
while [ "$attempt" -lt 20 ]; do
  if curl -fsS http://127.0.0.1:8765/health >/dev/null 2>&1; then
    console_ready=1
    break
  fi
  attempt=$((attempt + 1))
  sleep 1
done
if [ "$console_ready" -ne 1 ]; then
  printf '%s\n' "Deployment console did not become healthy; Caddy was not changed." >&2
  exit 4
fi

docker run --rm \
  -v "$runtime_root/config/Caddyfile:/etc/caddy/Caddyfile:ro" \
  -v "$runtime_root/caddy/apps:/etc/caddy/apps:ro" \
  caddy:2-alpine caddy validate --config /etc/caddy/Caddyfile

docker network inspect app-host >/dev/null 2>&1 || docker network create app-host >/dev/null
if ! R122_RUNTIME_ROOT="$runtime_root" docker compose \
  --env-file "$infrastructure_root/.env" \
  -f "$infrastructure_root/compose.yaml" \
  -f "$runtime_root/config/compose.override.yaml" \
  up -d caddy; then
  docker compose --env-file "$infrastructure_root/.env" -f "$infrastructure_root/compose.yaml" up -d --force-recreate caddy
  exit 5
fi

if ! curl -fsS http://127.0.0.1:8081/health >/dev/null || ! curl -fsS http://127.0.0.1:8081/deployments/health >/dev/null; then
  docker compose --env-file "$infrastructure_root/.env" -f "$infrastructure_root/compose.yaml" up -d --force-recreate caddy
  printf '%s\n' "Caddy verification failed and the original Caddy service was restored." >&2
  exit 6
fi

printf '%s\n' "$release_root"
