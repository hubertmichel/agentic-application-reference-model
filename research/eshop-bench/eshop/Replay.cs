// Expose the imports used by eShop's linked sources without pulling in its host.
global using System.Text.Json.Serialization;
global using eShop.EventBus.Abstractions;
global using eShop.EventBus.Events;
global using eShop.PaymentProcessor;
global using eShop.PaymentProcessor.IntegrationEvents.Events;
global using Microsoft.Extensions.Logging;
global using Microsoft.Extensions.Options;
using System.Text.Json;
using eShop.Ordering.Domain.AggregatesModel.OrderAggregate;
using eShop.Ordering.Domain.Events;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging.Abstractions;
using Handler = eShop.PaymentProcessor.IntegrationEvents.EventHandling.OrderStatusChangedToStockConfirmedIntegrationEventHandler;

if (args.Length != 1)
    throw new ArgumentException("Expected one E01 orders.jsonl file.");

string[] modes = ["forced", "suppressed", "blocked", "A", "B", "C", "Ce", "D1"];
var runs = File.ReadLines(args[0]).Select(line => JsonSerializer.Deserialize<Entry>(line)
    ?? throw new InvalidDataException("Null entry.")).ToLookup(e => e.run);
Require(runs.Count == 2 * modes.Length, "unexpected run count");

using var success = OptionsFor(true);
using var failure = OptionsFor(false);
var refused = new TestOrder(1);
await Deliver(refused, failure, false);
Require(refused.OrderStatus == OrderStatus.StockConfirmed, "a refusal paid the order");

foreach (var scenario in new[] { "S3", "S4" })
foreach (var mode in modes)
{
    var run = $"{scenario}/{mode}";
    var rows = runs[run].OrderBy(e => e.id).ToArray();
    Require(rows.Select(e => e.id).SequenceEqual(Enumerable.Range(1, 42)), $"{run}: order IDs");
    foreach (var e in rows)
    {
        int release = e.id <= 36 ? 0 : 120000 + 5000 * (e.id - 37);
        Require(e.release_ms == release, $"{run}: release time");
        var order = new TestOrder(e.id);
        Require(order.OrderStatus == OrderStatus.StockConfirmed, $"{run}: stock");
        Require(order.GetTotal() * 100 == e.amount_cents, $"{run}: amount");
        if (e.paid_ms is not int at)
            continue; // An unresolved order never contributes a successful effect.
        Require(at > release && at <= 240000, $"{run}: payment time");
        await Deliver(order, success, true);
        Require(order.OrderStatus == OrderStatus.Paid, $"{run}: unpaid order");
        order.SetPaidStatus(); // Duplicate notification must not emit a second paid event.
        var effect = order.DomainEvents.OfType<OrderStatusChangedToPaidDomainEvent>().Single();
        Require(effect.OrderId == e.id && order.GetTotal() * 100 == e.amount_cents,
            $"{run}: paid event or amount");
    }

    var at26 = rows.Count(e => e.paid_ms <= 26000);
    Require(at26 == (scenario == "S3" ? 3 : 36), $"{run}: payment count at 26 s");
    Require(!Eligible(rows, 26000), $"{run}: premature closure");
    bool eligible = Eligible(rows, 240000);
    // The negative controls finish all orders, but fail the witness deadline.
    bool expected = !(scenario == "S3" && mode is ("suppressed" or "blocked"));
    Require(rows.All(e => e.paid_ms.HasValue) && eligible == expected, $"{run}: recovery mismatch");
    Console.WriteLine($"{run} paid_26s={at26}/42 paid_240s={rows.Count(e => e.paid_ms.HasValue)}/42 eligible_by_time={eligible}");
}

// One completion per order, followed by 30 s. The separate Python judge checks the full trace.
static bool Eligible(Entry[] rows, int now) =>
    rows.All(e => e.paid_ms <= now - 30000)
    && rows.Where(e => e.id > 36).All(e => e.paid_ms <= e.release_ms + 60000);

static ServiceProvider OptionsFor(bool accepted) => new ServiceCollection()
    .Configure<PaymentOptions>(opt => opt.PaymentSucceeded = accepted).BuildServiceProvider();

static async Task Deliver(TestOrder order, IServiceProvider services, bool expectPaid)
{
    var bus = new Capture();
    var handler = new Handler(bus, services.GetRequiredService<IOptionsMonitor<PaymentOptions>>(),
        NullLogger<Handler>.Instance);
    await handler.Handle(new OrderStatusChangedToStockConfirmedIntegrationEvent(order.Id));
    switch (bus.Events.Single())
    {
        case OrderPaymentSucceededIntegrationEvent ok when expectPaid && ok.OrderId == order.Id:
            order.SetPaidStatus();
            break;
        case OrderPaymentFailedIntegrationEvent failed when !expectPaid && failed.OrderId == order.Id:
            break;
        default:
            throw new InvalidDataException("Unexpected PaymentProcessor result.");
    }
}

static void Require(bool condition, string reason)
{
    if (!condition) throw new InvalidDataException(reason);
}

sealed class Capture : IEventBus
{
    public List<IntegrationEvent> Events { get; } = [];
    public Task PublishAsync(IntegrationEvent message)
    {
        Events.Add(message);
        return Task.CompletedTask;
    }
}

sealed class TestOrder : Order
{
    public TestOrder(int id) : base("bench", "E01", new Address(), "simulated")
    {
        Id = id;
        AddOrderItem(99, "E01", 199.99m, 0m, "");
        SetAwaitingValidationStatus();
        SetStockConfirmedStatus();
    }
}

sealed class Entry
{
    public required string run { get; init; }
    public required int id { get; init; }
    public required int release_ms { get; init; }
    public required int? paid_ms { get; init; }
    public required int amount_cents { get; init; }
}
