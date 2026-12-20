-- One empty database per runner, after Ordering.API applies its own migrations.
-- 43 is the lost event control. 44 is the independent warm-up. Neither is scored.
INSERT INTO ordering.buyers ("Id","IdentityGuid","Name") VALUES (1,'e02','E02');
INSERT INTO ordering.orders ("Id","BuyerId","OrderDate","OrderStatus","Address_City",
    "Address_Country","Address_State","Address_Street","Address_ZipCode")
SELECT i,1,now(),'StockConfirmed','Lille','FR','Nord','Test','59000'
FROM generate_series(1,44) AS s(i);
INSERT INTO ordering."orderItems" ("Id","OrderId","ProductId","ProductName","UnitPrice","Units","Discount")
SELECT i,i,99,'Synthetic order',199.99,1,0 FROM generate_series(1,44) AS s(i);

CREATE TABLE public.transitions (
    order_id int NOT NULL, before_status text NOT NULL, after_status text NOT NULL,
    changed_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE FUNCTION public.track_status() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO public.transitions(order_id, before_status, after_status)
    VALUES (NEW."Id", OLD."OrderStatus", NEW."OrderStatus");
    RETURN NEW;
END $$;
CREATE TRIGGER status_audit AFTER UPDATE OF "OrderStatus" ON ordering.orders
    FOR EACH ROW WHEN (OLD."OrderStatus" IS DISTINCT FROM NEW."OrderStatus")
    EXECUTE FUNCTION public.track_status();

CREATE VIEW public.observations AS
SELECT o."Id" AS id, o."OrderStatus" AS status,
    (SELECT round(sum(i."Units" * i."UnitPrice")*100)::integer FROM ordering."orderItems" i
        WHERE i."OrderId"=o."Id") AS cents,
    (SELECT count(*) FROM public.transitions t WHERE t.order_id=o."Id"
        AND t.after_status='Paid' AND t.before_status='StockConfirmed') AS transitions,
    (SELECT count(*) FROM public.transitions t WHERE t.order_id=o."Id"
        AND t.after_status<>'Paid') AS regressions,
    (SELECT count(*) FROM ordering."IntegrationEventLog" e WHERE e."State"=2
        AND e."EventTypeName" LIKE '%OrderStatusChangedToPaidIntegrationEvent'
        AND e."Content"::jsonb->>'OrderId'=o."Id"::text) AS outbox
FROM ordering.orders o;
GRANT SELECT ON public.observations TO e02_reader;
