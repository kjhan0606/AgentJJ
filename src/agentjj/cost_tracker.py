"""Cost tracking for API usage."""

from dataclasses import dataclass, field
from datetime import datetime, date
from typing import Dict, List, Optional
import json
from pathlib import Path


# Pricing per 1M tokens (approximate, as of 2024)
MODEL_PRICING = {
    "gemini-2.0-flash": {"input": 0.075, "output": 0.30},
    "gemini-1.5-flash": {"input": 0.075, "output": 0.30},
    "gemini-1.5-pro": {"input": 1.25, "output": 5.00},
    "claude-3-opus": {"input": 15.00, "output": 75.00},
    "claude-3-sonnet": {"input": 3.00, "output": 15.00},
    "claude-3-haiku": {"input": 0.25, "output": 1.25},
    "claude-code": {"input": 0.0, "output": 0.0},  # CLI usage - different pricing
}


@dataclass
class CostEntry:
    """A single cost entry."""
    timestamp: datetime
    model: str
    input_tokens: int
    output_tokens: int
    input_cost: float
    output_cost: float
    total_cost: float

    def to_dict(self) -> dict:
        return {
            "timestamp": self.timestamp.isoformat(),
            "model": self.model,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "input_cost": self.input_cost,
            "output_cost": self.output_cost,
            "total_cost": self.total_cost,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "CostEntry":
        return cls(
            timestamp=datetime.fromisoformat(data["timestamp"]),
            model=data["model"],
            input_tokens=data["input_tokens"],
            output_tokens=data["output_tokens"],
            input_cost=data["input_cost"],
            output_cost=data["output_cost"],
            total_cost=data["total_cost"],
        )


@dataclass
class DailyCost:
    """Daily cost summary."""
    date: str
    total_cost: float
    entries: int


class CostTracker:
    """Tracker for API costs."""

    def __init__(self, data_dir: Path):
        """Initialize the cost tracker."""
        self.data_dir = data_dir
        self.cost_file = data_dir / "costs.json"
        self.entries: List[CostEntry] = []
        self.daily_costs: Dict[str, float] = {}
        self._load()

    def _load(self) -> None:
        """Load cost data from file."""
        if self.cost_file.exists():
            try:
                with open(self.cost_file, "r") as f:
                    data = json.load(f)
                self.entries = [CostEntry.from_dict(e) for e in data.get("entries", [])]
                self.daily_costs = data.get("daily_costs", {})
            except Exception:
                pass

    def save(self) -> None:
        """Save cost data to file."""
        data = {
            "entries": [e.to_dict() for e in self.entries[-1000:]],  # Keep last 1000
            "daily_costs": self.daily_costs,
        }
        with open(self.cost_file, "w") as f:
            json.dump(data, f, indent=2)

    def calculate_cost(
        self,
        model: str,
        input_tokens: int,
        output_tokens: int
    ) -> tuple[float, float, float]:
        """Calculate cost for token usage.

        Returns:
            Tuple of (input_cost, output_cost, total_cost)
        """
        pricing = MODEL_PRICING.get(model, {"input": 0.0, "output": 0.0})

        input_cost = (input_tokens / 1_000_000) * pricing["input"]
        output_cost = (output_tokens / 1_000_000) * pricing["output"]
        total_cost = input_cost + output_cost

        return input_cost, output_cost, total_cost

    def record_usage(
        self,
        model: str,
        input_tokens: int,
        output_tokens: int
    ) -> CostEntry:
        """Record API usage and calculate cost."""
        input_cost, output_cost, total_cost = self.calculate_cost(
            model, input_tokens, output_tokens
        )

        entry = CostEntry(
            timestamp=datetime.now(),
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            input_cost=input_cost,
            output_cost=output_cost,
            total_cost=total_cost,
        )

        self.entries.append(entry)

        # Update daily costs
        today = date.today().isoformat()
        self.daily_costs[today] = self.daily_costs.get(today, 0.0) + total_cost

        self.save()
        return entry

    def get_session_cost(self) -> float:
        """Get total cost for current session (today)."""
        today = date.today().isoformat()
        return self.daily_costs.get(today, 0.0)

    def get_monthly_cost(self) -> float:
        """Get total cost for current month."""
        current_month = date.today().strftime("%Y-%m")
        return sum(
            cost for day, cost in self.daily_costs.items()
            if day.startswith(current_month)
        )

    def get_total_cost(self) -> float:
        """Get all-time total cost."""
        return sum(self.daily_costs.values())

    def get_recent_costs(self, days: int = 7) -> List[DailyCost]:
        """Get costs for recent days."""
        from datetime import timedelta
        today = date.today()

        result = []
        for i in range(days):
            day = (today - timedelta(days=i)).isoformat()
            cost = self.daily_costs.get(day, 0.0)
            entries = sum(1 for e in self.entries if e.timestamp.date().isoformat() == day)
            result.append(DailyCost(date=day, total_cost=cost, entries=entries))

        return result

    def get_cost_summary(self) -> str:
        """Get formatted cost summary."""
        session = self.get_session_cost()
        monthly = self.get_monthly_cost()
        total = self.get_total_cost()

        return f"""
💰 Cost Summary
━━━━━━━━━━━━━━━━━━━━━━
Today:    ${session:>8.4f}
Month:    ${monthly:>8.4f}
All-time: ${total:>8.4f}
"""

    def get_cost_by_model(self) -> Dict[str, float]:
        """Get cost breakdown by model."""
        costs = {}
        for entry in self.entries:
            costs[entry.model] = costs.get(entry.model, 0.0) + entry.total_cost
        return costs

    def format_cost(self, cost: float) -> str:
        """Format cost for display."""
        if cost < 0.01:
            return f"${cost:.4f}"
        elif cost < 1.0:
            return f"${cost:.3f}"
        else:
            return f"${cost:.2f}"


# Global instance
_cost_tracker: Optional[CostTracker] = None


def get_cost_tracker(data_dir: Optional[Path] = None) -> CostTracker:
    """Get the global cost tracker instance."""
    global _cost_tracker
    if _cost_tracker is None:
        if data_dir is None:
            import os
            data_dir = Path(os.path.expanduser("~/.config/agentjj"))
            data_dir.mkdir(parents=True, exist_ok=True)
        _cost_tracker = CostTracker(data_dir)
    return _cost_tracker
