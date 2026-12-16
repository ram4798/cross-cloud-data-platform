"""Generate reproducible synthetic customer activity events."""

import json
import random
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from uuid import UUID

EVENT_TYPES = [
    "page_view",
    "product_view",
    "add_to_cart",
    "checkout",
]

DEVICE_TYPES = ["mobile", "desktop", "tablet"]

TRAFFIC_SOURCES = [
    "organic",
    "paid",
    "direct",
    "referral",
]

BASE_DATE = datetime(2026, 6, 1, tzinfo=timezone.utc)


class EventGenerator:
    """Generate synthetic customer browsing activity."""

    def __init__(self, seed=42):
        self.random = random.Random(seed)

    def generate_uuid(self):
        return str(
            UUID(
                int=self.random.getrandbits(128),
                version=4,
            )
        )

    def generate_events(
        self,
        customer_ids,
        product_ids,
        count=20000,
    ):
        if not customer_ids or not product_ids:
            raise ValueError("Customer and product IDs are required.")

        if count < 0:
            raise ValueError("Event count cannot be negative.")

        events = []

        while len(events) < count:
            customer_id = self.random.choice(customer_ids)
            product_id = self.random.choice(product_ids)
            session_id = self.generate_uuid()

            device = self.random.choices(
                DEVICE_TYPES,
                weights=[60, 35, 5],
                k=1,
            )[0]

            traffic = self.random.choice(TRAFFIC_SOURCES)

            session_start = BASE_DATE + timedelta(
                seconds=self.random.randrange(30 * 86400 - 300)
            )

            journey = ["page_view"]

            if self.random.random() < 0.80:
                journey.append("product_view")

                if self.random.random() < 0.45:
                    journey.append("add_to_cart")

                    if self.random.random() < 0.40:
                        journey.append("checkout")

            for position, event_type in enumerate(journey):
                if len(events) >= count:
                    break

                timestamp = session_start + timedelta(seconds=position * 60)

                events.append(
                    {
                        "event_id": self.generate_uuid(),
                        "customer_id": customer_id,
                        "product_id": (
                            None if event_type == "page_view" else product_id
                        ),
                        "session_id": session_id,
                        "event_type": event_type,
                        "event_timestamp": timestamp.isoformat(),
                        "device_type": device,
                        "traffic_source": traffic,
                        "schema_version": 1,
                    }
                )

        return events


def partition_events(events):
    """Group events by UTC calendar date."""

    partitions = defaultdict(list)

    for event in events:
        timestamp = datetime.fromisoformat(event["event_timestamp"])
        date = timestamp.astimezone(timezone.utc).date().isoformat()
        partitions[date].append(event)

    return dict(sorted(partitions.items()))


def serialize_jsonl(events):
    """Serialize records as newline-delimited JSON."""

    return "".join(json.dumps(event, sort_keys=True) + "\n" for event in events).encode(
        "utf-8"
    )
