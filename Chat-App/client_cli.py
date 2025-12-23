import socket
import threading
import sys

# Configuration
HOST = '127.0.0.1'
PORT = 5555

class ChatClient:
    """
    Simple CLI chat client.
    """
    
    def __init__(self, host=HOST, port=PORT):
        """
        Initialize the client.
        
        Args:
            host (str): Server IP address
            port (int): Server port
        """
        self.host = host
        self.port = port
        self.socket = None
        self.running = False
        self.username = None
    
    def connect(self):
        """
        Connect to the server.
        """
        try:
            # Create socket and connect
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.host, self.port))
            print(f"[CLIENT] Connected to {self.host}:{self.port}", flush=True)
            
            # Handle username registration
            if not self.register_username():
                print("[CLIENT] Registration failed. Exiting.", flush=True)
                return
            
            self.running = True
            
            # Start receive thread
            receive_thread = threading.Thread(target=self.receive_messages)
            receive_thread.daemon = True
            receive_thread.start()
            
            # Main thread handles sending
            self.send_messages()
            
        except ConnectionRefusedError:
            print(f"[ERROR] Could not connect to {self.host}:{self.port}", flush=True)
            print("[ERROR] Make sure the server is running!", flush=True)
        except Exception as e:
            print(f"[ERROR] Connection error: {e}", flush=True)
    
    def register_username(self):
        """
        Handle the username registration process.
        Returns True if successful, False otherwise.
        """
        max_attempts = 5
        
        for attempt in range(max_attempts):
            try:
                # Receive prompt from server
                prompt = self.socket.recv(1024).decode('utf-8')
                print(prompt, end='', flush=True)  # "Enter your username: "
                
                # Get username from user
                username = input().strip()
                
                if not username:
                    continue
                
                # Send username to server
                self.socket.sendall(username.encode('utf-8'))
                
                # Wait for response (either welcome message or error)
                self.socket.settimeout(5.0)  # 5 second timeout
                response = self.socket.recv(4096).decode('utf-8')
                self.socket.settimeout(None)
                
                # Check if registration was successful
                if response.startswith("ERROR:"):
                    # Registration failed - print error and try again
                    print(response, flush=True)
                    continue
                elif "Welcome" in response or "=" in response:
                    # Success! Print welcome message
                    print(response, end='', flush=True)
                    self.username = username
                    return True
                else:
                    # Unknown response
                    print(response, end='', flush=True)
                    
            except socket.timeout:
                print("[ERROR] Server response timeout", flush=True)
                return False
            except Exception as e:
                print(f"[ERROR] Registration error: {e}", flush=True)
                return False
        
        print("[ERROR] Maximum registration attempts exceeded", flush=True)
        return False
    
    def receive_messages(self):
        """
        Receive and display messages from server.
        Runs in a separate thread.
        """
        while self.running:
            try:
                # Receive data from server
                data = self.socket.recv(4096)
                
                if not data:
                    # Server closed connection
                    print("\n[CLIENT] Disconnected from server", flush=True)
                    self.running = False
                    break
                
                # Display message
                message = data.decode('utf-8')
                
                # Print message (overwrite current input line if needed)
                print(f"\r{message}", end='', flush=True)
                
                # If message doesn't end with newline, add one
                if not message.endswith('\n'):
                    print(flush=True)
                
            except Exception as e:
                if self.running:
                    print(f"\n[ERROR] Receive error: {e}", flush=True)
                    self.running = False
                break
    
    def send_messages(self):
        """
        Read user input and send to server.
        Runs in main thread.
        """
        try:
            print("\nYou can start chatting now!", flush=True)
            print("(Type your messages and press Enter)\n", flush=True)
            
            while self.running:
                # Read user input
                try:
                    message = input()
                except EOFError:
                    # Handle Ctrl+D
                    break
                
                if not message:
                    continue
                
                # Send to server
                try:
                    self.socket.sendall(message.encode('utf-8'))
                except:
                    print("[ERROR] Failed to send message", flush=True)
                    self.running = False
                    break
                
                # Check for quit command
                if message.upper() in ['QUIT', 'EXIT']:
                    self.running = False
                    break
        
        except KeyboardInterrupt:
            print("\n[CLIENT] Disconnecting...", flush=True)
            self.running = False
        
        finally:
            self.disconnect()
    
    def disconnect(self):
        """
        Close connection to server.
        """
        self.running = False
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
        print("[CLIENT] Disconnected", flush=True)

def main():
    """
    Main entry point for the client.
    """
    # Force unbuffered output
    sys.stdout.reconfigure(line_buffering=True) if hasattr(sys.stdout, 'reconfigure') else None
    
    print("=" * 50, flush=True)
    print("        CHAT CLIENT", flush=True)
    print("=" * 50, flush=True)
    
    client = ChatClient(HOST, PORT)
    client.connect()

if __name__ == "__main__":
    main()