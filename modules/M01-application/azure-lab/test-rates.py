#!/usr/bin/env python3
"""Offline tests for rate selection; no external calls."""
import importlib.util
import pathlib
import unittest
from unittest.mock import patch
from io import BytesIO
from urllib.error import HTTPError

spec=importlib.util.spec_from_file_location("rates",pathlib.Path(__file__).with_name("retail-rates.py"))
rates=importlib.util.module_from_spec(spec)
spec.loader.exec_module(rates)

def row(meter, unit, value, currency="USD", **overrides):
    res=dict(currencyCode=currency,armRegionName="westeurope",
             serviceName="Azure Container Apps",productName="Azure Container Apps",
             skuName="Standard",meterName=meter,unitOfMeasure=unit,
             retailPrice=value,tierMinimumUnits=0)
    res.update(overrides)
    return res

CPU="Standard vCPU Active Usage"
RAM="Standard Memory Active Usage"

class RateTests(unittest.TestCase):
    def test_selects_positive_precise_rates(self):
        rows=[row(CPU,"1 Second",.000024),
              row(RAM,"1 GiB Second",.000003)]
        self.assertEqual(rates.active_rates(rows,"USD"),{CPU:.000024,RAM:.000003})
    def test_zero_not_free(self):
        rows=[row(CPU,"1 Second",0,currency="EUR"),
              row(RAM,"1 GiB Second",0,currency="EUR")]
        self.assertIsNone(rates.active_rates(rows,"EUR"))
    def test_wrong_region_currency_unit_or_sku_not_accepted(self):
        rows=[row(CPU,"1 Second",.000024,armRegionName="eastus"),
              row(CPU,"1 Hour",.000024),
              row(CPU,"1 Second",.000024,skuName="Dedicated"),
              row(CPU,"1 Second",.000024,currency="EUR"),
              row(RAM,"1 GiB Second",.000003)]
        self.assertIsNone(rates.active_rates(rows,"USD"))
    def test_conservative_max_and_no_invalid_value(self):
        rows=[row(CPU,"1 Second",.000024),
              row(CPU,"1 Second",.000026),
              row(CPU,"1 Second",float("inf")),
              row(CPU,"1 Second",True),
              row(CPU,"1 Second",.000030,tierMinimumUnits=1),
              row(RAM,"1 GiB Second",.000003)]
        self.assertEqual(rates.active_rates(rows,"USD"),{CPU:.000026,RAM:.000003})

class RetryTests(unittest.TestCase):
    def test_429_then_success(self):
        error = HTTPError(rates.ENDPOINT, 429, "rate limited", {"Retry-After": "3"}, BytesIO())
        with patch.object(rates.urllib.request, "urlopen", side_effect=[error, BytesIO(b'{"Items": []}')]), patch.object(rates.time, "sleep") as sleep:
            self.assertEqual(rates.fetch_page(rates.ENDPOINT), {"Items": []})
            sleep.assert_called_once_with(3)
    def test_long_retry_after_fails_closed(self):
        error = HTTPError(rates.ENDPOINT, 429, "rate limited", {"Retry-After": "120"}, BytesIO())
        with patch.object(rates.urllib.request, "urlopen", side_effect=error), patch.object(rates.time, "sleep") as sleep:
            with self.assertRaises(HTTPError):
                rates.fetch_page(rates.ENDPOINT)
            sleep.assert_not_called()
    def test_socket_timeout_then_success(self):
        with patch.object(rates.urllib.request, "urlopen", side_effect=[TimeoutError(), BytesIO(b'{"Items": []}')]), patch.object(rates.time, "sleep") as sleep:
            self.assertEqual(rates.fetch_page(rates.ENDPOINT), {"Items": []})
            sleep.assert_called_once_with(2)
    def test_read_timeout_retries_then_fails(self):
        with patch.object(rates.urllib.request, "urlopen", side_effect=[BytesIO(), BytesIO(), BytesIO()]), patch.object(rates.json, "load", side_effect=TimeoutError()), patch.object(rates.time, "sleep") as sleep:
            with self.assertRaises(TimeoutError):
                rates.fetch_page(rates.ENDPOINT)
            self.assertEqual([c.args[0] for c in sleep.call_args_list], [2, 4])
    def test_nonretryable_error(self):
        error = HTTPError(rates.ENDPOINT, 403, "forbidden", {}, BytesIO())
        with patch.object(rates.urllib.request, "urlopen", side_effect=error), patch.object(rates.time, "sleep") as sleep:
            with self.assertRaises(HTTPError):
                rates.fetch_page(rates.ENDPOINT)
            sleep.assert_not_called()

if __name__=="__main__":
    unittest.main()
