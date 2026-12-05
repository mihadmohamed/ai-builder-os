#!/bin/sh
set -eu

if [ "$#" -ne 4 ]; then
  printf '%s\n' "Usage: $0 <candidate-root> <server-data-root> <launch-agents-dir> <expected-content-sha256>" >&2
  exit 2
fi

candidate_root="${1%/}"
server_data_root="${2%/}"
launch_agents_dir="${3%/}"
expected_sha="$4"
runtime_root="$server_data_root/deployment-console"
manifest="$candidate_root/release-manifest.json"
launch_agent="$launch_agents_dir/com.mihadmohamed.ai-builder-os.deployment-console.plist"
label="com.mihadmohamed.ai-builder-os.deployment-console"

python_bin="$runtime_root/venv/bin/python"
if [ ! -x "$python_bin" ] || [ ! -f "$manifest" ] || [ ! -f "$launch_agent" ]; then
  printf '%s\n' "Candidate, existing runtime, or LaunchAgent is unavailable." >&2
  exit 3
fi

release_id="$($python_bin -c 'import json,sys; print(json.load(open(sys.argv[1]))["release_id"])' "$manifest")"
manifest_sha="$($python_bin -c 'import json,sys; print(json.load(open(sys.argv[1]))["content_sha256"])' "$manifest")"
approved_rollback="$($python_bin -c 'import json,sys; print(json.load(open(sys.argv[1])).get("rollback_release_id", ""))' "$manifest")"
if [ "$manifest_sha" != "$expected_sha" ]; then
  printf '%s\n' "Candidate content identity does not match the approved identity." >&2
  exit 4
fi

current_link="$runtime_root/current"
previous_target=""
if [ -L "$current_link" ]; then
  previous_target="$(readlink "$current_link")"
fi
if [ -z "$previous_target" ] || [ "$(basename "$previous_target")" != "$approved_rollback" ]; then
  printf '%s\n' "Installed rollback target changed after candidate preparation; fresh approval is required." >&2
  exit 5
fi
release_root="$runtime_root/releases/$release_id"
if [ ! -d "$release_root" ]; then
  staging="$runtime_root/releases/.${release_id}.staging-$$"
  cp -R "$candidate_root" "$staging"
  mv "$staging" "$release_root"
fi

candidate_port=8876
candidate_log="$runtime_root/logs/${release_id}.candidate.log"
PYTHONPATH="$release_root/app" \
AI_BUILDER_OS_DEPLOYMENT_MANIFESTS="$release_root/disposable-app/deployment.yaml" \
AI_BUILDER_OS_DEPLOYMENT_RUNTIME_ROOT="$runtime_root/state" \
AI_BUILDER_OS_DEPLOYMENT_CONSOLE_DIST="$release_root/dist" \
AI_BUILDER_OS_RELEASE_ID="$release_id" \
AI_BUILDER_OS_RELEASE_SHA256="$manifest_sha" \
AI_BUILDER_OS_ROLLBACK_RELEASE_ID="$(basename "$previous_target")" \
"$python_bin" "$release_root/tools/run_deployment_console.py" --host 127.0.0.1 --port "$candidate_port" >"$candidate_log" 2>&1 &
candidate_pid=$!
trap 'kill "$candidate_pid" >/dev/null 2>&1 || true' EXIT INT TERM

attempt=0
while [ "$attempt" -lt 20 ]; do
  if curl -fsS "http://127.0.0.1:$candidate_port/health" >/dev/null \
    && curl -fsS "http://127.0.0.1:$candidate_port/api/v1/execution-graphs" | grep -q 'controller-read-only' \
    && curl -fsS "http://127.0.0.1:$candidate_port/api/v1/release" | grep -q "$manifest_sha"; then
    break
  fi
  attempt=$((attempt + 1))
  sleep 1
done
if [ "$attempt" -ge 20 ]; then
  printf '%s\n' "Candidate validation failed; the installed release was not changed." >&2
  exit 6
fi
kill "$candidate_pid" >/dev/null 2>&1 || true
wait "$candidate_pid" >/dev/null 2>&1 || true
trap - EXIT INT TERM

next_link="$runtime_root/.current.next-$$"
ln -s "$release_root" "$next_link"
# On macOS, plain `mv` follows a destination symlink that resolves to a
# directory. `-h` replaces the symlink itself, preserving the atomic switch.
mv -fh "$next_link" "$current_link"

rollback() {
  if [ -n "$previous_target" ]; then
    restore_link="$runtime_root/.current.rollback-$$"
    ln -s "$previous_target" "$restore_link"
    mv -fh "$restore_link" "$current_link"
    launchctl kickstart -k "gui/$(id -u)/$label" >/dev/null 2>&1 || true
  fi
}

launchctl kickstart -k "gui/$(id -u)/$label"
attempt=0
while [ "$attempt" -lt 20 ]; do
  if curl -fsS http://127.0.0.1:8765/health >/dev/null \
    && curl -fsS http://127.0.0.1:8765/api/v1/release | grep -q "$manifest_sha"; then
    break
  fi
  attempt=$((attempt + 1))
  sleep 1
done
if [ "$attempt" -ge 20 ]; then
  rollback
  printf '%s\n' "Promotion health failed; the previous release pointer was restored." >&2
  exit 7
fi

if ! curl -fsS http://127.0.0.1:8081/deployments/health >/dev/null \
  || ! curl -fsS http://127.0.0.1:8081/deployments/api/v1/release | grep -q "$manifest_sha"; then
  rollback
  printf '%s\n' "Private-route identity validation failed; the previous release pointer was restored." >&2
  exit 8
fi

printf '%s\n' "$release_id"
