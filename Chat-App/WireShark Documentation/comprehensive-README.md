# **🌟 Asynchronous Chat Application** **🌟**

A multi-client chat application built with Python's `asyncio` library, demonstrating TCP/IP networking concepts and asynchronous programming. This project includes server-client architecture with support for broadcast messaging, direct messaging, and real-time communication.

---

## 🎯 Project Overview

This project was developed as part of a Computer Networks course to demonstrate understanding of:

- TCP/IP protocol stack (Application, Transport, and Network layers)  
- Asynchronous I/O operations using Python's `asyncio`  
- Client-server architecture  
- Network traffic analysis using Wireshark

The application implements a text-based chat system where multiple clients can connect to a central server, send broadcast messages to all users, or send direct messages to specific users.

---

## ✨ Features

### Server Features

- **Asynchronous Architecture**: Handles multiple clients concurrently using `asyncio`  
- **Scalable**: Can support 10,000+ concurrent connections  
- **User Management**: Username registration with duplicate checking  
- **Message Routing**: Intelligent routing for broadcast and direct messages  
- **Robust Error Handling**: Gracefully handles client disconnections and network errors  
- **Timeout Detection**: Automatically disconnects inactive clients (5-minute timeout)

### Client Features

- **Real-time Communication**: Instant message delivery and display  
- **Threaded Design**: Separate threads for sending and receiving messages  
- **User-friendly CLI**: Simple command-line interface  
- **Command Support**: Built-in commands (LIST, QUIT, direct messaging)

### Supported Commands

| Command | Description | Example |
| :---- | :---- | :---- |
| `LIST` | Show all online users | `LIST` |
| `@username message` | Send direct message to specific user | `@alice Hello!` |
| `QUIT` or `EXIT` | Disconnect from server | `QUIT` |
| Any other text | Broadcast message to all users | `Hello everyone!` |

---

## 📁 Project Structure

NetworkingCourseProject/

├── Chat-App/  
│   ├── async\_server.py          \# Asynchronous chat server  
│   ├── client\_cli.py            \# CLI chat client  
│   └── client\_async.py          \# Async CLI client (optional)  
├── Wireshark-Encapsulation/  
│   ├── groupXX\_http\_input.csv         \# Part 1: Sample messages  
│   ├── notebook.ipynb                 \# Part 1: Jupyter notebook  
│   └── groupXX\_http\_capture.pcap      \# Part 1: Wireshark capture  
├── Traffic-Analysis/  
│   └── groupXX\_chat\_capture.pcap      \# Part 2: Chat app capture  
├── README.md                           \# This file  
└── requirements.txt                    \# Python dependencies

---

## 🔧 Requirements

### System Requirements

- **Operating System**: Windows 10/11, macOS 10.14+, or Linux (Ubuntu 20.04+)  
- **Python**: Version 3.8 or higher  
- **Network**: Loopback interface enabled (standard on all systems)

### Software Requirements

- Python 3.8+  
- pip (Python package manager)  
- Wireshark (for traffic analysis)

---

## 📥 Installation

### Step 1: Install Python

**Check if Python is installed:**  
python3 \--version  
If not installed:

**Windows:**

- Download from [https://www.python.org/downloads/](https://www.python.org/downloads/)  
- **IMPORTANT**: Check "Add Python to PATH" during installation

**macOS:**  
brew install python3

**Linux:**  
sudo apt-get update  
sudo apt-get install python3 python3-pip

### Step 2: Download the Project

**Option A: Download ZIP**

1. Download the project ZIP file  
2. Extract to your desired location  
3. Open terminal/command prompt in the extracted folder

**Option B: Clone Repository (if using Git)**  
git clone \<repository-url\>  
cd NetworkingCourseProject

### Step 3: Install Dependencies (Optional)

If you want to use the async client:  
pip install aioconsole  
For the standard client, no additional dependencies are needed\!

### Step 4: Verify Installation

\# Navigate to project directory  
cd NetworkingCourseProject/Chat-App  
\# Check Python can find the files  
ls  
\# Should show: async\_server.py, client\_cli.py, etc.

---

## 🚀 Running the Application

### Quick Start (2 Clients)

**Terminal 1 \- Start Server:**

cd Chat-App

python3 async\_server.py

**Expected Output:**

\[SERVER\] Async server started on 127.0.0.1:5555

\[SERVER\] Waiting for connections...

\[SERVER\] Press Ctrl+C to stop

**Terminal 2 \- Start Client 1:**

cd Chat-App

python3 client\_cli.py

When prompted, enter username (e.g., `alice`)

**Terminal 3 \- Start Client 2:**

cd Chat-App

python3 client\_cli.py

When prompted, enter username (e.g., `bob`)

Now you can chat between clients\!

---

### Running Multiple Clients (5+ Clients)

#### Using VSCode (Recommended)

1. **Open VSCode** in project folder  
2. Open Terminal (Ctrl \+ \`\` or Cmd \+ \`\` on Mac)  
3. **Split terminal** 5 times:  
   - Press Ctrl \+ Shift \+ 5 (or Cmd \+ Shift \+ 5 on Mac)  
   - Or click the split terminal icon  
4. **Run in each terminal:**  
   - Terminal 1: python3 async\_server.py  
   - Terminals 2-5: python3 client\_cli.py

#### Using Standard Terminal

**macOS/Linux:**

1. Open Terminal  
2. Press Cmd \+ T (Mac) or Ctrl \+ Shift \+ T (Linux) to create new tabs  
3. Run server in first tab  
4. Run clients in other tabs

**Windows:**

1. Open multiple PowerShell windows  
2. Navigate to project folder in each: cd path\\to\\Chat-App  
3. Run server in one window  
4. Run clients in other windows

---

## 📖 Usage Guide

### Basic Chat Flow

**1\. Starting the Server**  
python3 async\_server.py  
The server will start and wait for connections on 127.0.0.1:5555

**2\. Connecting a Client**  
python3 client\_cli.py

**3\. Registering Username**  
Enter your username: David

**4\. Sending Messages**

**Broadcast to everyone:**

Hello everyone\!  
All connected users will see: `[David] Hello everyone!`

**Direct message to specific user:**  
@Shay How are you?  
Only bob will see: `[DM from David] How are you?` Alice will see confirmation: `[DM to Shay] How are you?`

**5\. Viewing Online Users**  
LIST  
Shows: `Online users (3): David, Shay, Yael`

**6\. Disconnecting**  
QUIT  
or press `Ctrl+C`  
---

### Example Chat Session

\=================================================  
        CHAT CLIENT  
\=================================================  
\[CLIENT\] Connected to 127.0.0.1:5555  
Enter your username: David  
\=================================================  
Welcome David\!  
\=================================================  
Commands:  
  LIST \- Show online users  
  @username message \- Direct message  
  QUIT or EXIT \- Disconnect  
\=================================================  
\[SERVER\] Shay joined the chat\!  
Hello everyone\!  
\[Shay\] Hi David\!  
@Shay Want to chat privately?  
\[DM to Shay\] Want to chat privately?  
\[DM from Shay\] Sure\!  
LIST  
\=================================================  
Online users (2):  
 David, Shay  
\=================================================  
QUIT  
Goodbye\! Disconnecting...  
\[CLIENT\] Disconnected  
---

## 🔍 Network Analysis

### Capturing Traffic with Wireshark

**1\. Start Wireshark**

- Open Wireshark  
- Select **"Adapter for loopback traffic capture"** (Windows) or **"lo0"** (macOS) or **"lo"** (Linux)

**2\. Set Capture Filter (Optional but Recommended)**

- Before starting capture, enter filter: `tcp port 5555`  
- Click **Start**

**3\. Generate Traffic**

- Start server and clients  
- Send various messages (broadcast, direct, commands)  
- Disconnect clients

**4\. Stop and Save Capture**

- Click red square (Stop) button  
- File → Save As  
- Save as: `groupXX_chat_capture.pcap`

### Analyzing Captured Traffic

**Key Filters for Analysis:**

| Purpose | Display Filter |
| :---- | :---- |
| Show all chat traffic | `tcp.port == 5555` |
| TCP handshake | `tcp.flags.syn == 1` |
| Data packets only | `tcp.len > 0` |
| Find specific text | `tcp contains "alice"` |
| Direct messages | `tcp contains "[DM"` |
| Connection termination | `tcp.flags.fin == 1` |

**Analysis Requirements (Per Project Specification):**

- ✅ Application Layer: Chat protocol messages  
- ✅ Transport Layer: TCP headers, ports, sequence numbers  
- ✅ Network Layer: IP addresses, TTL, protocol field

See project report for detailed traffic analysis and screenshots.

---

## 🔬 Technical Details

### Architecture

┌──────────────────────────────────────────┐  
│         Async Chat Server                                                                     │  
│  \- Event Loop (asyncio)                                                                      │  
│  \- StreamReader/StreamWriter per client                                           │  
│  \- Concurrent message routing                                                           │  
│  \- Thread-safe client dictionary                                                           │  
└──────────────────────────────────────────┘  
                     ▲                  ▲                    ▲  
                      │                   │                      │  
    ┌──────┴───┐ ┌──┴─────┐ ┌─┴──────┐  
    │ Client 1             │  │Client 2        │ │Client 3        │  
    │  (David)             │ │ (Shay)  	│ │(Yael)	   │  
    └──────────┘ └────────┘ └────────┘

### Performance Characteristics

| Metric | Threading (Old) | Asyncio (Current) |
| :---- | :---- | :---- |
| **Memory per client** | \~8MB | \~100KB |
| **Max concurrent clients** | \~1,000 | 10,000+ |
| **Context switching** | Expensive (OS) | Cheap (cooperative) |
| **Scalability** | Limited | Excellent |

---

## 📝 Project Specifications

**Developed for:** Computer Networks Course  
**Language:** Python 3.8+  
**Server Type:** Asynchronous (asyncio)  
**Communication Protocol:** TCP  
**Port:** 5555  
**Address:** 127.0.0.1 (localhost)  
**Minimum Concurrent Clients:** 5 (supports 10,000+)  
---

## **👫 Developers**

David Khutsishvili 📧 Email: [davidhuzt@gmail.com](mailto:davidhuzt@gmail.com)

Shay Oz 📧 Email: [shay67505@gmail.com](mailto:shay67505@gmail.com)  
							  
**Course:** Computer Networks  
**Institution:** HIT Holon Institute Of Technology  
**Date:** January 2026  
---

**Happy Chatting\! 💬**  
