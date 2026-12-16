"""Generate reproducible synthetic e-commerce records."""

import random
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from faker import Faker

CATEGORIES = [
    "Electronics",
    "Clothing",
    "Home and Kitchen",
    "Sports",
    "Books",
    "Beauty",
    "Grocery",
    "Accessories",
]

COUNTRIES = [
    "United States",
    "India",
    "Canada",
    "United Kingdom",
    "Germany",
    "Australia",
]

ORDER_STATUSES = [
    "pending",
    "confirmed",
    "shipped",
    "delivered",
    "cancelled",
]

PAYMENT_METHODS = [
    "credit_card",
    "debit_card",
    "paypal",
    "gift_card",
]

BASE_DATE = datetime(2026, 1, 1, tzinfo=timezone.utc)


class EcommerceGenerator:
    """Generate related operational datasets."""

    def __init__(self, seed=42):
        self.random = random.Random(seed)
        self.fake = Faker("en_US")
        self.fake.seed_instance(seed)

    def generate_customers(self, count=1000):
        customers = []

        for customer_id in range(1, count + 1):
            customers.append(
                {
                    "customer_id": customer_id,
                    "full_name": self.fake.name(),
                    "email": f"customer{customer_id}@example.com",
                    "country": self.random.choice(COUNTRIES),
                }
            )

        return customers

    def generate_products(self, count=200):
        products = []

        for product_id in range(1, count + 1):
            category = self.random.choice(CATEGORIES)

            products.append(
                {
                    "product_id": product_id,
                    "product_name": f"{category} Product {product_id}",
                    "category": category,
                    "unit_price": Decimal(self.random.randint(500, 150000))
                    / Decimal("100"),
                }
            )

        return products

    def generate_transactions(
        self,
        customers,
        products,
        order_count=5000,
    ):
        orders = []
        order_items = []
        payments = []

        for order_id in range(1, order_count + 1):
            customer = self.random.choice(customers)

            order_date = BASE_DATE + timedelta(
                seconds=self.random.randint(0, 180 * 24 * 3600)
            )

            status = self.random.choices(
                ORDER_STATUSES,
                weights=[5, 10, 15, 60, 10],
                k=1,
            )[0]

            orders.append(
                {
                    "order_id": order_id,
                    "customer_id": customer["customer_id"],
                    "order_date": order_date,
                    "order_status": status,
                }
            )

            total = Decimal("0.00")

            for product in self.random.sample(products, 3):
                quantity = self.random.randint(1, 5)
                price = product["unit_price"]

                order_items.append(
                    {
                        "order_item_id": len(order_items) + 1,
                        "order_id": order_id,
                        "product_id": product["product_id"],
                        "quantity": quantity,
                        "unit_price": price,
                    }
                )

                total += quantity * price

            if status == "cancelled":
                payment_status = self.random.choice(["failed", "refunded"])
            elif status == "pending":
                payment_status = "pending"
            else:
                payment_status = "completed"

            payments.append(
                {
                    "payment_id": order_id,
                    "order_id": order_id,
                    "amount": total,
                    "currency": "USD",
                    "payment_method": self.random.choice(PAYMENT_METHODS),
                    "payment_status": payment_status,
                }
            )

        return orders, order_items, payments

    def generate_all(
        self,
        customer_count=1000,
        product_count=200,
        order_count=5000,
    ):
        customers = self.generate_customers(customer_count)
        products = self.generate_products(product_count)

        orders, items, payments = self.generate_transactions(
            customers,
            products,
            order_count,
        )

        return {
            "customers": customers,
            "products": products,
            "orders": orders,
            "order_items": items,
            "payments": payments,
        }
