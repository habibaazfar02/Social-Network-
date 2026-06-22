# Social Network Graph Project

A Flask-based social network application that models users and friendships as a graph. The project supports user signup and login, profile updates, friend requests, bidirectional friendships, mutual friend lookup, friend recommendations, shortest path search, and graph data for visualization.

The core data structure is an adjacency-list graph:

- Each `User` is a graph node.
- Each friendship is an undirected edge between two users.
- Graph queries are implemented in `SocialNetwork`.
- Data is saved in JSON files under `data/`.

## Features

- User signup, login, profile update, and delete
- Admin login shortcut
- Add and remove friendships
- Send, accept, and reject friend requests
- View a user's friends
- Find mutual friends between two users
- Recommend friends using friends-of-friends
- Find the shortest path between two users using BFS
- Return graph nodes and edges for frontend visualization
- Optional NetworkX/Matplotlib graph visualization
- Unit tests for core classes and graph operations

## Project Structure

```text
social_network_project/
+-- app.py
+-- requirements.txt
+-- test_social_network.py
+-- data/
|   +-- users.json
|   +-- friend_requests.json
+-- model/
|   +-- __init__.py
|   +-- user.py
|   +-- social_network.py
+-- static/
|   +-- style.css
|   +-- theme.css
|   +-- js/main.js
+-- templates/
    +-- dashboard.html
    +-- friends.html
    +-- add_friend.html
    +-- mutual.html
    +-- recommendations.html
    +-- graph_view.html
    +-- login.html
```

## Requirements

- Python 3.10 or newer
- Flask
- Flask-CORS
- NetworkX
- Matplotlib

Dependencies are listed in `requirements.txt`.

## Setup Instructions

### 1. Open the Project

Open the project folder in VS Code:

```powershell
cd G:\social_network_project
code .
```

### 2. Create a Virtual Environment

If the `venv` folder is missing, create one:

```powershell
python -m venv venv
```

### 3. Activate the Virtual Environment

```powershell
.\venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, run:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Then activate the environment again.

### 4. Install Dependencies

```powershell
pip install -r requirements.txt
```

### 5. Run the App

```powershell
python app.py
```

The app runs at:

```text
http://127.0.0.1:5000
```

In VS Code, you can also open `app.py` and press `F5`, or choose the launch configuration named `Run Social Network Flask App`.

## Usage Guide

### Web Pages

Open the app in a browser:

```text
http://127.0.0.1:5000
```

Available pages:

| Page | URL | Purpose |
|---|---|---|
| Dashboard | `/` or `/dashboard` | Main app view |
| Friend Version | `/friend-version` | Alternate friend-focused view |
| Friends | `/friends` | View friends |
| Add Friend | `/add-friend` | Add friends or manage connections |
| Mutual Friends | `/mutual` | Find mutual friends |
| Recommendations | `/recommendations` | View friend recommendations |
| Graph View | `/graph-view` | View graph data visually |

### Login

Normal users are stored in `data/users.json`.

Example user logins from the current data file:

| User ID | Password |
|---|---|
| `001` | `1234` |
| `002` | `1234` |
| `003` | `1234` |
| `004` | `1234` |
| `005` | `12345` |

Admin login:

| User ID | Password |
|---|---|
| `admin` | `admin123` |

### Data Format

Users are stored in `data/users.json`:

```json
{
  "users": [
    {
      "user_id": "001",
      "name": "Habiba",
      "email": "habiba@gmail.com",
      "password": "1234",
      "profile_picture": "default.png",
      "friends": ["002"]
    }
  ]
}
```

Friend requests are stored in `data/friend_requests.json`:

```json
{
  "requests": [
    {
      "from": "001",
      "to": "002",
      "status": "pending"
    }
  ]
}
```

Important notes:

- Every user must have a unique `user_id`.
- JSON cannot contain trailing commas.
- Friend IDs in the `friends` list should match existing user IDs.
- Friendships are intended to be bidirectional.

## HTTP API Documentation

All API responses are JSON. Most endpoints also have a non-`/api` alias, for example `/api/users` and `/users`.

### User Management

#### Get All Users

```http
GET /api/users
```

Response:

```json
{
  "success": true,
  "users": []
}
```

#### Sign Up

```http
POST /api/signup
Content-Type: application/json
```

Body:

```json
{
  "user_id": "006",
  "name": "New User",
  "email": "new@example.com",
  "password": "1234",
  "profile_picture": "default.png"
}
```

Success response status: `201`

#### Login

```http
POST /api/login
Content-Type: application/json
```

Body:

```json
{
  "user_id": "001",
  "password": "1234"
}
```

Response:

```json
{
  "success": true,
  "message": "Login successful",
  "role": "user",
  "user": {}
}
```

#### Get One User

```http
GET /api/users/<user_id>
```

Example:

```http
GET /api/users/001
```

#### Update Profile

```http
PUT /api/users/<user_id>/profile
Content-Type: application/json
```

Body:

```json
{
  "name": "Updated Name",
  "email": "updated@example.com",
  "password": "new-password",
  "profile_picture": "default.png"
}
```

Only non-empty values are applied.

#### Delete User

```http
DELETE /api/users/<user_id>
```

Deletes the user and removes that user ID from other users' friend lists.

### Friendships

#### Add Friendship

```http
POST /api/friendship
Content-Type: application/json
```

Body:

```json
{
  "user1Id": "001",
  "user2Id": "002"
}
```

Creates a bidirectional friendship.

#### Remove Friendship

```http
DELETE /api/friendship
Content-Type: application/json
```

Body:

```json
{
  "user1Id": "001",
  "user2Id": "002"
}
```

Removes the friendship from both users.

### Friend Requests

#### Get Friend Requests

```http
GET /api/friend-requests
```

Optional query parameter:

```http
GET /api/friend-requests?userId=001
```

Returns all requests, or only requests involving the given user.

#### Send Friend Request

```http
POST /api/friend-requests
Content-Type: application/json
```

Body:

```json
{
  "fromId": "001",
  "toId": "002"
}
```

Creates a pending request if both users exist and are not already friends.

#### Respond to Friend Request

```http
POST /api/friend-requests/respond
Content-Type: application/json
```

Body:

```json
{
  "fromId": "001",
  "toId": "002",
  "action": "accept"
}
```

`action` must be either `accept` or `reject`.

When accepted, the app creates a friendship and removes the pending request.

### Graph Queries

#### Get Friends

```http
GET /api/users/<user_id>/friends
```

Example:

```http
GET /api/users/001/friends
```

#### Get Mutual Friends

```http
GET /api/mutual-friends?user1Id=001&user2Id=002
```

Response includes `mutualFriends`.

#### Get Friend Recommendations

```http
GET /api/users/<user_id>/recommendations
```

Recommendations are based on friends-of-friends who are not already direct friends.

#### Get Shortest Path

```http
GET /api/shortest-path?fromId=001&toId=004
```

Uses breadth-first search to find the shortest connection path between two users.

#### Get Graph Data

```http
GET /api/graph
```

Response:

```json
{
  "success": true,
  "nodes": [
    { "id": "001", "name": "Habiba" }
  ],
  "edges": [
    { "source": "001", "target": "002" }
  ]
}
```

#### Open Matplotlib Visualization

```http
GET /graph/visualize
```

Attempts to draw the graph using NetworkX and Matplotlib.

## Class API Documentation

### `User`

Defined in `model/user.py`.

Represents one user in the social network graph.

#### Constructor

```python
User(userId: str, name: str, email: str = "", password: str = "", profile_picture: str = "default.png")
```

Creates a user with:

- `userId`: unique user identifier
- `name`: display name
- `email`: optional email address
- `password`: optional password
- `profile_picture`: optional profile picture filename
- `_friends`: a set of friend IDs

Raises `ValueError` if `userId` or `name` is empty.

#### Methods

| Method | Returns | Description |
|---|---|---|
| `getUserId()` | `str` | Returns the user's ID. |
| `getName()` | `str` | Returns the user's name. |
| `getEmail()` | `str` | Returns the user's email. |
| `getPassword()` | `str` | Returns the user's password. |
| `getProfilePicture()` | `str` | Returns the user's profile picture filename. |
| `getFriends()` | `Set[str]` | Returns the set of friend IDs. |
| `addFriend(friendId: str)` | `None` | Adds a friend ID to the user's friend set. |
| `removeFriend(friendId: str)` | `None` | Removes a friend ID if present. |
| `isFriend(friendId: str)` | `bool` | Checks whether the friend ID exists in the friend set. |
| `getFriendCount()` | `int` | Returns the number of friends. |
| `toDict()` | `Dict[str, Any]` | Converts the user to JSON-compatible dictionary form. |
| `fromDict(data)` | `User` | Static method that creates a `User` from dictionary data. |

#### Example

```python
from model.user import User

user = User("001", "Habiba", "habiba@gmail.com", "1234")
user.addFriend("002")

print(user.getName())
print(user.isFriend("002"))
print(user.toDict())
```

### `SocialNetwork`

Defined in `model/social_network.py`.

Stores all users and implements graph operations using an adjacency-list approach. The class persists users to a JSON file after changes.

#### Constructor

```python
SocialNetwork(filePath: str = "data/users.json")
```

Creates a social network and loads users from the given JSON file.

#### File Operations

| Method | Returns | Description |
|---|---|---|
| `loadFromFile()` | `None` | Loads users from the configured JSON file. Missing files create an empty network. Invalid user entries are skipped. |
| `saveToFile()` | `None` | Saves all users to the configured JSON file. |

#### User Operations

| Method | Returns | Description |
|---|---|---|
| `addUser(userId, name, email="", password="", profile_picture="default.png")` | `bool` | Adds a new user. Returns `False` if the ID already exists. |
| `removeUser(userId)` | `bool` | Removes a user and deletes that ID from all friend lists. |
| `getUser(userId)` | `Optional[User]` | Returns a `User` object or `None`. |
| `userExists(userId)` | `bool` | Checks whether the user ID exists. |
| `getUserCount()` | `int` | Returns the total number of users. |
| `getAllUsers()` | `List[User]` | Returns all user objects. |
| `updateUserProfile(userId, name="", email="", password="", profile_picture="")` | `bool` | Updates non-empty profile fields for an existing user. |

#### Friendship Operations

| Method | Returns | Description |
|---|---|---|
| `addFriendship(user1Id, user2Id)` | `bool` | Adds a bidirectional friendship. Returns `False` if users are already friends. |
| `removeFriendship(user1Id, user2Id)` | `bool` | Removes a bidirectional friendship. Returns `False` if no friendship exists. |

`addFriendship` raises `ValueError` for empty IDs, self-friendship, or missing users.

#### Query Operations

| Method | Returns | Description |
|---|---|---|
| `getFriends(userId)` | `List[str]` | Returns the user's friend IDs. |
| `getMutualFriends(user1Id, user2Id)` | `List[str]` | Returns friend IDs shared by both users. |
| `recommendFriends(userId)` | `List[str]` | Returns recommended user IDs based on friends-of-friends. |
| `getShortestPath(fromId, toId)` | `List[str]` | Uses BFS to return the shortest path between two users. Returns `[]` if no path exists. |
| `visualizeGraph()` | `None` | Uses NetworkX and Matplotlib to display the graph. |

#### Example

```python
from model.social_network import SocialNetwork

network = SocialNetwork("data/users.json")
network.addUser("006", "New User", "new@example.com", "1234")
network.addFriendship("001", "006")

print(network.getFriends("001"))
print(network.getMutualFriends("001", "002"))
print(network.recommendFriends("001"))
print(network.getShortestPath("001", "006"))
```

## Testing

The project includes tests for the `User` and `SocialNetwork` classes.

Install pytest if needed:

```powershell
pip install pytest
```

Run tests:

```powershell
pytest
```

The tests cover:

- User creation and validation
- Friend add/remove behavior
- JSON serialization and loading
- User add/remove behavior
- Bidirectional friendships
- Mutual friend lookup
- Friend recommendations
- Shortest path search
- Validation edge cases

## Common Problems

### Running the wrong file

Run `app.py`, not `model/social_network.py`.

Correct:

```powershell
python app.py
```

### Login fails after editing JSON

Check `data/users.json` for:

- Missing or duplicated `user_id` values
- Invalid JSON syntax
- Trailing commas
- Wrong password value
- Friend IDs that do not match existing users

### Matplotlib or NumPy DLL issue

The main web app can run without opening the graph visualization window. If `/graph/visualize` fails because Windows blocks a plotting DLL, use `/api/graph` or the browser graph page instead.

## Notes

- Passwords are stored as plain text for learning/demo purposes only.
- The project uses JSON files instead of a database.
- The app runs with Flask debug mode enabled for development.
- Do not use the built-in Flask development server for production.
