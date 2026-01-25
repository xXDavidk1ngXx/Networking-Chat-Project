"""
animations.py - Terminal animations for the chat client.

Provides various animation effects for a more engaging user experience.
"""

import sys
import time

# Try to import colors, fallback if not available
try:
    from Shared.colors import Colors
except ImportError:
    try:
        from colors import Colors
    except ImportError:
        class Colors:
            CYAN = '\033[96m'
            GREEN = '\033[92m'
            YELLOW = '\033[93m'
            MAGENTA = '\033[95m'
            RED = '\033[91m'
            BLUE = '\033[94m'
            WHITE = '\033[97m'
            BRIGHT_CYAN = '\033[96m'
            BRIGHT_GREEN = '\033[92m'
            BRIGHT_YELLOW = '\033[93m'
            BOLD = '\033[1m'
            DIM = '\033[2m'
            RESET = '\033[0m'
            
            @classmethod
            def colorize(cls, text, *colors):
                color_str = ''.join(colors)
                return f"{color_str}{text}{cls.RESET}"


class TerminalAnimations:
    """Collection of terminal animations."""
    
    # Spinner frames
    SPINNERS = {
        'dots': ['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏'],
        'dots2': ['⣾', '⣽', '⣻', '⢿', '⡿', '⣟', '⣯', '⣷'],
    }
    
    @staticmethod
    def clear_line():
        """Clear the current line."""
        sys.stdout.write('\r\033[K')
        sys.stdout.flush()
    
    @staticmethod
    def hide_cursor():
        """Hide the terminal cursor."""
        sys.stdout.write('\033[?25l')
        sys.stdout.flush()
    
    @staticmethod
    def show_cursor():
        """Show the terminal cursor."""
        sys.stdout.write('\033[?25h')
        sys.stdout.flush()
    
    # ==================== TYPING EFFECT ====================
    
    @staticmethod
    def typing_effect(text: str, delay: float = 0.02, color: str = None, newline: bool = True):
        """
        Print text with a typewriter effect.
        
        Args:
            text: Text to print
            delay: Delay between characters
            color: Optional color code
            newline: Whether to add newline at end
        """
        if color:
            sys.stdout.write(color)
        
        for char in text:
            sys.stdout.write(char)
            sys.stdout.flush()
            time.sleep(delay)
        
        if color:
            sys.stdout.write(Colors.RESET)
        
        if newline:
            sys.stdout.write('\n')
        sys.stdout.flush()
    
    # ==================== LOADING SPINNER ====================
    
    @staticmethod
    def spinner(message: str, duration: float = 1.0, spinner_type: str = 'dots'):
        """
        Show a loading spinner for a duration.
        
        Args:
            message: Message to show with spinner
            duration: How long to spin
            spinner_type: Type of spinner animation
        """
        frames = TerminalAnimations.SPINNERS.get(spinner_type, TerminalAnimations.SPINNERS['dots'])
        
        TerminalAnimations.hide_cursor()
        start_time = time.time()
        frame_idx = 0
        
        try:
            while time.time() - start_time < duration:
                frame = frames[frame_idx % len(frames)]
                colored_frame = Colors.colorize(frame, Colors.CYAN)
                sys.stdout.write(f'\r  {colored_frame} {message}')
                sys.stdout.flush()
                time.sleep(0.08)
                frame_idx += 1
            
            # Clear and show completion
            TerminalAnimations.clear_line()
            sys.stdout.write(f'\r  {Colors.colorize("✓", Colors.BRIGHT_GREEN)} {message}\n')
            sys.stdout.flush()
        finally:
            TerminalAnimations.show_cursor()
    
    # ==================== FADE IN LINES ====================
    
    @staticmethod
    def fade_in_lines(lines: list, delay: float = 0.03):
        """
        Print lines with a fade-in effect (line by line).
        
        Args:
            lines: List of (text, color) tuples or just strings
            delay: Delay between lines
        """
        for line in lines:
            if isinstance(line, tuple):
                text, color = line
                print(Colors.colorize(text, color))
            else:
                print(line)
            time.sleep(delay)
    
    # ==================== MAIN ANIMATED BANNER ====================
    
    @staticmethod
    def animated_banner():
        """Display the animated chat banner."""
        TerminalAnimations.hide_cursor()
        
        try:
            # Banner lines - "TERMINAL" in ASCII art
            terminal_lines = [
                "████████╗███████╗██████╗ ███╗   ███╗██╗███╗   ██╗ █████╗ ██╗     ",
                "╚══██╔══╝██╔════╝██╔══██╗████╗ ████║██║████╗  ██║██╔══██╗██║     ",
                "   ██║   █████╗  ██████╔╝██╔████╔██║██║██╔██╗ ██║███████║██║     ",
                "   ██║   ██╔══╝  ██╔══██╗██║╚██╔╝██║██║██║╚██╗██║██╔══██║██║     ",
                "   ██║   ███████╗██║  ██║██║ ╚═╝ ██║██║██║ ╚████║██║  ██║███████╗",
                "   ╚═╝   ╚══════╝╚═╝  ╚═╝╚═╝     ╚═╝╚═╝╚═╝  ╚═══╝╚═╝  ╚═╝╚══════╝",
            ]
            
            # "CHAT-APP" in ASCII art
            chatapp_lines = [
                " ██████╗██╗  ██╗ █████╗ ████████╗       █████╗ ██████╗ ██████╗ ",
                "██╔════╝██║  ██║██╔══██╗╚══██╔══╝      ██╔══██╗██╔══██╗██╔══██╗",
                "██║     ███████║███████║   ██║   █████╗███████║██████╔╝██████╔╝",
                "██║     ██╔══██║██╔══██║   ██║   ╚════╝██╔══██║██╔═══╝ ██╔═══╝ ",
                "╚██████╗██║  ██║██║  ██║   ██║         ██║  ██║██║     ██║     ",
                " ╚═════╝╚═╝  ╚═╝╚═╝  ╚═╝   ╚═╝         ╚═╝  ╚═╝╚═╝     ╚═╝     ",
            ]
            
            print()
            
            # Print "TERMINAL" with animation
            for line in terminal_lines:
                print(Colors.colorize(f"  {line}", Colors.BRIGHT_CYAN, Colors.BOLD))
                time.sleep(0.03)
            
            print()  # Small gap between words
            
            # Print "CHAT-APP" with animation
            for line in chatapp_lines:
                print(Colors.colorize(f"  {line}", Colors.BRIGHT_GREEN, Colors.BOLD))
                time.sleep(0.03)
            
            time.sleep(0.15)
            
            # Separator line
            print()
            separator = "─" * 68
            print(Colors.colorize(f"  {separator}", Colors.DIM))
            print()
            
            # Taglines with typing effect
            TerminalAnimations.typing_effect(
                "          ★ The #1 developer chat app ★",
                delay=0.015,
                color=Colors.BRIGHT_YELLOW + Colors.BOLD
            )
            
            time.sleep(0.1)
            
            TerminalAnimations.typing_effect(
                "             Never leave your terminal",
                delay=0.015,
                color=Colors.WHITE
            )
            
            print()
            
            # Version info (no animation, just appears)
            version_text = "           (v3.0 - Now with Group Chat!)"
            print(Colors.colorize(version_text, Colors.DIM))
            
            print()
            print(Colors.colorize(f"  {separator}", Colors.DIM))
            print()
            
        finally:
            TerminalAnimations.show_cursor()
    
    # ==================== SIMPLE BANNER (FALLBACK) ====================
    
    @staticmethod
    def simple_banner():
        """Display a simple non-animated banner as fallback."""
        banner = """
  ████████╗███████╗██████╗ ███╗   ███╗██╗███╗   ██╗ █████╗ ██╗     
  ╚══██╔══╝██╔════╝██╔══██╗████╗ ████║██║████╗  ██║██╔══██╗██║     
     ██║   █████╗  ██████╔╝██╔████╔██║██║██╔██╗ ██║███████║██║     
     ██║   ██╔══╝  ██╔══██╗██║╚██╔╝██║██║██║╚██╗██║██╔══██║██║     
     ██║   ███████╗██║  ██║██║ ╚═╝ ██║██║██║ ╚████║██║  ██║███████╗
     ╚═╝   ╚══════╝╚═╝  ╚═╝╚═╝     ╚═╝╚═╝╚═╝  ╚═══╝╚═╝  ╚═╝╚══════╝

   ██████╗██╗  ██╗ █████╗ ████████╗       █████╗ ██████╗ ██████╗ 
  ██╔════╝██║  ██║██╔══██╗╚══██╔══╝      ██╔══██╗██╔══██╗██╔══██╗
  ██║     ███████║███████║   ██║   █████╗███████║██████╔╝██████╔╝
  ██║     ██╔══██║██╔══██║   ██║   ╚════╝██╔══██║██╔═══╝ ██╔═══╝ 
  ╚██████╗██║  ██║██║  ██║   ██║         ██║  ██║██║     ██║     
   ╚═════╝╚═╝  ╚═╝╚═╝  ╚═╝   ╚═╝         ╚═╝  ╚═╝╚═╝     ╚═╝     

  ────────────────────────────────────────────────────────────────

          ★ The #1 developer chat app ★
             Never leave your terminal
           (v3.0 - Now with Group Chat!)

  ────────────────────────────────────────────────────────────────
"""
        print(Colors.colorize(banner, Colors.CYAN, Colors.BOLD))
    
    # ==================== CONNECTION ANIMATION ====================
    
    @staticmethod
    def connection_animation(host: str, port: int):
        """
        Show a simple connection animation.
        
        Args:
            host: Server host
            port: Server port
        """
        print()
        TerminalAnimations.spinner(f"Connecting to {host}:{port}...", duration=0.6)
    
    # ==================== WELCOME MESSAGE ====================
    
    @staticmethod
    def welcome_user(username: str):
        """
        Show a welcome message for the user.
        
        Args:
            username: The logged in username
        """
        print()
        
        # Simple welcome with color
        username_colored = Colors.colorize(username, Colors.BRIGHT_CYAN, Colors.BOLD)
        welcome_text = f"  ✨ Welcome, {username_colored}!"
        print(Colors.colorize(welcome_text, Colors.BRIGHT_GREEN))
        
        print()


# ==================== CONVENIENCE FUNCTIONS ====================

def animate_startup():
    """Run the startup animation sequence."""
    try:
        TerminalAnimations.animated_banner()
    except Exception:
        # Fallback to simple banner
        try:
            TerminalAnimations.simple_banner()
        except Exception:
            print("\n  === Terminal Chat-App v3.0 ===\n")

def animate_connection(host: str, port: int):
    """Run connection animation."""
    try:
        TerminalAnimations.connection_animation(host, port)
    except Exception:
        print(f"  Connecting to {host}:{port}...")

def animate_welcome(username: str):
    """Run welcome animation."""
    try:
        TerminalAnimations.welcome_user(username)
    except Exception:
        print(f"\n  Welcome, {username}!\n")


# ==================== TEST ====================

if __name__ == "__main__":
    print("\n=== Testing Animations ===\n")
    
    print("1. Animated Banner:")
    animate_startup()
    
    print("\n2. Connection Animation:")
    animate_connection("127.0.0.1", 5555)
    
    print("\n3. Welcome Message:")
    animate_welcome("TestUser")
    
    print("\n=== Test complete! ===\n")