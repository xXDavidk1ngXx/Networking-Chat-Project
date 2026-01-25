# Networking Course Project

A Computer Networks course project demonstrating practical implementation of TCP/IP networking concepts through a fully-featured asynchronous multi-client chat application with comprehensive network traffic analysis documentation.

## Chat Application Overview

The developer #1 Chat-Application!
all you'r chats are in one place. Never leave your Terminal for a Cheap GUI!

The Chat-App is an asynchronous multi-client chat system built with Python. It features a TCP/IP server that handles multiple simultaneous connections using Python's `asyncio`, and a command-line client with an interactive terminal interface. Users can register, login, send direct messages to other users, create and manage group chats, and receive real-time notifications—all while network traffic can be captured and analyzed with Wireshark.

## Creators

<!-- Add your names and details here -->
-David Khutsishvili 📧 Email: davidhuzt@gmail.com
-Shay Oz 📧 Email: shay67505@gmail.com

Course: Computer Networks
Institution: HIT Holon Institute Of Technology
Date: January 2026

Happy Chatting! 💬
---

## Detailed Documentation

### Project Structure

```
NetworkingCourseProject/
├── Chat-App/
│   ├── Client/
│   │   └── client_cli.py              # CLI chat client
│   ├── Server/
│   │   └── async_server.py            # Async TCP server
│   ├── Shared/
│   │   ├── models.py                  # Data models & storage
│   │   ├── colors.py                  # Terminal colors/styling
│   │   ├── chat_session.py            # Chat session management
│   │   ├── menu.py                    # Interactive menu system
│   │   └── animations.py              # Terminal animations
│   └── WireShark Documentation/
│       ├── comprehensive-README.md    # Network analysis docs
│       └── Picture Documantation/     # Wireshark screenshots
├── Wireshark-Encapsulation/           # Network traffic analysis
│   ├── groupXX_http_capture.pcap      # TCP/IP capture file
│   ├── groupXX_http_input_ports.csv   # Port mapping data
│   └── raw_tcp_ip_notebook_fallback_annotated-v1.ipynb
└── ComputerNetworksProject_v1.docx    # Project documentation
```

### Architecture

The application uses a **Client-Server Architecture** with asynchronous I/O:

```
┌─────────────────┐         TCP/IP         ┌──────────────────┐
│  Client 1 (CLI) │◄──────────────────────►│                  │
│                 │                        │  AsyncChatServer │
├─────────────────┤         TCP/IP         │                  │
│  Client 2 (CLI) │◄──────────────────────►│  (async/await)   │
│                 │                        │                  │
├─────────────────┤         TCP/IP         │  Port: 5555      │
│  Client N (CLI) │◄──────────────────────►│  Host: 127.0.0.1 │
└─────────────────┘                        └──────────────────┘
```

### Technology Stack

| Component | Technology |
|-----------|-----------|
| Language | Python 3.8+ |
| Networking | TCP/IP Sockets |
| Concurrency | asyncio (async/await) |
| Client I/O | Threading (send/receive) |
| Terminal UI | ANSI color codes |
| Authentication | SHA-256 with salt |
| Storage | In-memory |
| Network Analysis | Wireshark |

### Features

#### User Management
- User registration with secure password hashing (SHA-256 + salt)
- Login authentication
- Online/offline status tracking
- Single-session enforcement per user

#### Direct Messaging (DMs)
- Private messages between users
- Offline message queuing with automatic delivery on reconnect
- Delivery confirmation
- Chat history tracking

#### Group Chat
- Create and manage groups
- Invite users to groups
- Accept/decline invitations
- Group message broadcasting
- Owner permissions (remove members, delete group)
- Group message history

#### Terminal UI
- Colorized output with ANSI codes
- Interactive arrow-key navigable menus
- Real-time status notifications
- Animated startup sequence

### Commands

#### General Mode
| Command | Description |
|---------|-------------|
| `LIST` / `USERS` | Show all registered users with status |
| `@` | Interactive user/group selection menu |
| `@username message` | Send direct message |
| `#groupname message` | Send group message |
| `HISTORY` | Show recent chat history |
| `STATS` | Server statistics |
| `HELP` | Show available commands |
| `/groups` | List your groups and pending invitations |
| `QUIT` / `EXIT` | Disconnect |

#### Chat Mode Commands
| Command | Description |
|---------|-------------|
| `/switch` or `/@` | Switch to different chat |
| `/back` or `/b` | Exit chat mode |
| `/info` | Show current chat info |
| `/help` | Show chat commands |
| `/list` or `/users` | Show user list |
| `/groups` | Show groups |
| `/history` | Show chat history |
| `/quit` or `/q` | Quit application |

#### Group Commands
| Command | Description |
|---------|-------------|
| `/gcreate <name>` | Create a group |
| `/ginvite <group> <user>` | Invite user to group |
| `/gaccept <name>` | Accept group invitation |
| `/gdecline <name>` | Decline group invitation |
| `/gleave <name>` | Leave group |
| `/gremove <group> <user>` | Remove member (owner only) |
| `/gdelete <name>` | Delete group (owner only) |
| `/ginfo <name>` | Show group info |
| `/ghistory <name>` | Show group message history |

### Running the Application

#### Quick Start

```bash
# Terminal 1: Start the server
cd Chat-App
python Server/async_server.py

# Terminal 2: Start a client
python Client/client_cli.py

# Terminal 3: Start another client
python Client/client_cli.py
```

#### First-Time User Flow
1. **Connect**: Client establishes TCP connection to server
2. **Authenticate**: Choose Login or Register
3. **Register** (new user):
   - Enter username (4-20 characters, alphanumeric + underscore/hyphen)
   - Enter password (minimum 4 characters)
   - Confirm password
4. **Login** (existing user):
   - Enter username
   - Enter password
5. **Chat**: Use `@` to select users/groups or type commands

### Communication Protocol

The application uses a text-based, line-oriented protocol over TCP:

**Direct Message:**
```
Client sends:   @username message content
Server sends:   [DM from sender] message content    (to recipient)
Server sends:   [DM to recipient] message content   (to sender)
```

**Group Message:**
```
Client sends:   #groupname message content
Server sends:   [#groupname] [HH:MM] sender: message content
```

**System Notifications:**
```
Server sends:   [SYSTEM] user is now online
Server sends:   [SYSTEM] user is now offline
```

### Network Analysis

The project includes Wireshark documentation demonstrating:
- TCP three-way handshake
- Protocol stack layering (Application → Transport → Network)
- Message encapsulation and packet structure
- Multi-client communication
- Username and message packet contents
- Online status update broadcasts

See the `WireShark Documentation/` folder for captured screenshots and the `Wireshark-Encapsulation/` folder for PCAP files and analysis notebooks.

### Constraints & Limits

| Limit | Value |
|-------|-------|
| Max pending messages per user | 100 |
| Max chat history per user | 500 |
| Max groups per user | 20 |
| Max messages per group | 1000 |
| Username length | 4-20 characters |
| Password length | 4-50 characters |
| Inactivity timeout | 300 seconds |
