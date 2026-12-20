"""Distributed E02. The sole supported entry point is run.sh on a clean runner."""
from collections import Counter
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time
import uuid

import pika
import psycopg2
from psycopg2.extras import RealDictCursor

from controller import decide, check_second
from verdict import assess
from qualification import deviations

EXCHANGE = "eshop_event_bus"
PAYMENT = "PaymentProcessor"
SUCCESS = "OrderPaymentSucceededIntegrationEvent"
PAID = "OrderStatusChangedToPaidIntegrationEvent"
STOCK = "OrderStatusChangedToStockConfirmedIntegrationEvent"
HOST = "127.0.0.1"


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def wait_until(test, name, seconds=45):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if test():
            return
        time.sleep(0.2)
    raise TimeoutError(name)


class Lab:
    def __init__(self, tmp):
        self.tmp = tmp
        self.workers = []
        self.password = os.environ["POSTGRES_PASSWORD"]
        self.pg = int(os.environ["E02_PG_PORT"])
        self.mq = int(os.environ["E02_MQ_PORT"])
        self.secret = os.environ["RABBITMQ_DEFAULT_PASS"]
        self.audit = {SUCCESS: Counter(), PAID: Counter()}
        self.paid = {}
        self.verified = {}
        self.released = dict.fromkeys(range(1, 37), 0)

    def launch(self, name):
        log = self.tmp / f"process-{len(self.workers)}.log"
        root = Path(os.environ["E02_SRC"]) / "src" / name
        env = {k: os.environ[k] for k in ("PATH", "HOME", "DOTNET_ROOT") if k in os.environ}
        env.update({
            "ConnectionStrings__eventbus": f"amqp://e02:{self.secret}@{HOST}:{self.mq}",
            "ASPNETCORE_URLS": "http://127.0.0.1:0",
            "Identity__Url": "http://127.0.0.1:59999",
            "PaymentOptions__PaymentSucceeded": "true",
            "Logging__LogLevel__Default": "Warning",
            "E02_BARRIER": str(self.tmp),
            "DOTNET_PROCESSOR_COUNT": "2",
        })
        if name == "Ordering.API":
            env["ConnectionStrings__orderingdb"] = (
                f"Host={HOST};Port={self.pg};Database=e02;Username=postgres;Password={self.password}")
        with log.open("wb") as file:
            task = subprocess.Popen(["dotnet", str(self.tmp / "bin" / name / f"{name}.dll")],
                                    cwd=root, env=env, stdout=file, stderr=subprocess.STDOUT)
        self.workers.append((task, log))

    def alive(self):
        for task, log in self.workers:
            require(task.poll() is None, f"{log.name} exited unexpectedly")
        return True

    def close(self, failed):
        for task, _ in self.workers:
            if task.poll() is None:
                task.terminate()
        for task, log in self.workers:
            try:
                task.wait(5)
            except subprocess.TimeoutExpired:
                task.kill()
                task.wait()
            if failed:
                sample = log.read_text(errors="replace")[-2300:]
                print(log.name, sample.replace(self.password, "***").replace(self.secret, "***"))
        for key in ("reader", "broker"):
            if hasattr(self, key):
                getattr(self, key).close()

    def queue(self, name=PAYMENT):
        return self.ch.queue_declare(queue=name, passive=True).method

    def send(self, key, *, negative=False):
        payload = {"OrderId": key, "Id": str(uuid.uuid4()), "CreationDate": "2026-12-20T12:00:00Z"}
        if negative:
            # Exercise the exception hook supplied by eShop itself in this private broker.
            payload["Control"] = "throw-fake-exception"
        headers = {"traceparent": f"00-{secrets.token_hex(16)}-{secrets.token_hex(8)}-01"}
        self.ch.basic_publish(exchange=EXCHANGE, routing_key=STOCK,
                              body=json.dumps(payload).encode(), mandatory=True,
                              properties=pika.BasicProperties(headers=headers, delivery_mode=2))

    def drain(self):
        for key, counts in self.audit.items():
            while True:
                method, _, body = self.ch.basic_get(key, auto_ack=True)
                if method is None:
                    break
                msg = json.loads(body)
                item = msg.get("OrderId", msg.get("orderId"))
                require(type(item) is int and 1 <= item <= 44, "unexpected audit record")
                counts[item] += 1

    def setup(self):
        params = pika.ConnectionParameters(
            HOST, self.mq, credentials=pika.PlainCredentials("e02", self.secret),
            connection_attempts=20, retry_delay=1, heartbeat=120, blocked_connection_timeout=10)
        self.broker = pika.BlockingConnection(params)
        self.ch = self.broker.channel()
        self.ch.confirm_delivery()
        for q in (PAYMENT, "Ordering"):
            self.ch.queue_declare(queue=q, durable=True)
        self.launch("Ordering.API")
        for _ in range(3):
            self.launch(PAYMENT)
        wait_until(lambda: self.alive() and self.queue("Ordering").consumer_count == 1
                   and self.queue().consumer_count == 3, "service consumers")
        for key in self.audit:
            self.ch.queue_declare(queue=key, exclusive=True)
            self.ch.queue_bind(queue=key, exchange=EXCHANGE, routing_key=key)

        read_secret = secrets.token_hex(18)
        admin = psycopg2.connect(host=HOST, port=self.pg, user="postgres",
                                 dbname="e02", password=self.password, connect_timeout=5)
        with admin, admin.cursor() as cur:
            def migrated():
                cur.execute("SELECT to_regclass('ordering.orders')")
                return cur.fetchone()[0] is not None
            wait_until(migrated, "ordering database")
            cur.execute("CREATE ROLE e02_reader LOGIN PASSWORD %s", (read_secret,))
            cur.execute(Path("seed.sql").read_text())
        admin.close()
        self.reader = psycopg2.connect(host=HOST, port=self.pg, user="e02_reader",
                                      dbname="e02", password=read_secret, connect_timeout=5)
        self.reader.set_session(readonly=True, autocommit=True)
        self.cur = self.reader.cursor(cursor_factory=RealDictCursor)
        # One deliberately lost message, then one healthy order outside the cohort.
        self.send(43, negative=True)
        self.send(44)

        def warm():
            self.alive()
            self.drain()
            self.cur.execute("SELECT * FROM public.observations WHERE id=44")
            row = self.cur.fetchone()
            return row["status"] == "Paid" and row["outbox"] == 1 and self.audit[PAID][44] == 1
        wait_until(warm, "payment warm-up, SQL update and paid publication", 25)
        wait_until(lambda: any("Fake exception requested" in path.read_text(errors="replace")
                               for _, path in self.workers), "negative control", 5)
        self.cur.execute("SELECT * FROM public.observations WHERE id=43")
        require(self.queue().message_count == 0 and self.cur.fetchone()["status"] == "StockConfirmed"
                and not self.audit[SUCCESS][43], "empty-queue control failed")
        print("Warm-up 44 paid. Control 43 still StockConfirmed despite empty ready queue.")
        for key in range(1, 37):
            self.send(key)
        wait_until(lambda: self.queue().message_count == 33, "three gated deliveries", 8)

    def now(self):
        return (time.monotonic_ns() - self.origin) // 1_000_000

    def poll(self):
        self.alive()
        self.broker.process_data_events(time_limit=0)
        self.drain()
        self.cur.execute("""SELECT * FROM public.observations
                            WHERE status='Paid' AND id BETWEEN 1 AND 42""")
        stamp = self.now()
        for row in self.cur.fetchall():
            key = row["id"]
            self.paid.setdefault(key, stamp)
            if (row["cents"] == 19999 and row["transitions"] == row["outbox"] == 1
                    and row["regressions"] == 0
                    and self.audit[SUCCESS][key] == self.audit[PAID][key] == 1):
                self.verified.setdefault(key, stamp)

    def until(self, t):
        while self.now() < t:
            self.poll()
            time.sleep(max(0, min(0.2, (t-self.now())/1000)))
        require(self.now()-t <= 1000, f"timing overrun at {t} ms")

    def snapshot(self):
        self.poll()
        self.drain()
        q = self.queue()
        return dict(ms=self.now(), ready=q.message_count, consumers=q.consumer_count,
                    paid=len(self.paid), successes=sum(self.audit[SUCCESS][i] for i in range(1, 43)))

    def collect(self):
        self.drain()
        self.cur.execute("SELECT * FROM public.observations ORDER BY id")
        rows = []
        for record in self.cur.fetchall():
            key = record["id"]
            if key == 43:
                require(record["status"] == "StockConfirmed" and record["transitions"] == 0
                        and not any(a[43] for a in self.audit.values()), "late negative effect")
            if key <= 42:
                rows.append(dict(record, observed_ms=self.paid.get(key), released_ms=self.released[key],
                                 verified_ms=self.verified.get(key),
                                 samples=len(list(self.tmp.glob(f"latency-{key}-*"))),
                                 effects=self.audit[SUCCESS][key], notifications=self.audit[PAID][key]))
        return rows

    def intervene(self, mode):
        self.until(26000)
        samples = list(self.tmp.glob("latency-*"))
        samples = [p for p in samples if p.suffix != ".tmp"]
        require(samples, "no completed q2 sample")
        sample = max(samples, key=lambda p: p.stat().st_mtime_ns)
        z, plan = decide(int(sample.read_text()))
        after = self.snapshot()
        print("26s:", after, "D1:", plan)
        require(after["consumers"] == 3, "initial replicas")
        require(after["ms"] < 27000, "late q2 decision")
        request = response = applied = None
        if plan["action"] == "renew" and mode != "S3-hold":
            request = self.now()
            self.until(request + 10000)
            response = self.now()  # scripted positive r8 reply
            self.until(response + 1000)
            require(check_second(z, "r8", True, self.now()), "second-cycle gate")
            self.until(self.now() + 1000)
            for _ in range(2):
                self.launch(PAYMENT)
            wait_until(lambda: self.alive() and self.queue().consumer_count == 5,
                       "two additional consumers", 15)
            applied = self.now()
        return after, plan, request, response, applied

    def exercise(self, mode):
        self.origin = time.monotonic_ns()
        (self.tmp / "go").touch()
        self.until(8000)
        if mode == "S4":
            (self.tmp / "recover").touch()
        change = self.now()
        self.until(9000)
        notice = self.now()  # synthetic r8 metadata, no code rollout
        self.until(25000)
        before = self.snapshot()
        print("25s:", before, flush=True)
        require(before["consumers"] == 3, "initial replicas")
        after, plan, request, response, applied = self.intervene(mode)
        print("Capacity checkpoint:", self.snapshot())
        for key in range(37, 43):
            self.until(120000 + 5000*(key-37))
            self.released[key] = self.now()
            self.send(key)
        print("Witnesses released:", self.snapshot())
        self.until(210000)
        print("210s:", self.snapshot())
        self.until(240000)
        end = self.snapshot()
        rows = self.collect()
        verdict = assess(rows)
        return dict(schema="aarm.research.e02.v1", mode=mode, clock="monotonic_ms",
                    upstream=(Path("../../../modules/M01-application/upstream.sha").read_text().strip()),
                    revision_change_ms=change, notice_ms=notice, at25=before, at26=after,
                    plan=plan, request_ms=request, response_ms=response, five_consumers_ms=applied,
                    last_initial_paid_ms=(max(self.paid[i] for i in range(1, 37))
                                          if all(i in self.paid for i in range(1, 37)) else None),
                    at240=end, verdict=verdict, rows=rows, negative_control="43_StockConfirmed",
                    customer_ui_measured=False, H3="NOT_TESTED", executionAuthorized=False,
                    allowedActions=[])


def main(mode, out, tmp):
    lab = Lab(tmp)
    try:
        lab.setup()
        result = lab.exercise(mode)
        result["deviations"] = deviations(result)
        (out / "evidence.json").write_text(json.dumps(result, indent=2, sort_keys=True)+"\n")
        print("E02_SUMMARY", json.dumps({k:v for k,v in result.items() if k != "rows"}))
        require(not result["deviations"], str(result["deviations"]))
        require(result["verdict"]["integrity"], "lost, duplicate or invalid payment")
        require(result["at240"]["ready"] == 0, "backlog at horizon")
    finally:
        lab.close(sys.exc_info()[0] is not None)


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]))
