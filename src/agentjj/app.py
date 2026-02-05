"""Main Textual application for AgentJJ with all fancy features."""

import pyperclip
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, Center
from textual.widgets import Static

from .config import Config, FileRequestMode
from .models.messages import Message, MessageRole, ExecutionLog
from .services.claude_service import ClaudeService
from .services.gemini_service import GeminiService
from .services.session_service import SessionService
from .services.file_service import FileService
from .services.git_service import GitService
from .widgets.claude_panel import ClaudePanel
from .widgets.gemini_panel import GeminiPanel
from .widgets.instruction_panel import InstructionPanel
from .widgets.settings_modal import SettingsModal
from .widgets.session_modal import SessionModal
from .widgets.file_browser_modal import FileBrowserModal
from .widgets.status_bar import StatusBar
from .widgets.command_palette import CommandPalette, Command
from .widgets.theme_modal import ThemeModal
from .widgets.stats_modal import StatsModal
from .widgets.template_modal import TemplateModal
from .widgets.bookmark_modal import BookmarkModal
from .widgets.history_search_modal import HistorySearchModal
from .widgets.git_modal import GitModal
from .widgets.file_confirm_modal import FileConfirmModal
from .widgets.diff_modal import DiffModal
from .widgets.chain_modal import ChainModal, ChainProgressModal
from .widgets.image_modal import ImageModal
from .widgets.preset_modal import PresetModal
from .widgets.ssh_modal import SSHModal
from .widgets.voice_button import VoiceButton
from .themes import get_theme_css, THEMES
from .banner import get_splash_content
from .stats import StatsManager
from .templates import TemplateManager
from .bookmarks import BookmarkManager
from .sounds import SoundManager, SoundType, get_sound_manager
from .token_counter import TokenCounter, get_token_counter
from .cost_tracker import CostTracker, get_cost_tracker
from .auto_retry import async_retry, RetryConfig, RetryableOperation
from .prompt_chain import PromptChain, ChainStep, get_chain_manager
from .project_presets import PresetManager, ProjectPreset, get_preset_manager
from .image_support import ImageProcessor, get_image_processor
from .diff_viewer import DiffViewer, get_diff_viewer
from .voice_input import VoiceInputManager, VoiceInputState, get_voice_manager
from .plugin_system import PluginManager, PluginHook, get_plugin_manager
from .ssh_remote import SSHManager, SSHConfig, get_ssh_manager
from .panel_layout import LayoutManager, SplitDirection, PanelId, get_layout_manager
from .vim_mode import VimMode, VimKeyHandler


class SplashScreen(Static):
    """Splash screen with ASCII art banner."""

    DEFAULT_CSS = """
    SplashScreen {
        width: 100%;
        height: 100%;
        content-align: center middle;
        text-align: center;
    }
    """

    def __init__(self):
        super().__init__(get_splash_content())


class AgentJJApp(App):
    """Main AgentJJ TUI application with all fancy features."""

    CSS = """
    Screen {
        layout: grid;
        grid-size: 1;
        grid-rows: 1fr auto;
    }

    #splash-container {
        width: 100%;
        height: 100%;
        align: center middle;
    }

    Horizontal#main-container {
        height: 100%;
    }

    Horizontal#main-container > ClaudePanel {
        width: 2fr;
    }

    Horizontal#main-container > InstructionPanel {
        width: 2fr;
    }

    Horizontal#main-container > GeminiPanel {
        width: 2fr;
    }
    """

    BINDINGS = [
        Binding("ctrl+q", "quit", "종료", show=True),
        Binding("ctrl+c", "cancel", "취소", show=True),
        Binding("ctrl+p", "open_command_palette", "명령 팔레트", show=True),
        Binding("ctrl+s", "open_settings", "설정", show=True),
        Binding("ctrl+n", "new_session", "새 세션", show=True),
        Binding("ctrl+o", "open_sessions", "세션 관리", show=True),
        Binding("ctrl+l", "clear_chat", "대화 초기화", show=False),
        Binding("ctrl+e", "export_log", "로그 저장", show=False),
        Binding("ctrl+y", "copy_last_output", "결과 복사", show=False),
        Binding("ctrl+f", "open_file_browser", "파일 탐색", show=False),
        Binding("ctrl+d", "send_directory_context", "디렉토리 정보 전송", show=False),
        Binding("ctrl+t", "open_templates", "템플릿", show=False),
        Binding("ctrl+b", "add_bookmark", "북마크", show=False),
        Binding("ctrl+g", "open_git", "Git", show=False),
        Binding("f1", "show_help", "도움말", show=True),
        Binding("y", "submit_instruction", "지시서 실행", show=False),
        Binding("e", "toggle_edit", "편집 모드", show=False),
        Binding("n", "reject_instruction", "지시서 거부", show=False),
        # New advanced features
        Binding("ctrl+i", "open_image", "이미지 첨부", show=False),
        Binding("ctrl+k", "open_chain", "프롬프트 체인", show=False),
        Binding("ctrl+r", "open_presets", "프로젝트 프리셋", show=False),
        Binding("ctrl+u", "open_ssh", "SSH 연결", show=False),
        Binding("f2", "toggle_layout", "레이아웃 전환", show=False),
        Binding("f3", "expand_left", "왼쪽 패널 확대", show=False),
        Binding("f4", "expand_right", "오른쪽 패널 확대", show=False),
        Binding("f5", "open_diff", "Diff 보기", show=False),
        Binding("f6", "toggle_vim_mode", "Vim 모드", show=False),
        Binding("f7", "open_usage_stats", "사용량 통계", show=False),
        Binding("f8", "toggle_sound", "소리 알림", show=False),
    ]

    TITLE = "AgentJJ - Gemini + Claude-code"

    def __init__(self, config: Config):
        """Initialize the application."""
        super().__init__()
        self.config = config
        self.gemini_service = GeminiService(config.gemini_api_key, config.gemini_model)
        self.claude_service = ClaudeService(config.claude_command, config.working_directory)
        self.session_service = SessionService(config)
        self.file_service = FileService(config.working_directory)
        self.git_service = GitService(config.working_directory)

        # New fancy services
        self.stats_manager = StatsManager(config.data_dir)
        self.template_manager = TemplateManager(config.data_dir)
        self.bookmark_manager = BookmarkManager(config.data_dir)

        # Advanced feature services
        self.sound_manager = get_sound_manager()
        self.token_counter = get_token_counter()
        self.cost_tracker = get_cost_tracker()
        self.chain_manager = get_chain_manager()
        self.preset_manager = get_preset_manager()
        self.image_processor = get_image_processor()
        self.diff_viewer = get_diff_viewer()
        self.voice_manager = get_voice_manager()
        self.plugin_manager = get_plugin_manager()
        self.ssh_manager = get_ssh_manager()
        self.layout_manager = get_layout_manager()

        # Vim mode
        self.vim_handler = VimKeyHandler(
            on_mode_change=self._on_vim_mode_change
        )
        self.vim_mode_enabled = False

        # Sound notifications enabled
        self.sound_enabled = True

        # Current theme name
        self._theme_name = "default"

        # File request mode
        self.file_request_mode = config.file_request_mode

        # Create initial session
        self.current_session = self.session_service.create_session()
        self._current_instruction: str | None = None
        self._last_claude_output: str = ""

        # Splash screen state
        self._show_splash = True

        # Konami code state for easter egg
        self._konami_sequence = []
        self._konami_code = ["up", "up", "down", "down", "left", "right", "left", "right", "b", "a"]

        # Set up layout manager callback
        self.layout_manager.on_layout_change = self._on_layout_change

    def compose(self) -> ComposeResult:
        """Compose the application layout."""
        if self._show_splash:
            with Center(id="splash-container"):
                yield SplashScreen()
            yield StatusBar()
        else:
            with Horizontal(id="main-container"):
                yield ClaudePanel()
                yield InstructionPanel()
                yield GeminiPanel()
            yield StatusBar()

    def on_mount(self) -> None:
        """Set up initial state after mounting."""
        # Apply theme
        self._apply_theme(self._theme_name)

        # Record app start in stats
        self.stats_manager.record_session_start()

        if self._show_splash:
            # Show splash for 2 seconds then switch to main UI
            self.set_timer(2.0, self._hide_splash)
            self.status_bar.set_status("Loading... Press any key to skip")
        else:
            self._setup_main_ui()

    def _hide_splash(self) -> None:
        """Hide splash and show main UI."""
        if self._show_splash:
            self._show_splash = False
            self.refresh(recompose=True)

    def _setup_main_ui(self) -> None:
        """Set up the main UI after splash."""
        self.status_bar.set_model_info(self.gemini_service.model_id)
        self.status_bar.set_workdir_info(self.claude_service.working_directory or ".")
        self.status_bar.update_key_hints(
            "Ctrl+P: 명령 | Ctrl+S: 설정 | F1: 도움말 | Ctrl+Q: 종료"
        )

    def watch__show_splash(self, value: bool) -> None:
        """React to splash screen state change."""
        if not value:
            # Delay setup to allow recompose
            self.set_timer(0.1, self._setup_main_ui)

    def on_key(self, event) -> None:
        """Handle key events for easter eggs and splash skip."""
        if self._show_splash:
            self._hide_splash()
            return

        # Konami code detection
        key = event.key
        self._konami_sequence.append(key)
        if len(self._konami_sequence) > 10:
            self._konami_sequence.pop(0)

        if self._konami_sequence == self._konami_code:
            self._trigger_easter_egg()
            self._konami_sequence = []

    def _trigger_easter_egg(self) -> None:
        """Trigger the Konami code easter egg."""
        self.notify("🎮 Konami Code Activated! You found the secret!", severity="information")
        self.stats_manager.stats.total_runs += 100  # Bonus!
        self.stats_manager.save()

    def _apply_theme(self, theme_name: str) -> None:
        """Apply a theme to the application."""
        if theme_name in THEMES:
            self._theme_name = theme_name
            # Note: Full CSS theming would require app restart or dynamic CSS injection
            # For now, we store the preference

    @property
    def claude_panel(self) -> ClaudePanel:
        """Get the Claude panel."""
        return self.query_one(ClaudePanel)

    @property
    def instruction_panel(self) -> InstructionPanel:
        """Get the instruction panel."""
        return self.query_one(InstructionPanel)

    @property
    def gemini_panel(self) -> GeminiPanel:
        """Get the Gemini panel."""
        return self.query_one(GeminiPanel)

    @property
    def status_bar(self) -> StatusBar:
        """Get the status bar."""
        return self.query_one(StatusBar)

    # ==================== Command Palette ====================

    async def action_open_command_palette(self) -> None:
        """Open the command palette."""
        if self._show_splash:
            return

        result = await self.push_screen_wait(CommandPalette())

        if result:
            await self._execute_command(result)

    async def _execute_command(self, command: Command) -> None:
        """Execute a command from the palette."""
        cmd_handlers = {
            # Basic commands
            "settings": self.action_open_settings,
            "new_session": self.action_new_session,
            "open_sessions": self.action_open_sessions,
            "file_browser": self.action_open_file_browser,
            "send_dir": self.action_send_directory_context,
            "clear_chat": self.action_clear_chat,
            "export_log": self.action_export_log,
            "copy_output": self.action_copy_last_output,
            "bookmark": self.action_add_bookmark,
            "templates": self.action_open_templates,
            "stats": self.action_open_stats,
            "achievements": self.action_open_stats,
            "theme": self.action_open_theme,
            "git_status": self.action_open_git,
            "git_diff": self.action_open_git,
            "git_commit": self.action_open_git,
            "history": self.action_search_history,
            "help": self.action_show_help,
            "quit": self.action_quit,
            # Advanced features
            "image": self.action_open_image,
            "chain": self.action_open_chain,
            "presets": self.action_open_presets,
            "ssh": self.action_open_ssh,
            "diff": self.action_open_diff,
            "vim_mode": self.action_toggle_vim_mode,
            "usage": self.action_open_usage_stats,
            "sound": self.action_toggle_sound,
            "layout": self.action_toggle_layout,
            "expand_left": self.action_expand_left,
            "expand_right": self.action_expand_right,
        }

        handler = cmd_handlers.get(command.id)
        if handler:
            await handler()

    # ==================== Gemini Panel Events ====================

    async def on_gemini_panel_request_submitted(
        self, event: GeminiPanel.RequestSubmitted
    ) -> None:
        """Handle user request submission based on file request mode."""
        if self._show_splash:
            return

        self.gemini_panel.set_input_disabled(True)

        # Handle based on file request mode
        if self.file_request_mode == FileRequestMode.PROJECT_SCAN:
            await self._handle_request_with_project_scan(event.request)
        elif self.file_request_mode == FileRequestMode.MANUAL:
            await self._handle_request_manual(event.request)
        elif self.file_request_mode == FileRequestMode.AUTO_CONFIRM:
            await self._handle_request_auto_confirm(event.request)
        else:  # AUTO (default)
            await self._handle_request_auto(event.request)

    async def _handle_request_auto(self, request: str) -> None:
        """Handle request with automatic file loading."""
        self.status_bar.set_status("Gemini가 분석 중...", show_spinner=True)

        # Record run in stats
        self.stats_manager.record_run()

        # Add user message to session
        user_msg = Message(role=MessageRole.USER, content=request)
        self.current_session.add_message(user_msg)

        try:
            from .services.gemini_service import FileRequest
            file_request, initial_response = await self.gemini_service.generate_with_file_request(
                request
            )

            if file_request:
                # Gemini requested files - load them automatically
                await self._process_file_request(file_request.files)
            else:
                # No file request - initial response is the instruction
                self.gemini_panel.add_message(initial_response, "assistant")
                self._finalize_instruction(initial_response)

        except Exception as e:
            self._handle_request_error(e)

    async def _handle_request_auto_confirm(self, request: str) -> None:
        """Handle request with file loading confirmation."""
        self.status_bar.set_status("Gemini가 분석 중...", show_spinner=True)

        # Record run in stats
        self.stats_manager.record_run()

        # Add user message to session
        user_msg = Message(role=MessageRole.USER, content=request)
        self.current_session.add_message(user_msg)

        try:
            from .services.gemini_service import FileRequest
            file_request, initial_response = await self.gemini_service.generate_with_file_request(
                request
            )

            if file_request:
                # Show file request in chat
                file_list = ", ".join(file_request.files)
                self.gemini_panel.add_message(
                    f"📂 파일 요청: {file_list}", "assistant"
                )

                # Ask user for confirmation
                confirmed_files = await self.push_screen_wait(
                    FileConfirmModal(file_request.files)
                )

                if confirmed_files:
                    await self._process_file_request(confirmed_files)
                else:
                    # User rejected - generate without files
                    self.gemini_panel.add_message(
                        "⚠️ 파일 로드가 취소되었습니다. 파일 없이 진행합니다.", "claude_result"
                    )
                    await self._generate_streaming_instruction()
            else:
                # No file request - initial response is the instruction
                self.gemini_panel.add_message(initial_response, "assistant")
                self._finalize_instruction(initial_response)

        except Exception as e:
            self._handle_request_error(e)

    async def _handle_request_with_project_scan(self, request: str) -> None:
        """Handle request with project structure sent first."""
        self.status_bar.set_status("프로젝트 구조 스캔 중...", show_spinner=True)

        # Record run in stats
        self.stats_manager.record_run()

        # Add user message to session
        user_msg = Message(role=MessageRole.USER, content=request)
        self.current_session.add_message(user_msg)

        try:
            # First, send project structure
            context = self.file_service.get_context_for_gemini(include_tree=True)
            self.gemini_service.add_directory_context(context)

            self.gemini_panel.add_message(
                "📁 프로젝트 구조가 Gemini에 전송되었습니다.", "claude_result"
            )

            # Add to session
            files_msg = Message(
                role=MessageRole.SYSTEM,
                content=f"[프로젝트 구조 전송]\n{context[:300]}..."
            )
            self.current_session.add_message(files_msg)

            # Now generate instruction with streaming
            await self._generate_streaming_instruction()

        except Exception as e:
            self._handle_request_error(e)

    async def _handle_request_manual(self, request: str) -> None:
        """Handle request without automatic file loading."""
        self.status_bar.set_status("Gemini가 지시서를 생성하는 중...", show_spinner=True)

        # Record run in stats
        self.stats_manager.record_run()

        # Add user message to session
        user_msg = Message(role=MessageRole.USER, content=request)
        self.current_session.add_message(user_msg)

        try:
            await self._generate_streaming_instruction()
        except Exception as e:
            self._handle_request_error(e)

    async def _process_file_request(self, files: list) -> None:
        """Process file request and continue generation."""
        self.status_bar.set_status(
            f"📂 파일 로딩 중: {', '.join(files[:3])}...",
            show_spinner=True
        )

        # Show file request in chat
        file_list = ", ".join(files)
        self.gemini_panel.add_message(
            f"📂 파일 요청: {file_list}", "assistant"
        )

        # Load the requested files
        files_content = await self._load_requested_files(files)

        # Show loaded files in chat
        loaded_count = sum(1 for c in files_content.values() if not c.startswith("[오류]"))
        self.gemini_panel.add_message(
            f"✅ {loaded_count}개 파일 로드 완료", "claude_result"
        )

        # Add files to Gemini context
        formatted_files = self.gemini_service.add_auto_loaded_files(files_content)

        # Add to session
        files_msg = Message(
            role=MessageRole.SYSTEM,
            content=f"[자동 로드된 파일]\n{file_list}"
        )
        self.current_session.add_message(files_msg)

        # Now continue to generate the actual instruction
        self.status_bar.set_status("Gemini가 지시서를 생성하는 중...", show_spinner=True)

        streaming_msg = self.gemini_panel.start_streaming_message()
        full_instruction = ""

        async for chunk in self.gemini_service.continue_after_files(formatted_files):
            full_instruction += chunk
            streaming_msg.append_content(chunk)

        self.gemini_panel.finish_streaming_message(streaming_msg)
        self._finalize_instruction(full_instruction)

    async def _generate_streaming_instruction(self) -> None:
        """Generate instruction with streaming (no file request check)."""
        self.status_bar.set_status("Gemini가 지시서를 생성하는 중...", show_spinner=True)

        streaming_msg = self.gemini_panel.start_streaming_message()
        full_instruction = ""

        # Get the last user message from history for context
        # (it was already added to Gemini history by add_user_message in generate_with_file_request)
        async for chunk in self.gemini_service.generate_instruction_stream("이제 지시서를 생성해주세요."):
            full_instruction += chunk
            streaming_msg.append_content(chunk)

        self.gemini_panel.finish_streaming_message(streaming_msg)
        self._finalize_instruction(full_instruction)

    def _finalize_instruction(self, instruction: str) -> None:
        """Finalize instruction and show in panel."""
        self._current_instruction = instruction

        # Add assistant message to session
        assistant_msg = Message(role=MessageRole.ASSISTANT, content=instruction)
        self.current_session.add_message(assistant_msg)

        # Show instruction in the instruction panel for review
        self.instruction_panel.set_instruction(instruction)
        self.status_bar.set_status("지시서를 검토해주세요. Y: 실행 | E: 편집 | N: 거부")

    def _handle_request_error(self, error: Exception) -> None:
        """Handle error during request processing."""
        self.status_bar.set_status(f"오류: {error}")
        self.gemini_panel.add_message(f"오류 발생: {error}", "assistant")
        self.gemini_panel.set_input_disabled(False)
        self.gemini_panel.focus_input()

    async def _load_requested_files(self, file_paths: list) -> dict:
        """Load files requested by Gemini.

        Args:
            file_paths: List of file paths to load

        Returns:
            Dict mapping file paths to their contents
        """
        import os
        from pathlib import Path

        files_content = {}
        workdir = Path(self.file_service.working_directory)

        for file_path in file_paths[:10]:  # Limit to 10 files
            # Handle both absolute and relative paths
            if os.path.isabs(file_path):
                full_path = Path(file_path)
            else:
                full_path = workdir / file_path

            # Check if it's a directory
            if full_path.is_dir():
                # Get directory listing instead
                try:
                    items = list(full_path.iterdir())[:20]  # Limit items
                    listing = "\n".join(
                        f"{'[DIR]' if p.is_dir() else '[FILE]'} {p.name}"
                        for p in items
                    )
                    files_content[file_path] = f"[디렉토리 목록]\n{listing}"
                except Exception as e:
                    files_content[file_path] = f"[오류] 디렉토리를 읽을 수 없습니다: {e}"
            elif full_path.exists():
                # Read file content
                try:
                    content, is_text = self.file_service.read_file(str(full_path))
                    if is_text:
                        files_content[file_path] = content
                    else:
                        files_content[file_path] = "[바이너리 파일 - 내용 표시 불가]"
                except Exception as e:
                    files_content[file_path] = f"[오류] 파일을 읽을 수 없습니다: {e}"
            else:
                files_content[file_path] = f"[오류] 파일이 존재하지 않습니다: {full_path}"

        return files_content

    # ==================== Instruction Panel Events ====================

    async def on_instruction_panel_instruction_submitted(
        self, event: InstructionPanel.InstructionSubmitted
    ) -> None:
        """Handle instruction submission from the instruction panel."""
        if event.edited:
            self.status_bar.set_status("편집된 지시서로 실행합니다")

        # Clear instruction panel and execute
        self.instruction_panel.clear_instruction()
        await self._execute_instruction(event.instruction)

        # Re-enable input and auto-save
        self.gemini_panel.set_input_disabled(False)
        self.gemini_panel.focus_input()
        self._current_instruction = None
        self.session_service.save_session(self.current_session)

    async def on_instruction_panel_instruction_rejected(
        self, event: InstructionPanel.InstructionRejected
    ) -> None:
        """Handle instruction rejection from the instruction panel."""
        self.status_bar.set_status("지시서가 거부되었습니다")
        self.claude_panel.write("[거부됨] 지시서 실행이 취소되었습니다.\n")

        # Clear instruction panel and re-enable input
        self.instruction_panel.clear_instruction()
        self.gemini_panel.set_input_disabled(False)
        self.gemini_panel.focus_input()
        self._current_instruction = None

    def action_submit_instruction(self) -> None:
        """Submit the current instruction (Y key)."""
        if self._show_splash:
            return
        if self.instruction_panel.has_instruction:
            self.instruction_panel.submit_instruction()

    def action_toggle_edit(self) -> None:
        """Toggle edit mode (E key)."""
        if self._show_splash:
            return
        if self.instruction_panel.has_instruction:
            self.instruction_panel.toggle_edit_mode()

    def action_reject_instruction(self) -> None:
        """Reject the current instruction (N key)."""
        if self._show_splash:
            return
        if self.instruction_panel.has_instruction:
            self.instruction_panel.reject_instruction()

    # ==================== Claude Execution ====================

    async def _execute_instruction(self, instruction: str) -> None:
        """Execute a Claude-code instruction."""
        self.status_bar.set_status("Claude-code 실행 중...", show_spinner=True)
        self.claude_panel.clear()
        self.claude_panel.write(f"[실행 중] 지시서:\n{instruction}\n\n")
        self.claude_panel.write("=" * 50 + "\n\n")

        output_parts = []
        success = True
        try:
            async for chunk in self.claude_service.execute_stream(instruction):
                self.claude_panel.write(chunk)
                output_parts.append(chunk)

            self.status_bar.set_status("실행 완료")
            self.claude_panel.write("\n\n" + "=" * 50)
            self.claude_panel.write("\n[완료] Claude-code 실행이 완료되었습니다.\n")

            # Record successful execution
            self.stats_manager.record_execution(success=True)

        except Exception as e:
            success = False
            self.status_bar.set_status(f"실행 오류: {e}")
            self.claude_panel.write(f"\n[오류] {e}\n")
            output_parts.append(f"\n[오류] {e}\n")
            self.stats_manager.record_execution(success=False)

        # Store output for clipboard
        full_output = "".join(output_parts)
        self._last_claude_output = full_output

        # Add Claude result to Gemini history for context
        self.gemini_service.add_claude_result(full_output)

        # Add to session
        claude_result_msg = Message(
            role=MessageRole.CLAUDE_RESULT,
            content=f"[Claude 실행 결과]\n{full_output[:2000]}..."
            if len(full_output) > 2000
            else f"[Claude 실행 결과]\n{full_output}",
        )
        self.current_session.add_message(claude_result_msg)

        # Create execution log
        log = ExecutionLog(
            instruction=instruction,
            output=full_output,
            success=success,
            working_directory=self.claude_service.working_directory or "",
        )
        self.current_session.add_execution_log(log)

        # Save execution log if enabled
        if self.config.log_enabled:
            self.session_service.save_execution_log(log, self.current_session.id)

    async def action_cancel(self) -> None:
        """Cancel the current operation."""
        if self._show_splash:
            return
        if self.claude_service.is_running:
            await self.claude_service.cancel()
            self.status_bar.set_status("실행이 취소되었습니다")
            self.claude_panel.write("\n[취소됨] 사용자에 의해 실행이 취소되었습니다.\n")

    # ==================== Settings ====================

    async def action_open_settings(self) -> None:
        """Open settings modal."""
        if self._show_splash:
            return

        result = await self.push_screen_wait(
            SettingsModal(
                current_model=self.gemini_service.model_id,
                current_workdir=self.claude_service.working_directory or "",
                current_file_mode=self.file_request_mode,
            )
        )

        if result:
            # Apply new settings
            if result["model"] != self.gemini_service.model_id:
                self.gemini_service.set_model(result["model"])
                self.status_bar.set_model_info(result["model"])
                self.current_session.gemini_model = result["model"]

            if result["workdir"] != self.claude_service.working_directory:
                self.claude_service.set_working_directory(result["workdir"])
                self.file_service.set_working_directory(result["workdir"])
                self.git_service.set_working_directory(result["workdir"])
                self.status_bar.set_workdir_info(result["workdir"])
                self.current_session.working_directory = result["workdir"]

            # Apply file request mode
            if "file_mode" in result:
                self.file_request_mode = FileRequestMode(result["file_mode"])

            self.status_bar.set_status("설정이 저장되었습니다")

    # ==================== Session Management ====================

    async def action_new_session(self) -> None:
        """Create a new session."""
        if self._show_splash:
            return

        # Save current session
        self.session_service.save_session(self.current_session)

        # Create new session
        self.current_session = self.session_service.create_session()
        self.current_session.gemini_model = self.gemini_service.model_id
        self.current_session.working_directory = self.claude_service.working_directory or ""

        # Reset UI
        self.gemini_service.reset_chat()
        self.gemini_panel.clear_history()
        self.claude_panel.clear()
        self.instruction_panel.clear_instruction()

        # Record new session in stats
        self.stats_manager.record_session_start()

        self.status_bar.set_status(f"새 세션: {self.current_session.name}")

    async def action_open_sessions(self) -> None:
        """Open session management modal."""
        if self._show_splash:
            return

        sessions = self.session_service.list_sessions()
        result = await self.push_screen_wait(
            SessionModal(sessions, self.current_session.id)
        )

        if result:
            action = result["action"]

            if action == "new":
                # Save current and create new
                self.session_service.save_session(self.current_session)
                self.current_session = self.session_service.create_session(result.get("name"))
                self.current_session.gemini_model = self.gemini_service.model_id
                self.current_session.working_directory = self.claude_service.working_directory or ""
                self.gemini_service.reset_chat()
                self.gemini_panel.clear_history()
                self.claude_panel.clear()
                self.instruction_panel.clear_instruction()
                self.status_bar.set_status(f"새 세션: {self.current_session.name}")

            elif action == "open":
                # Save current and load selected
                self.session_service.save_session(self.current_session)
                loaded = self.session_service.load_session(result["session_id"])
                if loaded:
                    self.current_session = loaded
                    # Restore Gemini history
                    self.gemini_service.reset_chat()
                    self.gemini_service.load_history(loaded.messages)
                    # Restore settings
                    self.gemini_service.set_model(loaded.gemini_model)
                    self.claude_service.set_working_directory(loaded.working_directory or None)
                    self.file_service.set_working_directory(loaded.working_directory or ".")
                    self.git_service.set_working_directory(loaded.working_directory or ".")
                    self.status_bar.set_model_info(loaded.gemini_model)
                    self.status_bar.set_workdir_info(loaded.working_directory or ".")
                    # Restore UI
                    self.gemini_panel.clear_history()
                    for msg in loaded.messages:
                        self.gemini_panel.add_message(msg.content, msg.role.value)
                    self.claude_panel.clear()
                    self.instruction_panel.clear_instruction()
                    self.status_bar.set_status(f"세션 로드: {loaded.name}")

            elif action == "delete":
                if result["session_id"] != self.current_session.id:
                    self.session_service.delete_session(result["session_id"])
                    self.status_bar.set_status("세션이 삭제되었습니다")
                else:
                    self.status_bar.set_status("현재 세션은 삭제할 수 없습니다")

    async def action_clear_chat(self) -> None:
        """Clear current chat history."""
        if self._show_splash:
            return

        self.gemini_service.reset_chat()
        self.gemini_panel.clear_history()
        self.claude_panel.clear()
        self.instruction_panel.clear_instruction()
        self.current_session.messages.clear()
        self.status_bar.set_status("대화가 초기화되었습니다")

    async def action_export_log(self) -> None:
        """Export session log to file."""
        if self._show_splash:
            return

        try:
            path = self.session_service.export_session_log(self.current_session)
            self.status_bar.set_status(f"로그 저장: {path.name}")
        except Exception as e:
            self.status_bar.set_status(f"로그 저장 실패: {e}")

    async def action_copy_last_output(self) -> None:
        """Copy last Claude output to clipboard."""
        if self._show_splash:
            return

        if self._last_claude_output:
            try:
                pyperclip.copy(self._last_claude_output)
                self.status_bar.set_status("결과가 클립보드에 복사되었습니다")
            except Exception as e:
                self.status_bar.set_status(f"복사 실패: {e}")
        else:
            self.status_bar.set_status("복사할 결과가 없습니다")

    # ==================== File Browser ====================

    async def action_open_file_browser(self) -> None:
        """Open file browser modal."""
        if self._show_splash:
            return

        workdir = self.claude_service.working_directory or "."
        result = await self.push_screen_wait(FileBrowserModal(workdir))

        if result:
            action = result["action"]

            if action == "tree":
                # Send directory tree to Gemini
                await self._send_directory_context()

            elif action == "files":
                # Send selected file contents to Gemini
                files = result.get("files", [])
                await self._send_files_context(files)

    async def action_send_directory_context(self) -> None:
        """Send directory structure to Gemini as context."""
        if self._show_splash:
            return
        await self._send_directory_context()

    async def _send_directory_context(self) -> None:
        """Internal method to send directory context."""
        self.status_bar.set_status("디렉토리 정보를 Gemini에 전송 중...", show_spinner=True)

        try:
            context = self.file_service.get_context_for_gemini(include_tree=True)
            self.gemini_service.add_directory_context(context)

            # Show in Gemini panel
            self.gemini_panel.add_message(
                f"[시스템] 작업 디렉토리 정보가 Gemini에 전송되었습니다.\n"
                f"경로: {self.file_service.working_directory}",
                "claude_result"
            )

            # Add to session
            context_msg = Message(
                role=MessageRole.SYSTEM,
                content=f"[작업 디렉토리 정보 전송]\n{context[:500]}..."
            )
            self.current_session.add_message(context_msg)

            self.status_bar.set_status("디렉토리 정보 전송 완료")

        except Exception as e:
            self.status_bar.set_status(f"디렉토리 정보 전송 실패: {e}")

    async def _send_files_context(self, files: list) -> None:
        """Send file contents to Gemini as context."""
        self.status_bar.set_status("파일 내용을 Gemini에 전송 중...", show_spinner=True)

        try:
            sent_files = []
            for file_path in files[:5]:  # Limit to 5 files
                content, _ = self.file_service.read_file(file_path)
                self.gemini_service.add_file_content(file_path, content)
                sent_files.append(file_path)

            # Show in Gemini panel
            file_list = "\n".join(f"  - {f}" for f in sent_files)
            self.gemini_panel.add_message(
                f"[시스템] 다음 파일 내용이 Gemini에 전송되었습니다:\n{file_list}",
                "claude_result"
            )

            # Add to session
            context_msg = Message(
                role=MessageRole.SYSTEM,
                content=f"[파일 내용 전송]\n{file_list}"
            )
            self.current_session.add_message(context_msg)

            self.status_bar.set_status(f"{len(sent_files)}개 파일 내용 전송 완료")

        except Exception as e:
            self.status_bar.set_status(f"파일 내용 전송 실패: {e}")

    # ==================== Templates ====================

    async def action_open_templates(self) -> None:
        """Open template selection modal."""
        if self._show_splash:
            return

        result = await self.push_screen_wait(TemplateModal(self.template_manager))

        if result:
            # Insert template content into Gemini input
            self.gemini_panel.set_input_value(result)
            self.template_manager.record_usage(result)
            self.status_bar.set_status("템플릿이 입력창에 삽입되었습니다")

    # ==================== Bookmarks ====================

    async def action_add_bookmark(self) -> None:
        """Add a bookmark for current conversation."""
        if self._show_splash:
            return

        if self._last_claude_output or self.current_session.messages:
            # Get last meaningful content
            content = self._last_claude_output or (
                self.current_session.messages[-1].content
                if self.current_session.messages
                else ""
            )

            if content:
                title = f"Session: {self.current_session.name}"
                self.bookmark_manager.add(
                    title=title,
                    content=content[:500],
                    tags=["session", self.current_session.id[:8]],
                )
                self.status_bar.set_status("북마크가 추가되었습니다")
            else:
                self.status_bar.set_status("북마크할 내용이 없습니다")
        else:
            self.status_bar.set_status("북마크할 내용이 없습니다")

    async def action_open_bookmarks(self) -> None:
        """Open bookmarks modal."""
        if self._show_splash:
            return

        result = await self.push_screen_wait(BookmarkModal(self.bookmark_manager))

        if result:
            # Insert bookmark content into Gemini input
            self.gemini_panel.set_input_value(result)
            self.status_bar.set_status("북마크 내용이 입력창에 삽입되었습니다")

    # ==================== Statistics ====================

    async def action_open_stats(self) -> None:
        """Open statistics modal."""
        if self._show_splash:
            return

        await self.push_screen_wait(StatsModal(self.stats_manager))

    # ==================== Theme ====================

    async def action_open_theme(self) -> None:
        """Open theme selection modal."""
        if self._show_splash:
            return

        result = await self.push_screen_wait(ThemeModal(self._theme_name))

        if result:
            self._apply_theme(result)
            self.status_bar.set_status(f"테마 변경: {result}")

    # ==================== Git ====================

    async def action_open_git(self) -> None:
        """Open git modal."""
        if self._show_splash:
            return

        await self.push_screen_wait(GitModal(self.git_service))

    # ==================== History Search ====================

    async def action_search_history(self) -> None:
        """Search conversation history."""
        if self._show_splash:
            return

        result = await self.push_screen_wait(HistorySearchModal(self.session_service))

        if result:
            content, session_id = result
            # Insert found content into Gemini input
            self.gemini_panel.set_input_value(content[:500])
            self.status_bar.set_status("검색 결과가 입력창에 삽입되었습니다")

    # ==================== Help ====================

    async def action_show_help(self) -> None:
        """Show help information."""
        if self._show_splash:
            return

        help_text = """
[bold]AgentJJ - Gemini + Claude-code[/bold]

[yellow]주요 기능:[/yellow]
• Gemini가 사용자 요청을 Claude-code 지시서로 변환
• 지시서 검토/편집 후 승인하여 실행
• 실행 결과를 Gemini가 참조하여 연속 작업

[yellow]기본 단축키:[/yellow]
• Ctrl+P: 명령 팔레트
• Ctrl+S: 설정
• Ctrl+N: 새 세션
• Ctrl+O: 세션 관리
• Ctrl+F: 파일 탐색
• Ctrl+D: 디렉토리 정보 전송
• Ctrl+T: 템플릿
• Ctrl+B: 북마크 추가
• Ctrl+G: Git
• Ctrl+L: 대화 초기화
• Ctrl+E: 로그 저장
• Ctrl+Y: 결과 복사
• F1: 도움말
• Ctrl+Q: 종료

[yellow]고급 기능:[/yellow]
• Ctrl+I: 이미지 첨부
• Ctrl+K: 프롬프트 체인
• Ctrl+R: 프로젝트 프리셋
• Ctrl+U: SSH 연결
• F2: 레이아웃 전환
• F3/F4: 패널 크기 조절
• F5: Diff 보기
• F6: Vim 모드
• F7: 사용량 통계
• F8: 소리 알림

[yellow]지시서 검토:[/yellow]
• Y: 실행
• E: 편집 모드
• N: 거부
"""
        self.notify(help_text, title="도움말", severity="information", timeout=10)

    # ==================== Advanced Features ====================

    def _on_vim_mode_change(self, mode: VimMode) -> None:
        """Handle Vim mode changes."""
        mode_names = {
            VimMode.NORMAL: "NORMAL",
            VimMode.INSERT: "INSERT",
            VimMode.VISUAL: "VISUAL",
            VimMode.COMMAND: "COMMAND",
        }
        if self.vim_mode_enabled:
            self.status_bar.set_status(f"Vim: {mode_names.get(mode, 'NORMAL')}")

    def _on_layout_change(self, state) -> None:
        """Handle layout changes."""
        # Update CSS for panel sizes
        sizes = self.layout_manager.get_css_sizes()
        # Apply sizes would require dynamic CSS updates
        self.status_bar.set_status(
            f"레이아웃: Claude {state.claude_size}% | Gemini {100 - state.claude_size}%"
        )

    async def action_toggle_vim_mode(self) -> None:
        """Toggle Vim mode."""
        if self._show_splash:
            return

        self.vim_mode_enabled = not self.vim_mode_enabled
        status = "활성화" if self.vim_mode_enabled else "비활성화"
        self.status_bar.set_status(f"Vim 모드 {status}")

        if self.sound_enabled:
            self.sound_manager.play(SoundType.NOTIFICATION)

    async def action_toggle_sound(self) -> None:
        """Toggle sound notifications."""
        if self._show_splash:
            return

        self.sound_enabled = not self.sound_enabled
        status = "활성화" if self.sound_enabled else "비활성화"
        self.status_bar.set_status(f"소리 알림 {status}")

    async def action_toggle_layout(self) -> None:
        """Toggle layout direction."""
        if self._show_splash:
            return

        direction = self.layout_manager.toggle_split_direction()
        dir_name = "가로" if direction == SplitDirection.HORIZONTAL else "세로"
        self.status_bar.set_status(f"레이아웃: {dir_name} 분할")

    async def action_expand_left(self) -> None:
        """Expand left (Claude) panel."""
        if self._show_splash:
            return

        size = self.layout_manager.expand_claude()
        self.status_bar.set_status(f"Claude 패널: {size}%")

    async def action_expand_right(self) -> None:
        """Expand right (Gemini) panel."""
        if self._show_splash:
            return

        size = self.layout_manager.expand_gemini()
        self.status_bar.set_status(f"Gemini 패널: {100 - self.layout_manager.state.claude_size}%")

    async def action_open_image(self) -> None:
        """Open image attachment modal."""
        if self._show_splash:
            return

        workdir = self.claude_service.working_directory or "."
        result = await self.push_screen_wait(ImageModal(workdir))

        if result:
            image_path = result
            try:
                # Process image for Gemini
                processed = self.image_processor.prepare_for_gemini(image_path)
                if processed:
                    # Add image to Gemini context
                    self.gemini_service.add_image_context(processed)
                    self.gemini_panel.add_message(
                        f"🖼️ 이미지 첨부: {image_path}", "claude_result"
                    )
                    self.status_bar.set_status("이미지가 Gemini에 전송되었습니다")

                    if self.sound_enabled:
                        self.sound_manager.play(SoundType.NOTIFICATION)
                else:
                    self.status_bar.set_status("이미지 처리 실패")
            except Exception as e:
                self.status_bar.set_status(f"이미지 오류: {e}")

    async def action_open_chain(self) -> None:
        """Open prompt chain modal."""
        if self._show_splash:
            return

        result = await self.push_screen_wait(ChainModal(self.chain_manager))

        if result:
            # Execute the selected chain
            chain = result
            await self._execute_chain(chain)

    async def _execute_chain(self, chain: PromptChain) -> None:
        """Execute a prompt chain."""
        # Show progress modal
        progress_modal = ChainProgressModal(chain)
        self.push_screen(progress_modal)

        try:
            for i, step in enumerate(chain.steps):
                progress_modal.update_progress(i, f"실행 중: {step.name}")

                # Execute step
                self.gemini_panel.add_message(f"[체인 단계 {i+1}] {step.name}", "claude_result")

                if step.wait_for_approval:
                    # Need user approval - pop modal temporarily
                    self.pop_screen()
                    self._current_instruction = step.prompt
                    self.instruction_panel.set_instruction(step.prompt)
                    self.status_bar.set_status("체인 단계 승인 대기 중...")
                    return  # Wait for user action

                # Auto-execute step
                streaming_msg = self.gemini_panel.start_streaming_message()
                full_response = ""

                async for chunk in self.gemini_service.generate_instruction_stream(step.prompt):
                    full_response += chunk
                    streaming_msg.append_content(chunk)

                self.gemini_panel.finish_streaming_message(streaming_msg)

                # Store output for next step
                chain.step_outputs[step.name] = full_response

            progress_modal.update_progress(len(chain.steps), "완료!")
            self.status_bar.set_status("프롬프트 체인 완료")

            if self.sound_enabled:
                self.sound_manager.play(SoundType.SUCCESS)

        except Exception as e:
            self.status_bar.set_status(f"체인 실행 오류: {e}")
            if self.sound_enabled:
                self.sound_manager.play(SoundType.ERROR)
        finally:
            await self.pop_screen_wait()

    async def action_open_presets(self) -> None:
        """Open project presets modal."""
        if self._show_splash:
            return

        workdir = self.claude_service.working_directory or "."
        result = await self.push_screen_wait(PresetModal(self.preset_manager, workdir))

        if result:
            preset = result
            # Apply preset settings
            if preset.gemini_model:
                self.gemini_service.set_model(preset.gemini_model)
                self.status_bar.set_model_info(preset.gemini_model)

            if preset.path:
                self.claude_service.set_working_directory(preset.path)
                self.file_service.set_working_directory(preset.path)
                self.git_service.set_working_directory(preset.path)
                self.status_bar.set_workdir_info(preset.path)

            if preset.file_request_mode:
                self.file_request_mode = FileRequestMode(preset.file_request_mode)

            # Auto-load files
            if preset.auto_load_files:
                files_content = await self._load_requested_files(preset.auto_load_files)
                self.gemini_service.add_auto_loaded_files(files_content)
                self.gemini_panel.add_message(
                    f"📂 프리셋 파일 로드: {', '.join(preset.auto_load_files[:3])}...",
                    "claude_result"
                )

            # Apply custom prompt
            if preset.custom_system_prompt:
                self.gemini_service.set_custom_system_prompt(preset.custom_system_prompt)

            self.preset_manager.record_usage(preset.id)
            self.status_bar.set_status(f"프리셋 적용: {preset.name}")

            if self.sound_enabled:
                self.sound_manager.play(SoundType.NOTIFICATION)

    async def action_open_ssh(self) -> None:
        """Open SSH connection modal."""
        if self._show_splash:
            return

        result = await self.push_screen_wait(SSHModal())

        if result:
            # SSH session connected
            session_name = result
            self.status_bar.set_status(f"SSH 연결됨: {session_name}")

            if self.sound_enabled:
                self.sound_manager.play(SoundType.NOTIFICATION)

    async def action_open_diff(self) -> None:
        """Open diff viewer modal."""
        if self._show_splash:
            return

        workdir = self.claude_service.working_directory or "."
        result = await self.push_screen_wait(DiffModal(workdir))

        if result:
            file1, file2 = result
            try:
                diff_output = self.diff_viewer.compare_files(file1, file2)
                self.claude_panel.clear()
                self.claude_panel.write(diff_output)
                self.status_bar.set_status(f"Diff: {file1} vs {file2}")
            except Exception as e:
                self.status_bar.set_status(f"Diff 오류: {e}")

    async def action_open_usage_stats(self) -> None:
        """Open usage statistics (tokens, cost)."""
        if self._show_splash:
            return

        # Show detailed usage stats
        token_status = self.token_counter.get_context_status()
        session_cost = self.cost_tracker.get_session_cost()
        monthly_cost = self.cost_tracker.get_monthly_cost()

        stats_text = f"""
[bold]📊 사용량 통계[/bold]

[yellow]토큰 사용량:[/yellow]
{token_status}

[yellow]비용:[/yellow]
• 세션: {self.cost_tracker.format_cost(session_cost)}
• 이번 달: {self.cost_tracker.format_cost(monthly_cost)}

[yellow]실행 통계:[/yellow]
• 총 실행: {self.stats_manager.stats.total_runs}회
• 성공: {self.stats_manager.stats.successful_runs}회
"""
        self.notify(stats_text, title="사용량 통계", severity="information", timeout=10)

    # ==================== Enhanced Execution with Sound ====================

    async def _execute_instruction_with_sound(self, instruction: str) -> None:
        """Execute instruction with sound notifications."""
        if self.sound_enabled:
            self.sound_manager.play(SoundType.START)

        await self._execute_instruction(instruction)

        # Play completion sound
        if self.sound_enabled:
            self.sound_manager.play(SoundType.SUCCESS)

    # ==================== Voice Input Handler ====================

    async def on_voice_button_voice_result(self, event: VoiceButton.VoiceResult) -> None:
        """Handle voice input result."""
        if event.error:
            self.status_bar.set_status(f"음성 인식 오류: {event.error}")
            if self.sound_enabled:
                self.sound_manager.play(SoundType.ERROR)
        elif event.text:
            # Insert recognized text into Gemini input
            self.gemini_panel.set_input_value(event.text)
            self.status_bar.set_status("음성 인식 완료")
            if self.sound_enabled:
                self.sound_manager.play(SoundType.NOTIFICATION)
