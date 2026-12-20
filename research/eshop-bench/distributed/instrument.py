"""Instrument the disposable M01 clone only. Abort on source drift."""
from pathlib import Path
import subprocess
import sys

PIN = "f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd"
# A file barrier starts the preloaded batch. Track service time independently
# of the injection switch. Warm-up and negative-control IDs bypass the delay.
DELAY = '''if (@event.OrderId is >= 1 and <= 42)
        {
            var lab = Environment.GetEnvironmentVariable("E02_BARRIER")
                ?? throw new InvalidOperationException("E02 missing barrier");
            var gate = System.IO.Path.Combine(lab, "go");
            var release = System.IO.Path.Combine(lab, "recover");
            var timer = System.Diagnostics.Stopwatch.StartNew();
            while (!System.IO.File.Exists(gate))
            {
                if (timer.ElapsedMilliseconds > 60000) throw new TimeoutException("E02 gate");
                await Task.Delay(10);
            }
            timer.Restart();
            while (timer.ElapsedMilliseconds < 16000 && !System.IO.File.Exists(release))
                await Task.Delay(20);
            if (timer.ElapsedMilliseconds < 16000)
            {
                // A timer wake-up can precede the requested 500 ms interval.
                var recoveredAt = timer.Elapsed;
                await Task.Delay(500);
                while ((timer.Elapsed - recoveredAt).TotalMilliseconds < 500)
                    await Task.Delay(1);
            }
            var sample = System.IO.Path.Combine(lab, $"latency-{@event.OrderId}-{Guid.NewGuid():N}");
            System.IO.File.WriteAllText(sample + ".tmp", timer.ElapsedMilliseconds.ToString());
            System.IO.File.Move(sample + ".tmp", sample);
        }

        '''

PATCHES = (
    ("EventBusRabbitMQ/RabbitMQEventBus.cs", "await _consumerChannel.BasicConsumeAsync(",
     "await _consumerChannel.BasicQosAsync(0, 1, false);\n                await _consumerChannel.BasicConsumeAsync("),
    ("Ordering.API/Application/Commands/SetPaidOrderStatusCommandHandler.cs",
     "await Task.Delay(10000, cancellationToken);", "cancellationToken.ThrowIfCancellationRequested();"),
    ("PaymentProcessor/IntegrationEvents/EventHandling/OrderStatusChangedToStockConfirmedIntegrationEventHandler.cs",
     "if (options.CurrentValue.PaymentSucceeded)", DELAY + "if (options.CurrentValue.PaymentSucceeded)"),
)


def instrument(root):
    def git(*args):
        return subprocess.check_output(["git", "-C", root, *args], text=True).strip()
    if git("rev-parse", "HEAD") != PIN or git("status", "--porcelain"):
        raise ValueError("use a clean disposable M01 checkout")
    files = {}
    for rel, old, new in PATCHES:
        path = root / "src" / rel
        s = path.read_text(encoding="utf-8")
        if s.count(old) != 1:
            raise ValueError("unexpected upstream code " + rel)
        files[path] = s.replace(old, new)
    for path, text in files.items():
        path.write_text(text, encoding="utf-8")
    print(git("diff", "--", "src"))


if __name__ == "__main__":
    instrument(Path(sys.argv[1]))
