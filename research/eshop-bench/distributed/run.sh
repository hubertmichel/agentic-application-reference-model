#!/usr/bin/env bash
# Run only against new local containers. No cloud credentials.
set -euo pipefail
case "${1:-}" in S3|S4|S3-hold) ;; *) echo "Use S3, S4 or S3-hold" >&2; exit 2 ;; esac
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
    dotnet build "src/$svc/$svc.csproj" -c Release --nologo -v:q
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
pg=$(docker run -d --rm -p 127.0.0.1::5432 -e POSTGRES_PASSWORD -e POSTGRES_DB=e02 postgres:16-alpine)
mq=$(docker run -d --rm -p 127.0.0.1::5672 -e RABBITMQ_DEFAULT_USER=e02 -e RABBITMQ_DEFAULT_PASS rabbitmq:4.1-alpine)
export E02_PG_PORT=$(docker port "$pg" 5432/tcp | cut -d: -f2)
export E02_MQ_PORT=$(docker port "$mq" 5672/tcp | cut -d: -f2)
for container in "$pg" "$mq"; do
  docker image inspect "$(docker inspect -f '{{.Image}}' "$container")" --format '{{index .RepoDigests 0}}' >> "$out/images.txt"
done
for i in {1..60}; do
  if docker exec "$pg" pg_isready -q -U postgres -d e02 && docker exec "$mq" rabbitmq-diagnostics -q check_port_connectivity >/dev/null 2>&1; then
    break
  fi
  sleep 1
done
"$tmp/env/bin/python" -u run.py "$1" "$out" "$tmp"
