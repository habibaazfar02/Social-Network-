"""
test_social_network.py
Comprehensive pytest unit tests for the User and SocialNetwork classes.
Tests cover normal operations, graph algorithms, file I/O, and edge cases.
"""

import pytest
import json
import os
from model.user import User
from model.social_network import SocialNetwork

# ==========================================
# FIXTURES
# ==========================================

@pytest.fixture
def sample_user():
    """A basic user instance for testing."""
    return User("U001", "Alice")

@pytest.fixture
def empty_network(tmp_path):
    """An empty social network using a temporary file to avoid modifying real data."""
    file_path = tmp_path / "test_empty.json"
    # FIXED: Removed the accidental "file " typo
    return SocialNetwork(str(file_path))

@pytest.fixture
def populated_network(tmp_path):
    """
    A populated social network for testing queries and algorithms.
    Graph structure:
    Alice (U001) --- Bob (U002) --- David (U004)
       |                              |
       +------ Charlie (U003) --------+
    """
    file_path = tmp_path / "test_populated.json"
    network = SocialNetwork(str(file_path))
    
    network.addUser("U001", "Alice")
    network.addUser("U002", "Bob")
    network.addUser("U003", "Charlie")
    network.addUser("U004", "David")
    
    network.addFriendship("U001", "U002")
    network.addFriendship("U001", "U003")
    network.addFriendship("U002", "U004")
    network.addFriendship("U003", "U004")
    
    return network

# ==========================================
# USER CLASS TESTS
# ==========================================

class TestUser:
    # Normal Operations
    def test_initialization(self, sample_user):
        assert sample_user.getUserId() == "U001"
        assert sample_user.getName() == "Alice"
        assert sample_user.getFriends() == set()
        assert sample_user.getFriendCount() == 0

    def test_add_and_check_friend(self, sample_user):
        sample_user.addFriend("U002")
        assert sample_user.isFriend("U002") is True
        assert sample_user.isFriend("U003") is False
        assert sample_user.getFriendCount() == 1

    def test_remove_friend(self, sample_user):
        sample_user.addFriend("U002")
        sample_user.removeFriend("U002")
        assert sample_user.isFriend("U002") is False
        assert sample_user.getFriendCount() == 0

    def test_serialization(self, sample_user):
        sample_user.addFriend("U002")
        data = sample_user.toDict()
        
        # Reconstruct from dict
        new_user = User.fromDict(data)
        assert new_user.getUserId() == sample_user.getUserId()
        assert new_user.getName() == sample_user.getName()
        assert new_user.getFriends() == sample_user.getFriends()

    # Edge Cases & Validation
    def test_remove_non_existent_friend(self, sample_user):
        # Should not raise an error, just do nothing
        sample_user.removeFriend("U999")
        assert sample_user.getFriendCount() == 0

    def test_add_empty_friend_id(self, sample_user):
        # Robust validation should reject empty strings
        with pytest.raises(ValueError):
            sample_user.addFriend("")

    def test_is_friend_empty_string(self, sample_user):
        assert sample_user.isFriend("") is False


# ==========================================
# SOCIAL NETWORK CLASS TESTS
# ==========================================

class TestSocialNetworkFileOperations:
    def test_save_and_load(self, tmp_path):
        file_path = tmp_path / "test_save.json"
        net1 = SocialNetwork(str(file_path))
        net1.addUser("U001", "Alice")
        net1.addUser("U002", "Bob")
        net1.addFriendship("U001", "U002")
        
        # Load into a new instance
        net2 = SocialNetwork(str(file_path))
        assert net2.getUserCount() == 2
        assert net2.getUser("U001").isFriend("U002") is True

    def test_load_missing_file(self, tmp_path):
        file_path = tmp_path / "non_existent.json"
        net = SocialNetwork(str(file_path))
        assert net.getUserCount() == 0

class TestSocialNetworkUserOperations:
    def test_add_user_success(self, empty_network):
        assert empty_network.addUser("U001", "Alice") is True
        assert empty_network.getUserCount() == 1

    def test_add_user_duplicate(self, empty_network):
        empty_network.addUser("U001", "Alice")
        assert empty_network.addUser("U001", "Alice2") is False

    def test_remove_user_success(self, populated_network):
        assert populated_network.removeUser("U004") is True
        assert populated_network.getUserCount() == 3
        # Ensure U004 is removed from others' friend lists
        assert populated_network.getUser("U002").isFriend("U004") is False

    def test_remove_user_not_found(self, empty_network):
        assert empty_network.removeUser("U999") is False

    def test_user_exists(self, populated_network):
        assert populated_network.userExists("U001") is True
        assert populated_network.userExists("U999") is False

class TestSocialNetworkFriendshipOperations:
    def test_add_friendship_success(self, empty_network):
        empty_network.addUser("U001", "Alice")
        empty_network.addUser("U002", "Bob")
        assert empty_network.addFriendship("U001", "U002") is True
        # Check bidirectional
        assert empty_network.getUser("U001").isFriend("U002") is True
        assert empty_network.getUser("U002").isFriend("U001") is True

    def test_add_friendship_already_friends(self, populated_network):
        assert populated_network.addFriendship("U001", "U002") is False

    def test_add_friendship_self(self, empty_network):
        empty_network.addUser("U001", "Alice")
        # Note: Depending on your exact validation, this might return False or raise ValueError.
        # Our updated social_network.py raises ValueError for self-friending.
        with pytest.raises(ValueError):
            empty_network.addFriendship("U001", "U001")

    def test_add_friendship_user_not_found(self, empty_network):
        empty_network.addUser("U001", "Alice")
        # Our updated social_network.py raises ValueError if a user doesn't exist.
        with pytest.raises(ValueError):
            empty_network.addFriendship("U001", "U999")

    def test_remove_friendship_success(self, populated_network):
        assert populated_network.removeFriendship("U001", "U002") is True
        assert populated_network.getUser("U001").isFriend("U002") is False

    def test_remove_friendship_not_friends(self, populated_network):
        assert populated_network.removeFriendship("U001", "U004") is False

class TestSocialNetworkQueryOperations:
    def test_get_friends(self, populated_network):
        friends = populated_network.getFriends("U001")
        assert set(friends) == {"U002", "U003"}

    def test_get_friends_not_found(self, populated_network):
        assert populated_network.getFriends("U999") == []

    def test_get_mutual_friends(self, populated_network):
        # U002 (Bob) and U003 (Charlie) mutual friends: U001 (Alice) and U004 (David)
        mutual = populated_network.getMutualFriends("U002", "U003")
        assert set(mutual) == {"U001", "U004"}

    def test_recommend_friends(self, populated_network):
        # U001 friends: U002, U003. 
        # U002 friends: U001, U004. U003 friends: U001, U004.
        # Recommendation for U001 should be U004 (score 2)
        recs = populated_network.recommendFriends("U001")
        assert recs == ["U004"]

    def test_recommend_friends_no_recommendations(self, populated_network):
        populated_network.addUser("U005", "Eve") # Disconnected user
        recs = populated_network.recommendFriends("U005")
        assert recs == []

class TestSocialNetworkShortestPath:
    def test_shortest_path_direct(self, populated_network):
        path = populated_network.getShortestPath("U001", "U002")
        assert path == ["U001", "U002"]

    def test_shortest_path_indirect(self, populated_network):
        path = populated_network.getShortestPath("U001", "U004")
        # Length should be 3 (e.g., U001 -> U002 -> U004)
        assert len(path) == 3
        assert path[0] == "U001"
        assert path[-1] == "U004"

    def test_shortest_path_same_user(self, populated_network):
        path = populated_network.getShortestPath("U001", "U001")
        assert path == ["U001"]

    def test_shortest_path_no_path(self, tmp_path):
        file_path = tmp_path / "test_disconnected.json"
        net = SocialNetwork(str(file_path))
        net.addUser("U001", "Alice")
        net.addUser("U002", "Bob")
        path = net.getShortestPath("U001", "U002")
        assert path == []

class TestSocialNetworkEdgeCasesValidation:
    """Tests for the robust validation added in previous steps."""
    
    def test_add_user_empty_id(self, empty_network):
        with pytest.raises(ValueError):
            empty_network.addUser("", "Alice")

    def test_add_user_whitespace_name(self, empty_network):
        with pytest.raises(ValueError):
            empty_network.addUser("U001", "   ")

    def test_add_friendship_empty_id(self, populated_network):
        with pytest.raises(ValueError):
            populated_network.addFriendship("U001", "")
            
    def test_add_friendship_whitespace_id(self, populated_network):
        with pytest.raises(ValueError):
            populated_network.addFriendship("   ", "U002")