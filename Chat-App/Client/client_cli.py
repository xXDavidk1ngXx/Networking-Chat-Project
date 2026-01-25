"""
client_cli.py - Command-line chat client with chat switching.

Features:
- Login/register authentication
- Colorful terminal output
- Interactive user selection
- Chat mode with automatic message routing
- Non-disruptive notifications for messages from other users
- All chat mode commands start with /
- Group chat support
"""

import socket
import threading
import sys
import os
import re
import time

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from Shared.colors import Colors, ChatColors
from Shared.menu import UserSelectionMenu, ChatSelectionMenu
from Shared.chat_session import (
    ChatSession, 
    ChatType, 
    create_chat_mode_help,
    create_general_mode_help,
    create_group_help
)

from Shared.animations import animate_startup, animate_connection, animate_welcome

# Configuration
HOST = '127.0.0.1'
PORT = 5555


class ChatClient:
    """
    Command-line chat client with chat switching support.
    """
    
    def __init__(self, host=HOST, port=PORT):
        """Initialize the client."""
        self.host = host
        self.port = port
        self.socket = None
        self.running = False
        self.username = None
        self.authenticated = False
        
        # Chat session manager
        self.session: ChatSession = None
        
        # Known users list
        self.known_users = []  # List of (username, is_online) tuples
        
        # Known groups
        self.known_groups = []  # List of group names
        
        # Thread lock
        self.lock = threading.Lock()
        
        # Flag to suppress next prompt
        self._suppress_prompt = False
    
    def connect(self):
        """Connect to the server and start the client."""
        try:
            animate_connection(self.host, self.port)

            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.host, self.port))
            
            print(ChatColors.success_message(f"Connected to {self.host}:{self.port}"))
            
            if not self.authenticate():
                print(ChatColors.error_message("Authentication failed. Exiting."))
                self.disconnect()
                return
            
            self.running = True
            self.authenticated = True
            
            # Initialize chat session
            self.session = ChatSession(self.username)
            
            # Request user list
            self._request_user_list()
            
            # Start receive thread
            receive_thread = threading.Thread(target=self.receive_messages)
            receive_thread.daemon = True
            receive_thread.start()
            
            # Main thread handles sending
            self.send_messages()
        
        except ConnectionRefusedError:
            print(ChatColors.error_message(f"Could not connect to {self.host}:{self.port}"))
            print(ChatColors.error_message("Make sure the server is running!"))
        except Exception as e:
            print(ChatColors.error_message(f"Connection error: {e}"))
        finally:
            self.disconnect()
    
    def _request_user_list(self):
        """Request user list from server."""
        try:
            self.socket.sendall("LIST".encode('utf-8'))
        except:
            pass
    
    def _parse_user_list(self, message: str):
        """Parse user list from server response."""
        users = []
        lines = message.split('\n')
        
        for line in lines:
            if not line.strip() or '═' in line or 'Registered Users' in line:
                continue
            
            clean_line = Colors.strip_colors(line).strip()
            
            is_online = False
            username = None
            
            if '(online)' in clean_line.lower():
                is_online = True
                clean_line = clean_line.replace('●', '').replace('○', '').strip()
                if '(' in clean_line:
                    username = clean_line.split('(')[0].strip()
            
            elif '(offline)' in clean_line.lower():
                is_online = False
                clean_line = clean_line.replace('●', '').replace('○', '').strip()
                if '(' in clean_line:
                    username = clean_line.split('(')[0].strip()
            
            if username and username != self.username and len(username) > 0:
                users.append((username, is_online))
        
        if users:
            with self.lock:
                self.known_users = users
                
                # Update chat target status if in chat
                if self.session and self.session.is_in_chat():
                    target = self.session.get_current_target()
                    for u, online in users:
                        if u == target:
                            self.session.update_target_status(online)
                            break
    
    def _parse_groups_list(self, message: str):
        """Parse groups list from server response."""
        groups = []
        lines = message.split('\n')
        
        for line in lines:
            clean_line = Colors.strip_colors(line).strip()
            
            # Look for #groupname pattern
            if '#' in clean_line:
                # Extract group name (format: #groupname (owner) [X members])
                match = re.search(r'#([a-zA-Z0-9_-]+)', clean_line)
                if match:
                    group_name = match.group(1)
                    if group_name:
                        groups.append(group_name)
        
        if groups:
            with self.lock:
                self.known_groups = groups
    
    def authenticate(self) -> bool:
        """Handle authentication process."""
        try:
            while True:
                self.socket.settimeout(60.0)
                data = self.socket.recv(4096).decode('utf-8')
                self.socket.settimeout(None)
                
                if not data:
                    print(ChatColors.error_message("Server closed connection"))
                    return False
                
                display_data = self._colorize_server_message(data)
                
                if "SUCCESS:" in data:
                    print(display_data, end='', flush=True)
                    if "Login successful" in data or "You are now logged in" in data:
                        continue
                
                elif "Welcome back" in data or "Welcome," in data:
                    print(display_data, end='', flush=True)
                    return True
                
                elif data.startswith("ERROR:"):
                    print(display_data, end='', flush=True)
                    continue
                
                print(display_data, end='', flush=True)
                
                if data.rstrip().endswith(':') or data.rstrip().endswith('?'):
                    try:
                        user_input = input().strip()
                        self.socket.sendall(user_input.encode('utf-8'))
                        
                        if "Username:" in data or "Choose a username:" in data:
                            self._pending_username = user_input
                        elif hasattr(self, '_pending_username') and "SUCCESS" not in data:
                            self.username = self._pending_username
                    except EOFError:
                        return False
        
        except socket.timeout:
            print(ChatColors.error_message("Authentication timeout"))
            return False
        except Exception as e:
            print(ChatColors.error_message(f"Authentication error: {e}"))
            return False
    
    def _colorize_server_message(self, message: str) -> str:
        """Apply colors to server messages."""
        if '\033[' in message:
            return message
        
        if message.startswith("ERROR:"):
            return ChatColors.error_message(message[6:].strip()) + '\n'
        
        if message.startswith("SUCCESS:"):
            return ChatColors.success_message(message[8:].strip()) + '\n'
        
        if "[SYSTEM]" in message:
            msg_content = message.replace("[SYSTEM]", "").strip()
            return ChatColors.system_message(msg_content) + '\n'
        
        if "[DM from " in message:
            try:
                start = message.index("[DM from ") + 9
                end = message.index("]", start)
                sender = message[start:end]
                content = message[end + 1:].strip()
                return ChatColors.incoming_dm(sender, content) + '\n'
            except:
                pass
        
        if "[DM to " in message:
            try:
                start = message.index("[DM to ") + 7
                end = message.index("]", start)
                recipient = message[start:end]
                content = message[end + 1:].strip()
                return ChatColors.outgoing_dm(recipient, content) + '\n'
            except:
                pass
        
        if '═' in message or '╔' in message or '╚' in message:
            return Colors.colorize(message, ChatColors.MENU_BORDER)
        
        return message
    
    # ==================== MESSAGE PARSING ====================
    
    def _parse_incoming_dm(self, message: str):
        """Parse incoming DM. Returns (sender, content) or None."""
        clean_msg = Colors.strip_colors(message).strip()
        
        # Format: [DM from username] content
        match = re.search(r'\[DM from ([^\]]+)\]\s*(.*)', clean_msg)
        if match:
            sender = match.group(1).strip()
            content = match.group(2).strip()
            return (sender, content)
        
        # Check for green-colored message (incoming DM)
        if '\033[92m' in message or '\033[32m' in message:
            match = re.match(r'^([a-zA-Z0-9_-]+):\s*(.*)$', clean_msg)
            if match:
                sender = match.group(1).strip()
                content = match.group(2).strip()
                return (sender, content)
        
        return None
    
    def _parse_outgoing_dm(self, message: str):
        """Parse outgoing DM confirmation. Returns (recipient, content) or None."""
        clean_msg = Colors.strip_colors(message).strip()
        
        # Format: [DM to username] content
        match = re.search(r'\[DM to ([^\]]+)\]\s*(.*)', clean_msg)
        if match:
            recipient = match.group(1).strip()
            content = match.group(2).strip()
            content = re.sub(r'^\(.*?\)\s*', '', content)
            return (recipient, content)
        
        return None
    
    def _parse_incoming_group_message(self, message: str):
        """Parse incoming group message. Returns (group_name, sender, content) or None."""
        clean_msg = Colors.strip_colors(message).strip()
        
        # Format: [#groupname] [HH:MM] sender: content
        match = re.match(r'\[#([^\]]+)\]\s*\[(\d+:\d+)\]\s*([^:]+):\s*(.*)', clean_msg)
        if match:
            group_name = match.group(1)
            sender = match.group(3).strip()
            content = match.group(4).strip()
            return (group_name, sender, content)
        
        # Also try format without timestamp: [#groupname] sender: content
        match = re.match(r'\[#([^\]]+)\]\s*([^:]+):\s*(.*)', clean_msg)
        if match:
            group_name = match.group(1)
            sender = match.group(2).strip()
            content = match.group(3).strip()
            return (group_name, sender, content)
        
        return None
    
    def _parse_status_change(self, message: str):
        """Parse user status change. Returns (username, is_now_online) or None."""
        clean_msg = Colors.strip_colors(message).lower()
        
        if 'is now online' in clean_msg:
            match = re.search(r'\[system\]\s*([a-zA-Z0-9_-]+)\s+is now online', clean_msg)
            if not match:
                match = re.search(r'([a-zA-Z0-9_-]+)\s+is now online', clean_msg)
            if match:
                return (match.group(1), True)
        
        elif 'is now offline' in clean_msg:
            match = re.search(r'\[system\]\s*([a-zA-Z0-9_-]+)\s+is now offline', clean_msg)
            if not match:
                match = re.search(r'([a-zA-Z0-9_-]+)\s+is now offline', clean_msg)
            if match:
                return (match.group(1), False)
        
        return None
    
    def _update_user_status(self, username: str, is_online: bool):
        """Update a user's status in known_users list."""
        if username == self.username:
            return
        
        with self.lock:
            found = False
            for i, (u, _) in enumerate(self.known_users):
                if u == username:
                    self.known_users[i] = (username, is_online)
                    found = True
                    break
            
            if not found:
                self.known_users.append((username, is_online))
    
    # ==================== MESSAGE RECEIVING ====================
    
    def receive_messages(self):
        """Receive and display messages from server."""
        while self.running:
            try:
                data = self.socket.recv(4096)
                
                if not data:
                    print('\n' + ChatColors.system_message("Disconnected from server"))
                    self.running = False
                    break
                
                message = data.decode('utf-8')
                
                # Parse user list if present
                if "Registered Users" in message:
                    self._parse_user_list(message)
                
                # Parse groups list if present
                if "Your Groups:" in message:
                    self._parse_groups_list(message)
                
                self._handle_received_message(message)
            
            except Exception as e:
                if self.running:
                    print('\n' + ChatColors.error_message(f"Receive error: {e}"))
                    self.running = False
                break
    
    def _handle_received_message(self, message: str):
        """Handle received message based on current state."""
        
        clean_msg = Colors.strip_colors(message).strip()
        
        if not clean_msg:
            return
        
        # Check for status changes first
        status_change = self._parse_status_change(message)
        if status_change:
            username, is_online = status_change
            self._update_user_status(username, is_online)
            
            if self.session and self.session.is_in_chat():
                if self.session.get_current_target() == username:
                    self.session.update_target_status(is_online)
                    if is_online:
                        notif = Colors.colorize(f"● {username} is now online", Colors.BRIGHT_GREEN)
                    else:
                        notif = Colors.colorize(f"○ {username} is now offline (messages will be queued)", Colors.DIM)
                    print(f"\r{notif}")
                    self._show_prompt()
                    return
            
            display = self._colorize_server_message(message)
            print(f"\r{display}", end='', flush=True)
            self._show_prompt()
            return
        
        # Check for incoming GROUP message
        group_msg = self._parse_incoming_group_message(message)
        if group_msg:
            group_name, sender, content = group_msg
            self._handle_incoming_group_message(group_name, sender, content)
            return
        
        # Check for OUTGOING DM confirmation
        out_dm_info = self._parse_outgoing_dm(message)
        if out_dm_info:
            recipient, content = out_dm_info
            if self.session and self.session.is_in_chat():
                queued = 'queued' in clean_msg.lower() or 'offline' in clean_msg.lower()
                display = self.session.format_outgoing_message(content, queued)
                print(f"\r{display}")
            else:
                display = self._colorize_server_message(message)
                print(f"\r{display}", end='', flush=True)
            self._show_prompt()
            return
        
        # Check for INCOMING DM
        dm_info = self._parse_incoming_dm(message)
        if dm_info:
            sender, content = dm_info
            if sender != self.username:
                self._handle_incoming_dm(sender, content)
                return
        
        # Check for group invitation notification
        if self._is_group_invitation(message):
            self._handle_group_invitation_display(message)
            return
        
        # Default: display the message as-is (server responses, help, etc.)
        display = self._colorize_server_message(message)
        
        # Print on new line to avoid corrupting current input
        print(f"\r{' ' * 60}\r", end='')  # Clear current line
        print(display, end='', flush=True)
        
        if not message.endswith('\n'):
            print(flush=True)
        
        self._show_prompt()
    
    # ==================== MESSAGE HANDLERS ====================
    
    def _handle_incoming_dm(self, sender: str, content: str):
        """Handle incoming DM based on chat state."""
        
        if self.session and self.session.is_in_chat():
            current_target = self.session.get_current_target()
            
            if sender.lower() == current_target.lower():
                display = self.session.format_incoming_message(sender, content)
                print(f"\r{display}")
            else:
                self.session.add_unread_notification(sender, content[:30])
                notification = self.session.format_notification_bar(sender)
                print(f"\r{notification}")
        else:
            if self.session:
                self.session.add_unread_notification(sender, content[:30])
            display = ChatColors.incoming_dm(sender, content)
            print(f"\r{display}")
        
        self._show_prompt()
    
    def _handle_incoming_group_message(self, group_name: str, sender: str, content: str):
        """Handle incoming group message based on chat state."""
        
        if self.session and self.session.is_in_chat():
            current_target = self.session.get_current_target()
            current_type = self.session.chat_type
            
            if current_type == ChatType.GROUP and current_target == group_name:
                # Message from current group - show normally
                if sender != self.username:
                    display = self.session.format_incoming_message(sender, content)
                    print(f"\r{display}")
            else:
                # Message from different chat - show notification
                self.session.add_unread_notification(f"#{group_name}", content[:30])
                notification = self.session.format_notification_bar(f"#{group_name}")
                print(f"\r{notification}")
        else:
            # Not in chat mode
            if self.session:
                self.session.add_unread_notification(f"#{group_name}", content[:30])
            # Server already displayed the message
        
        self._show_prompt()
    
    # ==================== UI HELPERS ====================
    
    def _show_prompt(self):
        """Show the appropriate input prompt."""
        if self._suppress_prompt:
            self._suppress_prompt = False
            return
        
        if self.session:
            prompt = self.session.format_prompt()
        else:
            prompt = "> "
        print(prompt, end='', flush=True)
    
    def _show_chat_header(self):
        """Display the current chat header."""
        if self.session:
            header = self.session.format_header()
            print(header)
    
    # ==================== CHAT SELECTION ====================
    
    def _show_user_selection(self) -> tuple:
        """
        Show interactive user selection menu (DMs only).
        
        Returns:
            Tuple of (username, is_online) or None if cancelled
        """
        print(Colors.colorize("Fetching users...", Colors.DIM), end='', flush=True)
        
        try:
            self.socket.sendall("LIST".encode('utf-8'))
        except:
            print(f"\r{' ' * 30}\r", end='')
            print(ChatColors.error_message("Failed to fetch user list"))
            return None
        
        time.sleep(0.5)
        print(f"\r{' ' * 30}\r", end='', flush=True)
        
        with self.lock:
            users = self.known_users.copy()
        
        if not users:
            print(Colors.colorize("\n  📭 No other users available yet.", Colors.YELLOW))
            print(Colors.colorize("     Wait for others to join or check later with LIST\n", Colors.DIM))
            return None
        
        try:
            menu = UserSelectionMenu(
                users=users,
                title="Select User to Chat With",
                show_offline=True,
                allow_cancel=True
            )
            return menu.get_selected_user()
        except Exception as e:
            print(ChatColors.error_message(f"Menu error: {e}"))
            return None
    
    def _show_chat_selection(self) -> tuple:
        """
        Show interactive selection menu for DMs and Groups.
        
        Returns:
            Tuple of (type, name, is_online) where type is 'dm' or 'group'
            or None if cancelled or no options available
        """
        print(Colors.colorize("Fetching...", Colors.DIM), end='', flush=True)
        
        # Request user list and groups
        try:
            self.socket.sendall("LIST".encode('utf-8'))
            time.sleep(0.3)
            self.socket.sendall("/groups".encode('utf-8'))
            time.sleep(0.3)
        except:
            print(f"\r{' ' * 20}\r", end='')
            print(ChatColors.error_message("Failed to fetch data"))
            return None
        
        print(f"\r{' ' * 20}\r", end='', flush=True)
        
        with self.lock:
            users = self.known_users.copy()
            groups = self.known_groups.copy()
        
        # Handle case when no users and no groups
        if not users and not groups:
            self._show_no_chats_available_message()
            return None
        
        # Use ChatSelectionMenu from menu.py
        try:
            menu = ChatSelectionMenu(
                dm_users=users,
                groups=groups,
                title="Select Chat"
            )
            return menu.show()
        except Exception as e:
            # Handle any menu errors gracefully
            print(ChatColors.error_message(f"Menu error: {e}"))
            return None

    def _show_no_chats_available_message(self):
        """Show a helpful message when no users or groups are available."""
        border = Colors.colorize("═" * 50, Colors.YELLOW)
        
        message = f"""
    {border}
    {Colors.colorize("  📭 No Chats Available", Colors.BOLD, Colors.YELLOW)}
    {border}

    {Colors.colorize("  No other users or groups found.", Colors.WHITE)}

    {Colors.colorize("  What you can do:", Colors.BOLD)}
        {Colors.colorize("•", Colors.CYAN)} Wait for other users to come online
        {Colors.colorize("•", Colors.CYAN)} Create a group: {Colors.colorize("/gcreate <name>", Colors.GREEN)}
        {Colors.colorize("•", Colors.CYAN)} Check users later: {Colors.colorize("LIST", Colors.GREEN)}
        {Colors.colorize("•", Colors.CYAN)} View your groups: {Colors.colorize("/groups", Colors.GREEN)}

    {border}
    """
        print(message)
    
    # ==================== CHAT MODE ====================
    
    def _enter_chat_mode(self, username: str, is_online: bool):
        """Enter DM chat mode with a specific user."""
        self.session.enter_chat(username, ChatType.DIRECT, is_online)
        
        print()
        self._show_chat_header()
        
        if not is_online:
            print(Colors.colorize(
                f"Note: {username} is offline. Messages will be queued.",
                Colors.YELLOW
            ))
        
        print()
    
    def _enter_group_chat_mode(self, group_name: str):
        """Enter group chat mode."""
        self.session.enter_group_chat(group_name)
        
        print()
        self._show_chat_header()
        print()
        
        # Request group history
        try:
            self.socket.sendall(f"/ghistory {group_name}".encode('utf-8'))
        except:
            pass
    
    def _exit_chat_mode(self):
        """Exit chat mode and return to general mode."""
        if self.session:
            target = self.session.get_current_target()
            self.session.exit_chat()
            
            print()
            print(Colors.colorize(f"Left chat with {target}", Colors.DIM))
            print()
            self._show_chat_header()
            print()
    
    def _handle_chat_mode_command(self, command: str) -> bool:
        """
        Handle chat mode commands (all start with /).
        
        Returns:
            True if command was handled, False otherwise
        """
        if not command.startswith('/'):
            return False
        
        cmd = command[1:].lower().strip()
        cmd_parts = cmd.split(' ', 1)
        cmd_name = cmd_parts[0]
        cmd_args = cmd_parts[1] if len(cmd_parts) > 1 else ""
        
        # ===== GROUP HELP COMMAND (handle before other /g commands) =====
        if cmd_name == 'ghelp':
            if cmd_args:
                print(create_group_help(cmd_args))
            else:
                print(create_group_help())
            return True
        
        # Switch command - opens full chat selection (DMs + Groups)
        if cmd_name in ['@', 'switch', 's']:
            result = self._show_chat_selection()
            if result:
                chat_type, name, is_online = result
                if chat_type == 'dm':
                    self._enter_chat_mode(name, is_online)
                elif chat_type == 'group':
                    self._enter_group_chat_mode(name)
            else:
                print(Colors.colorize("Switch cancelled.", Colors.DIM))
            return True
        
        # Back/exit command
        if cmd_name in ['back', 'b', 'exit', 'e']:
            self._exit_chat_mode()
            return True
        
        # Info command
        if cmd_name == 'info':
            self._show_chat_header()
            return True
        
        # Help command (general)
        if cmd_name == 'help':
            print(create_chat_mode_help())
            return True
        
        # List command
        if cmd_name in ['list', 'users']:
            try:
                self.socket.sendall("LIST".encode('utf-8'))
            except:
                print(ChatColors.error_message("Failed to request user list"))
            return True
        
        # Groups command
        if cmd_name == 'groups':
            try:
                self.socket.sendall("/groups".encode('utf-8'))
            except:
                print(ChatColors.error_message("Failed to request groups"))
            return True
        
        # History command
        if cmd_name == 'history':
            try:
                self.socket.sendall("HISTORY".encode('utf-8'))
            except:
                print(ChatColors.error_message("Failed to request history"))
            return True
        
        # Stats command
        if cmd_name == 'stats':
            try:
                self.socket.sendall("STATS".encode('utf-8'))
            except:
                print(ChatColors.error_message("Failed to request stats"))
            return True
        
        # Quit command
        if cmd_name in ['quit', 'q']:
            self.running = False
            return True
        
        # Group commands (except ghelp which is handled above) - forward to server
        if cmd_name.startswith('g') and cmd_name != 'ghelp':
            try:
                self.socket.sendall(command.encode('utf-8'))
            except:
                print(ChatColors.error_message("Failed to send command"))
            return True
        
        # Unknown command
        print(Colors.colorize(f"Unknown command: /{cmd_name}. Type /help or /ghelp for commands.", Colors.YELLOW))
        return True
    
    # ==================== MAIN SEND LOOP ====================
    
    def send_messages(self):
        """Read user input and send to server."""
        try:
            #print()
            #print(Colors.colorize("Welcome! You can start chatting now.", Colors.BRIGHT_GREEN, Colors.BOLD))
            animate_welcome(self.username)
            print(Colors.colorize("Type @ to select a user/group and start a chat.", Colors.DIM))
            print(Colors.colorize("Type HELP for all commands.", Colors.DIM))
            print()
            
            self._show_chat_header()
            print()
            
            while self.running:
                self._show_prompt()
                
                try:
                    message = input()
                except EOFError:
                    break
                
                if not message:
                    continue
                
                message_stripped = message.strip()
                message_upper = message_stripped.upper()
                message_lower = message_stripped.lower()
                
                # ===== GLOBAL COMMANDS (work in any mode) =====
                
                # Quit command
                if message_upper in ['QUIT', 'EXIT', 'LOGOUT']:
                    self.running = False
                    break
                
                # Group help command (works in any mode)
                if message_lower.startswith('/ghelp'):
                    parts = message_stripped.split(' ', 1)
                    if len(parts) > 1:
                        print(create_group_help(parts[1]))
                    else:
                        print(create_group_help())
                    continue
                
                # ===== CHAT MODE (DM or Group) =====
                if self.session and self.session.is_in_chat():
                    
                    # Handle commands (start with /)
                    if message_stripped.startswith('/'):
                        if self._handle_chat_mode_command(message_stripped):
                            continue
                    
                    # Send message to current chat
                    target = self.session.get_current_target()
                    chat_type = self.session.chat_type
                    
                    if chat_type == ChatType.DIRECT:
                        full_message = f"@{target} {message_stripped}"
                    elif chat_type == ChatType.GROUP:
                        full_message = f"#{target} {message_stripped}"
                    else:
                        continue
                    
                    try:
                        self.socket.sendall(full_message.encode('utf-8'))
                    except:
                        print(ChatColors.error_message("Failed to send message"))
                        self.running = False
                        break
                    continue  # Important: continue to next iteration
                
                # ===== GENERAL MODE =====
                
                # Help command
                if message_upper == 'HELP':
                    print(create_general_mode_help())
                    continue
                
                # @ trigger for chat selection (DMs + Groups)
                if message_stripped == '@':
                    result = self._show_chat_selection()
                    if result:
                        chat_type, name, is_online = result
                        if chat_type == 'dm':
                            self._enter_chat_mode(name, is_online)
                        elif chat_type == 'group':
                            self._enter_group_chat_mode(name)
                    continue
                
                # Direct @user message format
                if message_stripped.startswith('@') and ' ' in message_stripped:
                    try:
                        self.socket.sendall(message_stripped.encode('utf-8'))
                    except:
                        print(ChatColors.error_message("Failed to send message"))
                        self.running = False
                        break
                    continue
                
                # Direct #group message format
                if message_stripped.startswith('#') and ' ' in message_stripped:
                    try:
                        self.socket.sendall(message_stripped.encode('utf-8'))
                    except:
                        print(ChatColors.error_message("Failed to send message"))
                        self.running = False
                        break
                    continue
                
                # Group commands in general mode (forward to server)
                if message_stripped.startswith('/g') and not message_lower.startswith('/ghelp'):
                    try:
                        self.socket.sendall(message_stripped.encode('utf-8'))
                    except:
                        print(ChatColors.error_message("Failed to send command"))
                    continue
                
                # LIST command
                if message_upper in ['LIST', 'USERS']:
                    try:
                        self.socket.sendall(message_stripped.encode('utf-8'))
                    except:
                        print(ChatColors.error_message("Failed to send command"))
                    continue
                
                # HISTORY command
                if message_upper == 'HISTORY':
                    try:
                        self.socket.sendall(message_stripped.encode('utf-8'))
                    except:
                        print(ChatColors.error_message("Failed to send command"))
                    continue
                
                # STATS command
                if message_upper == 'STATS':
                    try:
                        self.socket.sendall(message_stripped.encode('utf-8'))
                    except:
                        print(ChatColors.error_message("Failed to send command"))
                    continue
                
                # Forward anything else to server
                try:
                    self.socket.sendall(message_stripped.encode('utf-8'))
                except:
                    print(ChatColors.error_message("Failed to send message"))
                    self.running = False
                    break
        
        except KeyboardInterrupt:
            print('\n' + ChatColors.system_message("Disconnecting..."))
            self.running = False
    
    def disconnect(self):
        """Close connection to server."""
        self.running = False
        self.authenticated = False
        
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
        
        print(ChatColors.system_message("Disconnected"))


    #new helper methods 


    def _is_group_invitation(self, message: str) -> bool:
        """Check if message is a group invitation notification."""
        clean_msg = Colors.strip_colors(message).lower()
        return ("you've been invited to group" in clean_msg or 
                "you have been invited to group" in clean_msg or
                "/gaccept" in clean_msg or
                "/gdecline" in clean_msg)

    def _handle_group_invitation_display(self, message: str):
        """
        Handle display of group invitation notifications.
        Shows the invitation cleanly without disrupting input.
        """
        # Clear current line
        print(f"\r{' ' * 60}\r", end='')
        
        # Print a separator for visibility
        separator = Colors.colorize("─" * 50, Colors.YELLOW)
        print(f"\n{separator}")
        
        # Print the invitation message
        display = self._colorize_server_message(message)
        print(display, end='')
        
        # Print quick action reminder
        reminder = Colors.colorize(
            "  💡 Type /gaccept <name> or /gdecline <name> to respond",
            Colors.DIM
        )
        print(reminder)
        print(f"{separator}\n")
        
        # Show prompt again
        self._show_prompt()

    def _parse_group_notification(self, message: str):
        """
        Parse group-related notifications (invites, joins, leaves, etc.)
        
        Returns:
            Tuple of (notification_type, group_name, extra_info) or None
        """
        clean_msg = Colors.strip_colors(message).lower()
        
        # Invitation
        if "you've been invited to group" in clean_msg or "you have been invited to group" in clean_msg:
            match = re.search(r"group '([^']+)'", clean_msg)
            if match:
                return ('invitation', match.group(1), None)
        
        # Someone joined
        if "joined the group" in clean_msg:
            match = re.search(r'\[#([^\]]+)\].*?(\w+) joined', clean_msg)
            if match:
                return ('join', match.group(1), match.group(2))
        
        # Someone left
        if "left the group" in clean_msg:
            match = re.search(r'\[#([^\]]+)\].*?(\w+) left', clean_msg)
            if match:
                return ('leave', match.group(1), match.group(2))
        
        # Group deleted
        if "has been deleted" in clean_msg:
            match = re.search(r"group '([^']+)'.*deleted", clean_msg)
            if match:
                return ('deleted', match.group(1), None)
        
        # Removed from group
        if "you have been removed from group" in clean_msg:
            match = re.search(r"group '([^']+)'", clean_msg)
            if match:
                return ('removed', match.group(1), None)
        
        return None


def print_banner():
    """Print animated welcome banner."""
    animate_startup()


#def print_banner():
#    """Print welcome banner."""
#    banner = """
#╔══════════════════════════════════════════════════╗
#║                                                  ║
#║   ██████╗██╗  ██╗ █████╗ ████████╗               ║
#║  ██╔════╝██║  ██║██╔══██╗╚══██╔══╝               ║
#║  ██║     ███████║███████║   ██║                  ║
#║  ██║     ██╔══██║██╔══██║   ██║                  ║
#║  ╚██████╗██║  ██║██║  ██║   ██║                  ║
#║   ╚═════╝╚═╝  ╚═╝╚═╝  ╚═╝   ╚═╝                  ║
#║                                                  ║
#║          Terminal Chat Client v3.0               ║
#║             (Now with Group Chat!)               ║
#║                                                  ║
#╚══════════════════════════════════════════════════╝
#"""
#    print(Colors.colorize(banner, Colors.CYAN, Colors.BOLD))


def main():
    """Main entry point."""
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(line_buffering=True)
    
    print_banner()
    
    client = ChatClient(HOST, PORT)
    client.connect()


if __name__ == "__main__":
    main()