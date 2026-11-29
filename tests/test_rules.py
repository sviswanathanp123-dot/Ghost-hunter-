"""Unit tests for individual rules using minimal DataFrames."""

import pandas as pd
import pytest
from core.rules import out_greater_than_in, date_after_expiry, duplicate_id, future_date, amount_over_limit


def _df(**cols):
    return pd.DataFrame(cols)


# --- out_greater_than_in ---

def test_out_greater_than_in_hit():
    df = _df(qty_in=[100], qty_out=[200])
    r = out_greater_than_in(df, {})
    assert r["hits"].iloc[0] == True
    assert "200" in r["reasons"].iloc[0]


def test_out_greater_than_in_no_hit():
    df = _df(qty_in=[300], qty_out=[200])
    r = out_greater_than_in(df, {})
    assert r["hits"].iloc[0] == False


# --- date_after_expiry ---

def test_date_after_expiry_hit():
    df = _df(date=["2026-10-01"], expiry=["2026-08-15"])
    r = date_after_expiry(df, {})
    assert r["hits"].iloc[0] == True


def test_date_after_expiry_no_hit():
    df = _df(date=["2026-07-01"], expiry=["2026-08-15"])
    r = date_after_expiry(df, {})
    assert r["hits"].iloc[0] == False


# --- duplicate_id ---

def test_duplicate_id_flags_repeat():
    df = _df(id=["A1", "A2", "A1"])
    r = duplicate_id(df, {})
    assert list(r["hits"]) == [False, False, True]
    assert "A1" in r["reasons"].iloc[2]


def test_duplicate_id_no_repeat():
    df = _df(id=["A1", "A2", "A3"])
    r = duplicate_id(df, {})
    assert r["hits"].sum() == 0


# --- future_date ---

def test_future_date_hit():
    df = _df(date=["2099-01-01"])
    r = future_date(df, {}, reference_date="2026-01-01")
    assert r["hits"].iloc[0] == True


def test_future_date_no_hit():
    df = _df(date=["2020-01-01"])
    r = future_date(df, {}, reference_date="2026-01-01")
    assert r["hits"].iloc[0] == False


# --- amount_over_limit ---

def test_amount_over_limit_hit():
    df = _df(amount=[150000.0], limit=[5.0])
    cfg = {"limit_multiplier": 20000}
    r = amount_over_limit(df, cfg)
    assert r["hits"].iloc[0] == True


def test_amount_over_limit_no_hit():
    df = _df(amount=[50000.0], limit=[5.0])
    cfg = {"limit_multiplier": 20000}
    r = amount_over_limit(df, cfg)
    assert r["hits"].iloc[0] == False
