import json
import os
import logging
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from model.social_network import SocialNetwork

# ==========================================
# APP INITIALIZATION
# ==========================================
app = Flask(__name__)
CORS(app)

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Initialize Social Network
network = SocialNetwork("data/users.json")
FRIEND_REQUESTS_FILE = "data/friend_requests.json"


def load_friend_requests():
    if not os.path.exists(FRIEND_REQUESTS_FILE):
        return []
    try:
        with open(FRIEND_REQUESTS_FILE, "r", encoding="utf-8") as file:
            return json.load(file).get("requests", [])
    except (json.JSONDecodeError, OSError):
        return []


def save_friend_requests(requests):
    os.makedirs(os.path.dirname(FRIEND_REQUESTS_FILE), exist_ok=True)
    with open(FRIEND_REQUESTS_FILE, "w", encoding="utf-8") as file:
        json.dump({"requests": requests}, file, indent=4)


friend_requests = load_friend_requests()

# ==========================================
# HELPER FUNCTIONS
# ==========================================
def serialize_user(user, include_password=False):
    """
    Safely converts a User object to a dictionary for API responses.
    Uses hasattr to ensure compatibility with both the basic and extended User classes.
    """
    data = {
        "userId": user.getUserId(),
        "user_id": user.getUserId(),  # Added for frontend compatibility
        "name": user.getName(),
        "friends": list(user.getFriends()),
        "friendCount": user.getFriendCount()
    }
    
    # Safely append extended fields if the User class supports them
    if hasattr(user, 'getEmail'):
        data["email"] = user.getEmail()
    if hasattr(user, 'getProfilePicture'):
        data["profile_picture"] = user.getProfilePicture()
    if include_password and hasattr(user, 'getPassword'):
        data["password"] = user.getPassword()
        
    return data


def serialize_friend_request(friend_request):
    sender = network.getUser(friend_request["from"])
    receiver = network.getUser(friend_request["to"])
    return {
        "from": friend_request["from"],
        "to": friend_request["to"],
        "fromName": sender.getName() if sender else friend_request["from"],
        "toName": receiver.getName() if receiver else friend_request["to"],
        "status": friend_request.get("status", "pending")
    }

# ==========================================
# GLOBAL ERROR HANDLERS
# ==========================================
@app.errorhandler(ValueError)
def handle_value_error(e):
    """Handles validation errors raised by the core logic."""
    logging.warning(f"Validation Error: {e}")
    return jsonify({"success": False, "message": str(e)}), 400

@app.errorhandler(404)
def handle_not_found(e):
    return jsonify({"success": False, "message": "Endpoint not found"}), 404

@app.errorhandler(Exception)
def handle_internal_error(e):
    logging.error(f"Internal Server Error: {e}")
    return jsonify({"success": False, "message": "An unexpected error occurred on the server."}), 500

# ==========================================
# FRONTEND TEMPLATE ROUTES (Professional UI)
# ==========================================
@app.route('/')
@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

@app.route('/friend-version')
def friend_version():
    return render_template('friend_version.html')

@app.route('/friends')
def friends():
    return render_template('friends.html')

@app.route('/add-friend')
def add_friend():
    return render_template('add_friend.html')

@app.route('/mutual')
def mutual():
    return render_template('mutual.html')

@app.route('/recommendations')
def recommendations():
    return render_template('recommendations.html')

@app.route('/graph-view')
def graph_view():
    return render_template('graph_view.html')

# ==========================================
# API ROUTES: USER MANAGEMENT
# ==========================================
@app.route("/api/users", methods=["GET"])
@app.route("/users", methods=["GET"])
def get_users():
    users = [serialize_user(u) for u in network.getAllUsers()]
    return jsonify({"success": True, "users": users})

@app.route("/api/signup", methods=["POST"])
@app.route("/signup", methods=["POST"])
def signup():
    if not request.is_json:
        return jsonify({"success": False, "message": "Request must be JSON"}), 400

    data = request.get_json()
    # Support both 'user_id' (from new JSON) and 'userId' (from API)
    user_id = data.get("user_id") or data.get("userId")
    name = data.get("name")
    
    if not user_id or not name:
        return jsonify({"success": False, "message": "user_id (or userId) and name are required"}), 400

    # Extract extended fields if provided
    email = data.get("email", "")
    password = data.get("password", "")
    profile_picture = data.get("profile_picture", "default.png")

    # Smart fallback: Try extended addUser, fallback to basic if original class is used
    try:
        success = network.addUser(user_id, name, email, password, profile_picture)
    except TypeError:
        success = network.addUser(user_id, name)

    if success:
        user = network.getUser(user_id)
        return jsonify({"success": True, "message": "User added successfully", "user": serialize_user(user)}), 201
    
    return jsonify({"success": False, "message": "User already exists"}), 409

@app.route("/api/login", methods=["POST"])
@app.route("/login", methods=["POST"])
def login():
    if not request.is_json:
        return jsonify({"success": False, "message": "Request must be JSON"}), 400

    data = request.get_json()
    user_id = data.get("userId") or data.get("user_id")
    password = data.get("password", "")

    if user_id == "admin" and password == "admin123":
        return jsonify({
            "success": True,
            "message": "Admin login successful",
            "role": "admin",
            "user": {
                "userId": "admin",
                "user_id": "admin",
                "name": "Administrator",
                "email": "admin@socialgraph.local",
                "profile_picture": "default.png",
                "friends": [],
                "friendCount": 0
            }
        })

    user = network.getUser(user_id)

    if user is None:
        return jsonify({"success": False, "message": "User not found"}), 404

    stored_password = user.getPassword() if hasattr(user, "getPassword") else ""
    if stored_password and stored_password != password:
        return jsonify({"success": False, "message": "Incorrect password"}), 401

    return jsonify({"success": True, "message": "Login successful", "role": "user", "user": serialize_user(user)})

@app.route("/api/users/<user_id>", methods=["GET"])
@app.route("/users/<user_id>", methods=["GET"])
def get_user(user_id):
    user = network.getUser(user_id)
    if user is None: 
        return jsonify({"success": False, "message": "User not found"}), 404
    return jsonify({"success": True, "user": serialize_user(user)})

@app.route("/api/users/<user_id>/profile", methods=["PUT"])
@app.route("/users/<user_id>/profile", methods=["PUT"])
def update_profile(user_id):
    if not request.is_json:
        return jsonify({"success": False, "message": "Request must be JSON"}), 400

    data = request.get_json()
    success = network.updateUserProfile(
        user_id,
        name=data.get("name", ""),
        email=data.get("email", ""),
        password=data.get("password", ""),
        profile_picture=data.get("profile_picture", "")
    )

    if not success:
        return jsonify({"success": False, "message": "User not found"}), 404

    return jsonify({"success": True, "message": "Profile updated", "user": serialize_user(network.getUser(user_id))})

@app.route("/api/users/<user_id>", methods=["DELETE"])
@app.route("/users/<user_id>", methods=["DELETE"])
def delete_user(user_id):
    if network.removeUser(user_id):
        return jsonify({"success": True, "message": "User removed successfully"})
    return jsonify({"success": False, "message": "User not found"}), 404

# ==========================================
# API ROUTES: FRIENDSHIPS
# ==========================================
@app.route("/api/friendship", methods=["POST"])
@app.route("/friendship", methods=["POST"])
def add_friendship():
    if not request.is_json:
        return jsonify({"success": False, "message": "Request must be JSON"}), 400

    data = request.get_json()
    user1_id = data.get("user1Id")
    user2_id = data.get("user2Id")

    if not user1_id or not user2_id:
        return jsonify({"success": False, "message": "user1Id and user2Id are required"}), 400

    success = network.addFriendship(user1_id, user2_id)

    if success:
        return jsonify({"success": True, "message": "Friendship added successfully"})
    
    return jsonify({"success": False, "message": "Users are already friends or invalid IDs"}), 409

@app.route("/api/friendship", methods=["DELETE"])
@app.route("/friendship", methods=["DELETE"])
def remove_friendship():
    if not request.is_json:
        return jsonify({"success": False, "message": "Request must be JSON"}), 400

    data = request.get_json()
    user1_id = data.get("user1Id")
    user2_id = data.get("user2Id")

    if network.removeFriendship(user1_id, user2_id):
        return jsonify({"success": True, "message": "Friendship removed successfully"})
    
    return jsonify({"success": False, "message": "Friendship does not exist or users not found"}), 404

# ==========================================
# API ROUTES: FRIEND REQUESTS
# ==========================================
@app.route("/api/friend-requests", methods=["GET"])
@app.route("/friend-requests", methods=["GET"])
def get_friend_requests():
    user_id = request.args.get("userId")
    requests = friend_requests
    if user_id:
        requests = [
            item for item in requests
            if item.get("from") == user_id or item.get("to") == user_id
        ]
    return jsonify({"success": True, "requests": [serialize_friend_request(item) for item in requests]})

@app.route("/api/friend-requests", methods=["POST"])
@app.route("/friend-requests", methods=["POST"])
def send_friend_request():
    if not request.is_json:
        return jsonify({"success": False, "message": "Request must be JSON"}), 400

    data = request.get_json()
    from_id = data.get("fromId")
    to_id = data.get("toId")

    if not from_id or not to_id:
        return jsonify({"success": False, "message": "fromId and toId are required"}), 400
    if from_id == to_id:
        return jsonify({"success": False, "message": "Cannot send a request to yourself"}), 400
    if not network.userExists(from_id) or not network.userExists(to_id):
        return jsonify({"success": False, "message": "One or both users not found"}), 404
    if network.getUser(from_id).isFriend(to_id):
        return jsonify({"success": False, "message": "Users are already friends"}), 409

    duplicate = any(
        item.get("status") == "pending" and
        ((item.get("from") == from_id and item.get("to") == to_id) or
         (item.get("from") == to_id and item.get("to") == from_id))
        for item in friend_requests
    )
    if duplicate:
        return jsonify({"success": False, "message": "Friend request already pending"}), 409

    friend_requests.append({"from": from_id, "to": to_id, "status": "pending"})
    save_friend_requests(friend_requests)
    return jsonify({"success": True, "message": "Friend request sent"}), 201

@app.route("/api/friend-requests/respond", methods=["POST"])
@app.route("/friend-requests/respond", methods=["POST"])
def respond_friend_request():
    if not request.is_json:
        return jsonify({"success": False, "message": "Request must be JSON"}), 400

    data = request.get_json()
    from_id = data.get("fromId")
    to_id = data.get("toId")
    action = data.get("action")

    if action not in {"accept", "reject"}:
        return jsonify({"success": False, "message": "action must be accept or reject"}), 400

    request_item = next(
        (
            item for item in friend_requests
            if item.get("from") == from_id and item.get("to") == to_id and item.get("status") == "pending"
        ),
        None
    )

    if request_item is None:
        return jsonify({"success": False, "message": "Pending request not found"}), 404

    friend_requests.remove(request_item)
    if action == "accept":
        network.addFriendship(from_id, to_id)
    save_friend_requests(friend_requests)

    return jsonify({"success": True, "message": f"Friend request {action}ed"})

# ==========================================
# API ROUTES: GRAPH QUERIES
# ==========================================
@app.route("/api/users/<user_id>/friends", methods=["GET"])
@app.route("/users/<user_id>/friends", methods=["GET"])
def get_friends(user_id):
    if not network.userExists(user_id): 
        return jsonify({"success": False, "message": "User not found"}), 404
    return jsonify({"success": True, "userId": user_id, "friends": network.getFriends(user_id)})

@app.route("/api/mutual-friends", methods=["GET"])
@app.route("/mutual-friends", methods=["GET"])
def get_mutual_friends():
    user1_id = request.args.get("user1Id")
    user2_id = request.args.get("user2Id")
    
    if not user1_id or not user2_id:
        return jsonify({"success": False, "message": "user1Id and user2Id query parameters are required"}), 400
    
    if not network.userExists(user1_id) or not network.userExists(user2_id):
        return jsonify({"success": False, "message": "One or both users not found"}), 404

    return jsonify({
        "success": True, 
        "user1Id": user1_id, 
        "user2Id": user2_id, 
        "mutualFriends": network.getMutualFriends(user1_id, user2_id)
    })

@app.route("/api/users/<user_id>/recommendations", methods=["GET"])
@app.route("/users/<user_id>/recommendations", methods=["GET"])
def get_recommendations(user_id):
    if not network.userExists(user_id): 
        return jsonify({"success": False, "message": "User not found"}), 404
    return jsonify({"success": True, "userId": user_id, "recommendations": network.recommendFriends(user_id)})

@app.route("/api/shortest-path", methods=["GET"])
@app.route("/shortest-path", methods=["GET"])
def get_shortest_path():
    from_id = request.args.get("fromId")
    to_id = request.args.get("toId")
    
    if not from_id or not to_id:
        return jsonify({"success": False, "message": "fromId and toId query parameters are required"}), 400
    
    if not network.userExists(from_id) or not network.userExists(to_id):
        return jsonify({"success": False, "message": "One or both users not found"}), 404

    path = network.getShortestPath(from_id, to_id)
    if not path: 
        return jsonify({"success": False, "message": "No path found between the users"}), 404
        
    return jsonify({"success": True, "fromId": from_id, "toId": to_id, "path": path})

# ==========================================
# API ROUTES: VISUALIZATION DATA
# ==========================================
@app.route("/api/graph", methods=["GET"])
@app.route("/graph", methods=["GET"])
def get_graph():
    nodes, edges = [], []
    for user in network.getAllUsers():
        user_id = user.getUserId()
        nodes.append({"id": user_id, "name": user.getName()})
        
        for friend_id in user.getFriends():
            edge = sorted([user_id, friend_id])
            edge_object = {"source": edge[0], "target": edge[1]}
            if edge_object not in edges: 
                edges.append(edge_object)
                
    return jsonify({"success": True, "nodes": nodes, "edges": edges})

@app.route("/graph/visualize", methods=["GET"])
def visualize_graph():
    try:
        network.visualizeGraph()
        return jsonify({"success": True, "message": "Graph visualization opened"})
    except Exception as e:
        logging.error(f"Visualization error: {e}")
        return jsonify({"success": False, "message": "Failed to open visualization"}), 500

# ==========================================
# RUN APP
# ==========================================
if __name__ == "__main__":
    # Ensure data directory exists to prevent file errors
    os.makedirs("data", exist_ok=True)
    app.run(debug=True, host="127.0.0.1", port=5000)
