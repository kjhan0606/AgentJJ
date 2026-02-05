"""ASCII art banner and splash screen."""

import random

# ASCII art banners
BANNERS = [
    r"""
     █████╗  ██████╗ ███████╗███╗   ██╗████████╗     ██╗     ██╗
    ██╔══██╗██╔════╝ ██╔════╝████╗  ██║╚══██╔══╝     ██║     ██║
    ███████║██║  ███╗█████╗  ██╔██╗ ██║   ██║        ██║     ██║
    ██╔══██║██║   ██║██╔══╝  ██║╚██╗██║   ██║   ██   ██║██   ██║
    ██║  ██║╚██████╔╝███████╗██║ ╚████║   ██║   ╚█████╔╝╚█████╔╝
    ╚═╝  ╚═╝ ╚═════╝ ╚══════╝╚═╝  ╚═══╝   ╚═╝    ╚════╝  ╚════╝
    """,
    r"""
       _                    _       _ _
      /_\   __ _  ___ _ __ | |_    | | |
     //_\\ / _` |/ _ \ '_ \| __|_  | | |
    /  _  \ (_| |  __/ | | | ||_|| | | |
    \_/ \_/\__, |\___|_| |_|\__| \__,_|
           |___/
    """,
    r"""
    ╔═╗╔═╗╔═╗╔╗╔╔╦╗ ╦╦
    ╠═╣║ ╦║╣ ║║║ ║  ║║
    ╩ ╩╚═╝╚═╝╝╚╝ ╩ ╚╝╚╝
    """,
    r"""
       _   _   _   _   _   _   _   _
      / \ / \ / \ / \ / \ / \ / \ / \
     ( A | g | e | n | t | J | J |   )
      \_/ \_/ \_/ \_/ \_/ \_/ \_/ \_/
    """,
]

TAGLINES = [
    "🚀 Gemini + Claude = Superpowers",
    "🤖 Your AI Orchestrator",
    "⚡ Think Less, Do More",
    "🎯 Precision AI Automation",
    "🌟 Where Ideas Become Code",
    "💫 AI Synergy Unleashed",
    "🔮 The Future of Coding",
    "🎨 Crafting Code with AI",
]

TIPS = [
    "💡 Tip: Ctrl+G to set a new project goal",
    "💡 Tip: Ctrl+P to pause/resume execution",
    "💡 Tip: Press Y to approve a step, N to skip",
    "💡 Tip: Review the plan before approving",
    "💡 Tip: Add constraints to guide the AI",
    "💡 Tip: Define success criteria clearly",
    "💡 Tip: Use --classic for single request mode",
    "💡 Tip: F1 shows all keyboard shortcuts",
]


def get_random_banner() -> str:
    """Get a random ASCII banner."""
    return random.choice(BANNERS)


def get_random_tagline() -> str:
    """Get a random tagline."""
    return random.choice(TAGLINES)


def get_random_tip() -> str:
    """Get a random tip."""
    return random.choice(TIPS)


def get_splash_content() -> str:
    """Get full splash screen content."""
    banner = get_random_banner()
    tagline = get_random_tagline()
    tip = get_random_tip()

    return f"""
{banner}
                    {tagline}

    ╭─────────────────────────────────────────────────────╮
    │  Gemini 🔄 Plans & Generates Instructions           │
    │  Claude 🤖 Executes Tasks Step by Step              │
    │  You    👤 Set Goals & Stay in Control              │
    ╰─────────────────────────────────────────────────────╯

    {tip}

    Press any key to continue...
    """


def get_mini_logo() -> str:
    """Get a mini logo for status bar."""
    return "⚡AgentJJ"
