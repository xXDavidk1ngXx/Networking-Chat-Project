import socket
import threading
import sys
import time

# Configuration
HOST = '127.0.0.1'
PORT = 5555

class ChatServer:
    """
    A multi-client chat server with robust disconnection handling.
    """
    
    def __init__(self, host=HOST, port=PORT):
        self.host = host
        self.port = port
        self.server_socket = None
        
        # Dictionary to store connected clients
        # Key: username (str), Value: socket object
        self.clients = {}
        
        # Lock for thread-safe operations
        self.clients_lock = threading.Lock()
        
        # Track disconnected clients for cleanup
        self.disconnected_clients = set()
        
    def start(self):
        """Start the server and begin accepting connections."""
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        
        try:
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(5)
            print(f"[SERVER] Server started on {self.host}:{self.port}", flush=True)
            print("[SERVER] Waiting for connections...", flush=True)
            
            while True:
                client_socket, client_address = self.server_socket.accept()
                print(f"[SERVER] New connection from {client_address}", flush=True)
                
                client_thread = threading.Thread(
                    target=self.handle_client,
                    args=(client_socket, client_address),
                    daemon=True
                )
                client_thread.start()
                
        except KeyboardInterrupt:
            print("\n[SERVER] Shutting down...", flush=True)
            self.shutdown()
        except Exception as e:
            print(f"[ERROR] Server error: {e}", flush=True)
            self.shutdown()
    
    def handle_client(self, client_socket, client_address):
        """
        Handle a single client with comprehensive error handling.
        """
        username = None
        
        try:
            # Registration phase with timeout
            username = self.register_client(client_socket, client_address)
            
            if not username:
                return  # Registration failed
            
            print(f"[SERVER] User '{username}' registered from {client_address}", flush=True)
            
            # Send welcome message
            self.send_welcome_message(client_socket, username)
            
            # Notify others
            self.broadcast(f"[SERVER] {username} joined the chat!", exclude=username)
            
            # Main message loop with error handling
            while True:
                try:
                    # Set a reasonable timeout for recv
                    client_socket.settimeout(300.0)  # 5 minutes
                    data = client_socket.recv(1024)
                    client_socket.settimeout(None)
                    
                    if not data:
                        # Client closed connection gracefully
                        print(f"[SERVER] {username} disconnected gracefully", flush=True)
                        break
                    
                    message = data.decode('utf-8').strip()
                    
                    if not message:
                        continue
                    
                    print(f"[{username}] {message}", flush=True)
                    
                    # Handle commands
                    if message.upper() in ['QUIT', 'EXIT']:
                        self.safe_send(client_socket, "Goodbye! Disconnecting...\n")
                        break
                    
                    elif message.upper() == 'LIST':
                        self.send_client_list(client_socket)
                    
                    elif message.startswith('@'):
                        self.handle_direct_message(username, message)
                    
                    else:
                        self.broadcast(f"[{username}] {message}", exclude=username)
                
                except socket.timeout:
                    # Client hasn't sent anything in 5 minutes - disconnect
                    print(f"[SERVER] {username} timed out (no activity)", flush=True)
                    break
                
                except (ConnectionResetError, BrokenPipeError, OSError) as e:
                    # Client disconnected unexpectedly
                    print(f"[SERVER] {username} disconnected unexpectedly: {type(e).__name__}", flush=True)
                    break
                
                except UnicodeDecodeError:
                    # Invalid data received
                    print(f"[SERVER] {username} sent invalid data", flush=True)
                    self.safe_send(client_socket, "ERROR: Invalid message encoding\n")
                    continue
        
        except (ConnectionResetError, BrokenPipeError, OSError) as e:
            # Connection error during registration or main loop
            print(f"[SERVER] Connection error with {username or 'unknown'}: {type(e).__name__}", flush=True)
        
        except Exception as e:
            # Unexpected error
            print(f"[ERROR] Unexpected error with {username or 'unknown'}: {e}", flush=True)
            import traceback
            traceback.print_exc()
        
        finally:
            # Always clean up, no matter what happened
            self.cleanup_client(username, client_socket)
    
    def register_client(self, client_socket, client_address):
        """
        Handle username registration with proper error handling.
        Returns username if successful, None if failed.
        """
        max_attempts = 5
        
        for attempt in range(max_attempts):
            try:
                # Send prompt
                if not self.safe_send(client_socket, "Enter your username: "):
                    return None
                
                # Receive username with timeout
                client_socket.settimeout(30.0)
                data = client_socket.recv(1024)
                client_socket.settimeout(None)
                
                if not data:
                    print(f"[SERVER] {client_address} disconnected during registration", flush=True)
                    return None
                
                username_input = data.decode('utf-8').strip()
                
                # Validate username
                if not username_input or len(username_input) == 0:
                    self.safe_send(client_socket, "ERROR: Username cannot be empty.\n")
                    continue
                
                if len(username_input) > 20:
                    self.safe_send(client_socket, "ERROR: Username too long (max 20 chars).\n")
                    continue
                
                if not username_input.replace('_', '').replace('-', '').isalnum():
                    self.safe_send(client_socket, "ERROR: Username can only contain letters, numbers, _ and -.\n")
                    continue
                
                # Atomic check and register
                with self.clients_lock:
                    if username_input in self.clients:
                        msg = f"ERROR: Username '{username_input}' is already taken.\n"
                        self.safe_send(client_socket, msg)
                        print(f"[SERVER] {client_address} tried duplicate: {username_input}", flush=True)
                        continue
                    else:
                        # Register successfully
                        self.clients[username_input] = client_socket
                        return username_input
            
            except socket.timeout:
                print(f"[SERVER] {client_address} registration timeout", flush=True)
                return None
            
            except (ConnectionResetError, BrokenPipeError, OSError):
                print(f"[SERVER] {client_address} disconnected during registration", flush=True)
                return None
        
        # Max attempts exceeded
        self.safe_send(client_socket, "ERROR: Max registration attempts exceeded.\n")
        return None
    
    def send_welcome_message(self, client_socket, username):
        """Send welcome message to newly registered client."""
        welcome = "=" * 50 + "\n"
        welcome += f"Welcome {username}!\n"
        welcome += "=" * 50 + "\n"
        welcome += "Commands:\n"
        welcome += "  LIST - Show online users\n"
        welcome += "  @username message - Direct message\n"
        welcome += "  QUIT or EXIT - Disconnect\n"
        welcome += "=" * 50 + "\n"
        self.safe_send(client_socket, welcome)
    
    def safe_send(self, client_socket, message):
        """
        Safely send a message, catching all possible errors.
        Returns True if successful, False if failed.
        """
        try:
            client_socket.sendall(message.encode('utf-8'))
            return True
        except (ConnectionResetError, BrokenPipeError, OSError, AttributeError):
            # Client disconnected or socket closed
            return False
        except Exception as e:
            print(f"[ERROR] Unexpected error in safe_send: {e}", flush=True)
            return False
    
    def cleanup_client(self, username, client_socket):
        """
        Clean up a disconnected client.
        Removes from dictionary and notifies others.
        """
        if username:
            with self.clients_lock:
                if username in self.clients:
                    del self.clients[username]
                    print(f"[SERVER] Removed {username} from active clients", flush=True)
            
            # Notify others (outside the lock to avoid deadlock)
            self.broadcast(f"[SERVER] {username} left the chat", exclude=username)
            print(f"[SERVER] {username} cleanup complete", flush=True)
        
        # Close socket
        try:
            client_socket.close()
        except:
            pass
    
    def send_client_list(self, client_socket):
        """Send list of online users."""
        with self.clients_lock:
            users = list(self.clients.keys())
        
        if users:
            msg = "=" * 50 + "\n"
            msg += f"Online users ({len(users)}):\n"
            msg += "  " + ", ".join(users) + "\n"
            msg += "=" * 50 + "\n"
        else:
            msg = "No users online.\n"
        
        self.safe_send(client_socket, msg)
    
    def handle_direct_message(self, sender, message):
        """Handle direct messages with error handling."""
        try:
            parts = message.split(' ', 1)
            
            if len(parts) < 2:
                with self.clients_lock:
                    if sender in self.clients:
                        self.safe_send(self.clients[sender], "Usage: @username message\n")
                return
            
            target_username = parts[0][1:]
            actual_message = parts[1]
            
            with self.clients_lock:
                # Check if sender still exists
                if sender not in self.clients:
                    return
                
                if target_username in self.clients:
                    # Send to recipient
                    target_socket = self.clients[target_username]
                    dm = f"[DM from {sender}] {actual_message}\n"
                    
                    if self.safe_send(target_socket, dm):
                        # Confirm to sender
                        confirmation = f"[DM to {target_username}] {actual_message}\n"
                        self.safe_send(self.clients[sender], confirmation)
                    else:
                        # Target disconnected
                        error = f"ERROR: Failed to deliver message to {target_username}\n"
                        self.safe_send(self.clients[sender], error)
                else:
                    # User not found
                    error = f"ERROR: User '{target_username}' not found.\n"
                    self.safe_send(self.clients[sender], error)
        
        except Exception as e:
            print(f"[ERROR] Error in direct message: {e}", flush=True)
    
    def broadcast(self, message, exclude=None):
        """
        Broadcast message to all clients with robust error handling.
        Automatically removes disconnected clients.
        """
        message_with_newline = message + "\n"
        failed_clients = []
        
        with self.clients_lock:
            # Get copy of clients to iterate
            clients_copy = list(self.clients.items())
        
        # Send to each client (outside lock to avoid blocking)
        for username, client_socket in clients_copy:
            if username == exclude:
                continue
            
            if not self.safe_send(client_socket, message_with_newline):
                # Failed to send - mark for removal
                failed_clients.append(username)
                print(f"[SERVER] Failed to send to {username}, marking for cleanup", flush=True)
        
        # Remove failed clients
        if failed_clients:
            with self.clients_lock:
                for username in failed_clients:
                    if username in self.clients:
                        del self.clients[username]
                        print(f"[SERVER] Removed disconnected client: {username}", flush=True)
    
    def shutdown(self):
        """Gracefully shutdown the server."""
        print("[SERVER] Closing all connections...", flush=True)
        
        with self.clients_lock:
            for username, client_socket in list(self.clients.items()):
                try:
                    self.safe_send(client_socket, "Server is shutting down. Goodbye!\n")
                    client_socket.close()
                except:
                    pass
            self.clients.clear()
        
        if self.server_socket:
            self.server_socket.close()
        
        print("[SERVER] Server shut down complete", flush=True)

def main():
    server = ChatServer(HOST, PORT)
    server.start()

if __name__ == "__main__":
    main()