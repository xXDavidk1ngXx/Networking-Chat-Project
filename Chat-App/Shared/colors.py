"""
colors.py - Terminal colors and styling utilities.

This module provides ANSI color codes and helper functions for
styling terminal output. Works on most modern terminals.

ANSI escape codes work by sending special character sequences
that the terminal interprets as formatting commands.

Format: \033[<code>m
- \033 is the escape character
- [ starts the control sequence
- <code> is the color/style code
- m ends the sequence
"""

import sys
import os


class Colors:
    """
    ANSI color codes for terminal styling.
    
    Usage:
        print(f"{Colors.GREEN}This is green{Colors.RESET}")
        print(Colors.colorize("This is blue", Colors.BLUE))
    """
    
    # Reset all formatting
    RESET = '\033[0m'
    
    # Text styles
    BOLD = '\033[1m'
    DIM = '\033[2m'
    ITALIC = '\033[3m'
    UNDERLINE = '\033[4m'
    BLINK = '\033[5m'
    REVERSE = '\033[7m'  # Swap foreground/background
    HIDDEN = '\033[8m'
    
    # Regular colors (foreground)
    BLACK = '\033[30m'
    RED = '\033[31m'
    GREEN = '\033[32m'
    YELLOW = '\033[33m'
    BLUE = '\033[34m'
    MAGENTA = '\033[35m'
    CYAN = '\033[36m'
    WHITE = '\033[37m'
    
    # Bright/Light colors (foreground)
    BRIGHT_BLACK = '\033[90m'   # Gray
    BRIGHT_RED = '\033[91m'
    BRIGHT_GREEN = '\033[92m'
    BRIGHT_YELLOW = '\033[93m'
    BRIGHT_BLUE = '\033[94m'
    BRIGHT_MAGENTA = '\033[95m'
    BRIGHT_CYAN = '\033[96m'
    BRIGHT_WHITE = '\033[97m'
    
    # Background colors
    BG_BLACK = '\033[40m'
    BG_RED = '\033[41m'
    BG_GREEN = '\033[42m'
    BG_YELLOW = '\033[43m'
    BG_BLUE = '\033[44m'
    BG_MAGENTA = '\033[45m'
    BG_CYAN = '\033[46m'
    BG_WHITE = '\033[47m'
    
    # Bright background colors
    BG_BRIGHT_BLACK = '\033[100m'
    BG_BRIGHT_RED = '\033[101m'
    BG_BRIGHT_GREEN = '\033[102m'
    BG_BRIGHT_YELLOW = '\033[103m'
    BG_BRIGHT_BLUE = '\033[104m'
    BG_BRIGHT_MAGENTA = '\033[105m'
    BG_BRIGHT_CYAN = '\033[106m'
    BG_BRIGHT_WHITE = '\033[107m'
    
    # Cursor movement
    CURSOR_UP = '\033[A'
    CURSOR_DOWN = '\033[B'
    CURSOR_RIGHT = '\033[C'
    CURSOR_LEFT = '\033[D'
    CURSOR_HOME = '\033[H'
    
    # Screen control
    CLEAR_SCREEN = '\033[2J'
    CLEAR_LINE = '\033[2K'
    CLEAR_TO_END = '\033[K'
    
    # Check if colors are supported
    _enabled = True
    
    @classmethod
    def disable(cls):
        """Disable colors (useful for non-supporting terminals)."""
        cls._enabled = False
    
    @classmethod
    def enable(cls):
        """Enable colors."""
        cls._enabled = True
    
    @classmethod
    def is_supported(cls) -> bool:
        """
        Check if the terminal likely supports colors.
        
        Returns:
            True if colors are probably supported
        """
        # Check for NO_COLOR environment variable (standard)
        if os.environ.get('NO_COLOR'):
            return False
        
        # Check if output is a terminal (not piped/redirected)
        if not sys.stdout.isatty():
            return False
        
        # Check TERM environment variable
        term = os.environ.get('TERM', '')
        if term == 'dumb':
            return False
        
        # Windows check
        if sys.platform == 'win32':
            # Windows 10+ supports ANSI codes
            return True
        
        return True
    
    @classmethod
    def colorize(cls, text: str, *codes) -> str:
        """
        Apply color codes to text.
        
        Args:
            text: The text to colorize
            *codes: Color codes to apply (can combine multiple)
            
        Returns:
            Colorized string with reset at the end
            
        Example:
            colorize("Hello", Colors.BOLD, Colors.RED)
        """
        if not cls._enabled:
            return text
        
        combined_codes = ''.join(codes)
        return f"{combined_codes}{text}{cls.RESET}"
    
    @classmethod
    def strip_colors(cls, text: str) -> str:
        """
        Remove all ANSI color codes from text.
        
        Args:
            text: Text possibly containing color codes
            
        Returns:
            Plain text without color codes
        """
        import re
        ansi_escape = re.compile(r'\033\[[0-9;]*m')
        return ansi_escape.sub('', text)


class ChatColors:
    """
    Predefined color schemes for chat application elements.
    
    This provides semantic coloring - colors based on meaning
    rather than specific color codes.
    """
    
    # Message types
    INCOMING_DM = Colors.BRIGHT_GREEN
    OUTGOING_DM = Colors.BRIGHT_CYAN
    SYSTEM = Colors.BRIGHT_YELLOW
    ERROR = Colors.BRIGHT_RED
    SUCCESS = Colors.BRIGHT_GREEN
    WARNING = Colors.YELLOW
    
    # UI elements
    TIMESTAMP = Colors.DIM
    USERNAME = Colors.BOLD
    MENU_TITLE = Colors.BOLD + Colors.MAGENTA
    MENU_BORDER = Colors.MAGENTA
    MENU_OPTION = Colors.WHITE
    MENU_SELECTED = Colors.BOLD + Colors.CYAN
    PROMPT = Colors.BRIGHT_WHITE
    
    # Status indicators
    ONLINE = Colors.BRIGHT_GREEN
    OFFLINE = Colors.BRIGHT_BLACK  # Gray
    
    # Group chat
    GROUP_MESSAGE = Colors.BRIGHT_MAGENTA
    GROUP_NAME = Colors.BOLD + Colors.MAGENTA
    
    @classmethod
    def incoming_dm(cls, sender: str, message: str, timestamp: str = None) -> str:
        """Format an incoming DM with colors."""
        time_part = ""
        if timestamp:
            time_part = f"{Colors.colorize(f'[{timestamp}]', cls.TIMESTAMP)} "
        
        sender_part = Colors.colorize(sender, cls.USERNAME, cls.INCOMING_DM)
        msg_part = Colors.colorize(message, cls.INCOMING_DM)
        
        return f"{time_part}{sender_part}: {msg_part}"
    
    @classmethod
    def outgoing_dm(cls, recipient: str, message: str, timestamp: str = None) -> str:
        """Format an outgoing DM with colors."""
        time_part = ""
        if timestamp:
            time_part = f"{Colors.colorize(f'[{timestamp}]', cls.TIMESTAMP)} "
        
        to_part = Colors.colorize(f"To {recipient}", cls.USERNAME, cls.OUTGOING_DM)
        msg_part = Colors.colorize(message, cls.OUTGOING_DM)
        
        return f"{time_part}{to_part}: {msg_part}"
    
    @classmethod
    def system_message(cls, message: str) -> str:
        """Format a system message with colors."""
        prefix = Colors.colorize("[SYSTEM]", cls.SYSTEM, Colors.BOLD)
        msg = Colors.colorize(message, cls.SYSTEM)
        return f"{prefix} {msg}"
    
    @classmethod
    def error_message(cls, message: str) -> str:
        """Format an error message with colors."""
        prefix = Colors.colorize("[ERROR]", cls.ERROR, Colors.BOLD)
        msg = Colors.colorize(message, cls.ERROR)
        return f"{prefix} {msg}"
    
    @classmethod
    def success_message(cls, message: str) -> str:
        """Format a success message with colors."""
        prefix = Colors.colorize("[SUCCESS]", cls.SUCCESS, Colors.BOLD)
        msg = Colors.colorize(message, cls.SUCCESS)
        return f"{prefix} {msg}"
    
    @classmethod
    def user_status(cls, username: str, is_online: bool) -> str:
        """Format a username with online/offline status."""
        if is_online:
            status_icon = Colors.colorize("●", cls.ONLINE)
            status_text = Colors.colorize("online", cls.ONLINE)
            name = Colors.colorize(username, cls.USERNAME)
            return f"  {status_icon} {name} ({status_text})"
        else:
            status_icon = Colors.colorize("○", cls.OFFLINE)
            status_text = Colors.colorize("offline", cls.OFFLINE)
            name = Colors.colorize(username, Colors.DIM)
            return f"  {status_icon} {name} ({status_text})"
    
    @classmethod
    def menu_box(cls, title: str, options: list, width: int = 40) -> str:
        """
        Create a colored menu box.
        
        Args:
            title: Menu title
            options: List of menu options
            width: Box width in characters
            
        Returns:
            Formatted menu string
        """
        border_color = cls.MENU_BORDER
        title_color = cls.MENU_TITLE
        
        # Box drawing characters
        top_left = "╔"
        top_right = "╗"
        bottom_left = "╚"
        bottom_right = "╝"
        horizontal = "═"
        vertical = "║"
        
        lines = []
        
        # Top border
        top = f"{top_left}{horizontal * (width - 2)}{top_right}"
        lines.append(Colors.colorize(top, border_color))
        
        # Title
        title_padded = f"  {title}  ".center(width - 2)
        lines.append(
            Colors.colorize(vertical, border_color) +
            Colors.colorize(title_padded, title_color) +
            Colors.colorize(vertical, border_color)
        )
        
        # Separator
        sep = f"{vertical}{horizontal * (width - 2)}{vertical}"
        lines.append(Colors.colorize(sep, border_color))
        
        # Options
        for option in options:
            option_padded = f"  {option}".ljust(width - 2)
            lines.append(
                Colors.colorize(vertical, border_color) +
                option_padded +
                Colors.colorize(vertical, border_color)
            )
        
        # Bottom border
        bottom = f"{bottom_left}{horizontal * (width - 2)}{bottom_right}"
        lines.append(Colors.colorize(bottom, border_color))
        
        return '\n'.join(lines)


class Spinner:
    """
    Simple text spinner for showing activity.
    
    Usage:
        spinner = Spinner("Loading")
        for i in range(10):
            spinner.spin()
            time.sleep(0.1)
        spinner.stop("Done!")
    """
    
    FRAMES = ['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏']
    
    def __init__(self, message: str = ""):
        self.message = message
        self.frame_index = 0
    
    def spin(self):
        """Display next spinner frame."""
        frame = self.FRAMES[self.frame_index]
        colored_frame = Colors.colorize(frame, Colors.CYAN)
        sys.stdout.write(f"\r{colored_frame} {self.message}")
        sys.stdout.flush()
        self.frame_index = (self.frame_index + 1) % len(self.FRAMES)
    
    def stop(self, final_message: str = None):
        """Stop spinner and optionally show final message."""
        sys.stdout.write('\r' + ' ' * (len(self.message) + 5) + '\r')
        if final_message:
            print(final_message)


# Enable colors on Windows
def setup_windows_colors():
    """
    Enable ANSI colors on Windows terminal.
    
    Windows 10+ supports ANSI codes but they need to be enabled.
    """
    if sys.platform == 'win32':
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            # Enable ANSI escape sequences
            kernel32.SetConsoleMode(
                kernel32.GetStdHandle(-11),  # STD_OUTPUT_HANDLE
                7  # ENABLE_PROCESSED_OUTPUT | ENABLE_WRAP_AT_EOL_OUTPUT | ENABLE_VIRTUAL_TERMINAL_PROCESSING
            )
        except Exception:
            # If it fails, colors might not work but won't crash
            pass


# Auto-setup on import
setup_windows_colors()


# Convenience function for quick testing
def demo():
    """Demonstrate all colors and styles."""
    print("\n" + "=" * 50)
    print(Colors.colorize("COLOR DEMONSTRATION", Colors.BOLD, Colors.MAGENTA))
    print("=" * 50 + "\n")
    
    print(Colors.colorize("Regular Colors:", Colors.BOLD))
    colors = ['BLACK', 'RED', 'GREEN', 'YELLOW', 'BLUE', 'MAGENTA', 'CYAN', 'WHITE']
    for color in colors:
        code = getattr(Colors, color)
        print(f"  {Colors.colorize(color, code)}")
    
    print(f"\n{Colors.colorize('Bright Colors:', Colors.BOLD)}")
    for color in colors:
        code = getattr(Colors, f'BRIGHT_{color}')
        print(f"  {Colors.colorize(f'BRIGHT_{color}', code)}")
    
    print(f"\n{Colors.colorize('Styles:', Colors.BOLD)}")
    print(f"  {Colors.colorize('BOLD', Colors.BOLD)}")
    print(f"  {Colors.colorize('DIM', Colors.DIM)}")
    print(f"  {Colors.colorize('UNDERLINE', Colors.UNDERLINE)}")
    print(f"  {Colors.colorize('REVERSE', Colors.REVERSE)}")
    
    print(f"\n{Colors.colorize('Chat Examples:', Colors.BOLD)}")
    print(ChatColors.incoming_dm("alice", "Hey, how are you?", "10:30"))
    print(ChatColors.outgoing_dm("alice", "I'm great, thanks!", "10:31"))
    print(ChatColors.system_message("bob is now online"))
    print(ChatColors.error_message("User not found"))
    print(ChatColors.success_message("Message delivered"))
    
    print(f"\n{Colors.colorize('User Status:', Colors.BOLD)}")
    print(ChatColors.user_status("alice", True))
    print(ChatColors.user_status("bob", False))
    
    print("\n" + ChatColors.menu_box("Main Menu", [
        "1. Login",
        "2. Register",
        "3. Exit"
    ]))
    
    print()


if __name__ == "__main__":
    demo()