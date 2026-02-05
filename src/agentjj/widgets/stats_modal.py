"""Statistics and achievements dashboard modal."""

from textual.app import ComposeResult
from textual.containers import Vertical, Horizontal, VerticalScroll, Grid
from textual.screen import ModalScreen
from textual.widgets import Button, Static, TabbedContent, TabPane

from ..stats import StatsManager, Achievement


class AchievementCard(Static):
    """A card displaying an achievement."""

    DEFAULT_CSS = """
    AchievementCard {
        width: 100%;
        height: 3;
        padding: 0 1;
        margin-bottom: 1;
        border: solid $primary-darken-2;
    }

    AchievementCard.locked {
        opacity: 0.5;
    }

    AchievementCard.unlocked {
        border: solid $success;
    }
    """

    def __init__(self, achievement: Achievement):
        """Initialize the card."""
        classes = "unlocked" if achievement.unlocked else "locked"
        status = "✅" if achievement.unlocked else "🔒"
        content = f"{achievement.icon} {achievement.name} {status}\n   [dim]{achievement.description}[/dim]"
        super().__init__(content, classes=classes)


class StatsModal(ModalScreen[None]):
    """Modal for viewing statistics and achievements."""

    DEFAULT_CSS = """
    StatsModal {
        align: center middle;
    }

    StatsModal > Vertical {
        width: 70;
        height: 35;
        background: $surface;
        border: thick $primary;
        padding: 1 2;
    }

    StatsModal > Vertical > Static#stats-title {
        text-align: center;
        text-style: bold;
        background: $primary;
        padding: 1;
        margin-bottom: 1;
    }

    StatsModal > Vertical > TabbedContent {
        height: 1fr;
    }

    StatsModal > Vertical > Horizontal {
        height: auto;
        align: center middle;
        margin-top: 1;
    }

    StatsModal .stats-content {
        padding: 1;
    }

    StatsModal .stat-row {
        height: 1;
        margin-bottom: 0;
    }

    StatsModal .stat-label {
        width: 20;
    }

    StatsModal .stat-value {
        width: 1fr;
        text-style: bold;
    }
    """

    BINDINGS = [
        ("escape", "close", "Close"),
    ]

    def __init__(self, stats_manager: StatsManager):
        """Initialize the modal."""
        super().__init__()
        self.stats_manager = stats_manager

    def compose(self) -> ComposeResult:
        """Compose the modal."""
        stats = self.stats_manager.stats
        achievements = self.stats_manager.get_achievements()
        unlocked = sum(1 for a in achievements if a.unlocked)

        with Vertical():
            yield Static("📊 Statistics & Achievements", id="stats-title")

            with TabbedContent():
                with TabPane("Statistics", id="stats-tab"):
                    yield Static(self.stats_manager.get_stats_summary(), classes="stats-content")

                with TabPane(f"Achievements ({unlocked}/{len(achievements)})", id="achievements-tab"):
                    with VerticalScroll():
                        for achievement in achievements:
                            yield AchievementCard(achievement)

                with TabPane("Daily Activity", id="activity-tab"):
                    yield Static(self._get_activity_chart(), classes="stats-content")

            with Horizontal():
                yield Button("Close", id="close", variant="primary")

    def _get_activity_chart(self) -> str:
        """Generate an ASCII activity chart."""
        daily = self.stats_manager.stats.daily_runs
        if not daily:
            return "No activity data yet."

        # Get last 14 days
        from datetime import date, timedelta
        today = date.today()
        days = [(today - timedelta(days=i)).isoformat() for i in range(13, -1, -1)]

        # Build chart
        max_runs = max(daily.get(d, 0) for d in days) or 1
        chart_lines = ["Activity (last 14 days):", ""]

        # Create bars
        for day in days:
            runs = daily.get(day, 0)
            bar_len = int((runs / max_runs) * 20) if max_runs > 0 else 0
            bar = "█" * bar_len + "░" * (20 - bar_len)
            short_date = day[5:]  # MM-DD
            chart_lines.append(f"  {short_date} │{bar}│ {runs}")

        return "\n".join(chart_lines)

    def action_close(self) -> None:
        """Close the modal."""
        self.dismiss(None)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "close":
            self.dismiss(None)
