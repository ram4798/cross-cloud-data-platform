"""Unit tests for synthetic e-commerce datasets."""

from collections import defaultdict
from decimal import Decimal

import pytest

from cross_cloud.generators.ecommerce import EcommerceGenerator


@pytest.fixture
def datasets():
    return EcommerceGenerator(seed=42).generate_all(
        customer_count=20,
        product_count=10,
        order_count=100,
    )


def test_record_counts(datasets):
    assert len(datasets["customers"]) == 20
    assert len(datasets["products"]) == 10
    assert len(datasets["orders"]) == 100
    assert len(datasets["order_items"]) == 300
    assert len(datasets["payments"]) == 100


def test_unique_customer_emails(datasets):
    emails = [row["email"] for row in datasets["customers"]]
    assert len(emails) == len(set(emails))


def test_order_customer_relationship(datasets):
    customer_ids = {row["customer_id"] for row in datasets["customers"]}

    assert all(row["customer_id"] in customer_ids for row in datasets["orders"])


def test_order_item_relationships(datasets):
    order_ids = {row["order_id"] for row in datasets["orders"]}

    product_ids = {row["product_id"] for row in datasets["products"]}

    for item in datasets["order_items"]:
        assert item["order_id"] in order_ids
        assert item["product_id"] in product_ids
        assert item["quantity"] > 0
        assert item["unit_price"] > 0


def test_payment_totals(datasets):
    order_totals = defaultdict(lambda: Decimal("0.00"))

    for item in datasets["order_items"]:
        order_totals[item["order_id"]] += item["quantity"] * item["unit_price"]

    for payment in datasets["payments"]:
        assert payment["amount"] == order_totals[payment["order_id"]]


def test_one_payment_per_order(datasets):
    payment_orders = [row["order_id"] for row in datasets["payments"]]

    order_ids = {row["order_id"] for row in datasets["orders"]}

    assert len(payment_orders) == len(set(payment_orders))
    assert set(payment_orders) == order_ids


def test_reproducible_generation():
    first = EcommerceGenerator(seed=42).generate_all(10, 10, 20)
    second = EcommerceGenerator(seed=42).generate_all(10, 10, 20)

    assert first == second
