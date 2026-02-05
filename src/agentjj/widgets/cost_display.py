"""Cost and token display widgets."""

from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.widgets import Static
from textual.reactive import reactive

from ..cost_tracker import CostTracker
from ..token_counter import TokenCounter


class TokenDisplay(Static):
    """Widget displaying current token usage."""

    DEFAULT_CSS = """
    TokenDisplay {
        height: 1;
        padding: 0 1;
    }
    """

    tokens = reactive(0)
    limit = reactive(1000000)

    def __init__(self, token_counter: TokenCounter, **kwargs):
        """Initialize the display."""
        super().__init__(**kwargs)
        self.token_counter = token_counter

    def update_display(self) -> None:
        """Update the token display."""
        status = self.token_counter.get_context_status()
        self.update(f"📊 Tokens: {status}")

    def watch_tokens(self, tokens: int) -> None:
        """React to token changes."""
        self.update_display()


class CostDisplay(Static):
    """Widget displaying current cost."""

    DEFAULT_CSS = """
    CostDisplay {
        height: 1;
        padding: 0 1;
    }
    """

    cost = reactive(0.0)

    def __init__(self, cost_tracker: CostTracker, **kwargs):
        """Initialize the display."""
        super().__init__(**kwargs)
        self.cost_tracker = cost_tracker

    def update_display(self) -> None:
        """Update the cost display."""
        session_cost = self.cost_tracker.get_session_cost()
        formatted = self.cost_tracker.format_cost(session_cost)
        self.update(f"💰 Cost: {formatted}")

    def watch_cost(self, cost: float) -> None:
        """React to cost changes."""
        self.update_display()


class UsageBar(Static):
    """Compact usage bar for status display."""

    DEFAULT_CSS = """
    UsageBar {
        height: 1;
        width: auto;
    }

    UsageBar .usage-low {
        color: $success;
    }

    UsageBar .usage-medium {
        color: $warning;
    }

    UsageBar .usage-high {
        color: $error;
    }
    """

    def __init__(
        self,
        token_counter: TokenCounter,
        cost_tracker: CostTracker,
        **kwargs
    ):
        """Initialize the usage bar."""
        super().__init__(**kwargs)
        self.token_counter = token_counter
        self.cost_tracker = cost_tracker

    def render_usage(self) -> str:
        """Render the usage bar content."""
        # Token info
        tokens = self.token_counter.session_tokens.current_context_tokens
        limit = self.token_counter.session_tokens.model_limit
        percentage = (tokens / limit * 100) if limit > 0 else 0

        # Color based on usage
        if percentage < 50:
            token_color = "green"
        elif percentage < 80:
            token_color = "yellow"
        else:
            token_color = "red"

        # Cost info
        cost = self.cost_tracker.get_session_cost()
        cost_str = self.cost_tracker.format_cost(cost)

        return (
            f"[{token_color}]📊 {tokens:,}[/{token_color}]/{limit:,} "
            f"({percentage:.0f}%) | 💰 {cost_str}"
        )

    def refresh_display(self) -> None:
        """Refresh the display."""
        self.update(self.render_usage())


class DetailedUsagePanel(Static):
    """Detailed usage panel for modal display."""

    DEFAULT_CSS = """
    DetailedUsagePanel {
        width: 100%;
        height: auto;
        padding: 1;
        border: solid $primary;
    }
    """

    def __init__(
        self,
        token_counter: TokenCounter,
        cost_tracker: CostTracker,
        **kwargs
    ):
        """Initialize the panel."""
        super().__init__(**kwargs)
        self.token_counter = token_counter
        self.cost_tracker = cost_tracker

    def compose(self) -> ComposeResult:
        """Compose the panel."""
        yield Static(self._render_content())

    def _render_content(self) -> str:
        """Render the panel content."""
        tc = self.token_counter
        ct = self.cost_tracker

        # Token stats
        gemini = tc.session_tokens.gemini_usage
        claude = tc.session_tokens.claude_usage

        # Cost stats
        session_cost = ct.get_session_cost()
        monthly_cost = ct.get_monthly_cost()
        total_cost = ct.get_total_cost()

        return f"""
[bold]📊 Token Usage[/bold]
━━━━━━━━━━━━━━━━━━━━
Gemini Input:   {gemini.input_tokens:>10,}
Gemini Output:  {gemini.output_tokens:>10,}
Claude Input:   {claude.input_tokens:>10,}
Claude Output:  {claude.output_tokens:>10,}
━━━━━━━━━━━━━━━━━━━━
Total:          {tc.session_tokens.total_used:>10,}

Context: {tc.get_context_status()}

[bold]💰 Cost[/bold]
━━━━━━━━━━━━━━━━━━━━
Session:        {ct.format_cost(session_cost):>10}
This Month:     {ct.format_cost(monthly_cost):>10}
All-time:       {ct.format_cost(total_cost):>10}
"""

    def refresh_content(self) -> None:
        """Refresh the content."""
        self.update(self._render_content())
