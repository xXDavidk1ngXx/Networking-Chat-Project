"""
menu.py - Interactive terminal menu with arrow-key navigation.

This module provides an interactive menu that users can navigate
using arrow keys and select with Enter.

How it works:
1. We put the terminal in "raw" mode to read individual key presses
2. We capture arrow key sequences (which are multi-byte)
3. We redraw the menu after each key press
4. We restore terminal settings when done

Key sequences:
- Up arrow: \x1b[A (ESC [ A)
- Down arrow: \x1b[B (ESC [ B)
- Enter: \r or \n
- Escape: \x1b (alone)
"""

import sys
import os
from typing import List, Tuple, Optional, Callable

# Import colors for styling
try:
    from Shared.colors import Colors, ChatColors
except ImportError:
    # Fallback if imported differently (e.g., running directly)
    try:
        from colors import Colors, ChatColors
    except ImportError:
        # If colors module not found, create minimal fallback
        class Colors:
            RESET = ''
            BOLD = ''
            DIM = ''
            BRIGHT_CYAN = ''
            BRIGHT_GREEN = ''
            YELLOW = ''
            MAGENTA = ''
            
            @classmethod
            def colorize(cls, text, *args):
                return text
            
            @classmethod
            def strip_colors(cls, text):
                return text
        
        class ChatColors:
            MENU_BORDER = ''
            MENU_TITLE = ''
            
            @classmethod
            def error_message(cls, msg):
                return f"[ERROR] {msg}"


# Platform-specific imports for raw terminal input
# IMPORTANT: These must be conditional because tty/termios don't exist on Windows
if sys.platform == 'win32':
    # Windows: use msvcrt for keyboard input
    import msvcrt
    # Set these to None so we know they're not available
    tty = None
    termios = None
else:

    
    # Unix/Linux/Mac: use tty and termios for raw terminal input
    import tty
    import termios
    # msvcrt doesn't exist on Unix
    msvcrt = None


class InteractiveMenu:
    """
    Interactive arrow-key navigable menu for terminal.
    
    Features:
    - Arrow key navigation (up/down)
    - Enter to select
    - Escape to cancel
    - Visual highlighting of current selection
    - Support for disabled/unavailable options
    
    Usage:
        menu = InteractiveMenu("Select User", ["alice", "bob", "charlie"])
        selected = menu.show()
        if selected:
            print(f"You selected: {selected}")
    """
    
    def __init__(
        self,
        title: str,
        options: List[str],
        statuses: List[bool] = None,
        allow_cancel: bool = True,
        show_instructions: bool = True
    ):
        """
        Initialize the interactive menu.
        
        Args:
            title: Menu title displayed at top
            options: List of option strings to display
            statuses: Optional list of booleans (True=online, False=offline)
                     If provided, shows status indicator next to each option
            allow_cancel: Whether ESC key can cancel the menu
            show_instructions: Whether to show navigation instructions
        """
        self.title = title
        self.options = options
        self.statuses = statuses or [None] * len(options)
        self.allow_cancel = allow_cancel
        self.show_instructions = show_instructions
        
        # Current selection index
        self.selected_index = 0
        
        # Find first online user if statuses provided
        if statuses:
            for i, status in enumerate(statuses):
                if status:  # First online user
                    self.selected_index = i
                    break
    
    def _get_key(self) -> str:
        """
        Read a single key press from terminal.
        
        Returns:
            Key identifier: 'up', 'down', 'enter', 'escape', or the character
        """
        if sys.platform == 'win32':
            return self._get_key_windows()
        else:
            return self._get_key_unix()
    
    def _get_key_windows(self) -> str:
        """Get key press on Windows."""
        key = msvcrt.getch()
        
        # Check for special keys (arrow keys start with 0xe0 or 0x00)
        if key in (b'\xe0', b'\x00'):
            key2 = msvcrt.getch()
            if key2 == b'H':  # Up arrow
                return 'up'
            elif key2 == b'P':  # Down arrow
                return 'down'
            elif key2 == b'K':  # Left arrow
                return 'left'
            elif key2 == b'M':  # Right arrow
                return 'right'
            return 'unknown'
        
        # Enter key
        if key == b'\r':
            return 'enter'
        
        # Escape key
        if key == b'\x1b':
            return 'escape'
        
        # Regular character
        try:
            return key.decode('utf-8')
        except:
            return 'unknown'
    
    def _get_key_unix(self) -> str:
        """Get key press on Unix/Linux/Mac."""
        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        
        try:
            # Set terminal to raw mode
            tty.setraw(fd)
            
            # Read first character
            ch = sys.stdin.read(1)
            
            # Check for escape sequence (arrow keys)
            if ch == '\x1b':
                # Try to read more characters (non-blocking would be better)
                ch2 = sys.stdin.read(1)
                if ch2 == '[':
                    ch3 = sys.stdin.read(1)
                    if ch3 == 'A':
                        return 'up'
                    elif ch3 == 'B':
                        return 'down'
                    elif ch3 == 'C':
                        return 'right'
                    elif ch3 == 'D':
                        return 'left'
                # Just escape key
                return 'escape'
            
            # Enter key
            if ch == '\r' or ch == '\n':
                return 'enter'
            
            # Ctrl+C
            if ch == '\x03':
                raise KeyboardInterrupt
            
            return ch
        
        finally:
            # Restore terminal settings
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
    
    def _render(self) -> str:
        """
        Render the menu as a string.
        
        Returns:
            Formatted menu string
        """
        lines = []
        
        # Calculate width based on longest option
        max_option_len = max(len(opt) for opt in self.options) if self.options else 10
        width = max(40, max_option_len + 20)
        
        # Box characters
        tl, tr, bl, br = "╔", "╗", "╚", "╝"
        h, v = "═", "║"
        
        border_color = ChatColors.MENU_BORDER
        title_color = ChatColors.MENU_TITLE
        
        # Top border
        lines.append(Colors.colorize(f"{tl}{h * (width - 2)}{tr}", border_color))
        
        # Title
        title_padded = self.title.center(width - 2)
        lines.append(
            Colors.colorize(v, border_color) +
            Colors.colorize(title_padded, title_color) +
            Colors.colorize(v, border_color)
        )
        
        # Separator
        lines.append(Colors.colorize(f"{v}{h * (width - 2)}{v}", border_color))
        
        # Options
        for i, option in enumerate(self.options):
            is_selected = (i == self.selected_index)
            status = self.statuses[i] if i < len(self.statuses) else None
            
            # Build option line
            if is_selected:
                # Highlighted selection
                pointer = Colors.colorize("▶ ", Colors.BRIGHT_CYAN, Colors.BOLD)
                
                if status is not None:
                    status_icon = Colors.colorize("● ", Colors.BRIGHT_GREEN) if status else Colors.colorize("○ ", Colors.DIM)
                    option_text = Colors.colorize(option, Colors.BRIGHT_CYAN, Colors.BOLD)
                else:
                    status_icon = ""
                    option_text = Colors.colorize(option, Colors.BRIGHT_CYAN, Colors.BOLD)
            else:
                # Normal option
                pointer = "  "
                
                if status is not None:
                    status_icon = Colors.colorize("● ", Colors.BRIGHT_GREEN) if status else Colors.colorize("○ ", Colors.DIM)
                    if status:
                        option_text = option
                    else:
                        option_text = Colors.colorize(option, Colors.DIM)
                else:
                    status_icon = ""
                    option_text = option
            
            # Pad the line
            # Note: We need to calculate visible length (without color codes)
            visible_content = f"{Colors.strip_colors(pointer)}{Colors.strip_colors(status_icon)}{Colors.strip_colors(option_text)}"
            padding_needed = width - 4 - len(visible_content)
            padding = " " * max(0, padding_needed)
            
            line_content = f" {pointer}{status_icon}{option_text}{padding} "
            
            lines.append(
                Colors.colorize(v, border_color) +
                line_content +
                Colors.colorize(v, border_color)
            )
        
        # Instructions
        if self.show_instructions:
            lines.append(Colors.colorize(f"{v}{h * (width - 2)}{v}", border_color))
            
            instructions = "↑/↓: Navigate  Enter: Select"
            if self.allow_cancel:
                instructions += "  Esc: Cancel"
            
            instr_padded = instructions.center(width - 2)
            lines.append(
                Colors.colorize(v, border_color) +
                Colors.colorize(instr_padded, Colors.DIM) +
                Colors.colorize(v, border_color)
            )
        
        # Bottom border
        lines.append(Colors.colorize(f"{bl}{h * (width - 2)}{br}", border_color))
        
        return '\n'.join(lines)
    
    def _clear_menu(self, line_count: int):
        """
        Clear the menu from screen.
        
        Args:
            line_count: Number of lines to clear
        """
        # Move cursor up and clear each line
        for _ in range(line_count):
            sys.stdout.write('\033[A')  # Move up
            sys.stdout.write('\033[2K')  # Clear line
        sys.stdout.write('\r')  # Return to start of line
        sys.stdout.flush()
    
    def show(self) -> Optional[str]:
        """
        Display the menu and wait for user selection.
        
        Returns:
            Selected option string, or None if cancelled
        """
        if not self.options:
            print(ChatColors.error_message("No options available"))
            return None
        
        # Render initial menu
        menu_str = self._render()
        line_count = menu_str.count('\n') + 1
        print(menu_str)
        
        try:
            while True:
                key = self._get_key()
                
                if key == 'up':
                    # Move selection up
                    self.selected_index = (self.selected_index - 1) % len(self.options)
                
                elif key == 'down':
                    # Move selection down
                    self.selected_index = (self.selected_index + 1) % len(self.options)
                
                elif key == 'enter':
                    # Select current option
                    self._clear_menu(line_count)
                    return self.options[self.selected_index]
                
                elif key == 'escape' and self.allow_cancel:
                    # Cancel
                    self._clear_menu(line_count)
                    return None
                
                # Redraw menu
                self._clear_menu(line_count)
                menu_str = self._render()
                line_count = menu_str.count('\n') + 1
                print(menu_str)
        
        except KeyboardInterrupt:
            self._clear_menu(line_count)
            return None


class UserSelectionMenu(InteractiveMenu):
    """
    Specialized menu for selecting users from a list.
    
    Shows online/offline status and allows filtering.
    """
    
    def __init__(
        self,
        users: List[Tuple[str, bool]],
        title: str = "Select User",
        show_offline: bool = True,
        allow_cancel: bool = True
    ):
        """
        Initialize user selection menu.
        
        Args:
            users: List of (username, is_online) tuples
            title: Menu title
            show_offline: Whether to show offline users
            allow_cancel: Whether ESC can cancel
        """
        # Filter and sort users
        if show_offline:
            # Online users first, then offline
            sorted_users = sorted(users, key=lambda x: (not x[1], x[0]))
        else:
            sorted_users = [(u, s) for u, s in users if s]
        
        self.user_data = sorted_users
        
        # Extract names and statuses for parent class
        options = [u[0] for u in sorted_users]
        statuses = [u[1] for u in sorted_users]
        
        super().__init__(
            title=title,
            options=options,
            statuses=statuses,
            allow_cancel=allow_cancel
        )
    
    def get_selected_user(self) -> Optional[Tuple[str, bool]]:
        """
        Show menu and return selected user data.
        
        Returns:
            Tuple of (username, is_online) or None if cancelled
        """
        selected_name = self.show()
        
        if selected_name:
            # Find the user data
            for username, is_online in self.user_data:
                if username == selected_name:
                    return (username, is_online)
        
        return None


class ChatSelectionMenu(InteractiveMenu):
    
    """
    Menu for selecting between DM chats and group chats.
    """
    
    def __init__(
        self,
        dm_users: List[Tuple[str, bool]] = None,
        groups: List[str] = None,
        title: str = "Select Chat"
    ):
        """
        Initialize chat selection menu.
        
        Args:
            dm_users: List of (username, is_online) tuples
            groups: List of group names
            title: Menu title
        """
        self.dm_users = dm_users or []
        self.groups = groups or []
        
        options = []
        statuses = []
        self.option_types = []
        
        # Add DM section if there are users
        if self.dm_users:
            options.append(Colors.colorize("── Direct Messages ──", Colors.DIM))
            statuses.append(None)
            self.option_types.append('header')
            
            for username, is_online in sorted(self.dm_users, key=lambda x: (not x[1], x[0])):
                options.append(f"  @{username}")
                statuses.append(is_online)
                self.option_types.append(('dm', username, is_online))
        
        # Add Groups section if there are groups
        if self.groups:
            options.append(Colors.colorize("── Group Chats ──", Colors.DIM))
            statuses.append(None)
            self.option_types.append('header')
            
            for group in sorted(self.groups):
                options.append(f"  #{group}")
                statuses.append(True)  # Groups are always "available"
                self.option_types.append(('group', group, True))
        
        # Handle empty case
        if not options:
            # Add a placeholder so the menu doesn't crash
            options.append(Colors.colorize("  (No chats available)", Colors.DIM))
            statuses.append(None)
            self.option_types.append('empty')
        
        super().__init__(
            title=title,
            options=options,
            statuses=statuses,
            allow_cancel=True
        )
        
        self._skip_headers()
    
    def _skip_headers(self):
        """Ensure selection starts on a valid option."""
        while (self.selected_index < len(self.option_types) and 
               self.option_types[self.selected_index] in ['header', 'empty']):
            self.selected_index += 1
        
        # If we went past the end, wrap to 0
        if self.selected_index >= len(self.option_types):
            self.selected_index = 0
    
    def show(self) -> Optional[Tuple[str, str, bool]]:
        """
        Show menu and return selection.
        
        Returns:
            Tuple of (type, name, is_online) where type is 'dm' or 'group'
            or None if cancelled or empty
        """
        # Check if there are any valid options
        has_valid_options = any(
            opt not in ['header', 'empty'] 
            for opt in self.option_types
        )
        
        if not has_valid_options:
            return None
        
        menu_str = self._render()
        line_count = menu_str.count('\n') + 1
        print(menu_str)
        
        try:
            while True:
                key = self._get_key()
                
                if key == 'up':
                    new_index = self.selected_index - 1
                    while new_index >= 0 and self.option_types[new_index] in ['header', 'empty']:
                        new_index -= 1
                    if new_index >= 0:
                        self.selected_index = new_index
                    else:
                        # Wrap to bottom
                        self.selected_index = len(self.options) - 1
                        while self.option_types[self.selected_index] in ['header', 'empty']:
                            self.selected_index -= 1
                
                elif key == 'down':
                    new_index = self.selected_index + 1
                    while new_index < len(self.options) and self.option_types[new_index] in ['header', 'empty']:
                        new_index += 1
                    if new_index < len(self.options):
                        self.selected_index = new_index
                    else:
                        # Wrap to top
                        self.selected_index = 0
                        while self.option_types[self.selected_index] in ['header', 'empty']:
                            self.selected_index += 1
                
                elif key == 'enter':
                    self._clear_menu(line_count)
                    option_data = self.option_types[self.selected_index]
                    
                    if option_data in ['header', 'empty']:
                        continue
                    
                    if option_data[0] == 'dm':
                        return ('dm', option_data[1], option_data[2])
                    elif option_data[0] == 'group':
                        return ('group', option_data[1], True)
                
                elif key == 'escape':
                    self._clear_menu(line_count)
                    return None
                
                self._clear_menu(line_count)
                menu_str = self._render()
                line_count = menu_str.count('\n') + 1
                print(menu_str)
        
        except KeyboardInterrupt:
            self._clear_menu(line_count)
            return None


# Demo function
def demo():
    """Demonstrate the interactive menus."""
    print("\n" + "=" * 50)
    print(Colors.colorize("INTERACTIVE MENU DEMO", Colors.BOLD, Colors.MAGENTA))
    print("=" * 50 + "\n")
    
    # Demo 1: Simple menu
    print(Colors.colorize("Demo 1: Simple Menu", Colors.BOLD))
    print("-" * 30)
    
    menu = InteractiveMenu(
        "Select Option",
        ["Option A", "Option B", "Option C", "Exit"]
    )
    result = menu.show()
    print(f"You selected: {result}\n")
    
    # Demo 2: User selection
    print(Colors.colorize("Demo 2: User Selection", Colors.BOLD))
    print("-" * 30)
    
    users = [
        ("alice", True),
        ("bob", False),
        ("charlie", True),
        ("david", False),
        ("eve", True)
    ]
    
    user_menu = UserSelectionMenu(users, "Select User to Message")
    result = user_menu.get_selected_user()
    if result:
        print(f"You selected: {result[0]} (online: {result[1]})\n")
    else:
        print("Cancelled\n")
    
    # Demo 3: Chat selection (with groups placeholder)
    print(Colors.colorize("Demo 3: Chat Selection", Colors.BOLD))
    print("-" * 30)
    
    chat_menu = ChatSelectionMenu(
        dm_users=users,
        groups=["general", "random", "project-x"],
        title="Select Chat"
    )
    result = chat_menu.show()
    if result:
        print(f"You selected: {result}\n")
    else:
        print("Cancelled\n")


if __name__ == "__main__":
    demo()