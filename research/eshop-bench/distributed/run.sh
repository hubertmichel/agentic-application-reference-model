#!/usr/bin/env bash
# Run only against new local containers. No cloud credentials.
set -euo pipefail
case "${1:-}" in S3|S4|S3-hold) ;; *) echo "Use S3, S4 or S3-hold" >&2; exit 2 ;; esac
if [[ $# -lt 2 || $# -gt 5 ]]; then echo "Use MODE OUT [D1|C|Ce [Fresh|Q1|Q2|Both|Nominal|Delayed|Lost|Conflict [q2]]]" >&2; exit 2; fi
if [[ $# -ge 3 ]]; then
  case "$3" in D1|C|Ce) ;; *) echo "Invalid policy" >&2; exit 2 ;; esac
fi
if [[ $# -ge 4 ]]; then
  [[ "$1" != S3-hold ]] || { echo "Invalid E04/E05/E06 mode" >&2; exit 2; }
  case "$4" in
    Fresh|Q1|Q2|Both) experiment=e04 ;;
    Nominal|Delayed|Lost|Conflict) experiment=e05 ;;
    *) echo "Invalid observation ages or telemetry" >&2; exit 2 ;;
  esac
  if [[ $# == 5 ]]; then
    [[ "$experiment" == e05 && "$5" == q2 ]] || { echo "Invalid E06 target" >&2; exit 2; }
    experiment=e06
  fi
fi
cd "$(dirname "$0")"
out=$(realpath -m "$2")
mkdir "$out"
tmp=$(mktemp -d)
pg= mq=
cleanup() {
  if [[ -n "$mq" ]]; then docker rm -fv "$mq" >/dev/null || true; fi
  if [[ -n "$pg" ]]; then docker rm -fv "$pg" >/dev/null || true; fi
  rm -rf -- "$tmp"
}
trap cleanup EXIT
export DOTNET_CLI_TELEMETRY_OPTOUT=1
export DOTNET_NOLOGO=1
export E02_SRC="$tmp/upstream"
bash ../../../modules/M01-application/bootstrap.sh "$(cat ../../../modules/M01-application/upstream.sha)" "$E02_SRC"
python3 instrument.py "$E02_SRC" > "$out/changes.diff"
(
  cd "$E02_SRC"
  dotnet --version > "$out/sdk.txt"
  for svc in PaymentProcessor Ordering.API; do
    dotnet build "src/$svc/$svc.csproj" -c Release --nologo -v:q -o "$tmp/bin/$svc"
    test -f "$tmp/bin/$svc/$svc.dll"
  done
)
python3 -m venv "$tmp/env"
"$tmp/env/bin/python" -m pip install -q --only-binary=:all: pika==1.3.2 psycopg2-binary==2.9.10
export POSTGRES_PASSWORD="$(openssl rand -hex 18)"
export RABBITMQ_DEFAULT_PASS="$(openssl rand -hex 18)"
if [[ "${GITHUB_ACTIONS:-}" == "true" ]]; then
  echo "::add-mask::$POSTGRES_PASSWORD"
  echo "::add-mask::$RABBITMQ_DEFAULT_PASS"
fi
pg=$(docker run -d -p 127.0.0.1::5432 -e POSTGRES_PASSWORD -e POSTGRES_DB=e02 postgres:16-alpine@sha256:e7642ac3e515e24afb33f63eb6a21f3326e4c0ae6110129f5ef206ee48502c93)
mq=$(docker run -d -p 127.0.0.1::5672 -e RABBITMQ_DEFAULT_USER=e02 -e RABBITMQ_DEFAULT_PASS --hostname aarm-rabbit -e RABBITMQ_SERVER_ADDITIONAL_ERL_ARGS="+S 2:2" rabbitmq:4.1-alpine@sha256:2a9fb5a6f038b482dda21de3adb25c250db2dcfbfdc489832071cf62309f93d6)
export E02_PG_PORT=$(docker port "$pg" 5432/tcp | cut -d: -f2)
export E02_MQ_PORT=$(docker port "$mq" 5672/tcp | cut -d: -f2)
for container in "$pg" "$mq"; do
  docker image inspect "$(docker inspect -f '{{.Image}}' "$container")" --format '{{index .RepoDigests 0}}' >> "$out/images.txt"
done
# Do not start a competing Erlang VM while the broker creates its cookie.
for i in {1..60}; do
  if [[ "$(docker inspect -f '{{.State.Running}}' "$mq")" != true ]]; then
    docker logs --tail 40 "$mq" 2>&1 | sed "s/$RABBITMQ_DEFAULT_PASS/***/g" >&2
    exit 1
  fi
  if docker logs "$mq" 2>&1 | grep 'Server startup complete' >/dev/null &&
    docker exec "$pg" pg_isready -q -h 127.0.0.1 -U postgres -d e02; then
    break
  fi
  sleep 1
done
if [[ $# -ge 4 ]]; then
  "$tmp/env/bin/python" -u "../$experiment/trial.py" "$1" "$out" "$tmp" "$3" "$4"
elif [[ $# == 3 ]]; then
  "$tmp/env/bin/python" -u ../e03/trial.py "$1" "$out" "$tmp" "$3"
else
  "$tmp/env/bin/python" -u run.py "$1" "$out" "$tmp"
fi
