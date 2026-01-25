"""
async_server.py - Asynchronous multi-client chat server.

This server handles multiple clients concurrently using asyncio.
It supports user registration, authentication, and persistent sessions
(data persists while server is running, cleared on restart).

Features:
- User registration with password
- User login/authentication
- In-memory storage of users and chat history
- Concurrent client handling without threading
"""

import asyncio
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datetime import datetime
#from Shared.models import ServerStorage, Message
from Shared.models import ServerStorage, Message, GroupData, GroupMessage, GroupInvitation
from Shared.colors import Colors, ChatColors # For potential future use in colored terminal output

# Configuration
HOST = '127.0.0.1'
PORT = 5555


class AsyncChatServer:
    """
    Asynchronous multi-client chat server using asyncio.
    
    This server manages user registration, authentication, and messaging.
    All data is stored in-memory and lost when the server stops.
    """
    
    def __init__(self, host=HOST, port=PORT):
        """
        Initialize the async server.
        
        Args:
            host (str): IP address to bind to
            port (int): Port number to bind to
        """
        self.host = host
        self.port = port
        
        # In-memory storage for users, messages, etc.
        self.storage = ServerStorage()
        
        # Active connections: {username: StreamWriter}
        # Only stores currently connected users
        self.active_connections: dict[str, asyncio.StreamWriter] = {}
        
        # Lock for thread-safe operations
        self.lock = asyncio.Lock()
    
    async def start(self):
        """
        Start the async server and begin accepting connections.
        """
        server = await asyncio.start_server(
            self.handle_client,
            self.host,
            self.port
        )
        
        addr = server.sockets[0].getsockname()
        print(f"[SERVER] Async server started on {addr[0]}:{addr[1]}", flush=True)
        print("[SERVER] Waiting for connections...", flush=True)
        print("[SERVER] Press Ctrl+C to stop", flush=True)
        print("=" * 50, flush=True)
        
        async with server:
            await server.serve_forever()
    
    async def handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        """
        Handle a single client connection.
        
        This is the main entry point for each connected client.
        It handles the authentication flow and then the message loop.
        
        Args:
            reader: For reading data from client
            writer: For writing data to client
        """
        addr = writer.get_extra_info('peername')
        print(f"[SERVER] New connection from {addr}", flush=True)
        
        username = None
        
        try:
            # Step 1: Authentication (register or login)
            username = await self.authenticate_client(reader, writer, addr)
            
            if not username:
                # Authentication failed, close connection
                return
            
            print(f"[SERVER] User '{username}' authenticated from {addr}", flush=True)
            
            # Step 2: Register active connection and mark online
            async with self.lock:
                self.active_connections[username] = writer
                self.storage.set_user_online(username)
            
            # Step 3: Send welcome message
            await self.send_welcome_message(writer, username)
            
            # Step 4: Deliver any pending messages
            await self.deliver_pending_messages(username)
            
            # Step 5: Notify other users
            await self.broadcast_system_message(f"{username} is now online", exclude=username)
            
            # Step 6: Main message loop
            await self.message_loop(reader, writer, username)
        
        except ConnectionResetError:
            print(f"[SERVER] Connection reset: {username or addr}", flush=True)
        
        except Exception as e:
            print(f"[ERROR] Unexpected error with {username or addr}: {e}", flush=True)
            import traceback
            traceback.print_exc()
        
        finally:
            # Always clean up
            await self.cleanup_client(username, writer)
    
    async def authenticate_client(self, reader, writer, addr) -> str | None:
        """
        Handle the authentication flow (login or register).
        
        Args:
            reader: Client stream reader
            writer: Client stream writer
            addr: Client address
            
        Returns:
            Username if authenticated successfully, None otherwise
        """
        max_attempts = 5
        
        for attempt in range(max_attempts):
            try:
                # Send auth menu
                menu = "\n" + "=" * 40 + "\n"
                menu += "  Welcome to Chat Server!\n"
                menu += "=" * 40 + "\n"
                menu += "  1. Login\n"
                menu += "  2. Register\n"
                menu += "=" * 40 + "\n"
                menu += "Enter choice (1 or 2): "
                
                if not await self.safe_send(writer, menu):
                    return None
                
                # Receive choice
                data = await asyncio.wait_for(reader.read(1024), timeout=60.0)
                if not data:
                    return None
                
                choice = data.decode('utf-8').strip()
                
                if choice == '1':
                    # Login flow
                    result = await self.handle_login(reader, writer)
                    if result:
                        return result
                    # Login failed, show menu again
                    
                elif choice == '2':
                    # Register flow
                    result = await self.handle_register(reader, writer)
                    if result:
                        return result
                    # Registration failed, show menu again
                    
                else:
                    await self.safe_send(writer, "ERROR: Invalid choice. Please enter 1 or 2.\n")
            
            except asyncio.TimeoutError:
                print(f"[SERVER] {addr} authentication timeout", flush=True)
                await self.safe_send(writer, "ERROR: Timeout. Please reconnect.\n")
                return None
            
            except Exception as e:
                print(f"[ERROR] Auth error with {addr}: {e}", flush=True)
                return None
        
        await self.safe_send(writer, "ERROR: Too many failed attempts. Disconnecting.\n")
        return None
    
    async def handle_login(self, reader, writer) -> str | None:
        """
        Handle user login.
        
        Args:
            reader: Client stream reader
            writer: Client stream writer
            
        Returns:
            Username if login successful, None otherwise
        """
        try:
            # Get username
            await self.safe_send(writer, "Username: ")
            data = await asyncio.wait_for(reader.read(1024), timeout=30.0)
            if not data:
                return None
            username = data.decode('utf-8').strip()
            
            # Get password
            await self.safe_send(writer, "Password: ")
            data = await asyncio.wait_for(reader.read(1024), timeout=30.0)
            if not data:
                return None
            password = data.decode('utf-8').strip()
            
            # Authenticate
            async with self.lock:
                # Check if user is already logged in
                if username in self.active_connections:
                    await self.safe_send(writer, "ERROR: User is already logged in from another location.\n")
                    return None
                
                success, message = self.storage.authenticate_user(username, password)
            
            if success:
                await self.safe_send(writer, f"SUCCESS: {message}\n")
                return username
            else:
                await self.safe_send(writer, f"ERROR: {message}\n")
                return None
        
        except asyncio.TimeoutError:
            await self.safe_send(writer, "ERROR: Login timeout.\n")
            return None
    
    async def handle_register(self, reader, writer) -> str | None:
        """
        Handle new user registration.
        
        Args:
            reader: Client stream reader
            writer: Client stream writer
            
        Returns:
            Username if registration successful, None otherwise
        """
        try:
            # Get desired username
            await self.safe_send(writer, "Choose a username: ")
            data = await asyncio.wait_for(reader.read(1024), timeout=30.0)
            if not data:
                return None
            username = data.decode('utf-8').strip()
            
            # Get password
            await self.safe_send(writer, "Choose a password (min 4 characters): ")
            data = await asyncio.wait_for(reader.read(1024), timeout=30.0)
            if not data:
                return None
            password = data.decode('utf-8').strip()
            
            # Get password confirmation
            await self.safe_send(writer, "Confirm password: ")
            data = await asyncio.wait_for(reader.read(1024), timeout=30.0)
            if not data:
                return None
            password_confirm = data.decode('utf-8').strip()
            
            # Check passwords match
            if password != password_confirm:
                await self.safe_send(writer, "ERROR: Passwords do not match.\n")
                return None
            
            # Register user
            async with self.lock:
                success, message = self.storage.register_user(username, password)
            
            if success:
                await self.safe_send(writer, f"SUCCESS: {message}\n")
                await self.safe_send(writer, "You are now logged in.\n")
                return username
            else:
                await self.safe_send(writer, f"ERROR: {message}\n")
                return None
        
        except asyncio.TimeoutError:
            await self.safe_send(writer, "ERROR: Registration timeout.\n")
            return None
    
    async def message_loop(self, reader, writer, username: str):
        """Main message handling loop for an authenticated user."""
        while True:
            try:
                data = await asyncio.wait_for(
                    reader.read(1024),
                    timeout=300.0
                )
                
                if not data:
                    print(f"[SERVER] {username} disconnected", flush=True)
                    break
                
                message = data.decode('utf-8').strip()
                
                if not message:
                    continue
                
                print(f"[{username}] {message}", flush=True)
                
                # Parse command
                msg_lower = message.lower()
                msg_parts = message.split(' ', 1)
                cmd = msg_parts[0].lower()
                args = msg_parts[1] if len(msg_parts) > 1 else ""
                
                # === BASIC COMMANDS ===
                if msg_lower in ['quit', 'exit', 'logout']:
                    await self.safe_send(writer, "Goodbye!\n")
                    break
                
                elif msg_lower in ['list', 'users']:
                    await self.send_user_list(writer)
                
                elif msg_lower == 'history':
                    await self.send_chat_history(writer, username)
                
                elif msg_lower == 'help':
                    await self.send_help(writer)
                
                elif msg_lower == 'stats':
                    await self.send_stats(writer)
                
                # === GROUP COMMANDS ===
                elif cmd in ['/gcreate', '/gc']:
                    await self.handle_group_create(username, args)
                
                elif cmd in ['/ginvite', '/gi']:
                    await self.handle_group_invite(username, args)
                
                elif cmd == '/gaccept':
                    await self.handle_group_accept(username, args)
                
                elif cmd == '/gdecline':
                    await self.handle_group_decline(username, args)
                
                elif cmd in ['/gleave', '/gl']:
                    await self.handle_group_leave(username, args)
                
                elif cmd in ['/gremove', '/gr']:
                    await self.handle_group_remove(username, args)
                
                elif cmd == '/gdelete':
                    await self.handle_group_delete(username, args)
                
                elif cmd == '/groups':
                    await self.handle_groups_list(username)
                
                elif cmd in ['/ginfo', '/ginfо']:
                    await self.handle_group_info(username, args)
                
                elif cmd == '/ghistory':
                    await self.handle_group_history(username, args)
                
                # === GROUP MESSAGE (format: #groupname message) ===
                elif message.startswith('#') and ' ' in message:
                    parts = message.split(' ', 1)
                    group_name = parts[0][1:]  # Remove #
                    content = parts[1]
                    await self.handle_group_message(username, group_name, content)
                
                # === DIRECT MESSAGE ===
                elif message.startswith('@'):
                    await self.handle_direct_message(username, message)
                
                else:
                    await self.safe_send(writer, 
                        Colors.colorize("TIP: Use @username for DM, #groupname for group, or HELP for commands.\n", Colors.DIM))
            
            except asyncio.TimeoutError:
                print(f"[SERVER] {username} timed out", flush=True)
                await self.safe_send(writer, "Timeout. Disconnecting...\n")
                break
            
            except UnicodeDecodeError:
                await self.safe_send(writer, "ERROR: Invalid encoding.\n")
                continue
    
    async def handle_direct_message(self, sender: str, message: str):
        """Handle a direct message from one user to another."""
        try:
            parts = message.split(' ', 1)
            
            if len(parts) < 2:
                async with self.lock:
                    if sender in self.active_connections:
                        await self.safe_send(
                            self.active_connections[sender],
                            Colors.colorize("Usage: @username your message here", Colors.YELLOW) + "\n"
                        )
                return
            
            recipient = parts[0][1:]  # Remove @ symbol
            content = parts[1]
            
            # Create message object
            msg = Message(
                sender=sender,
                recipient=recipient,
                content=content,
                timestamp=datetime.now()
            )
            
            async with self.lock:
                if sender not in self.active_connections:
                    return
                
                sender_writer = self.active_connections[sender]
                
                # Check if recipient exists
                if not self.storage.user_exists(recipient):
                    await self.safe_send(
                        sender_writer,
                        ChatColors.error_message(f"User '{recipient}' does not exist.") + "\n"
                    )
                    return
                
                # Add to chat history
                self.storage.add_to_chat_history(sender, msg)
                self.storage.add_to_chat_history(recipient, msg)
                
                # Check if recipient is online
                if recipient in self.active_connections:
                    recipient_writer = self.active_connections[recipient]
                    
                    # IMPORTANT: Send with clear prefix for parsing
                    # Format: [DM from sender] content
                    dm_prefix = Colors.colorize(f"[DM from {sender}]", Colors.BRIGHT_GREEN, Colors.BOLD)
                    dm_content = Colors.colorize(f" {content}", Colors.BRIGHT_GREEN)
                    dm_display = f"{dm_prefix}{dm_content}\n"
                    
                    if await self.safe_send(recipient_writer, dm_display):
                        msg.delivered = True
                        # Confirmation to sender
                        confirm_prefix = Colors.colorize(f"[DM to {recipient}]", Colors.BRIGHT_CYAN)
                        confirm_content = Colors.colorize(f" {content}", Colors.BRIGHT_CYAN)
                        confirmation = f"{confirm_prefix}{confirm_content}\n"
                        await self.safe_send(sender_writer, confirmation)
                    else:
                        # Failed to deliver, queue it
                        self.storage.add_pending_message(recipient, msg)
                        queued_msg = Colors.colorize(
                            f"[DM to {recipient}] (offline, queued) {content}",
                            Colors.YELLOW
                        ) + "\n"
                        await self.safe_send(sender_writer, queued_msg)
                else:
                    # Recipient offline
                    if self.storage.add_pending_message(recipient, msg):
                        queued_msg = Colors.colorize(
                            f"[DM to {recipient}] (offline, queued) {content}",
                            Colors.YELLOW
                        ) + "\n"
                        await self.safe_send(sender_writer, queued_msg)
                    else:
                        await self.safe_send(
                            sender_writer,
                            ChatColors.error_message(f"Could not queue message for {recipient}.") + "\n"
                        )
        
        except Exception as e:
            print(f"[ERROR] Direct message error: {e}", flush=True)
            import traceback
            traceback.print_exc()
    
    async def deliver_pending_messages(self, username: str):
        """
        Deliver any pending messages to a user who just came online.
        
        Args:
            username: The user who just logged in
        """
        async with self.lock:
            if username not in self.active_connections:
                return
            
            writer = self.active_connections[username]
            messages = self.storage.get_pending_messages(username)
        
        if not messages:
            return
        
        # Send header
        await self.safe_send(writer, "\n" + "=" * 40 + "\n")
        await self.safe_send(writer, f"  You have {len(messages)} pending message(s):\n")
        await self.safe_send(writer, "=" * 40 + "\n")
        
        # Send each message
        for msg in messages:
            display = f"[{msg.timestamp.strftime('%Y-%m-%d %H:%M:%S')}] "
            display += f"From {msg.sender}: {msg.content}\n"
            await self.safe_send(writer, display)
        
        await self.safe_send(writer, "=" * 40 + "\n\n")
    
    async def send_welcome_message(self, writer, username: str):
        """Send colorful welcome message to authenticated user."""
        border = Colors.colorize("═" * 55, ChatColors.MENU_BORDER)
        title_color = ChatColors.MENU_TITLE
        
        welcome = f"\n{border}\n"
        welcome += Colors.colorize(f"  Welcome back, {username}!", title_color) + "\n"
        welcome += f"{border}\n"
        
        # Basic commands
        welcome += Colors.colorize("  📋 Basic Commands:", Colors.BOLD) + "\n"
        welcome += f"    {Colors.colorize('@', Colors.CYAN)}              - Interactive chat selection\n"
        welcome += f"    {Colors.colorize('@user msg', Colors.CYAN)}      - Send direct message\n"
        welcome += f"    {Colors.colorize('LIST', Colors.CYAN)}           - Show all users\n"
        welcome += f"    {Colors.colorize('HISTORY', Colors.CYAN)}        - Show chat history\n"
        welcome += f"    {Colors.colorize('HELP', Colors.CYAN)}           - Show all commands\n"
        welcome += f"    {Colors.colorize('QUIT', Colors.CYAN)}           - Disconnect\n"
        
        # Group commands
        welcome += f"\n"
        welcome += Colors.colorize("  👥 Group Commands:", Colors.BOLD) + "\n"
        welcome += f"    {Colors.colorize('/gcreate <name>', Colors.CYAN)}  - Create a group\n"
        welcome += f"    {Colors.colorize('/groups', Colors.CYAN)}          - List your groups\n"
        welcome += f"    {Colors.colorize('/ginvite <g> <u>', Colors.CYAN)} - Invite user to group\n"
        welcome += f"    {Colors.colorize('#group msg', Colors.CYAN)}       - Send group message\n"
        
        welcome += f"{border}\n"
        welcome += Colors.colorize("  Type HELP for full command list\n", Colors.DIM)
        welcome += f"{border}\n"
        
        await self.safe_send(writer, welcome)
    
    async def send_user_list(self, writer):
        """Send colorful list of all registered users with status."""
        async with self.lock:
            users = self.storage.get_all_users()
        
        if not users:
            await self.safe_send(writer, ChatColors.error_message("No registered users.") + "\n")
            return
        
        border = Colors.colorize("═" * 40, ChatColors.MENU_BORDER)
        
        msg = f"\n{border}\n"
        msg += Colors.colorize(f"  Registered Users ({len(users)}):", Colors.BOLD) + "\n"
        msg += f"{border}\n"
        
        for username, status in sorted(users):
            msg += ChatColors.user_status(username, status == "online") + "\n"
        
        msg += f"{border}\n"
        await self.safe_send(writer, msg)
    

    async def send_chat_history(self, writer, username: str):
        """Send colorful chat history."""
        async with self.lock:
            user = self.storage.get_user(username)
            if not user:
                return
            messages = user.get_recent_history(20)
        
        if not messages:
            await self.safe_send(writer, Colors.colorize("No chat history.\n", Colors.YELLOW))
            return
        
        border = Colors.colorize("═" * 40, ChatColors.MENU_BORDER)
        
        msg = f"\n{border}\n"
        msg += Colors.colorize(f"  Recent Chat History ({len(messages)} messages):", Colors.BOLD, Colors.MAGENTA) + "\n"
        msg += f"{border}\n"
        
        for m in messages:
            time_str = Colors.colorize(f"[{m.timestamp.strftime('%H:%M:%S')}]", Colors.DIM)
            
            if m.sender == username:
                # Outgoing message
                recipient_colored = Colors.colorize(m.recipient, Colors.CYAN)
                content_colored = Colors.colorize(m.content, Colors.BRIGHT_CYAN)
                msg += f"  {time_str} You → {recipient_colored}: {content_colored}\n"
            else:
                # Incoming message
                sender_colored = Colors.colorize(m.sender, Colors.GREEN)
                content_colored = Colors.colorize(m.content, Colors.BRIGHT_GREEN)
                msg += f"  {time_str} {sender_colored} → You: {content_colored}\n"
        
        msg += f"{border}\n"
        await self.safe_send(writer, msg)
    
    async def send_help(self, writer):
        """Send help with all commands including group commands."""
        border = Colors.colorize("═" * 55, ChatColors.MENU_BORDER)
        
        help_text = f"\n{border}\n"
        help_text += Colors.colorize("  📋 General Commands:", Colors.BOLD, Colors.MAGENTA) + "\n"
        help_text += f"{border}\n"
        
        general_cmds = [
            ("@", "Interactive chat selection"),
            ("@username message", "Send direct message"),
            ("#groupname message", "Send group message"),
            ("LIST / USERS", "Show all users"),
            ("HISTORY", "Show your DM history"),
            ("STATS", "Server statistics"),
            ("HELP", "Show this help"),
            ("QUIT / EXIT", "Disconnect"),
        ]
        
        for cmd, desc in general_cmds:
            cmd_colored = Colors.colorize(cmd, Colors.CYAN)
            help_text += f"  {cmd_colored:<28} - {desc}\n"
        
        help_text += f"\n{border}\n"
        help_text += Colors.colorize("  👥 Group Commands:", Colors.BOLD, Colors.MAGENTA) + "\n"
        help_text += f"{border}\n"
        
        group_cmds = [
            ("/gcreate <name>", "Create a new group"),
            ("/groups", "List your groups & invitations"),
            ("/ginfo <group>", "Show group info"),
            ("/ginvite <group> <user>", "Invite user to group"),
            ("/gaccept <group>", "Accept group invitation"),
            ("/gdecline <group>", "Decline invitation"),
            ("/gleave <group>", "Leave a group"),
            ("/gremove <group> <user>", "Remove user (owner only)"),
            ("/gdelete <group>", "Delete group (owner only)"),
            ("/ghistory <group>", "Show group message history"),
        ]
        
        for cmd, desc in group_cmds:
            cmd_colored = Colors.colorize(cmd, Colors.CYAN)
            help_text += f"  {cmd_colored:<28} - {desc}\n"
        
        # Add /ghelp reference
        help_text += f"\n{border}\n"
        help_text += Colors.colorize("  💡 More Help:", Colors.BOLD, Colors.YELLOW) + "\n"
        help_text += f"{border}\n"
        help_text += f"  {Colors.colorize('/ghelp', Colors.CYAN):<28} - Detailed group commands help\n"
        help_text += f"  {Colors.colorize('/ghelp <command>', Colors.CYAN):<28} - Help for specific command\n"
        help_text += f"    Example: {Colors.colorize('/ghelp gcreate', Colors.GREEN)}\n"
        help_text += f"{border}\n"
        
        await self.safe_send(writer, help_text)


    
    async def send_stats(self, writer):
        """Send colorful server statistics."""
        async with self.lock:
            stats = self.storage.get_stats()
        
        border = Colors.colorize("═" * 40, ChatColors.MENU_BORDER)
        
        msg = f"\n{border}\n"
        msg += Colors.colorize("  Server Statistics:", Colors.BOLD, Colors.MAGENTA) + "\n"
        msg += f"{border}\n"
        
        stat_items = [
            ("Total users", stats['total_users']),
            ("Online users", stats['online_users']),
            ("Offline users", stats['offline_users']),
            ("Pending messages", stats['total_pending_messages']),
            ("History messages", stats['total_history_messages']),
        ]
        
        for label, value in stat_items:
            label_colored = Colors.colorize(label, Colors.WHITE)
            value_colored = Colors.colorize(str(value), Colors.BRIGHT_CYAN)
            msg += f"  {label_colored}: {value_colored}\n"
        
        msg += f"{border}\n"
        await self.safe_send(writer, msg)
    
    async def broadcast_system_message(self, message: str, exclude: str = None):
        """
        Broadcast a colored system message to all online users.
        """
        formatted = ChatColors.system_message(message) + "\n"
        
        async with self.lock:
            connections = list(self.active_connections.items())
        
        for username, writer in connections:
            if username != exclude:
                await self.safe_send(writer, formatted)
    
    async def safe_send(self, writer, message: str) -> bool:
        """
        Safely send a message to a client.
        
        Args:
            writer: Client stream writer
            message: Message to send
            
        Returns:
            True if successful, False otherwise
        """
        try:
            writer.write(message.encode('utf-8'))
            await writer.drain()
            return True
        except Exception:
            return False
    
    async def cleanup_client(self, username: str | None, writer):
        """
        Clean up a disconnected client.
        
        Args:
            username: Username (may be None if not authenticated)
            writer: Client stream writer
        """
        if username:
            async with self.lock:
                # Remove from active connections
                if username in self.active_connections:
                    del self.active_connections[username]
                
                # Mark user as offline (but keep their data!)
                self.storage.set_user_offline(username)
            
            # Notify other users
            await self.broadcast_system_message(f"{username} is now offline", exclude=username)
            print(f"[SERVER] {username} cleanup complete", flush=True)
        
        # Close connection
        try:
            writer.close()
            await writer.wait_closed()
        except:
            pass
    
    async def shutdown(self):
        """Gracefully shutdown the server."""
        print("\n[SERVER] Shutting down...", flush=True)
        
        async with self.lock:
            for username, writer in list(self.active_connections.items()):
                try:
                    await self.safe_send(writer, "Server shutting down. Goodbye!\n")
                    writer.close()
                    await writer.wait_closed()
                except:
                    pass
            self.active_connections.clear()
        
        print("[SERVER] Shutdown complete", flush=True)
    
 # ==================== GROUP COMMAND HANDLERS ====================
    # ==================== GROUP COMMAND HANDLERS ====================
    
    async def handle_group_create(self, username: str, args: str):
        """Handle /gcreate command."""
        async with self.lock:
            if username not in self.active_connections:
                return
            writer = self.active_connections[username]
            
            group_name = args.strip()
            if not group_name:
                await self.safe_send(writer, ChatColors.error_message("Usage: /gcreate <group_name>") + "\n")
                return
            
            success, message = self.storage.create_group(group_name, username)
            
            if success:
                await self.safe_send(writer, ChatColors.success_message(message) + "\n")
            else:
                await self.safe_send(writer, ChatColors.error_message(message) + "\n")
    
    async def handle_group_invite(self, username: str, args: str):
        """Handle /ginvite command."""
        parts = args.strip().split(' ', 1)
        
        async with self.lock:
            if username not in self.active_connections:
                return
            writer = self.active_connections[username]
            
            if len(parts) < 2:
                await self.safe_send(writer, ChatColors.error_message("Usage: /ginvite <group_name> <username>") + "\n")
                return
            
            group_name = parts[0]
            invitee = parts[1].strip()
            
            success, message = self.storage.invite_to_group(group_name, username, invitee)
            
            if success:
                await self.safe_send(writer, ChatColors.success_message(message) + "\n")
                
                # Notify the invitee if online
                if invitee in self.active_connections:
                    invitee_writer = self.active_connections[invitee]
                    notification = Colors.colorize(
                        f"📨 You've been invited to group '{group_name}' by {username}. "
                        f"Use /gaccept {group_name} or /gdecline {group_name}",
                        Colors.BRIGHT_YELLOW
                    )
                    await self.safe_send(invitee_writer, notification + "\n")
            else:
                await self.safe_send(writer, ChatColors.error_message(message) + "\n")
    
    async def handle_group_accept(self, username: str, args: str):
        """Handle /gaccept command."""
        group_name = args.strip()
        
        async with self.lock:
            if username not in self.active_connections:
                return
            writer = self.active_connections[username]
            
            if not group_name:
                await self.safe_send(writer, ChatColors.error_message("Usage: /gaccept <group_name>") + "\n")
                return
            
            success, message = self.storage.accept_invitation(username, group_name)
            
            if success:
                await self.safe_send(writer, ChatColors.success_message(message) + "\n")
            else:
                await self.safe_send(writer, ChatColors.error_message(message) + "\n")
                return  # Exit early if failed
        
        # Broadcast OUTSIDE the lock to avoid deadlock
        if success:
            await self.broadcast_to_group(
                group_name,
                f"👋 {username} joined the group!",
                exclude=username,
                system=True
            )
    
    async def handle_group_decline(self, username: str, args: str):
        """Handle /gdecline command."""
        group_name = args.strip()
        
        async with self.lock:
            if username not in self.active_connections:
                return
            writer = self.active_connections[username]
            
            if not group_name:
                await self.safe_send(writer, ChatColors.error_message("Usage: /gdecline <group_name>") + "\n")
                return
            
            success, message = self.storage.decline_invitation(username, group_name)
            
            if success:
                await self.safe_send(writer, ChatColors.success_message(f"Declined invitation to '{group_name}'") + "\n")
            else:
                await self.safe_send(writer, ChatColors.error_message(message) + "\n")
    
    async def handle_group_leave(self, username: str, args: str):
        """Handle /gleave command."""
        group_name = args.strip()
        
        async with self.lock:
            if username not in self.active_connections:
                return
            writer = self.active_connections[username]
            
            if not group_name:
                await self.safe_send(writer, ChatColors.error_message("Usage: /gleave <group_name>") + "\n")
                return
            
            success, message = self.storage.leave_group(username, group_name)
            
            if success:
                await self.safe_send(writer, ChatColors.success_message(message) + "\n")
            else:
                await self.safe_send(writer, ChatColors.error_message(message) + "\n")
                return  # Exit early if failed
        
        # Broadcast OUTSIDE the lock to avoid deadlock
        if success:
            await self.broadcast_to_group(
                group_name,
                f"👋 {username} left the group",
                system=True
            )
    
    async def handle_group_remove(self, username: str, args: str):
        """Handle /gremove command (owner only)."""
        parts = args.strip().split(' ', 1)
        
        async with self.lock:
            if username not in self.active_connections:
                return
            writer = self.active_connections[username]
            
            if len(parts) < 2:
                await self.safe_send(writer, ChatColors.error_message("Usage: /gremove <group_name> <username>") + "\n")
                return
            
            group_name = parts[0]
            target = parts[1].strip()
            
            success, message = self.storage.remove_from_group(group_name, username, target)
            
            if success:
                await self.safe_send(writer, ChatColors.success_message(message) + "\n")
                
                # Notify the removed user if online (still inside lock is OK for single send)
                if target in self.active_connections:
                    target_writer = self.active_connections[target]
                    notification = Colors.colorize(
                        f"❌ You have been removed from group '{group_name}' by {username}",
                        Colors.BRIGHT_RED
                    )
                    await self.safe_send(target_writer, notification + "\n")
            else:
                await self.safe_send(writer, ChatColors.error_message(message) + "\n")
                return  # Exit early if failed
        
        # Broadcast OUTSIDE the lock to avoid deadlock
        if success:
            await self.broadcast_to_group(
                group_name,
                f"❌ {target} was removed from the group by {username}",
                system=True
            )
    
    async def handle_group_delete(self, username: str, args: str):
        """Handle /gdelete command (owner only)."""
        group_name = args.strip()
        
        async with self.lock:
            if username not in self.active_connections:
                return
            writer = self.active_connections[username]
            
            if not group_name:
                await self.safe_send(writer, ChatColors.error_message("Usage: /gdelete <group_name>") + "\n")
                return
            
            # Get members before deletion to notify them
            group = self.storage.get_group(group_name)
            members = list(group.members) if group else []
            
            success, message = self.storage.delete_group(group_name, username)
            
            if success:
                await self.safe_send(writer, ChatColors.success_message(message) + "\n")
                
                # Notify all former members (except owner)
                for member in members:
                    if member != username and member in self.active_connections:
                        member_writer = self.active_connections[member]
                        notification = Colors.colorize(
                            f"🗑️ Group '{group_name}' has been deleted by the owner",
                            Colors.YELLOW
                        )
                        await self.safe_send(member_writer, notification + "\n")
            else:
                await self.safe_send(writer, ChatColors.error_message(message) + "\n")
    
    async def handle_groups_list(self, username: str):
        """Handle /groups command - list user's groups."""
        async with self.lock:
            if username not in self.active_connections:
                return
            writer = self.active_connections[username]
            
            groups = self.storage.get_user_groups(username)
            invitations = self.storage.get_user_invitations(username)
        
        border = Colors.colorize("═" * 45, ChatColors.MENU_BORDER)
        
        msg = f"\n{border}\n"
        msg += Colors.colorize("  👥 Your Groups:", Colors.BOLD, Colors.MAGENTA) + "\n"
        msg += f"{border}\n"
        
        if groups:
            for group in sorted(groups, key=lambda g: g.name):
                owner_tag = Colors.colorize(" (owner)", Colors.CYAN) if group.is_owner(username) else ""
                group_name = Colors.colorize(f"#{group.name}", Colors.BOLD)
                member_count = Colors.colorize(f"[{group.get_member_count()} members]", Colors.DIM)
                msg += f"  {group_name}{owner_tag} {member_count}\n"
        else:
            msg += Colors.colorize("  No groups yet. Create one with /gcreate <name>\n", Colors.DIM)
        
        # Show pending invitations
        if invitations:
            msg += f"\n{border}\n"
            msg += Colors.colorize("  📨 Pending Invitations:", Colors.BOLD, Colors.YELLOW) + "\n"
            msg += f"{border}\n"
            
            for inv in invitations:
                group_name = Colors.colorize(f"#{inv.group_name}", Colors.BOLD)
                invited_by = Colors.colorize(inv.invited_by, Colors.CYAN)
                msg += f"  {group_name} - from {invited_by}\n"
            
            msg += Colors.colorize("\n  Use /gaccept <name> or /gdecline <name>\n", Colors.DIM)
        
        msg += f"{border}\n"
        await self.safe_send(writer, msg)
    
    async def handle_group_info(self, username: str, args: str):
        """Handle /ginfo command."""
        group_name = args.strip()
        
        async with self.lock:
            if username not in self.active_connections:
                return
            writer = self.active_connections[username]
            
            if not group_name:
                await self.safe_send(writer, ChatColors.error_message("Usage: /ginfo <group_name>") + "\n")
                return
            
            group = self.storage.get_group(group_name)
            
            if not group:
                await self.safe_send(writer, ChatColors.error_message(f"Group '{group_name}' does not exist") + "\n")
                return
            
            if not group.is_member(username):
                await self.safe_send(writer, ChatColors.error_message("You are not a member of this group") + "\n")
                return
            
            # Get member online status
            members_status = self.storage.get_group_members_online_status(group_name)
        
        border = Colors.colorize("═" * 45, ChatColors.MENU_BORDER)
        
        msg = f"\n{border}\n"
        msg += Colors.colorize(f"  👥 Group: #{group.name}", Colors.BOLD, Colors.MAGENTA) + "\n"
        msg += f"{border}\n"
        
        owner_name = Colors.colorize(group.owner, Colors.CYAN)
        msg += f"  Owner: {owner_name}\n"
        msg += f"  Created: {group.created_at.strftime('%Y-%m-%d %H:%M')}\n"
        msg += f"  Messages: {len(group.messages)}\n"
        
        msg += f"\n  Members ({len(members_status)}):\n"
        for member, is_online in members_status:
            if is_online:
                status = Colors.colorize("● online", Colors.BRIGHT_GREEN)
            else:
                status = Colors.colorize("○ offline", Colors.DIM)
            
            member_name = Colors.colorize(member, Colors.BOLD)
            owner_tag = Colors.colorize(" 👑", Colors.YELLOW) if member == group.owner else ""
            msg += f"    {member_name}{owner_tag} ({status})\n"
        
        if group.pending_invitations:
            msg += f"\n  Pending invitations: {', '.join(group.pending_invitations)}\n"
        
        msg += f"{border}\n"
        await self.safe_send(writer, msg)
    
    async def handle_group_message(self, username: str, group_name: str, content: str):
        """
        Handle a message sent to a group.
        
        Args:
            username: Sender username
            group_name: Target group name
            content: Message content
        """
        async with self.lock:
            if username not in self.active_connections:
                return
            
            sender_writer = self.active_connections[username]
            
            success, message, group_msg = self.storage.add_group_message(group_name, username, content)
            
            if not success:
                await self.safe_send(sender_writer, ChatColors.error_message(message) + "\n")
                return
            
            group = self.storage.get_group(group_name)
            if not group:
                return
        
        # Broadcast OUTSIDE the lock to avoid deadlock
        await self.broadcast_to_group(
            group_name,
            content,
            sender=username,
            system=False
        )
    
    async def handle_group_history(self, username: str, args: str):
        """Handle /ghistory command."""
        group_name = args.strip()
        
        async with self.lock:
            if username not in self.active_connections:
                return
            writer = self.active_connections[username]
            
            if not group_name:
                await self.safe_send(writer, ChatColors.error_message("Usage: /ghistory <group_name>") + "\n")
                return
            
            success, message, messages = self.storage.get_group_history(group_name, username, 30)
            
            if not success:
                await self.safe_send(writer, ChatColors.error_message(message) + "\n")
                return
        
        border = Colors.colorize("═" * 45, ChatColors.MENU_BORDER)
        
        msg = f"\n{border}\n"
        msg += Colors.colorize(f"  📜 History for #{group_name} ({len(messages)} messages):", Colors.BOLD, Colors.MAGENTA) + "\n"
        msg += f"{border}\n"
        
        if messages:
            for m in messages:
                time_str = Colors.colorize(f"[{m.timestamp.strftime('%H:%M')}]", Colors.DIM)
                sender = Colors.colorize(m.sender, Colors.BOLD, Colors.GREEN if m.sender != username else Colors.CYAN)
                msg += f"  {time_str} {sender}: {m.content}\n"
        else:
            msg += Colors.colorize("  No messages yet.\n", Colors.DIM)
        
        msg += f"{border}\n"
        await self.safe_send(writer, msg)
    
    async def broadcast_to_group(self, group_name: str, content: str, sender: str = None, exclude: str = None, system: bool = False):
        """
        Broadcast a message to all online group members.
        
        Args:
            group_name: Group to broadcast to
            content: Message content
            sender: Username of sender (None for system messages)
            exclude: Username to exclude from broadcast
            system: Whether this is a system message
        """
        async with self.lock:
            group = self.storage.get_group(group_name)
            if not group:
                return
            
            members = list(group.members)
            connections = dict(self.active_connections)
        
        # Format message
        if system:
            formatted = Colors.colorize(f"[#{group_name}] ", Colors.MAGENTA) + Colors.colorize(content, Colors.YELLOW) + "\n"
        else:
            time_str = datetime.now().strftime("%H:%M")
            prefix = Colors.colorize(f"[#{group_name}]", Colors.MAGENTA)
            time_part = Colors.colorize(f"[{time_str}]", Colors.DIM)
            sender_colored = Colors.colorize(sender, Colors.BOLD, Colors.GREEN)
            formatted = f"{prefix} {time_part} {sender_colored}: {content}\n"
        
        # Send to all online members
        for member in members:
            if member == exclude:
                continue
            if member in connections:
                await self.safe_send(connections[member], formatted)



async def main():
    """Main entry point."""
    server = AsyncChatServer(HOST, PORT)
    
    try:
        await server.start()
    except KeyboardInterrupt:
        print("\n[SERVER] Received shutdown signal", flush=True)
        await server.shutdown()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n[SERVER] Server stopped", flush=True)