from typing import Set, Dict, Any

class User:
    """
    Represents a user in the social network graph.
    """

    def __init__(self, userId: str, name: str, email: str = "", password: str = "", profile_picture: str = "default.png") -> None:
        if not isinstance(userId, str) or not userId.strip():
            raise ValueError("User ID must be a non-empty string.")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("User name must be a non-empty string.")
            
        self._userId: str = userId.strip()
        self._name: str = name.strip()
        self._email: str = email.strip() if isinstance(email, str) else ""
        self._password: str = password.strip() if isinstance(password, str) else ""
        self._profile_picture: str = profile_picture.strip() if isinstance(profile_picture, str) else "default.png"
        self._friends: Set[str] = set()

    # --- Getters ---
    def getUserId(self) -> str: return self._userId
    def getName(self) -> str: return self._name
    def getEmail(self) -> str: return self._email
    def getPassword(self) -> str: return self._password
    def getProfilePicture(self) -> str: return self._profile_picture
    def getFriends(self) -> Set[str]: return self._friends

    # --- Friend Management ---
    def addFriend(self, friendId: str) -> None:
        """Adds a friend ID to this user's adjacency list."""
        if not isinstance(friendId, str) or not friendId.strip():
            raise ValueError("Friend ID must be a non-empty string.")
        self._friends.add(friendId.strip())

    def removeFriend(self, friendId: str) -> None:
        """Removes a friend ID from this user's adjacency list."""
        if not isinstance(friendId, str) or not friendId.strip():
            raise ValueError("Friend ID must be a non-empty string.")
        self._friends.discard(friendId.strip())

    def isFriend(self, friendId: str) -> bool:
        """Checks whether the given user ID is already a friend."""
        if not isinstance(friendId, str) or not friendId.strip():
            return False
        return friendId.strip() in self._friends

    def getFriendCount(self) -> int: return len(self._friends)

    # --- Serialization ---
    def toDict(self) -> Dict[str, Any]:
        return {
            "user_id": self._userId,
            "name": self._name,
            "email": self._email,
            "password": self._password,
            "profile_picture": self._profile_picture,
            "friends": list(self._friends)
        }

    @staticmethod
    def fromDict(data: Dict[str, Any]) -> "User":
        # Support both "user_id" (from your JSON) and "userId" (legacy fallback)
        user_id = data.get("user_id") or data.get("userId")
        name = data.get("name", "")
        
        if not user_id or not name:
            raise ValueError("Invalid user data: missing user_id or name.")
            
        user = User(
            userId=user_id,
            name=name,
            email=data.get("email", ""),
            password=data.get("password", ""),
            profile_picture=data.get("profile_picture", "default.png")
        )
        user._friends = set(data.get("friends", []))
        return user