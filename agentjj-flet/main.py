"""
AgentJJ - Flet UI with Gemini + Claude Backend
Full-featured AI orchestrator with history and settings
"""

import sys
import os
import asyncio
import json
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import List, Optional
from datetime import datetime

# Add the src directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import flet as ft

# Import services
from agentjj.services.planning_service import PlanningService
from agentjj.services.claude_service import ClaudeService
from agentjj.services.providers import ProviderType, get_available_providers
from agentjj.models.goal import ProjectGoal, ExecutionPlan, Phase as PlanPhase, PhaseStatus, StepStatus


# Data directory for saving history and settings
DATA_DIR = Path(__file__).parent / "data"
DATA_DIR.mkdir(exist_ok=True)
HISTORY_FILE = DATA_DIR / "history.json"
SETTINGS_FILE = DATA_DIR / "settings.json"


@dataclass
class OutputLine:
    time: str
    message: str
    type: str  # "info", "success", "error", "typing", "claude"


@dataclass
class Provider:
    id: str
    name: str
    icon: str
    status: str


@dataclass
class HistoryItem:
    id: str
    title: str
    description: str
    provider: str
    status: str  # "completed", "failed", "cancelled"
    created_at: str
    plan_summary: str = ""


class SettingsManager:
    """Manage application settings."""

    def __init__(self):
        self.settings = {
            "theme": "dark",
            "provider": "gemini",
            "working_directory": str(Path.home()),
        }
        self.load()

    def load(self):
        if SETTINGS_FILE.exists():
            try:
                with open(SETTINGS_FILE, "r") as f:
                    self.settings.update(json.load(f))
            except:
                pass

    def save(self):
        with open(SETTINGS_FILE, "w") as f:
            json.dump(self.settings, f, indent=2)

    def get(self, key: str, default=None):
        return self.settings.get(key, default)

    def set(self, key: str, value):
        self.settings[key] = value
        self.save()


class HistoryManager:
    """Manage goal history."""

    def __init__(self):
        self.history: List[HistoryItem] = []
        self.load()

    def load(self):
        if HISTORY_FILE.exists():
            try:
                with open(HISTORY_FILE, "r") as f:
                    data = json.load(f)
                    self.history = [HistoryItem(**item) for item in data]
            except:
                pass

    def save(self):
        with open(HISTORY_FILE, "w") as f:
            json.dump([asdict(item) for item in self.history], f, indent=2, ensure_ascii=False)

    def add(self, item: HistoryItem):
        self.history.insert(0, item)
        self.save()

    def get_all(self) -> List[HistoryItem]:
        return self.history

    def clear(self):
        self.history = []
        self.save()


class AgentJJApp:
    def __init__(self):
        self.page: Optional[ft.Page] = None
        self.settings = SettingsManager()
        self.history_manager = HistoryManager()

        self.current_provider = self.settings.get("provider", "gemini")
        self.current_view = "goals"  # "goals", "history", "statistics"

        # UI References
        self.goal_input: Optional[ft.TextField] = None
        self.description_input: Optional[ft.TextField] = None
        self.claude_output_column: Optional[ft.Column] = None  # Left panel - Claude
        self.gemini_output_column: Optional[ft.Column] = None  # Right panel - Gemini
        self.phases_column: Optional[ft.Column] = None
        self.progress_bar: Optional[ft.Container] = None
        self.progress_text: Optional[ft.Text] = None
        self.progress_percent: Optional[ft.Text] = None
        self.main_content: Optional[ft.Container] = None
        self.attached_files_row: Optional[ft.Row] = None
        self.file_picker: Optional[ft.FilePicker] = None

        # Gemini feature flags
        self.enable_code_execution = False
        self.enable_google_search = False
        self.attached_files: List[str] = []

        # Services
        self.planning_service: Optional[PlanningService] = None
        self.claude_service: Optional[ClaudeService] = None
        self.current_plan: Optional[ExecutionPlan] = None
        self.current_goal: Optional[ProjectGoal] = None
        self.is_planning = False
        self.is_executing = False
        self._cancel_requested = False

        # Check available providers
        available_list = get_available_providers()
        available_types = {p['type'] for p in available_list if p.get('available')}
        self.providers = [
            Provider("gemini", "Google Gemini", "🔷",
                    "connected" if ProviderType.GEMINI in available_types else "unavailable"),
            Provider("openai", "OpenAI GPT-4", "🟢",
                    "available" if ProviderType.OPENAI in available_types else "unavailable"),
            Provider("anthropic", "Anthropic Claude", "🟠",
                    "available" if ProviderType.ANTHROPIC in available_types else "unavailable"),
            Provider("ollama", "Ollama (Local)", "🏠",
                    "available" if ProviderType.OLLAMA in available_types else "unavailable"),
        ]

        self.outputs: List[OutputLine] = []

        # Initialize services
        self._init_services()

    def _init_services(self):
        """Initialize planning and claude services."""
        provider_map = {
            "gemini": ProviderType.GEMINI,
            "openai": ProviderType.OPENAI,
            "anthropic": ProviderType.ANTHROPIC,
            "ollama": ProviderType.OLLAMA,
        }
        try:
            self.planning_service = PlanningService(
                provider_type=provider_map.get(self.current_provider, ProviderType.GEMINI)
            )
        except Exception as e:
            pass

        self.claude_service = ClaudeService(
            working_directory=self.settings.get("working_directory")
        )

    def add_output(self, message: str, msg_type: str = "info"):
        """Add a line to the appropriate output panel."""
        now = datetime.now().strftime("%H:%M:%S")
        output_line = OutputLine(now, message, msg_type)
        self.outputs.append(output_line)

        # Route to appropriate panel
        if msg_type == "claude":
            # Claude output goes to left panel
            if self.claude_output_column and self.page:
                self.claude_output_column.controls.append(self.build_output_line(output_line))
                self.claude_output_column.scroll_to(offset=-1)
                self.claude_output_column.update()
        else:
            # Gemini and status messages go to right panel
            if self.gemini_output_column and self.page:
                self.gemini_output_column.controls.append(self.build_output_line(output_line))
                self.gemini_output_column.scroll_to(offset=-1)
                self.gemini_output_column.update()

    def main(self, page: ft.Page):
        self.page = page
        page.title = "AgentJJ - AI Orchestrator"

        # Load saved theme
        saved_theme = self.settings.get("theme", "dark")
        page.theme_mode = ft.ThemeMode.DARK if saved_theme == "dark" else ft.ThemeMode.LIGHT
        page.bgcolor = "#0a0a0f" if saved_theme == "dark" else "#f0f0f5"

        page.padding = 0
        page.spacing = 0
        page.theme = ft.Theme(color_scheme_seed="#6366f1")

        # Setup file picker (Flet 0.80+ uses page.services for services)
        self.file_picker = ft.FilePicker()
        # Use _services as workaround for Flet 0.80 bug
        if hasattr(page, 'services'):
            page.services.append(self.file_picker)
        else:
            page._services.append(self.file_picker)

        page.add(self.build_layout())
        self.add_output("AgentJJ started", "info")
        self.add_output(f"Provider: {self.current_provider}", "info")

    async def pick_and_attach_files(self, e):
        """Handle file picking with new async API."""
        files = await self.file_picker.pick_files(
            allow_multiple=True,
            allowed_extensions=["py", "js", "ts", "json", "txt", "md", "csv", "yaml", "yml", "png", "jpg", "jpeg", "gif", "pdf"]
        )
        if files:
            for f in files:
                self.attached_files.append(f.path)
                self.add_output(f"📎 Attached: {f.name}", "info")
            self.update_attached_files_display()

    def build_layout(self):
        return ft.Column(
            spacing=0,
            controls=[
                self.build_titlebar(),
                ft.Container(
                    expand=True,
                    content=ft.Row(
                        spacing=16,
                        controls=[
                            self.build_sidebar(),
                            self.build_main_panel(),      # Left - User input
                            self.build_gemini_panel(),    # Center - Gemini output
                            self.build_claude_panel(),    # Right - Claude output
                        ],
                        expand=True,
                    ),
                    padding=16,
                ),
                self.build_statusbar(),
            ],
            expand=True,
        )

    def build_titlebar(self):
        provider = next((p for p in self.providers if p.id == self.current_provider), self.providers[0])
        status_color = "#22c55e" if provider.status == "connected" else "#f59e0b" if provider.status == "available" else "#ef4444"
        is_dark = self.page and self.page.theme_mode == ft.ThemeMode.DARK

        return ft.Container(
            height=48,
            bgcolor="#12121a" if is_dark else "#e8e8f0",
            border=ft.border.only(bottom=ft.BorderSide(1, "#ffffff15")),
            padding=ft.padding.symmetric(horizontal=16),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Row(
                        spacing=8,
                        controls=[
                            ft.Text("🤖", size=24),
                            ft.Text("AgentJJ", weight=ft.FontWeight.W_600, size=14),
                            ft.Container(
                                content=ft.Text("v2.0", size=11, color=ft.Colors.ON_SURFACE_VARIANT),
                                bgcolor=ft.Colors.SURFACE_CONTAINER,
                                padding=ft.padding.symmetric(horizontal=6, vertical=2),
                                border_radius=4,
                            ),
                        ],
                    ),
                    ft.Container(
                        content=ft.Row(
                            spacing=8,
                            controls=[
                                ft.Text(provider.icon),
                                ft.Text(provider.name, size=13),
                                ft.Container(width=8, height=8, bgcolor=status_color, border_radius=4),
                            ],
                        ),
                        bgcolor="#1e1e2e" if is_dark else "#ffffff",
                        border=ft.border.all(1, "#ffffff15"),
                        padding=ft.padding.symmetric(horizontal=12, vertical=6),
                        border_radius=20,
                        on_click=self.show_provider_modal,
                    ),
                    ft.Row(
                        spacing=4,
                        controls=[
                            ft.IconButton(
                                icon=ft.Icons.LIGHT_MODE if is_dark else ft.Icons.DARK_MODE,
                                icon_size=18,
                                icon_color=ft.Colors.ON_SURFACE_VARIANT,
                                on_click=self.toggle_theme,
                            ),
                            ft.IconButton(icon=ft.Icons.SETTINGS, icon_size=18,
                                         icon_color=ft.Colors.ON_SURFACE_VARIANT,
                                         on_click=self.show_settings_modal),
                        ],
                    ),
                ],
            ),
        )

    def build_sidebar(self):
        return ft.Container(
            width=160,
            content=ft.Column(
                spacing=16,
                controls=[
                    self.build_glass_card(
                        content=ft.Column(
                            spacing=4,
                            controls=[
                                ft.Text("NAVIGATION", size=11, color=ft.Colors.ON_SURFACE_VARIANT, weight=ft.FontWeight.W_500),
                                ft.Container(height=8),
                                self.build_nav_button("🎯", "Goals", self.current_view == "goals",
                                                     on_click=lambda e: self.switch_view("goals")),
                                self.build_nav_button("📜", "History", self.current_view == "history",
                                                     on_click=lambda e: self.switch_view("history")),
                                self.build_nav_button("📊", "Statistics", self.current_view == "statistics",
                                                     on_click=lambda e: self.switch_view("statistics")),
                            ],
                        ),
                    ),
                    self.build_glass_card(
                        content=ft.Column(
                            spacing=4,
                            controls=[
                                ft.Text("SETTINGS", size=11, color=ft.Colors.ON_SURFACE_VARIANT, weight=ft.FontWeight.W_500),
                                ft.Container(height=8),
                                self.build_nav_button("🔄", "Provider", False, on_click=self.show_provider_modal),
                                self.build_nav_button("🎨", "Theme", False, on_click=self.toggle_theme),
                                self.build_nav_button("📁", "Directory", False, on_click=self.show_settings_modal),
                            ],
                        ),
                    ),
                    ft.Container(expand=True),
                    self.build_glass_card(
                        content=ft.Row(
                            spacing=8,
                            controls=[
                                ft.Container(width=8, height=8, bgcolor="#22c55e", border_radius=4),
                                ft.Text("All systems operational", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                            ],
                        ),
                    ),
                ],
                expand=True,
            ),
        )

    def build_nav_button(self, icon: str, label: str, active: bool, on_click=None):
        if active:
            return ft.Container(
                content=ft.Row(
                    spacing=10,
                    controls=[ft.Text(icon, size=16), ft.Text(label, size=13, color=ft.Colors.ON_SURFACE)],
                ),
                padding=ft.padding.symmetric(horizontal=12, vertical=10),
                border_radius=8,
                gradient=ft.LinearGradient(colors=["#6366f1", "#8b5cf6"]),
                shadow=ft.BoxShadow(blur_radius=15, color="#6366f180"),
                on_click=on_click,
            )
        return ft.Container(
            content=ft.Row(
                spacing=10,
                controls=[ft.Text(icon, size=16), ft.Text(label, size=13, color=ft.Colors.ON_SURFACE_VARIANT)],
            ),
            padding=ft.padding.symmetric(horizontal=12, vertical=10),
            border_radius=8,
            on_click=on_click,
        )

    def build_main_panel(self):
        self.main_content = ft.Container(
            expand=True,
            content=self.build_goals_view(),
        )
        return ft.Column(
            spacing=0,
            expand=True,
            controls=[
                ft.Container(
                    padding=ft.Padding(left=12, top=8, right=0, bottom=4),
                    content=ft.Text("📋 Commander", size=20, weight=ft.FontWeight.BOLD, color="#22c55e"),
                ),
                self.main_content,
            ],
        )

    def switch_view(self, view: str):
        self.current_view = view
        if view == "goals":
            self.main_content.content = self.build_goals_view()
        elif view == "history":
            self.main_content.content = self.build_history_view()
        elif view == "statistics":
            self.main_content.content = self.build_statistics_view()

        self.page.clean()
        self.page.add(self.build_layout())
        self.page.update()

    def build_goals_view(self):
        return ft.Column(
            spacing=16,
            scroll=ft.ScrollMode.AUTO,
            controls=[
                self.build_goal_card(),
                self.build_execution_card(),
            ],
        )

    def build_history_view(self):
        history = self.history_manager.get_all()

        if not history:
            return self.build_glass_card(
                content=ft.Column(
                    controls=[
                        ft.Text("📜 History", size=16, weight=ft.FontWeight.W_600),
                        ft.Divider(height=1, color="#ffffff10"),
                        ft.Container(height=40),
                        ft.Text("No history yet", size=14, color=ft.Colors.ON_SURFACE_VARIANT),
                        ft.Text("Complete some goals to see them here", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                ),
            )

        history_items = []
        for item in history:
            status_color = "#22c55e" if item.status == "completed" else "#ef4444" if item.status == "failed" else "#f59e0b"
            history_items.append(
                ft.Container(
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Column(
                                spacing=4,
                                controls=[
                                    ft.Text(item.title, size=14, weight=ft.FontWeight.W_500),
                                    ft.Text(f"{item.provider} • {item.created_at}", size=11, color=ft.Colors.ON_SURFACE_VARIANT),
                                ],
                            ),
                            ft.Container(
                                content=ft.Text(item.status.upper(), size=10, color=status_color),
                                bgcolor=status_color + "20",
                                padding=ft.padding.symmetric(horizontal=8, vertical=4),
                                border_radius=4,
                            ),
                        ],
                    ),
                    padding=12,
                    border=ft.border.only(bottom=ft.BorderSide(1, "#ffffff10")),
                )
            )

        return self.build_glass_card(
            content=ft.Column(
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text("📜 History", size=16, weight=ft.FontWeight.W_600),
                            ft.TextButton("Clear All", on_click=self.clear_history),
                        ],
                    ),
                    ft.Divider(height=1, color="#ffffff10"),
                    ft.Column(controls=history_items, scroll=ft.ScrollMode.AUTO),
                ],
            ),
        )

    def build_statistics_view(self):
        history = self.history_manager.get_all()
        total = len(history)
        completed = sum(1 for h in history if h.status == "completed")
        failed = sum(1 for h in history if h.status == "failed")

        return self.build_glass_card(
            content=ft.Column(
                controls=[
                    ft.Text("📊 Statistics", size=16, weight=ft.FontWeight.W_600),
                    ft.Divider(height=1, color="#ffffff10"),
                    ft.Container(height=20),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_AROUND,
                        controls=[
                            self.build_stat_card("Total Goals", str(total), "#6366f1"),
                            self.build_stat_card("Completed", str(completed), "#22c55e"),
                            self.build_stat_card("Failed", str(failed), "#ef4444"),
                        ],
                    ),
                ],
            ),
        )

    def build_stat_card(self, label: str, value: str, color: str):
        return ft.Container(
            content=ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text(value, size=32, weight=ft.FontWeight.W_700, color=color),
                    ft.Text(label, size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                ],
            ),
            padding=20,
            border_radius=12,
            bgcolor=color + "10",
        )

    def build_goal_card(self):
        self.goal_input = ft.TextField(
            hint_text="What do you want to build?",
            border_color="#ffffff15",
            focused_border_color="#6366f1",
            bgcolor=ft.Colors.SURFACE_CONTAINER,
            border_radius=10,
            content_padding=ft.padding.symmetric(horizontal=16, vertical=12),
        )

        self.description_input = ft.TextField(
            hint_text="Describe your goal in detail...",
            border_color="#ffffff15",
            focused_border_color="#6366f1",
            bgcolor=ft.Colors.SURFACE_CONTAINER,
            border_radius=10,
            multiline=True,
            min_lines=3,
            max_lines=5,
            content_padding=ft.padding.symmetric(horizontal=16, vertical=12),
        )

        self.attached_files_row = ft.Row(spacing=8, controls=[], wrap=True)

        return self.build_glass_card(
            content=ft.Column(
                spacing=16,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text("🎯 New Goal", size=16, weight=ft.FontWeight.W_600),
                            ft.Container(
                                content=ft.Text("Ready", size=11, color="#22c55e"),
                                bgcolor="#1a2e1a",
                                border=ft.border.all(1, "#22c55e30"),
                                padding=ft.padding.symmetric(horizontal=10, vertical=4),
                                border_radius=20,
                            ),
                        ],
                    ),
                    ft.Divider(height=1, color="#ffffff10"),
                    ft.Column(
                        spacing=16,
                        controls=[
                            ft.Column(spacing=6, controls=[
                                ft.Text("Goal Title", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                                self.goal_input,
                            ]),
                            ft.Column(spacing=6, controls=[
                                ft.Text("Description", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                                self.description_input,
                            ]),
                            # Attachments section
                            ft.Column(spacing=6, controls=[
                                ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    controls=[
                                        ft.Text("📎 Attachments", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                                        ft.TextButton(
                                            content=ft.Row(spacing=4, controls=[
                                                ft.Icon(ft.Icons.ATTACH_FILE, size=14),
                                                ft.Text("Add File", size=12),
                                            ]),
                                            on_click=self.pick_and_attach_files,
                                        ),
                                    ],
                                ),
                                self.attached_files_row,
                            ]),
                            # Gemini Features
                            ft.Column(spacing=8, controls=[
                                ft.Text("🔧 Gemini Features", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                                ft.Row(
                                    spacing=16,
                                    controls=[
                                        ft.Row(spacing=8, controls=[
                                            ft.Switch(
                                                value=self.enable_code_execution,
                                                on_change=self.toggle_code_execution,
                                                active_color="#6366f1",
                                            ),
                                            ft.Text("Code Execution", size=12),
                                        ]),
                                        ft.Row(spacing=8, controls=[
                                            ft.Switch(
                                                value=self.enable_google_search,
                                                on_change=self.toggle_google_search,
                                                active_color="#6366f1",
                                            ),
                                            ft.Text("Google Search", size=12),
                                        ]),
                                    ],
                                ),
                            ]),
                            ft.Row(
                                alignment=ft.MainAxisAlignment.END,
                                controls=[
                                    ft.ElevatedButton(
                                        content=ft.Row(spacing=8, controls=[ft.Text("🚀"), ft.Text("Create Plan")]),
                                        bgcolor="#6366f1",
                                        color="white",
                                        style=ft.ButtonStyle(
                                            shape=ft.RoundedRectangleBorder(radius=10),
                                            padding=ft.padding.symmetric(horizontal=20, vertical=10),
                                        ),
                                        on_click=self.create_plan,
                                    ),
                                ],
                            ),
                        ],
                    ),
                ],
            ),
        )

    def update_attached_files_display(self):
        """Update the display of attached files."""
        if not self.attached_files_row:
            return

        self.attached_files_row.controls.clear()
        for i, file_path in enumerate(self.attached_files):
            file_name = Path(file_path).name
            self.attached_files_row.controls.append(
                ft.Container(
                    content=ft.Row(
                        spacing=4,
                        controls=[
                            ft.Text(file_name[:20] + "..." if len(file_name) > 20 else file_name, size=11),
                            ft.IconButton(
                                icon=ft.Icons.CLOSE,
                                icon_size=12,
                                on_click=lambda e, idx=i: self.remove_attached_file(idx),
                            ),
                        ],
                    ),
                    bgcolor=ft.Colors.SURFACE_CONTAINER,
                    padding=ft.padding.symmetric(horizontal=8, vertical=4),
                    border_radius=4,
                )
            )
        self.page.update()

    def remove_attached_file(self, index: int):
        """Remove an attached file by index."""
        if 0 <= index < len(self.attached_files):
            removed = self.attached_files.pop(index)
            self.add_output(f"Removed: {Path(removed).name}", "info")
            self.update_attached_files_display()

    def toggle_code_execution(self, e):
        """Toggle code execution feature."""
        self.enable_code_execution = e.control.value
        if self.planning_service and hasattr(self.planning_service, '_provider'):
            provider = self.planning_service._provider
            if hasattr(provider, 'set_code_execution'):
                provider.set_code_execution(self.enable_code_execution)
        self.add_output(f"Code Execution: {'enabled' if self.enable_code_execution else 'disabled'}", "info")

    def toggle_google_search(self, e):
        """Toggle Google Search feature."""
        self.enable_google_search = e.control.value
        if self.planning_service and hasattr(self.planning_service, '_provider'):
            provider = self.planning_service._provider
            if hasattr(provider, 'set_google_search'):
                provider.set_google_search(self.enable_google_search)
        self.add_output(f"Google Search: {'enabled' if self.enable_google_search else 'disabled'}", "info")

    def build_execution_card(self):
        self.phases_column = ft.Column(spacing=8, controls=[])
        self.progress_text = ft.Text("No plan yet", size=13, color=ft.Colors.ON_SURFACE_VARIANT)
        self.progress_percent = ft.Text("0%", size=13, color="#6366f1", weight=ft.FontWeight.W_600)
        self.progress_bar = ft.Container(
            width=0,
            gradient=ft.LinearGradient(colors=["#6366f1", "#8b5cf6"]),
            border_radius=3,
        )

        return self.build_glass_card(
            content=ft.Column(
                spacing=16,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text("📊 Execution Progress", size=16, weight=ft.FontWeight.W_600),
                            ft.Row(spacing=12, controls=[self.progress_text, self.progress_percent]),
                        ],
                    ),
                    ft.Divider(height=1, color="#ffffff10"),
                    ft.Container(
                        height=6,
                        border_radius=3,
                        bgcolor=ft.Colors.SURFACE_CONTAINER,
                        content=self.progress_bar,
                    ),
                    self.phases_column,
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            # Left: Stop & Resume
                            ft.Row(spacing=8, controls=[
                                ft.OutlinedButton(
                                    content=ft.Row(spacing=6, controls=[
                                        ft.Icon(ft.Icons.STOP_CIRCLE, size=18, color="#ff6b6b"),
                                        ft.Text("Stop", color="#ff6b6b", weight=ft.FontWeight.BOLD, size=13),
                                    ]),
                                    style=ft.ButtonStyle(
                                        side=ft.BorderSide(2, "#ff6b6b60"),
                                        shape=ft.RoundedRectangleBorder(radius=10),
                                        bgcolor="#ff6b6b15",
                                    ),
                                    on_click=self.stop_all,
                                ),
                                ft.OutlinedButton(
                                    content=ft.Row(spacing=6, controls=[
                                        ft.Icon(ft.Icons.PLAY_CIRCLE, size=18, color="#f59e0b"),
                                        ft.Text("Resume", color="#f59e0b", weight=ft.FontWeight.BOLD, size=13),
                                    ]),
                                    style=ft.ButtonStyle(
                                        side=ft.BorderSide(2, "#f59e0b60"),
                                        shape=ft.RoundedRectangleBorder(radius=10),
                                        bgcolor="#f59e0b15",
                                    ),
                                    on_click=self.resume_execution,
                                ),
                            ]),
                            # Right: Execute, Approve, Cancel
                            ft.Row(spacing=8, controls=[
                                ft.OutlinedButton(
                                    content=ft.Text("▶ Execute", color="#6366f1"),
                                    style=ft.ButtonStyle(
                                        side=ft.BorderSide(1, "#6366f130"),
                                        shape=ft.RoundedRectangleBorder(radius=10),
                                        bgcolor="#6366f120",
                                    ),
                                    on_click=self.execute_plan,
                                ),
                                ft.OutlinedButton(
                                    content=ft.Text("✓ Approve", color="#22c55e"),
                                    style=ft.ButtonStyle(
                                        side=ft.BorderSide(1, "#22c55e30"),
                                        shape=ft.RoundedRectangleBorder(radius=10),
                                        bgcolor="#1a2e1a",
                                    ),
                                    on_click=self.approve_plan,
                                ),
                                ft.OutlinedButton(
                                    content=ft.Text("✕ Cancel", color="#ef4444"),
                                    style=ft.ButtonStyle(
                                        side=ft.BorderSide(1, "#ef444430"),
                                        shape=ft.RoundedRectangleBorder(radius=10),
                                        bgcolor="#2e1a1a",
                                    ),
                                    on_click=self.cancel_plan,
                                ),
                            ]),
                        ],
                    ),
                ],
            ),
        )

    def build_phase_item(self, phase: PlanPhase, index: int, total: int):
        if phase.status == PhaseStatus.COMPLETED:
            icon = ft.Text("✓", color="#22c55e")
            bg_color = "#1a2e1a"
            border_color = "#22c55e20"
        elif phase.status == PhaseStatus.IN_PROGRESS:
            icon = ft.ProgressRing(width=14, height=14, stroke_width=2, color="#6366f1")
            bg_color = "#1a1a2e"
            border_color = "#6366f130"
        else:
            icon = ft.Text("○", color=ft.Colors.ON_SURFACE_VARIANT)
            bg_color = ft.Colors.SURFACE_CONTAINER
            border_color = "#ffffff10"

        steps_widgets = []
        for step in phase.steps:
            step_icon = "✓" if step.status == StepStatus.COMPLETED else "○"
            step_color = "#22c55e" if step.status == StepStatus.COMPLETED else ft.Colors.ON_SURFACE_VARIANT
            steps_widgets.append(
                ft.Row(spacing=8, controls=[
                    ft.Text(step_icon, color=step_color, size=12),
                    ft.Text(step.name, size=13, color=ft.Colors.ON_SURFACE_VARIANT),
                ])
            )

        content = [
            ft.Row(spacing=10, controls=[
                icon,
                ft.Text(f"Phase {index + 1}: {phase.name}", size=14, weight=ft.FontWeight.W_500),
            ]),
        ]

        if steps_widgets:
            content.append(
                ft.Container(
                    margin=ft.margin.only(left=24, top=12),
                    content=ft.Column(spacing=6, controls=steps_widgets),
                )
            )

        return ft.Container(
            content=ft.Column(controls=content),
            padding=ft.padding.symmetric(horizontal=16, vertical=12),
            border_radius=10,
            bgcolor=bg_color,
            border=ft.border.all(1, border_color),
        )

    def build_claude_panel(self):
        """Right panel - Claude execution output (Developer)."""
        self.claude_output_column = ft.Column(spacing=0, scroll=ft.ScrollMode.AUTO, auto_scroll=True, controls=[])

        return ft.Container(
            width=320,
            content=self.build_glass_card(
                content=ft.Column(
                    spacing=0,
                    controls=[
                        ft.Text("🛠 Developer", size=20, weight=ft.FontWeight.BOLD, color="#f59e0b"),
                        ft.Container(height=4),
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text("🤖 Claude Output", size=14, weight=ft.FontWeight.W_500, color=ft.Colors.ON_SURFACE_VARIANT),
                                ft.Row(
                                    spacing=4,
                                    controls=[
                                        ft.IconButton(icon=ft.Icons.COPY, icon_size=16,
                                                     icon_color=ft.Colors.ON_SURFACE_VARIANT,
                                                     on_click=self.copy_claude_output),
                                        ft.IconButton(icon=ft.Icons.DELETE, icon_size=16,
                                                     icon_color=ft.Colors.ON_SURFACE_VARIANT,
                                                     on_click=self.clear_claude_output),
                                    ],
                                ),
                            ],
                        ),
                        ft.Divider(height=1, color="#ffffff10"),
                        ft.Container(expand=True, content=self.claude_output_column),
                    ],
                    expand=True,
                ),
                expand=True,
            ),
        )

    def build_gemini_panel(self):
        """Right panel - Planning provider output (dynamically named)."""
        self.gemini_output_column = ft.Column(spacing=0, scroll=ft.ScrollMode.AUTO, auto_scroll=True, controls=[])

        # Get current provider info for panel title
        provider = next((p for p in self.providers if p.id == self.current_provider), self.providers[0])
        panel_title = f"{provider.icon} {provider.name} Output"

        return ft.Container(
            width=320,
            content=self.build_glass_card(
                content=ft.Column(
                    spacing=0,
                    controls=[
                        ft.Text("🔍 Auditor", size=20, weight=ft.FontWeight.BOLD, color="#6366f1"),
                        ft.Container(height=4),
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text(panel_title, size=14, weight=ft.FontWeight.W_500, color=ft.Colors.ON_SURFACE_VARIANT),
                                ft.Row(
                                    spacing=4,
                                    controls=[
                                        ft.IconButton(icon=ft.Icons.COPY, icon_size=16,
                                                     icon_color=ft.Colors.ON_SURFACE_VARIANT,
                                                     on_click=self.copy_gemini_output),
                                        ft.IconButton(icon=ft.Icons.DELETE, icon_size=16,
                                                     icon_color=ft.Colors.ON_SURFACE_VARIANT,
                                                     on_click=self.clear_gemini_output),
                                    ],
                                ),
                            ],
                        ),
                        ft.Divider(height=1, color="#ffffff10"),
                        ft.Container(expand=True, content=self.gemini_output_column),
                    ],
                    expand=True,
                ),
                expand=True,
            ),
        )

    def build_output_line(self, output: OutputLine):
        colors = {
            "success": "#22c55e",
            "error": "#ef4444",
            "typing": "#6366f1",
            "claude": "#f59e0b",
            "info": ft.Colors.ON_SURFACE,
        }
        return ft.Container(
            content=ft.Row(
                spacing=12,
                controls=[
                    ft.Text(output.time, size=11, color=ft.Colors.ON_SURFACE_VARIANT, font_family="monospace"),
                    ft.Text(output.message, size=12, color=colors.get(output.type, ft.Colors.ON_SURFACE),
                           selectable=True, expand=True),
                ],
            ),
            padding=ft.padding.symmetric(vertical=4),
            border=ft.border.only(bottom=ft.BorderSide(1, "#ffffff08")),
        )

    def build_statusbar(self):
        provider = next((p for p in self.providers if p.id == self.current_provider), self.providers[0])
        is_dark = self.page and self.page.theme_mode == ft.ThemeMode.DARK
        wd = self.settings.get('working_directory', '~')
        return ft.Container(
            height=32,
            bgcolor="#12121a" if is_dark else "#e8e8f0",
            border=ft.border.only(top=ft.BorderSide(1, "#ffffff15")),
            padding=ft.Padding(left=16, right=16, top=4, bottom=4),
            content=ft.Row(
                spacing=20,
                controls=[
                    ft.Row(spacing=6, controls=[
                        ft.Container(width=6, height=6,
                                    bgcolor="#22c55e" if provider.status != "unavailable" else "#ef4444",
                                    border_radius=3),
                        ft.Text(provider.name, size=11, color=ft.Colors.ON_SURFACE_VARIANT),
                    ]),
                    ft.Row(spacing=6, controls=[
                        ft.Container(width=6, height=6, bgcolor="#22c55e", border_radius=3),
                        ft.Text("Claude Ready", size=11, color=ft.Colors.ON_SURFACE_VARIANT),
                    ]),
                    ft.Row(spacing=6, expand=True, alignment=ft.MainAxisAlignment.END, controls=[
                        ft.Icon(ft.Icons.FOLDER_OPEN, size=14, color=ft.Colors.ON_SURFACE_VARIANT),
                        ft.Text(wd, size=12, color=ft.Colors.ON_SURFACE_VARIANT,
                                weight=ft.FontWeight.W_500, selectable=True),
                    ]),
                ],
            ),
        )

    def build_glass_card(self, content, expand=False):
        is_dark = self.page and self.page.theme_mode == ft.ThemeMode.DARK
        return ft.Container(
            content=content,
            padding=16,
            border_radius=16,
            bgcolor="#1e1e2e" if is_dark else "#ffffff",
            border=ft.border.all(1, "#ffffff10" if is_dark else "#00000010"),
            expand=expand,
        )

    def toggle_theme(self, e=None):
        if self.page:
            if self.page.theme_mode == ft.ThemeMode.DARK:
                self.page.theme_mode = ft.ThemeMode.LIGHT
                self.page.bgcolor = "#f0f0f5"
                self.settings.set("theme", "light")
            else:
                self.page.theme_mode = ft.ThemeMode.DARK
                self.page.bgcolor = "#0a0a0f"
                self.settings.set("theme", "dark")
            self.page.clean()
            self.page.add(self.build_layout())
            self.page.update()

    def show_provider_modal(self, e=None):
        def close_modal(e):
            dialog.open = False
            self.page.update()

        def select_provider(provider_id):
            def handler(e):
                self.current_provider = provider_id
                self.settings.set("provider", provider_id)
                self._init_services()
                self.add_output(f"Switched to {provider_id}", "success")
                dialog.open = False
                self.page.clean()
                self.page.add(self.build_layout())
                self.page.update()
            return handler

        provider_options = []
        for p in self.providers:
            is_selected = p.id == self.current_provider
            status_color = "#22c55e" if p.status == "connected" else "#f59e0b" if p.status == "available" else "#ef4444"
            status_text = "● Connected" if p.status == "connected" else "○ Available" if p.status == "available" else "✕ API Key Required"

            provider_options.append(
                ft.Container(
                    content=ft.Row(
                        spacing=12,
                        controls=[
                            ft.Text(p.icon, size=24),
                            ft.Column(
                                spacing=2,
                                controls=[
                                    ft.Text(p.name, size=14, weight=ft.FontWeight.W_500),
                                    ft.Text(status_text, size=12, color=status_color),
                                ],
                                expand=True,
                            ),
                            ft.Text("✓", color="#6366f1") if is_selected else ft.Container(),
                        ],
                    ),
                    padding=ft.padding.symmetric(horizontal=16, vertical=12),
                    border_radius=10,
                    bgcolor=ft.Colors.SURFACE_CONTAINER if is_selected else ft.Colors.SURFACE,
                    border=ft.border.all(1, "#6366f1" if is_selected else "#ffffff15"),
                    on_click=select_provider(p.id) if p.status != "unavailable" else None,
                    disabled=p.status == "unavailable",
                    opacity=0.5 if p.status == "unavailable" else 1,
                )
            )

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("🔄 Select AI Provider"),
            content=ft.Column(spacing=8, controls=provider_options, tight=True),
            actions=[ft.TextButton("Close", on_click=close_modal)],
        )

        self.page.overlay.append(dialog)
        dialog.open = True
        self.page.update()

    def show_settings_modal(self, e=None):
        dir_input = ft.TextField(
            value=self.settings.get("working_directory", str(Path.home())),
            label="Working Directory",
            border_radius=10,
        )

        def save_settings(e):
            self.settings.set("working_directory", dir_input.value)
            if self.claude_service:
                self.claude_service.set_working_directory(dir_input.value)
            self.add_output(f"Working directory set to: {dir_input.value}", "success")
            dialog.open = False
            self.page.clean()
            self.page.add(self.build_layout())
            self.page.update()

        def close_modal(e):
            dialog.open = False
            self.page.update()

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("⚙️ Settings"),
            content=ft.Column(
                spacing=16,
                controls=[
                    dir_input,
                    ft.Text("This is the directory where Claude will execute commands.",
                           size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                ],
                tight=True,
                width=400,
            ),
            actions=[
                ft.TextButton("Cancel", on_click=close_modal),
                ft.ElevatedButton("Save", on_click=save_settings, bgcolor="#6366f1", color="white"),
            ],
        )

        self.page.overlay.append(dialog)
        dialog.open = True
        self.page.update()

    async def create_plan_async(self, goal_title: str, description: str):
        """Async function to create plan with streaming."""
        if not self.planning_service:
            self.add_output("Planning service not initialized!", "error")
            return

        self.is_planning = True
        self._cancel_requested = False
        self.add_output(f"Creating plan: {goal_title}", "info")
        self.add_output(f"Using {self.current_provider}...", "typing")

        # Show enabled features
        features = []
        if self.enable_code_execution:
            features.append("Code Execution")
        if self.enable_google_search:
            features.append("Google Search")
        if self.attached_files:
            features.append(f"{len(self.attached_files)} file(s)")
        if features:
            self.add_output(f"Features: {', '.join(features)}", "info")

        # Attach files to provider
        if self.planning_service and hasattr(self.planning_service, '_provider'):
            provider = self.planning_service._provider
            if hasattr(provider, 'attach_file'):
                for file_path in self.attached_files:
                    provider.attach_file(file_path)
                    self.add_output(f"📎 Sending: {Path(file_path).name}", "typing")

        self.current_goal = ProjectGoal(title=goal_title, description=description)

        try:
            full_response = ""
            async for chunk in self.planning_service.create_plan_stream(self.current_goal, ""):
                if self._cancel_requested:
                    self.add_output("⏹ Planning stopped by user", "error")
                    return
                full_response += chunk
                if len(full_response) % 200 == 0:
                    self.add_output(f"Generating... ({len(full_response)} chars)", "typing")

            self.add_output("Plan received!", "success")

            plan = self.planning_service._parse_plan(full_response)
            if plan:
                self.current_plan = plan
                self.current_goal.plan = plan
                self.update_phases_display()
                self.add_output(f"Plan created with {len(plan.phases)} phases", "success")
            else:
                self.add_output("Failed to parse plan", "error")
                self.add_output(full_response[:300] + "...", "info")

        except Exception as e:
            self.add_output(f"Error: {str(e)}", "error")
        finally:
            self.is_planning = False
            # Clear attached files after use
            self.attached_files.clear()
            self.update_attached_files_display()

    def create_plan(self, e):
        if self.is_planning:
            self.add_output("Already planning...", "error")
            return

        goal_title = self.goal_input.value if self.goal_input else ""
        description = self.description_input.value if self.description_input else ""

        if not goal_title:
            self.add_output("Please enter a goal title", "error")
            return

        self.page.run_task(self.create_plan_async, goal_title, description)

    def update_phases_display(self):
        if not self.current_plan or not self.phases_column:
            return

        self.phases_column.controls.clear()

        total = len(self.current_plan.phases)
        for i, phase in enumerate(self.current_plan.phases):
            if i == 0:
                phase.status = PhaseStatus.IN_PROGRESS
            self.phases_column.controls.append(self.build_phase_item(phase, i, total))

        if self.progress_text:
            self.progress_text.value = f"Phase 1 of {total}"
        if self.progress_percent:
            self.progress_percent.value = f"{int(100/total) if total > 0 else 0}%"
        if self.progress_bar:
            self.progress_bar.width = 50

        self.page.update()

    async def execute_plan_async(self):
        """Execute the plan using Claude."""
        if not self.current_plan or not self.claude_service:
            self.add_output("No plan or Claude service!", "error")
            return

        self.is_executing = True
        self._cancel_requested = False
        self.add_output("Starting execution with Claude...", "claude")

        try:
            total_phases = len(self.current_plan.phases)
            for phase_idx, phase in enumerate(self.current_plan.phases):
                if self._cancel_requested:
                    self.add_output("⏹ Execution stopped by user", "error")
                    return

                phase.status = PhaseStatus.IN_PROGRESS
                self.update_phases_display()
                self.add_output(f"▶ Phase {phase_idx + 1}: {phase.name}", "claude")

                for step in phase.steps:
                    if self._cancel_requested:
                        self.add_output("⏹ Execution stopped by user", "error")
                        return

                    step.status = StepStatus.RUNNING
                    self.add_output(f"  • {step.name}", "info")

                    instruction = step.instruction or step.description or step.name

                    try:
                        async for chunk in self.claude_service.execute_stream(instruction):
                            if self._cancel_requested:
                                await self.claude_service.cancel()
                                self.add_output("⏹ Claude stopped mid-step", "error")
                                return
                            # Show Claude output in real-time
                            for line in chunk.split('\n'):
                                if line.strip():
                                    self.add_output(f"    {line[:80]}", "claude")

                        step.status = StepStatus.COMPLETED
                        self.add_output(f"  ✓ {step.name} completed", "success")
                    except Exception as e:
                        step.status = StepStatus.FAILED
                        self.add_output(f"  ✗ {step.name} failed: {e}", "error")

                phase.status = PhaseStatus.COMPLETED

                # Update progress
                progress = int(((phase_idx + 1) / total_phases) * 100)
                if self.progress_text:
                    self.progress_text.value = f"Phase {phase_idx + 1} of {total_phases}"
                if self.progress_percent:
                    self.progress_percent.value = f"{progress}%"
                if self.progress_bar:
                    self.progress_bar.width = progress * 5

                self.update_phases_display()

            self.add_output("✓ All phases completed!", "success")

            # Save to history
            self.history_manager.add(HistoryItem(
                id=self.current_goal.id if self.current_goal else "",
                title=self.current_goal.title if self.current_goal else "",
                description=self.current_goal.description if self.current_goal else "",
                provider=self.current_provider,
                status="completed",
                created_at=datetime.now().strftime("%Y-%m-%d %H:%M"),
                plan_summary=self.current_plan.summary if self.current_plan else "",
            ))

        except Exception as e:
            self.add_output(f"Execution error: {e}", "error")
            if self.current_goal:
                self.history_manager.add(HistoryItem(
                    id=self.current_goal.id,
                    title=self.current_goal.title,
                    description=self.current_goal.description,
                    provider=self.current_provider,
                    status="failed",
                    created_at=datetime.now().strftime("%Y-%m-%d %H:%M"),
                ))
        finally:
            self.is_executing = False

    def execute_plan(self, e):
        if not self.current_plan:
            self.add_output("No plan to execute. Create a plan first.", "error")
            return
        if self.is_executing:
            self.add_output("Already executing...", "error")
            return
        if not self.current_plan.approved:
            self.add_output("Please approve the plan first.", "error")
            return

        self.page.run_task(self.execute_plan_async)

    def approve_plan(self, e):
        if self.current_plan:
            self.current_plan.approved = True
            self.add_output("Plan approved! Click 'Execute' to start.", "success")
        else:
            self.add_output("No plan to approve", "error")

    def stop_all(self, e):
        """Stop both planning and Claude execution immediately."""
        self._cancel_requested = True
        stopped = []

        # Stop Claude execution
        if self.is_executing and self.claude_service:
            self.page.run_task(self.claude_service.cancel)
            self.is_executing = False
            stopped.append("Claude execution")

        # Stop planning
        if self.is_planning:
            self.is_planning = False
            stopped.append("Planning")

        if stopped:
            self.add_output(f"⏹ Stopped: {', '.join(stopped)}", "error")
        else:
            self.add_output("⏹ Nothing is running", "info")
        self.page.update()

    def resume_execution(self, e):
        """Resume execution from the last incomplete phase/step."""
        if not self.current_plan:
            self.add_output("No plan to resume", "error")
            return
        if self.is_executing:
            self.add_output("Already executing...", "error")
            return
        if not self.current_plan.approved:
            self.add_output("Please approve the plan first", "error")
            return

        # Find first incomplete phase
        has_incomplete = False
        for phase in self.current_plan.phases:
            if phase.status != PhaseStatus.COMPLETED:
                has_incomplete = True
                break

        if not has_incomplete:
            self.add_output("All phases already completed", "info")
            return

        self.add_output("▶ Resuming execution...", "info")
        self.page.run_task(self.resume_plan_async)

    async def resume_plan_async(self):
        """Resume execution from the last stopped point."""
        if not self.current_plan or not self.claude_service:
            return

        self.is_executing = True
        self._cancel_requested = False

        try:
            total_phases = len(self.current_plan.phases)
            for phase_idx, phase in enumerate(self.current_plan.phases):
                # Skip completed phases
                if phase.status == PhaseStatus.COMPLETED:
                    continue

                if self._cancel_requested:
                    self.add_output("⏹ Execution stopped by user", "error")
                    return

                phase.status = PhaseStatus.IN_PROGRESS
                self.update_phases_display()
                self.add_output(f"▶ Phase {phase_idx + 1}: {phase.name}", "claude")

                for step in phase.steps:
                    # Skip completed steps
                    if step.status == StepStatus.COMPLETED:
                        continue

                    if self._cancel_requested:
                        self.add_output("⏹ Execution stopped by user", "error")
                        return

                    step.status = StepStatus.RUNNING
                    self.add_output(f"  • {step.name}", "info")

                    instruction = step.instruction or step.description or step.name

                    try:
                        async for chunk in self.claude_service.execute_stream(instruction):
                            if self._cancel_requested:
                                await self.claude_service.cancel()
                                self.add_output("⏹ Claude stopped mid-step", "error")
                                return
                            for line in chunk.split('\n'):
                                if line.strip():
                                    self.add_output(f"    {line[:80]}", "claude")

                        step.status = StepStatus.COMPLETED
                        self.add_output(f"  ✓ {step.name} completed", "success")
                    except Exception as e:
                        step.status = StepStatus.FAILED
                        self.add_output(f"  ✗ {step.name} failed: {e}", "error")

                phase.status = PhaseStatus.COMPLETED

                progress = int(((phase_idx + 1) / total_phases) * 100)
                if self.progress_text:
                    self.progress_text.value = f"Phase {phase_idx + 1} of {total_phases}"
                if self.progress_percent:
                    self.progress_percent.value = f"{progress}%"
                if self.progress_bar:
                    self.progress_bar.width = progress * 5

                self.update_phases_display()

            self.add_output("✓ All phases completed!", "success")

        except Exception as e:
            self.add_output(f"Execution error: {e}", "error")
        finally:
            self.is_executing = False

    def cancel_plan(self, e):
        if self.is_executing and self.claude_service:
            self.page.run_task(self.claude_service.cancel)
            self.add_output("Cancelling execution...", "info")

        if self.current_goal:
            self.history_manager.add(HistoryItem(
                id=self.current_goal.id,
                title=self.current_goal.title,
                description=self.current_goal.description,
                provider=self.current_provider,
                status="cancelled",
                created_at=datetime.now().strftime("%Y-%m-%d %H:%M"),
            ))

        self.current_plan = None
        self.current_goal = None
        if self.phases_column:
            self.phases_column.controls.clear()
        if self.progress_text:
            self.progress_text.value = "No plan yet"
        if self.progress_percent:
            self.progress_percent.value = "0%"
        if self.progress_bar:
            self.progress_bar.width = 0
        self.add_output("Plan cancelled", "info")
        self.page.update()

    def clear_history(self, e):
        self.history_manager.clear()
        self.add_output("History cleared", "info")
        self.switch_view("history")

    def copy_claude_output(self, e):
        claude_outputs = [o for o in self.outputs if o.type == "claude"]
        output_text = "\n".join([f"[{o.time}] {o.message}" for o in claude_outputs])
        self.page.set_clipboard(output_text)
        self.add_output("Claude output copied", "success")

    def clear_claude_output(self, e):
        self.outputs = [o for o in self.outputs if o.type != "claude"]
        if self.claude_output_column:
            self.claude_output_column.controls.clear()
            self.claude_output_column.update()

    def copy_gemini_output(self, e):
        gemini_outputs = [o for o in self.outputs if o.type != "claude"]
        output_text = "\n".join([f"[{o.time}] {o.message}" for o in gemini_outputs])
        self.page.set_clipboard(output_text)
        self.add_output("Gemini output copied", "success")

    def clear_gemini_output(self, e):
        self.outputs = [o for o in self.outputs if o.type == "claude"]
        if self.gemini_output_column:
            self.gemini_output_column.controls.clear()
            self.gemini_output_column.update()


def main():
    import argparse
    parser = argparse.ArgumentParser(description="AgentJJ - AI Orchestrator")
    parser.add_argument("--mode", choices=["web", "desktop"], default="web",
                        help="Run mode: 'web' (browser) or 'desktop' (X11 standalone)")
    parser.add_argument("--port", type=int, default=8888,
                        help="Port for web mode (default: 8888)")
    parser.add_argument("--host", default="127.0.0.1",
                        help="Host for web mode (default: 127.0.0.1)")
    args = parser.parse_args()

    app = AgentJJApp()

    if args.mode == "desktop":
        print("Starting AgentJJ in Desktop mode (X11)...")
        ft.run(app.main, view=ft.AppView.FLET_APP)
    else:
        print(f"Starting AgentJJ in Web mode at http://{args.host}:{args.port}/")
        ft.run(app.main, view=ft.AppView.WEB_BROWSER, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
