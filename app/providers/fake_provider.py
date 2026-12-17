import random
from dataclasses import dataclass
from datetime import datetime, timedelta


NODE_TYPES = {
    "gpu-s": {
        "gpus": 1,
        "hourly_price": 1.00,
    },
    "gpu-m": {
        "gpus": 4,
        "hourly_price": 4.50,
    },
    "gpu-l": {
        "gpus": 8,
        "hourly_price": 8.50,
    },
}


class CapacityUnavailable(Exception):
    """Raised when the cloud provider has insufficient capacity."""
    pass


@dataclass
class LaunchResult:
    ready_at: datetime | None


class FakeProvider:

    def __init__(self, seed: int = 42):
        self.random = random.Random(seed)
        self.capacity_failures_remaining = 0

    def launch_node(
        self,
        node_type: str,
        launched_at: datetime
    ) -> LaunchResult:

        if node_type not in NODE_TYPES:
            raise ValueError(f"Unsupported node type: {node_type}")

        # Simulate bursts of provider capacity failures.
        if self.capacity_failures_remaining > 0:
            self.capacity_failures_remaining -= 1
            raise CapacityUnavailable("Provider capacity unavailable")

        if self.random.random() < 0.10:
            self.capacity_failures_remaining = self.random.randint(1, 3)
            raise CapacityUnavailable("Provider capacity unavailable")

        # Simulate a 3% chance that the node never becomes ready.
        if self.random.random() < 0.03:
            return LaunchResult(ready_at=None)

        # Simulate startup taking 4–8 minutes.
        startup_seconds = self.random.randint(240, 480)

        ready_at = launched_at + timedelta(seconds=startup_seconds)

        return LaunchResult(ready_at=ready_at)

    def terminate_node(self, node_id: str):
        # Fake provider: no real cloud resources to terminate.
        return {
            "node_id": node_id,
            "status": "terminated"
        }

provider = FakeProvider(seed=7)