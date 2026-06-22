import json
import os
import logging
from typing import Dict, List, Optional
from collections import deque
try:
    from model.user import User
except ModuleNotFoundError:
    from user import User

class SocialNetwork:
    def __init__(self, filePath: str = "data/users.json") -> None:
        self._users: Dict[str, User] = {}
        self._filePath = filePath
        self.loadFromFile()

    # ==================================
    # JSON FILE OPERATIONS
    # ==================================
    def loadFromFile(self) -> None:
        if not os.path.exists(self._filePath):
            logging.warning(f"Data file {self._filePath} not found. Starting with empty network.")
            return

        try:
            with open(self._filePath, "r", encoding="utf-8") as file:
                data = json.load(file)
        except json.JSONDecodeError:
            logging.error(f"Corrupted JSON file at {self._filePath}. Starting with empty network.")
            return

        self._users.clear()
        for userData in data.get("users", []):
            try:
                user = User.fromDict(userData)
                self._users[user.getUserId()] = user
            except ValueError as e:
                logging.warning(f"Skipping invalid user data: {e}")

    def saveToFile(self) -> None:
        data = {
            "users": [user.toDict() for user in self._users.values()]
        }
        try:
            os.makedirs(os.path.dirname(self._filePath), exist_ok=True)
            with open(self._filePath, "w", encoding="utf-8") as file:
                json.dump(data, file, indent=4)
        except Exception as e:
            logging.error(f"Failed to save data to file: {e}")

    # ==================================
    # USER OPERATIONS
    # ==================================
    def addUser(self, userId: str, name: str, email: str = "", password: str = "", profile_picture: str = "default.png") -> bool:
        if not isinstance(userId, str) or not userId.strip():
            raise ValueError("User ID cannot be empty.")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("User name cannot be empty.")
            
        userId = userId.strip()
        name = name.strip()

        if userId in self._users:
            return False # Duplicate entry

        self._users[userId] = User(userId, name, email, password, profile_picture)
        self.saveToFile()
        return True

    def removeUser(self, userId: str) -> bool:
        if not isinstance(userId, str) or not userId.strip():
            raise ValueError("User ID cannot be empty.")
            
        userId = userId.strip()
        if userId not in self._users:
            return False

        for user in self._users.values():
            user.removeFriend(userId)

        del self._users[userId]
        self.saveToFile()
        return True

    def getUser(self, userId: str) -> Optional[User]:
        if not isinstance(userId, str) or not userId.strip(): return None
        return self._users.get(userId.strip())

    def userExists(self, userId: str) -> bool:
        if not isinstance(userId, str) or not userId.strip(): return False
        return userId.strip() in self._users

    def getUserCount(self) -> int: return len(self._users)
    def getAllUsers(self) -> List[User]: return list(self._users.values())

    def updateUserProfile(self, userId: str, name: str = "", email: str = "", password: str = "", profile_picture: str = "") -> bool:
        if not self.userExists(userId):
            return False

        user = self._users[userId.strip()]
        if name and isinstance(name, str):
            user._name = name.strip()
        if email and isinstance(email, str):
            user._email = email.strip()
        if password and isinstance(password, str):
            user._password = password.strip()
        if profile_picture and isinstance(profile_picture, str):
            user._profile_picture = profile_picture.strip()

        self.saveToFile()
        return True

    # ==================================
    # FRIENDSHIP OPERATIONS
    # ==================================
    def addFriendship(self, user1Id: str, user2Id: str) -> bool:
        if not isinstance(user1Id, str) or not user1Id.strip(): raise ValueError("User 1 ID cannot be empty.")
        if not isinstance(user2Id, str) or not user2Id.strip(): raise ValueError("User 2 ID cannot be empty.")
            
        user1Id = user1Id.strip()
        user2Id = user2Id.strip()

        if user1Id == user2Id:
            raise ValueError("Cannot add yourself as a friend.")
        if user1Id not in self._users: raise ValueError(f"User '{user1Id}' does not exist.")
        if user2Id not in self._users: raise ValueError(f"User '{user2Id}' does not exist.")
        if self._users[user1Id].isFriend(user2Id): return False # Duplicate

        self._users[user1Id].addFriend(user2Id)
        self._users[user2Id].addFriend(user1Id)
        self.saveToFile()
        return True

    def removeFriendship(self, user1Id: str, user2Id: str) -> bool:
        if not isinstance(user1Id, str) or not user1Id.strip(): raise ValueError("User 1 ID cannot be empty.")
        if not isinstance(user2Id, str) or not user2Id.strip(): raise ValueError("User 2 ID cannot be empty.")
            
        user1Id = user1Id.strip()
        user2Id = user2Id.strip()

        if user1Id not in self._users or user2Id not in self._users: return False
        if not self._users[user1Id].isFriend(user2Id): return False

        self._users[user1Id].removeFriend(user2Id)
        self._users[user2Id].removeFriend(user1Id)
        self.saveToFile()
        return True

    # ==================================
    # QUERY OPERATIONS
    # ==================================
    def getFriends(self, userId: str) -> List[str]:
        if not self.userExists(userId): return []
        return list(self._users[userId.strip()].getFriends())

    def getMutualFriends(self, user1Id: str, user2Id: str) -> List[str]:
        if not self.userExists(user1Id) or not self.userExists(user2Id): return []
        friends1 = self._users[user1Id.strip()].getFriends()
        friends2 = self._users[user2Id.strip()].getFriends()
        return list(friends1.intersection(friends2))

    def recommendFriends(self, userId: str) -> List[str]:
        if not self.userExists(userId): return []
        user = self._users[userId.strip()]
        recommendations: Dict[str, int] = {}

        for friendId in user.getFriends():
            if friendId not in self._users: continue
            friend = self._users[friendId]
            for potentialId in friend.getFriends():
                if potentialId == userId or user.isFriend(potentialId): continue
                recommendations[potentialId] = recommendations.get(potentialId, 0) + 1

        sortedRecommendations = sorted(recommendations.items(), key=lambda item: item[1], reverse=True)
        return [rec[0] for rec in sortedRecommendations]

    # ==================================
    # BFS SHORTEST PATH
    # ==================================
    def getShortestPath(self, fromId: str, toId: str) -> List[str]:
        if not self.userExists(fromId) or not self.userExists(toId): return []
        
        fromId = fromId.strip()
        toId = toId.strip()
        if fromId == toId: return [fromId]

        queue = deque([[fromId]])
        visited = set([fromId]) 

        while queue:
            path = queue.popleft()
            current = path[-1]

            if current == toId: return path

            for friendId in self._users[current].getFriends():
                if friendId not in visited:
                    visited.add(friendId)
                    newPath = list(path)
                    newPath.append(friendId)
                    queue.append(newPath)
        return []

    # ==================================
    # VISUALIZATION
    # ==================================
    def visualizeGraph(self) -> None:
        import networkx as nx
        import matplotlib.pyplot as plt

        if not self._users: print("Graph is empty. Nothing to visualize."); return
        graph = nx.Graph()
        for userId in self._users: graph.add_node(userId)
        for userId, user in self._users.items():
            for friendId in user.getFriends(): graph.add_edge(userId, friendId)

        plt.figure(figsize=(8, 6))
        pos = nx.spring_layout(graph)
        nx.draw(graph, pos, with_labels=True, node_size=2500, font_size=10, node_color="lightblue", font_weight="bold")
        plt.title("Social Network Graph")
        plt.show()


if __name__ == "__main__":
    print("This file is part of the app model. To run the website, start app.py instead.")
