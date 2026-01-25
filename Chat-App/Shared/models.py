"""
models.py - Data models for the chat application.

This module defines the data structures used to store user information,
messages, and other data in memory during the server session.

All data is stored in-memory only - when the server stops, all data is lost.
This is intentional per project requirements.
"""

from __future__ import annotations # for forward references in type hints in GroupData

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
import hashlib
import secrets

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List, Set, Dict

@dataclass
class Message:
    """
    Represents a single chat message.
    
    Attributes:
        sender: Username of who sent the message
        recipient: Username of recipient (or group name for group messages)
        content: The actual message text
        timestamp: When the message was sent
        is_group_message: Whether this is a group message
        delivered: Whether the message has been delivered to recipient
    """
    sender: str
    recipient: str
    content: str
    timestamp: datetime = field(default_factory=datetime.now)
    is_group_message: bool = False
    delivered: bool = False
    
    def to_display_string(self) -> str:
        """
        Format the message for display to the user.
        
        Returns:
            Formatted string like "[timestamp] sender: content"
        """
        time_str = self.timestamp.strftime("%H:%M:%S")
        return f"[{time_str}] {self.sender}: {self.content}"


@dataclass
class UserData:
    """
    Represents a registered user in the system.
    
    This stores all persistent (within session) data about a user,
    including their credentials, status, and chat history.
    
    Attributes:
        username: Unique identifier for the user
        password_hash: Hashed password (never store plain text!)
        salt: Random salt used for password hashing
        created_at: When the user registered
        status: Current status - "online" or "offline"
        last_seen: Last time the user was active
        chat_history: List of messages sent/received by this user
    """
    username: str
    password_hash: str
    salt: str
    created_at: datetime = field(default_factory=datetime.now)
    status: str = "offline"
    last_seen: Optional[datetime] = None
    chat_history: list = field(default_factory=list)
    
    def add_to_history(self, message: Message):
        """
        Add a message to user's chat history.
        
        Args:
            message: The Message object to add to history
        """
        self.chat_history.append(message)
    
    def get_recent_history(self, count: int = 50) -> list:
        """
        Get the most recent messages from chat history.
        
        Args:
            count: Maximum number of messages to return
            
        Returns:
            List of most recent Message objects
        """
        return self.chat_history[-count:] if self.chat_history else []


class PasswordManager:
    """
    Handles password hashing and verification.
    
    Uses SHA-256 with a random salt for security.
    Even though data is in-memory only, we follow security best practices.
    
    Why hash passwords?
    - If someone dumps server memory, they won't see plain passwords
    - Good habit for real-world applications
    - Users often reuse passwords, so we protect them anyway
    """
    
    @staticmethod
    def generate_salt() -> str:
        """
        Generate a random salt for password hashing.
        
        Returns:
            A 32-character hexadecimal string
        """
        return secrets.token_hex(16)
    
    @staticmethod
    def hash_password(password: str, salt: str) -> str:
        """
        Hash a password with the given salt.
        
        Args:
            password: Plain text password
            salt: Random salt string
            
        Returns:
            Hexadecimal hash string
        """
        # Combine password and salt, then hash
        salted = f"{salt}{password}{salt}".encode('utf-8')
        return hashlib.sha256(salted).hexdigest()
    
    @staticmethod
    def verify_password(password: str, salt: str, password_hash: str) -> bool:
        """
        Verify a password against a stored hash.
        
        Args:
            password: Plain text password to verify
            salt: The salt used when creating the hash
            password_hash: The stored hash to compare against
            
        Returns:
            True if password matches, False otherwise
        """
        return PasswordManager.hash_password(password, salt) == password_hash


class ServerStorage:
    """
    Central in-memory storage for all server data.
    
    This class acts as our "database" but exists only in RAM.
    When the server stops, all data is lost.
    
    Thread Safety Note:
    - This class is NOT thread-safe by itself
    - The server must use asyncio.Lock when accessing this data
    - All methods assume the caller holds the appropriate lock
    
    Attributes:
        users: Dictionary mapping username -> UserData
        pending_messages: Dictionary mapping username -> list of undelivered Messages
    """
    
    # Maximum number of pending messages per user (prevent memory issues)
    MAX_PENDING_MESSAGES = 100
    
    # Maximum number of messages in chat history per user
    MAX_HISTORY_SIZE = 500
    
    MAX_GROUPS_PER_USER = 20  # Maximum groups a user can create


    def __init__(self):
        """Initialize empty storage."""
        # Registered users: {username: UserData}
        self.users: dict[str, UserData] = {}
        
        # Messages waiting to be delivered: {username: [Message, ...]}
        self.pending_messages: dict[str, list[Message]] = {}

        # NEW: Group storage
        self.groups: dict[str, GroupData] = {}  # {group_name: GroupData}
        self.user_invitations: dict[str, list[GroupInvitation]] = {}  # {username: [invitations]}
        
        print("[STORAGE] In-memory storage initialized", flush=True)
    
    def user_exists(self, username: str) -> bool:
        """
        Check if a username is already registered.
        
        Args:
            username: The username to check
            
        Returns:
            True if user exists, False otherwise
        """
        return username in self.users
    
    def register_user(self, username: str, password: str) -> tuple[bool, str]:
        """
        Register a new user.
        
        Args:
            username: Desired username
            password: Plain text password
            
        Returns:
            Tuple of (success: bool, message: str)
        """
        # Validate username
        if not username or len(username) == 0:
            return False, "Username cannot be empty"
        
        if len(username) > 20:
            return False, "Username too long (max 20 characters)"
        
        if not username.replace('_', '').replace('-', '').isalnum():
            return False, "Username can only contain letters, numbers, _ and -"
        
        # Check if username is taken
        if self.user_exists(username):
            return False, f"Username '{username}' is already registered"
        
        # Validate password
        if not password or len(password) < 4:
            return False, "Password must be at least 4 characters"
        
        if len(password) > 50:
            return False, "Password too long (max 50 characters)"
        
        # Create user with hashed password
        salt = PasswordManager.generate_salt()
        password_hash = PasswordManager.hash_password(password, salt)
        
        user = UserData(
            username=username,
            password_hash=password_hash,
            salt=salt
        )
        
        # Store user
        self.users[username] = user
        
        # Initialize empty pending messages queue
        self.pending_messages[username] = []
        
        print(f"[STORAGE] New user registered: {username}", flush=True)
        return True, f"User '{username}' registered successfully"
    
    def authenticate_user(self, username: str, password: str) -> tuple[bool, str]:
        """
        Authenticate a user login attempt.
        
        Args:
            username: Username attempting to login
            password: Plain text password
            
        Returns:
            Tuple of (success: bool, message: str)
        """
        # Check if user exists
        if not self.user_exists(username):
            return False, "Invalid username or password"
        
        user = self.users[username]
        
        # Verify password
        if not PasswordManager.verify_password(password, user.salt, user.password_hash):
            # Generic message to prevent username enumeration
            return False, "Invalid username or password"
        
        return True, "Login successful"
    
    def set_user_online(self, username: str):
        """
        Mark a user as online.
        
        Args:
            username: The user to mark online
        """
        if username in self.users:
            self.users[username].status = "online"
            self.users[username].last_seen = datetime.now()
            print(f"[STORAGE] User '{username}' is now online", flush=True)
    
    def set_user_offline(self, username: str):
        """
        Mark a user as offline.
        
        Args:
            username: The user to mark offline
        """
        if username in self.users:
            self.users[username].status = "offline"
            self.users[username].last_seen = datetime.now()
            print(f"[STORAGE] User '{username}' is now offline", flush=True)
    
    def is_user_online(self, username: str) -> bool:
        """
        Check if a user is currently online.
        
        Args:
            username: The username to check
            
        Returns:
            True if online, False if offline or doesn't exist
        """
        if username in self.users:
            return self.users[username].status == "online"
        return False
    
    def get_user(self, username: str) -> Optional[UserData]:
        """
        Get a user's data.
        
        Args:
            username: The username to look up
            
        Returns:
            UserData object or None if not found
        """
        return self.users.get(username)
    
    def add_pending_message(self, username: str, message: Message) -> bool:
        """
        Add a message to a user's pending queue (for offline delivery).
        
        Args:
            username: Recipient username
            message: The message to queue
            
        Returns:
            True if added, False if queue is full or user doesn't exist
        """
        if username not in self.pending_messages:
            # User doesn't exist, can't queue message
            return False
        
        # Check queue size limit
        if len(self.pending_messages[username]) >= self.MAX_PENDING_MESSAGES:
            print(f"[STORAGE] Pending message queue full for {username}", flush=True)
            return False
        
        self.pending_messages[username].append(message)
        print(f"[STORAGE] Queued message for offline user '{username}'", flush=True)
        return True
    
    def get_pending_messages(self, username: str) -> list[Message]:
        """
        Get and clear all pending messages for a user.
        
        This is called when a user comes online to deliver queued messages.
        
        Args:
            username: The username to get messages for
            
        Returns:
            List of pending Message objects (empty if none)
        """
        if username not in self.pending_messages:
            return []
        
        # Get messages and clear the queue
        messages = self.pending_messages[username]
        self.pending_messages[username] = []
        
        if messages:
            print(f"[STORAGE] Delivering {len(messages)} pending messages to '{username}'", flush=True)
        
        return messages
    
    def add_to_chat_history(self, username: str, message: Message):
        """
        Add a message to a user's chat history.
        
        Args:
            username: The user whose history to update
            message: The message to add
        """
        if username in self.users:
            user = self.users[username]
            user.add_to_history(message)
            
            # Trim history if too long (keep memory bounded)
            if len(user.chat_history) > self.MAX_HISTORY_SIZE:
                # Remove oldest messages
                user.chat_history = user.chat_history[-self.MAX_HISTORY_SIZE:]
    
    def get_all_users(self) -> list[tuple[str, str]]:
        """
        Get list of all registered users with their status.
        
        Returns:
            List of tuples: [(username, status), ...]
        """
        return [(username, user.status) for username, user in self.users.items()]
    
    def get_stats(self) -> dict:
        """
        Get storage statistics (useful for debugging).
        
        Returns:
            Dictionary with various stats
        """
        total_pending = sum(len(msgs) for msgs in self.pending_messages.values())
        total_history = sum(len(u.chat_history) for u in self.users.values())
        online_count = sum(1 for u in self.users.values() if u.status == "online")
        
        return {
            "total_users": len(self.users),
            "online_users": online_count,
            "offline_users": len(self.users) - online_count,
            "total_pending_messages": total_pending,
            "total_history_messages": total_history
        }
    
    # ==================== GROUP METHODS ====================

    def create_group(self, name: str, owner: str) -> tuple[bool, str]:
        """
        Create a new group.
        
        Args:
            name: Group name (must be unique)
            owner: Username of creator
            
        Returns:
            Tuple of (success, message)
        """
        # Validate group name
        if not name or len(name) == 0:
            return False, "Group name cannot be empty"
        
        if len(name) > 30:
            return False, "Group name too long (max 30 characters)"
        
        if not name.replace('_', '').replace('-', '').replace(' ', '').isalnum():
            return False, "Group name can only contain letters, numbers, spaces, _ and -"
        
        # Check if group exists
        if name.lower() in [g.lower() for g in self.groups.keys()]:
            return False, f"Group '{name}' already exists"
        
        # Check if owner exists
        if not self.user_exists(owner):
            return False, "User does not exist"
        
        # Check user's group creation limit
        owned_groups = sum(1 for g in self.groups.values() if g.owner == owner)
        if owned_groups >= self.MAX_GROUPS_PER_USER:
            return False, f"You can only create up to {self.MAX_GROUPS_PER_USER} groups"
        
        # Create group
        group = GroupData(name=name, owner=owner)
        self.groups[name] = group
        
        print(f"[STORAGE] Group '{name}' created by {owner}", flush=True)
        return True, f"Group '{name}' created successfully"
    
    def delete_group(self, name: str, requester: str) -> tuple[bool, str]:
        """
        Delete a group (owner only).
        
        Args:
            name: Group name
            requester: Username requesting deletion
            
        Returns:
            Tuple of (success, message)
        """
        if name not in self.groups:
            return False, f"Group '{name}' does not exist"
        
        group = self.groups[name]
        
        if group.owner != requester:
            return False, "Only the group owner can delete the group"
        
        # Remove all pending invitations for this group
        for username in list(self.user_invitations.keys()):
            self.user_invitations[username] = [
                inv for inv in self.user_invitations[username]
                if inv.group_name != name
            ]
        
        del self.groups[name]
        print(f"[STORAGE] Group '{name}' deleted by {requester}", flush=True)
        return True, f"Group '{name}' deleted"
    
    def get_group(self, name: str) -> Optional[GroupData]:
        """Get a group by name."""
        return self.groups.get(name)
    
    def group_exists(self, name: str) -> bool:
        """Check if a group exists."""
        return name in self.groups
    
    def invite_to_group(self, group_name: str, inviter: str, invitee: str) -> tuple[bool, str]:
        """
        Invite a user to a group.
        
        Args:
            group_name: Name of the group
            inviter: Username sending the invite
            invitee: Username being invited
            
        Returns:
            Tuple of (success, message)
        """
        # Validate group
        if group_name not in self.groups:
            return False, f"Group '{group_name}' does not exist"
        
        group = self.groups[group_name]
        
        # Check if inviter is a member
        if not group.is_member(inviter):
            return False, "You are not a member of this group"
        
        # Check if invitee exists
        if not self.user_exists(invitee):
            return False, f"User '{invitee}' does not exist"
        
        # Check if already a member
        if group.is_member(invitee):
            return False, f"{invitee} is already a member of this group"
        
        # Check if already invited
        if group.has_pending_invitation(invitee):
            return False, f"{invitee} already has a pending invitation"
        
        # Add invitation to group
        group.add_invitation(invitee)
        
        # Add to user's invitation list
        if invitee not in self.user_invitations:
            self.user_invitations[invitee] = []
        
        invitation = GroupInvitation(group_name=group_name, invited_by=inviter)
        self.user_invitations[invitee].append(invitation)
        
        print(f"[STORAGE] {inviter} invited {invitee} to group '{group_name}'", flush=True)
        return True, f"Invitation sent to {invitee}"
    
    def accept_invitation(self, username: str, group_name: str) -> tuple[bool, str]:
        """
        Accept a group invitation.
        
        Args:
            username: User accepting
            group_name: Group to join
            
        Returns:
            Tuple of (success, message)
        """
        # Check if group exists
        if group_name not in self.groups:
            return False, f"Group '{group_name}' does not exist"
        
        group = self.groups[group_name]
        
        # Check if user has invitation
        if not group.has_pending_invitation(username):
            return False, "You don't have an invitation to this group"
        
        # Add user to group
        group.add_member(username)
        
        # Remove invitation from user's list
        if username in self.user_invitations:
            self.user_invitations[username] = [
                inv for inv in self.user_invitations[username]
                if inv.group_name != group_name
            ]
        
        print(f"[STORAGE] {username} joined group '{group_name}'", flush=True)
        return True, f"You joined '{group_name}'"
    
    def decline_invitation(self, username: str, group_name: str) -> tuple[bool, str]:
        """
        Decline a group invitation.
        
        Args:
            username: User declining
            group_name: Group invitation to decline
            
        Returns:
            Tuple of (success, message)
        """
        # Check if group exists
        if group_name not in self.groups:
            # Still remove from user's invitations if group was deleted
            if username in self.user_invitations:
                self.user_invitations[username] = [
                    inv for inv in self.user_invitations[username]
                    if inv.group_name != group_name
                ]
            return True, "Invitation declined"
        
        group = self.groups[group_name]
        
        # Remove from group's pending
        group.remove_invitation(username)
        
        # Remove from user's list
        if username in self.user_invitations:
            self.user_invitations[username] = [
                inv for inv in self.user_invitations[username]
                if inv.group_name != group_name
            ]
        
        print(f"[STORAGE] {username} declined invitation to '{group_name}'", flush=True)
        return True, f"Invitation to '{group_name}' declined"
    
    def leave_group(self, username: str, group_name: str) -> tuple[bool, str]:
        """
        Leave a group.
        
        Args:
            username: User leaving
            group_name: Group to leave
            
        Returns:
            Tuple of (success, message)
        """
        if group_name not in self.groups:
            return False, f"Group '{group_name}' does not exist"
        
        group = self.groups[group_name]
        
        if not group.is_member(username):
            return False, "You are not a member of this group"
        
        if group.is_owner(username):
            return False, "Owner cannot leave. Transfer ownership or delete the group."
        
        group.remove_member(username)
        print(f"[STORAGE] {username} left group '{group_name}'", flush=True)
        return True, f"You left '{group_name}'"
    
    def remove_from_group(self, group_name: str, remover: str, target: str) -> tuple[bool, str]:
        """
        Remove a user from a group (owner only).
        
        Args:
            group_name: Group name
            remover: Username doing the removal (must be owner)
            target: Username to remove
            
        Returns:
            Tuple of (success, message)
        """
        if group_name not in self.groups:
            return False, f"Group '{group_name}' does not exist"
        
        group = self.groups[group_name]
        
        if not group.is_owner(remover):
            return False, "Only the group owner can remove members"
        
        if target == remover:
            return False, "You cannot remove yourself. Use delete group instead."
        
        if not group.is_member(target):
            return False, f"{target} is not a member of this group"
        
        group.remove_member(target)
        print(f"[STORAGE] {remover} removed {target} from '{group_name}'", flush=True)
        return True, f"{target} removed from '{group_name}'"
    
    def add_group_message(self, group_name: str, sender: str, content: str) -> tuple[bool, str, Optional[GroupMessage]]:
        """
        Add a message to a group.
        
        Args:
            group_name: Group to send to
            sender: Username of sender
            content: Message content
            
        Returns:
            Tuple of (success, message, GroupMessage or None)
        """
        if group_name not in self.groups:
            return False, f"Group '{group_name}' does not exist", None
        
        group = self.groups[group_name]
        
        if not group.is_member(sender):
            return False, "You are not a member of this group", None
        
        msg = group.add_message(sender, content)
        return True, "Message sent", msg
    
    def get_user_groups(self, username: str) -> list[GroupData]:
        """Get all groups a user is a member of."""
        return [g for g in self.groups.values() if g.is_member(username)]
    
    def get_user_invitations(self, username: str) -> list[GroupInvitation]:
        """Get all pending invitations for a user."""
        return self.user_invitations.get(username, [])
    
    def get_group_members_online_status(self, group_name: str) -> list[tuple[str, bool]]:
        """
        Get all members of a group with their online status.
        
        Returns:
            List of (username, is_online) tuples
        """
        if group_name not in self.groups:
            return []
        
        group = self.groups[group_name]
        result = []
        
        for member in group.members:
            is_online = self.is_user_online(member)
            result.append((member, is_online))
        
        return sorted(result, key=lambda x: (not x[1], x[0]))  # Online first
    
    def get_all_groups(self) -> list[tuple[str, int]]:
        """
        Get list of all groups with member count.
        
        Returns:
            List of (group_name, member_count) tuples
        """
        return [(name, group.get_member_count()) for name, group in self.groups.items()]
    
    def get_group_history(self, group_name: str, username: str, count: int = 50) -> tuple[bool, str, list]:
        """
        Get group message history.
        
        Args:
            group_name: Group name
            username: User requesting (must be member)
            count: Number of messages to return
            
        Returns:
            Tuple of (success, message, list of GroupMessage)
        """
        if group_name not in self.groups:
            return False, f"Group '{group_name}' does not exist", []
        
        group = self.groups[group_name]
        
        if not group.is_member(username):
            return False, "You are not a member of this group", []
        
        messages = group.get_recent_messages(count)
        return True, "History retrieved", messages
    





@dataclass
class GroupInvitation:
    """
    Represents a pending invitation to join a group.
    
    Attributes:
        group_name: Name of the group
        invited_by: Username who sent the invitation
        invited_at: When the invitation was sent
    """
    group_name: str
    invited_by: str
    invited_at: datetime = field(default_factory=datetime.now)
    
    def to_display_string(self) -> str:
        """Format invitation for display."""
        time_str = self.invited_at.strftime("%Y-%m-%d %H:%M")
        return f"Group '{self.group_name}' - invited by {self.invited_by} at {time_str}"


@dataclass
class GroupMessage:
    """
    Represents a message sent in a group chat.
    
    Attributes:
        sender: Username who sent the message
        group_name: Name of the group
        content: Message content
        timestamp: When the message was sent
    """
    sender: str
    group_name: str
    content: str
    timestamp: datetime = field(default_factory=datetime.now)
    
    def to_display_string(self) -> str:
        """Format message for display."""
        time_str = self.timestamp.strftime("%H:%M")
        return f"[{time_str}] {self.sender}: {self.content}"


@dataclass
class GroupData:
    """
    Represents a group chat.
    
    Attributes:
        name: Unique group name (identifier)
        owner: Username of the group creator
        members: Set of usernames who are members
        created_at: When the group was created
        messages: List of all messages in the group
        pending_invitations: Set of usernames with pending invitations
    """
    name: str
    owner: str
    members: Set[str] = field(default_factory=set)
    created_at: datetime = field(default_factory=datetime.now)
    messages: List[GroupMessage] = field(default_factory=list)
    pending_invitations: Set[str] = field(default_factory=set)
    
    # Maximum messages to store per group
    MAX_MESSAGES = 1000
    
    def __post_init__(self):
        """Ensure owner is in members."""
        self.members.add(self.owner)
    
    def add_member(self, username: str) -> bool:
        """
        Add a member to the group.
        
        Args:
            username: User to add
            
        Returns:
            True if added, False if already a member
        """
        if username in self.members:
            return False
        self.members.add(username)
        # Remove from pending if was invited
        self.pending_invitations.discard(username)
        return True
    
    def remove_member(self, username: str) -> bool:
        """
        Remove a member from the group.
        
        Args:
            username: User to remove
            
        Returns:
            True if removed, False if not a member
        """
        if username not in self.members:
            return False
        if username == self.owner:
            return False  # Can't remove owner
        self.members.discard(username)
        return True
    
    def is_member(self, username: str) -> bool:
        """Check if user is a member."""
        return username in self.members
    
    def is_owner(self, username: str) -> bool:
        """Check if user is the owner."""
        return username == self.owner
    
    def add_invitation(self, username: str) -> bool:
        """
        Add a pending invitation.
        
        Args:
            username: User to invite
            
        Returns:
            True if invitation added, False if already member or invited
        """
        if username in self.members:
            return False
        if username in self.pending_invitations:
            return False
        self.pending_invitations.add(username)
        return True
    
    def remove_invitation(self, username: str):
        """Remove a pending invitation."""
        self.pending_invitations.discard(username)
    
    def has_pending_invitation(self, username: str) -> bool:
        """Check if user has a pending invitation."""
        return username in self.pending_invitations
    
    def add_message(self, sender: str, content: str) -> GroupMessage:
        """
        Add a message to the group.
        
        Args:
            sender: Username of sender
            content: Message content
            
        Returns:
            The created GroupMessage
        """
        msg = GroupMessage(
            sender=sender,
            group_name=self.name,
            content=content
        )
        self.messages.append(msg)
        
        # Trim if too many messages
        if len(self.messages) > self.MAX_MESSAGES:
            self.messages = self.messages[-self.MAX_MESSAGES:]
        
        return msg
    
    def get_recent_messages(self, count: int = 50) -> List[GroupMessage]:
        """Get the most recent messages."""
        return self.messages[-count:] if self.messages else []
    
    def get_member_count(self) -> int:
        """Get number of members."""
        return len(self.members)
    
    def get_info_string(self) -> str:
        """Get formatted group info."""
        created_str = self.created_at.strftime("%Y-%m-%d %H:%M")
        members_str = ", ".join(sorted(self.members))
        return (
            f"Group: {self.name}\n"
            f"Owner: {self.owner}\n"
            f"Created: {created_str}\n"
            f"Members ({len(self.members)}): {members_str}\n"
            f"Messages: {len(self.messages)}"
        )