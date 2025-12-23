import asyncio
import sys

# Configuration
HOST = '127.0.0.1'
PORT = 5555

class AsyncChatServer:
    """
    Asynchronous multi-client chat server using asyncio.
    Handles multiple clients concurrently without threading.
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
        
        # Dictionary to store connected clients
        # Key: username (str), Value: StreamWriter object
        self.clients = {}
        
        # Lock for async operations (though asyncio is single-threaded,
        # this prevents issues if we add threading later)
        self.clients_lock = asyncio.Lock()
        
    async def start(self):
        """
        Start the async server and begin accepting connections.
        """
        # Create async server
        server = await asyncio.start_server(
            self.handle_client,  # Callback for each new connection
            self.host,
            self.port
        )
        
        addr = server.sockets[0].getsockname()
        print(f"[SERVER] Async server started on {addr[0]}:{addr[1]}", flush=True)
        print("[SERVER] Waiting for connections...", flush=True)
        print("[SERVER] Press Ctrl+C to stop", flush=True)
        
        # Run server forever
        async with server:
            await server.serve_forever()
    
    async def handle_client(self, reader, writer):
        """
        Handle a single client connection asynchronously.
        
        Args:
            reader (asyncio.StreamReader): For reading data from client
            writer (asyncio.StreamWriter): For writing data to client
        """
        # Get client address
        addr = writer.get_extra_info('peername')
        print(f"[SERVER] New connection from {addr}", flush=True)
        
        username = None
        
        try:
            # Step 1: Register username
            username = await self.register_client(reader, writer, addr)
            
            if not username:
                return  # Registration failed
            
            print(f"[SERVER] User '{username}' registered from {addr}", flush=True)
            
            # Send welcome message
            await self.send_welcome_message(writer, username)
            
            # Notify other users
            await self.broadcast(f"[SERVER] {username} joined the chat!", exclude=username)
            
            # Step 2: Main message loop
            while True:
                try:
                    # Read data from client (non-blocking!)
                    # Use wait_for to add timeout
                    data = await asyncio.wait_for(
                        reader.read(1024),
                        timeout=300.0  # 5 minute timeout
                    )
                    
                    if not data:
                        # Client disconnected gracefully
                        print(f"[SERVER] {username} disconnected gracefully", flush=True)
                        break
                    
                    # Decode message
                    message = data.decode('utf-8').strip()
                    
                    if not message:
                        continue
                    
                    print(f"[{username}] {message}", flush=True)
                    
                    # Handle commands
                    if message.upper() in ['QUIT', 'EXIT']:
                        await self.safe_send(writer, "Goodbye! Disconnecting...\n")
                        break
                    
                    elif message.upper() == 'LIST':
                        await self.send_client_list(writer)
                    
                    elif message.startswith('@'):
                        await self.handle_direct_message(username, message)
                    
                    else:
                        # Broadcast to all users
                        await self.broadcast(f"[{username}] {message}", exclude=username)
                
                except asyncio.TimeoutError:
                    # Client hasn't sent anything in 5 minutes
                    print(f"[SERVER] {username} timed out (no activity)", flush=True)
                    await self.safe_send(writer, "Timeout due to inactivity. Disconnecting...\n")
                    break
                
                except UnicodeDecodeError:
                    print(f"[SERVER] {username} sent invalid UTF-8 data", flush=True)
                    await self.safe_send(writer, "ERROR: Invalid message encoding\n")
                    continue
        
        except ConnectionResetError:
            print(f"[SERVER] {username or 'Unknown'} connection reset", flush=True)
        
        except Exception as e:
            print(f"[ERROR] Unexpected error with {username or 'unknown'}: {e}", flush=True)
            import traceback
            traceback.print_exc()
        
        finally:
            # Always clean up
            await self.cleanup_client(username, writer)
    
    async def register_client(self, reader, writer, addr):
        """
        Handle username registration.
        Returns username if successful, None if failed.
        """
        max_attempts = 5
        
        for attempt in range(max_attempts):
            try:
                # Send prompt
                if not await self.safe_send(writer, "Enter your username: "):
                    return None
                
                # Receive username with timeout
                data = await asyncio.wait_for(reader.read(1024), timeout=30.0)
                
                if not data:
                    print(f"[SERVER] {addr} disconnected during registration", flush=True)
                    return None
                
                username_input = data.decode('utf-8').strip()
                
                # Validate username
                if not username_input or len(username_input) == 0:
                    await self.safe_send(writer, "ERROR: Username cannot be empty.\n")
                    continue
                
                if len(username_input) > 20:
                    await self.safe_send(writer, "ERROR: Username too long (max 20 chars).\n")
                    continue
                
                if not username_input.replace('_', '').replace('-', '').isalnum():
                    await self.safe_send(writer, "ERROR: Username can only contain letters, numbers, _ and -.\n")
                    continue
                
                # Atomic check and register
                async with self.clients_lock:
                    if username_input in self.clients:
                        msg = f"ERROR: Username '{username_input}' is already taken.\n"
                        await self.safe_send(writer, msg)
                        print(f"[SERVER] {addr} tried duplicate: {username_input}", flush=True)
                        continue
                    else:
                        # Register successfully
                        self.clients[username_input] = writer
                        return username_input
            
            except asyncio.TimeoutError:
                print(f"[SERVER] {addr} registration timeout", flush=True)
                return None
            
            except ConnectionResetError:
                print(f"[SERVER] {addr} disconnected during registration", flush=True)
                return None
        
        # Max attempts exceeded
        await self.safe_send(writer, "ERROR: Max registration attempts exceeded.\n")
        return None
    
    async def send_welcome_message(self, writer, username):
        """Send welcome message to newly registered client."""
        welcome = "=" * 50 + "\n"
        welcome += f"Welcome {username}!\n"
        welcome += "=" * 50 + "\n"
        welcome += "Commands:\n"
        welcome += "  LIST - Show online users\n"
        welcome += "  @username message - Direct message\n"
        welcome += "  QUIT or EXIT - Disconnect\n"
        welcome += "=" * 50 + "\n"
        await self.safe_send(writer, welcome)
    
    async def safe_send(self, writer, message):
        """
        Safely send a message, handling all errors.
        Returns True if successful, False if failed.
        """
        try:
            writer.write(message.encode('utf-8'))
            await writer.drain()  # Ensure data is sent
            return True
        except ConnectionResetError:
            return False
        except Exception as e:
            print(f"[ERROR] Error in safe_send: {e}", flush=True)
            return False
    
    async def cleanup_client(self, username, writer):
        """
        Clean up a disconnected client.
        """
        if username:
            async with self.clients_lock:
                if username in self.clients:
                    del self.clients[username]
                    print(f"[SERVER] Removed {username} from active clients", flush=True)
            
            # Notify others (outside lock)
            await self.broadcast(f"[SERVER] {username} left the chat", exclude=username)
            print(f"[SERVER] {username} cleanup complete", flush=True)
        
        # Close writer
        try:
            writer.close()
            await writer.wait_closed()
        except:
            pass
    
    async def send_client_list(self, writer):
        """Send list of online users."""
        async with self.clients_lock:
            users = list(self.clients.keys())
        
        if users:
            msg = "=" * 50 + "\n"
            msg += f"Online users ({len(users)}):\n"
            msg += "  " + ", ".join(users) + "\n"
            msg += "=" * 50 + "\n"
        else:
            msg = "No users online.\n"
        
        await self.safe_send(writer, msg)
    
    async def handle_direct_message(self, sender, message):
        """Handle direct messages asynchronously."""
        try:
            parts = message.split(' ', 1)
            
            if len(parts) < 2:
                async with self.clients_lock:
                    if sender in self.clients:
                        await self.safe_send(self.clients[sender], "Usage: @username message\n")
                return
            
            target_username = parts[0][1:]
            actual_message = parts[1]
            
            async with self.clients_lock:
                if sender not in self.clients:
                    return
                
                if target_username in self.clients:
                    target_writer = self.clients[target_username]
                    dm = f"[DM from {sender}] {actual_message}\n"
                    
                    if await self.safe_send(target_writer, dm):
                        confirmation = f"[DM to {target_username}] {actual_message}\n"
                        await self.safe_send(self.clients[sender], confirmation)
                    else:
                        error = f"ERROR: Failed to deliver message to {target_username}\n"
                        await self.safe_send(self.clients[sender], error)
                else:
                    error = f"ERROR: User '{target_username}' not found.\n"
                    await self.safe_send(self.clients[sender], error)
        
        except Exception as e:
            print(f"[ERROR] Error in direct message: {e}", flush=True)
    
    async def broadcast(self, message, exclude=None):
        """
        Broadcast message to all clients concurrently.
        Automatically removes disconnected clients.
        """
        message_with_newline = message + "\n"
        failed_clients = []
        
        async with self.clients_lock:
            # Get copy of clients
            clients_copy = list(self.clients.items())
        
        # Create tasks to send to all clients concurrently
        tasks = []
        for username, writer in clients_copy:
            if username == exclude:
                continue
            
            # Create a task for each send operation
            task = asyncio.create_task(
                self._broadcast_to_client(username, writer, message_with_newline, failed_clients)
            )
            tasks.append(task)
        
        # Wait for all sends to complete
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        
        # Remove failed clients
        if failed_clients:
            async with self.clients_lock:
                for username in failed_clients:
                    if username in self.clients:
                        del self.clients[username]
                        print(f"[SERVER] Removed disconnected client: {username}", flush=True)
    
    async def _broadcast_to_client(self, username, writer, message, failed_clients):
        """Helper function to broadcast to a single client."""
        if not await self.safe_send(writer, message):
            failed_clients.append(username)
            print(f"[SERVER] Failed to send to {username}", flush=True)
    
    async def shutdown(self):
        """Gracefully shutdown the server."""
        print("\n[SERVER] Shutting down server...", flush=True)
        
        async with self.clients_lock:
            for username, writer in list(self.clients.items()):
                try:
                    await self.safe_send(writer, "Server is shutting down. Goodbye!\n")
                    writer.close()
                    await writer.wait_closed()
                except:
                    pass
            self.clients.clear()
        
        print("[SERVER] Server shutdown complete", flush=True)

async def main():
    """Main entry point for the async server."""
    server = AsyncChatServer(HOST, PORT)
    
    try:
        await server.start()
    except KeyboardInterrupt:
        print("\n[SERVER] Received shutdown signal", flush=True)
        await server.shutdown()

if __name__ == "__main__":
    # Run the async server
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n[SERVER] Server stopped", flush=True)