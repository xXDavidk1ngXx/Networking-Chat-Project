"""
chat_session.py - Chat session management for the client.

This module manages the "active chat" state, tracking which user
or group the client is currently chatting with.

Features:
- Track current chat partner (user or group)
- Manage chat mode state
- Format messages for current chat
- Handle chat switching
- Non-disruptive notifications for messages from other users
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List, Tuple, Dict
from enum import Enum

# Import colors
try:
    from Shared.colors import Colors, ChatColors
except ImportError:
    try:
        from colors import Colors, ChatColors
    except ImportError:
        # Fallback
        class Colors:
            RESET = ''
            BOLD = ''
            DIM = ''
            BRIGHT_CYAN = ''
            BRIGHT_GREEN = ''
            BRIGHT_YELLOW = ''
            YELLOW = ''
            MAGENTA = ''
            WHITE = ''
            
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
            
            @classmethod
            def incoming_dm(cls, sender, content):
                return f"[{sender}] {content}"


class ChatType(Enum):
    """Type of chat session."""
    NONE = "none"           # No active chat (general mode)
    DIRECT = "direct"       # Direct message with a user
    GROUP = "group"         # Group chat (for future use)


@dataclass
class ChatMessage:
    """A message in the chat session."""
    sender: str
    content: str
    timestamp: datetime = field(default_factory=datetime.now)
    is_outgoing: bool = False
    delivered: bool = True


class ChatSession:
    """
    Manages the current chat session state.
    
    This tracks who the user is currently chatting with and
    handles message routing accordingly.
    """
    
    def __init__(self, username: str):
        """
        Initialize chat session manager.
        
        Args:
            username: The current user's username
        """
        self.username = username
        
        # Current chat state
        self.chat_type: ChatType = ChatType.NONE
        self.chat_target: Optional[str] = None
        self.target_online: bool = False
        
        # Local message cache
        self.current_chat_messages: List[ChatMessage] = []
        
        # Unread message notifications: {username: (count, last_message_preview)}
        self.unread_notifications: Dict[str, Tuple[int, str]] = {}
        
        # Flag to indicate new notifications since last prompt
        self.has_new_notifications: bool = False
    
    def is_in_chat(self) -> bool:
        """Check if currently in an active chat."""
        return self.chat_type != ChatType.NONE and self.chat_target is not None
    
    def get_current_target(self) -> Optional[str]:
        """Get the current chat target."""
        return self.chat_target
    
    def enter_chat(self, target: str, chat_type: ChatType = ChatType.DIRECT, is_online: bool = True):
        """Enter a chat with a user or group."""
        self.chat_type = chat_type
        self.chat_target = target
        self.target_online = is_online
        self.current_chat_messages = []
        
        # Clear unread for this chat
        if target in self.unread_notifications:
            del self.unread_notifications[target]
    
    def exit_chat(self):
        """Exit current chat and return to general mode."""
        self.chat_type = ChatType.NONE
        self.chat_target = None
        self.target_online = False
        self.current_chat_messages = []
    
    def update_target_status(self, is_online: bool):
        """Update the online status of current chat target."""
        self.target_online = is_online
    
    def add_unread_notification(self, from_user: str, message_preview: str = ""):
        """
        Add an unread message notification.
        
        Args:
            from_user: Username who sent the message
            message_preview: Short preview of the message
        """
        if from_user in self.unread_notifications:
            count, _ = self.unread_notifications[from_user]
            self.unread_notifications[from_user] = (count + 1, message_preview)
        else:
            self.unread_notifications[from_user] = (1, message_preview)
        
        self.has_new_notifications = True
    
    def get_unread_count(self, from_user: str) -> int:
        """Get unread count from a specific user."""
        if from_user in self.unread_notifications:
            return self.unread_notifications[from_user][0]
        return 0
    
    def get_total_unread(self) -> int:
        """Get total unread messages."""
        return sum(count for count, _ in self.unread_notifications.values())
    
    def clear_unread(self, from_user: str):
        """Clear unread count for a user."""
        if from_user in self.unread_notifications:
            del self.unread_notifications[from_user]
    
    def clear_notification_flag(self):
        """Clear the new notification flag."""
        self.has_new_notifications = False
    
    def format_header(self) -> str:
        """Format the chat header for display."""
        if not self.is_in_chat():
            return self._format_general_header()
        
        if self.chat_type == ChatType.DIRECT:
            return self._format_dm_header()
        elif self.chat_type == ChatType.GROUP:
            return self._format_group_header()
        
        return ""
    
    def _format_general_header(self) -> str:
        """Format header for general mode."""
        border_char = "═"
        width = 54
        
        lines = []
        
        # Top border
        top_border = Colors.colorize("╔" + border_char * (width - 2) + "╗", ChatColors.MENU_BORDER)
        lines.append(top_border)
        
        # Title
        title = "  📋 General Mode - Not in a chat"
        title_padded = title.ljust(width - 3)
        lines.append(
            Colors.colorize("║", ChatColors.MENU_BORDER) +
            Colors.colorize(title_padded, Colors.BOLD, Colors.WHITE) +
            Colors.colorize("║", ChatColors.MENU_BORDER)
        )
        
        # Hint
        hint = "  Type @ to start a chat, HELP for commands"
        hint_padded = hint.ljust(width - 3)
        lines.append(
            Colors.colorize("║", ChatColors.MENU_BORDER) +
            Colors.colorize(hint_padded, Colors.DIM) +
            Colors.colorize("║", ChatColors.MENU_BORDER)
        )
        
        # Bottom border
        bottom_border = Colors.colorize("╚" + border_char * (width - 2) + "╝", ChatColors.MENU_BORDER)
        lines.append(bottom_border)
        
        # Show unread notifications if any
        if self.unread_notifications:
            lines.append("")
            lines.append(self._format_unread_summary())
        
        return '\n'.join(lines)
    
    def _format_dm_header(self) -> str:
        """Format header for DM chat mode."""
        border_char = "═"
        width = 54
        
        lines = []
        
        # Top border
        top_border = Colors.colorize("╔" + border_char * (width - 2) + "╗", ChatColors.MENU_BORDER)
        lines.append(top_border)
        
        # Chat target with status
        if self.target_online:
            status_icon = Colors.colorize("●", Colors.BRIGHT_GREEN)
            status_text = Colors.colorize("online", Colors.BRIGHT_GREEN)
        else:
            status_icon = Colors.colorize("○", Colors.DIM)
            status_text = Colors.colorize("offline - messages queued", Colors.DIM)
        
        target_name = Colors.colorize(self.chat_target, Colors.BOLD, Colors.CYAN)
        title = f"  💬 Chatting with: {target_name} ({status_icon} {status_text})"
        
        # We need to pad without color codes
        visible_title = f"  💬 Chatting with: {self.chat_target} (● {'online' if self.target_online else 'offline - messages queued'})"
        padding = width - 3 - len(visible_title) + len(title) - len(visible_title)
        
        lines.append(
            Colors.colorize("║", ChatColors.MENU_BORDER) +
            title + " " * max(0, width - 3 - len(Colors.strip_colors(title))) +
            Colors.colorize("║", ChatColors.MENU_BORDER)
        )
        
        # Commands hint
        hint = "  Commands: /switch /back /help  |  Just type to send"
        hint_padded = hint.ljust(width - 3)
        lines.append(
            Colors.colorize("║", ChatColors.MENU_BORDER) +
            Colors.colorize(hint_padded, Colors.DIM) +
            Colors.colorize("║", ChatColors.MENU_BORDER)
        )
        
        # Bottom border
        bottom_border = Colors.colorize("╚" + border_char * (width - 2) + "╝", ChatColors.MENU_BORDER)
        lines.append(bottom_border)
        
        return '\n'.join(lines)
    
    def _format_group_header(self) -> str:
        """Format header for group chat mode."""
        border_char = "═"
        width = 54
        
        lines = []
        
        top_border = Colors.colorize("╔" + border_char * (width - 2) + "╗", ChatColors.MENU_BORDER)
        lines.append(top_border)
        
        group_name = Colors.colorize(f"#{self.chat_target}", Colors.BOLD, Colors.MAGENTA)
        title = f"  👥 Group Chat: {group_name}"
        
        lines.append(
            Colors.colorize("║", ChatColors.MENU_BORDER) +
            title.ljust(width - 3 + len(title) - len(Colors.strip_colors(title))) +
            Colors.colorize("║", ChatColors.MENU_BORDER)
        )
        
        hint = "  Commands: /switch /back /help  |  Just type to send"
        hint_padded = hint.ljust(width - 3)
        lines.append(
            Colors.colorize("║", ChatColors.MENU_BORDER) +
            Colors.colorize(hint_padded, Colors.DIM) +
            Colors.colorize("║", ChatColors.MENU_BORDER)
        )
        
        bottom_border = Colors.colorize("╚" + border_char * (width - 2) + "╝", ChatColors.MENU_BORDER)
        lines.append(bottom_border)
        
        return '\n'.join(lines)
    
    def _format_unread_summary(self) -> str:
        """Format summary of unread messages."""
        if not self.unread_notifications:
            return ""
        
        lines = []
        
        header = Colors.colorize("📬 Unread Messages:", Colors.BRIGHT_YELLOW, Colors.BOLD)
        lines.append(header)
        
        for username, (count, preview) in self.unread_notifications.items():
            user_colored = Colors.colorize(username, Colors.BOLD)
            count_colored = Colors.colorize(f"({count})", Colors.BRIGHT_YELLOW)
            lines.append(f"   • {user_colored} {count_colored}")
        
        hint = Colors.colorize("   Type @ to open and reply", Colors.DIM)
        lines.append(hint)
        
        return '\n'.join(lines)
    
    def format_notification_bar(self, from_user: str) -> str:
        """
        Format a non-disruptive notification bar for messages from other users.
        
        This appears when in chat mode and receiving a message from someone else.
        
        Args:
            from_user: Username who sent the message
            
        Returns:
            Formatted notification bar
        """
        count = self.get_unread_count(from_user)
        
        # Create a visible notification bar
        user_colored = Colors.colorize(from_user, Colors.BOLD, Colors.BRIGHT_YELLOW)
        
        if count > 1:
            count_str = Colors.colorize(f"({count} messages)", Colors.BRIGHT_YELLOW)
        else:
            count_str = Colors.colorize("(1 message)", Colors.BRIGHT_YELLOW)
        
        # Build the notification bar with borders
        icon = "📬"
        hint = Colors.colorize("/switch to reply", Colors.DIM)
        
        # Create bordered notification
        border_color = Colors.YELLOW
        left = Colors.colorize("┌─", border_color)
        right = Colors.colorize("─┐", border_color)
        
        notification = f"\n{left} {icon} New message from {user_colored} {count_str} ─ {hint} {right}\n"
        
        return notification
    
    def format_prompt(self) -> str:
        """Format the input prompt based on current state."""
        if self.is_in_chat():
            if self.chat_type == ChatType.DIRECT:
                target = Colors.colorize(self.chat_target, Colors.CYAN)
                arrow = Colors.colorize(">", Colors.DIM)
                return f"[@{target}]{arrow} "
            elif self.chat_type == ChatType.GROUP:
                target = Colors.colorize(self.chat_target, Colors.MAGENTA)
                arrow = Colors.colorize(">", Colors.DIM)
                return f"[#{target}]{arrow} "
        
        return Colors.colorize("> ", Colors.WHITE)
    
    
    def format_outgoing_message(self, content: str, queued: bool = False) -> str:
        """Format an outgoing message for display."""
        time_str = datetime.now().strftime("%H:%M")
        prefix = Colors.colorize(f"[{time_str}]", Colors.DIM)
        you = Colors.colorize("You", Colors.BOLD, Colors.CYAN)
        content_colored = Colors.colorize(content, Colors.BRIGHT_CYAN)
        
        if queued:
            status = Colors.colorize(" (queued)", Colors.YELLOW)
            return f"{prefix} {you}: {content_colored}{status}"
        else:
            return f"{prefix} {you}: {content_colored}"
    
    def format_incoming_message(self, sender: str, content: str) -> str:
        """Format an incoming message from the current chat partner."""
        time_str = datetime.now().strftime("%H:%M")
        prefix = Colors.colorize(f"[{time_str}]", Colors.DIM)
        sender_colored = Colors.colorize(sender, Colors.BOLD, Colors.GREEN)
        content_colored = Colors.colorize(content, Colors.BRIGHT_GREEN)
        
        return f"{prefix} {sender_colored}: {content_colored}"
    

    #for group
    def enter_group_chat(self, group_name: str):
        """
        Enter a group chat.
        
        Args:
            group_name: Name of the group
        """
        self.chat_type = ChatType.GROUP
        self.chat_target = group_name
        self.target_online = True  # Groups are always "online"
        self.current_chat_messages = []
        
        # Clear unread for this group
        group_key = f"#{group_name}"
        if group_key in self.unread_notifications:
            del self.unread_notifications[group_key]



def create_chat_mode_help() -> str:
    """Create help text for chat mode commands."""
    border = Colors.colorize("═" * 50, ChatColors.MENU_BORDER)
    
    lines = [
        "",
        border,
        Colors.colorize("  💬 Chat Mode Commands:", Colors.BOLD, Colors.MAGENTA),
        border,
        "",
        Colors.colorize("  In chat mode, all commands start with /", Colors.YELLOW),
        Colors.colorize("  Any other text is sent as a message.", Colors.DIM),
        "",
    ]
    
    commands = [
        ("(just type)", "Send message to current chat partner"),
        ("", ""),
        ("/@ or /switch", "Open menu to switch to different chat"),
        ("/back or /b", "Exit chat mode, return to general"),
        ("/info", "Show current chat info"),
        ("", ""),
        ("/list", "Show all users (online/offline)"),
        ("/groups", "Show your groups"),
        ("/history", "Show your chat history"),
        ("/stats", "Show server statistics"),
        ("", ""),
        ("/help", "Show this help"),
        ("/ghelp", "Show group commands help"),
        ("/ghelp <cmd>", "Help for specific group command"),
        ("/quit", "Disconnect from server"),
    ]
    
    for cmd, desc in commands:
        if cmd == "":
            lines.append("")
        else:
            cmd_colored = Colors.colorize(cmd, Colors.CYAN)
            lines.append(f"  {cmd_colored:<22} - {desc}")
    
    lines.append("")
    lines.append(border)
    lines.append("")
    
    return '\n'.join(lines)


def create_general_mode_help() -> str:
    """Create help text for general mode commands."""
    border = Colors.colorize("═" * 55, ChatColors.MENU_BORDER)
    
    lines = [
        "",
        border,
        Colors.colorize("  📋 General Mode Commands:", Colors.BOLD, Colors.MAGENTA),
        border,
        "",
    ]
    
    commands = [
        ("@", "Open chat selection menu (DMs & groups)"),
        ("@username message", "Send a direct message"),
        ("#groupname message", "Send a group message"),
        ("", ""),
        ("LIST or USERS", "Show all registered users"),
        ("HISTORY", "Show your chat history"),
        ("STATS", "Show server statistics"),
        ("HELP", "Show this help"),
        ("QUIT or EXIT", "Disconnect from server"),
    ]
    
    for cmd, desc in commands:
        if cmd == "":
            lines.append("")
        else:
            cmd_colored = Colors.colorize(cmd, Colors.CYAN)
            lines.append(f"  {cmd_colored:<28} - {desc}")
    
    lines.append("")
    lines.append(border)
    lines.append(Colors.colorize("  👥 Group Commands:", Colors.BOLD, Colors.MAGENTA))
    lines.append(border)
    lines.append("")
    
    group_commands = [
        ("/gcreate <name>", "Create a new group"),
        ("/groups", "List your groups & invitations"),
        ("/ginfo <group>", "Show group details"),
        ("/ginvite <group> <user>", "Invite user to group"),
        ("/gaccept <group>", "Accept invitation"),
        ("/gdecline <group>", "Decline invitation"),
        ("/gleave <group>", "Leave a group"),
        ("/gremove <group> <user>", "Remove user (owner only)"),
        ("/gdelete <group>", "Delete group (owner only)"),
        ("/ghistory <group>", "Show group history"),
    ]
    
    for cmd, desc in group_commands:
        cmd_colored = Colors.colorize(cmd, Colors.CYAN)
        lines.append(f"  {cmd_colored:<28} - {desc}")
    
    # Add /ghelp section
    lines.append("")
    lines.append(border)
    lines.append(Colors.colorize("  💡 More Help:", Colors.BOLD, Colors.YELLOW))
    lines.append(border)
    lines.append("")
    lines.append(f"  {Colors.colorize('/ghelp', Colors.CYAN):<28} - Detailed group commands help")
    lines.append(f"  {Colors.colorize('/ghelp <command>', Colors.CYAN):<28} - Help for specific command")
    lines.append(f"    Example: {Colors.colorize('/ghelp gcreate', Colors.GREEN)}")
    
    lines.append("")
    lines.append(border)
    lines.append(Colors.colorize("  TIP: Type @ to start chatting!", Colors.DIM))
    lines.append(border)
    lines.append("")
    
    return '\n'.join(lines)

def create_group_help(specific_command: str = None) -> str:
    """
    Create help text for group commands.
    
    Args:
        specific_command: Optional specific command to show help for
        
    Returns:
        Formatted help string
    """
    border = Colors.colorize("═" * 58, ChatColors.MENU_BORDER)
    sub_border = Colors.colorize("─" * 58, Colors.DIM)
    
    # Specific command help
    command_details = {
        'gcreate': {
            'usage': '/gcreate <group_name>',
            'aliases': '/gc',
            'description': 'Create a new group chat',
            'examples': [
                '/gcreate study-group',
                '/gc my_team',
            ],
            'notes': [
                'Group names can contain letters, numbers, _, - and spaces',
                'Maximum 30 characters',
                'You become the owner of the group',
            ]
        },
        'groups': {
            'usage': '/groups',
            'aliases': None,
            'description': 'List all your groups and pending invitations',
            'examples': ['/groups'],
            'notes': [
                'Shows groups you are a member of',
                'Shows pending invitations you can accept/decline',
            ]
        },
        'ginfo': {
            'usage': '/ginfo <group_name>',
            'aliases': None,
            'description': 'Show detailed information about a group',
            'examples': ['/ginfo study-group'],
            'notes': [
                'Shows owner, members, online status',
                'You must be a member to view info',
            ]
        },
        'ginvite': {
            'usage': '/ginvite <group_name> <username>',
            'aliases': '/gi',
            'description': 'Invite a user to join a group',
            'examples': [
                '/ginvite study-group alice',
                '/gi my_team bob',
            ],
            'notes': [
                'Any member can invite others',
                'Invited user must accept to join',
            ]
        },
        'gaccept': {
            'usage': '/gaccept <group_name>',
            'aliases': None,
            'description': 'Accept a group invitation',
            'examples': ['/gaccept study-group'],
            'notes': [
                'You must have a pending invitation',
                'You can see all messages after joining',
            ]
        },
        'gdecline': {
            'usage': '/gdecline <group_name>',
            'aliases': None,
            'description': 'Decline a group invitation',
            'examples': ['/gdecline study-group'],
            'notes': ['The invitation will be removed']
        },
        'gleave': {
            'usage': '/gleave <group_name>',
            'aliases': '/gl',
            'description': 'Leave a group',
            'examples': ['/gleave study-group'],
            'notes': [
                'You cannot leave if you are the owner',
                'To leave as owner, delete the group or transfer ownership',
            ]
        },
        'gremove': {
            'usage': '/gremove <group_name> <username>',
            'aliases': '/gr',
            'description': 'Remove a user from a group (owner only)',
            'examples': ['/gremove study-group bob'],
            'notes': [
                'Only the group owner can remove members',
                'You cannot remove yourself',
            ]
        },
        'gdelete': {
            'usage': '/gdelete <group_name>',
            'aliases': None,
            'description': 'Delete a group (owner only)',
            'examples': ['/gdelete study-group'],
            'notes': [
                'Only the group owner can delete',
                'All members will be notified',
                'This action cannot be undone',
            ]
        },
        'ghistory': {
            'usage': '/ghistory <group_name>',
            'aliases': None,
            'description': 'Show message history for a group',
            'examples': ['/ghistory study-group'],
            'notes': [
                'Shows recent messages',
                'You must be a member to view history',
            ]
        },
    }
    
    # If specific command requested
    if specific_command:
        # Clean the command name
        cmd = specific_command.lower().strip().lstrip('/')
        
        # Try to find the command
        if cmd in command_details:
            details = command_details[cmd]
            lines = [
                "",
                border,
                Colors.colorize(f"  📖 Help: /{cmd}", Colors.BOLD, Colors.MAGENTA),
                border,
                "",
                Colors.colorize("  Usage:", Colors.BOLD),
                f"    {Colors.colorize(details['usage'], Colors.CYAN)}",
            ]
            
            if details['aliases']:
                lines.append(f"    Alias: {Colors.colorize(details['aliases'], Colors.DIM)}")
            
            lines.extend([
                "",
                Colors.colorize("  Description:", Colors.BOLD),
                f"    {details['description']}",
                "",
                Colors.colorize("  Examples:", Colors.BOLD),
            ])
            
            for example in details['examples']:
                lines.append(f"    {Colors.colorize(example, Colors.GREEN)}")
            
            if details['notes']:
                lines.extend([
                    "",
                    Colors.colorize("  Notes:", Colors.BOLD),
                ])
                for note in details['notes']:
                    lines.append(f"    • {note}")
            
            lines.extend(["", border, ""])
            return '\n'.join(lines)
        else:
            # Command not found
            return Colors.colorize(
                f"Unknown command: /{cmd}\nType /ghelp to see all group commands.",
                Colors.YELLOW
            )
    
    # Full group help
    lines = [
        "",
        border,
        Colors.colorize("  👥 Group Chat Commands", Colors.BOLD, Colors.MAGENTA),
        border,
        "",
        Colors.colorize("  Creating & Managing Groups:", Colors.BOLD, Colors.WHITE),
        sub_border,
    ]
    
    create_cmds = [
        ("/gcreate <name>", "/gc", "Create a new group"),
        ("/gdelete <name>", "", "Delete a group (owner only)"),
        ("/groups", "", "List your groups & invitations"),
        ("/ginfo <name>", "", "Show group details"),
    ]
    
    for cmd, alias, desc in create_cmds:
        cmd_colored = Colors.colorize(cmd, Colors.CYAN)
        alias_part = Colors.colorize(f" ({alias})", Colors.DIM) if alias else ""
        lines.append(f"    {cmd_colored}{alias_part}")
        lines.append(f"      └─ {desc}")
    
    lines.extend([
        "",
        Colors.colorize("  Membership:", Colors.BOLD, Colors.WHITE),
        sub_border,
    ])
    
    member_cmds = [
        ("/ginvite <group> <user>", "/gi", "Invite user to group"),
        ("/gaccept <group>", "", "Accept invitation"),
        ("/gdecline <group>", "", "Decline invitation"),
        ("/gleave <group>", "/gl", "Leave a group"),
        ("/gremove <group> <user>", "/gr", "Remove user (owner only)"),
    ]
    
    for cmd, alias, desc in member_cmds:
        cmd_colored = Colors.colorize(cmd, Colors.CYAN)
        alias_part = Colors.colorize(f" ({alias})", Colors.DIM) if alias else ""
        lines.append(f"    {cmd_colored}{alias_part}")
        lines.append(f"      └─ {desc}")
    
    lines.extend([
        "",
        Colors.colorize("  Messaging:", Colors.BOLD, Colors.WHITE),
        sub_border,
    ])
    
    msg_cmds = [
        ("#groupname message", "", "Send message to group"),
        ("/ghistory <group>", "", "Show group message history"),
    ]
    
    for cmd, alias, desc in msg_cmds:
        cmd_colored = Colors.colorize(cmd, Colors.CYAN)
        alias_part = Colors.colorize(f" ({alias})", Colors.DIM) if alias else ""
        lines.append(f"    {cmd_colored}{alias_part}")
        lines.append(f"      └─ {desc}")
    
    lines.extend([
        "",
        border,
        Colors.colorize("  💡 Tips:", Colors.BOLD, Colors.YELLOW),
        f"    • Type {Colors.colorize('/ghelp <command>', Colors.CYAN)} for detailed help",
        f"      Example: {Colors.colorize('/ghelp gcreate', Colors.GREEN)}",
        f"    • Use {Colors.colorize('@', Colors.CYAN)} to select a group to chat in",
        f"    • In group chat, just type to send messages",
        border,
        "",
    ])
    
    return '\n'.join(lines)