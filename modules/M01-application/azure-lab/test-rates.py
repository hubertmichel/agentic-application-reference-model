#!/usr/bin/env python3
"""Offline tests for rate selection; no external calls."""
import importlib.util
import pathlib
import unittest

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

if __name__=="__main__":
    unittest.main()
