const state = {
    currentUser: null,
    role: "user",
    users: [],
    graph: { nodes: [], edges: [] },
    requests: [],
    highlightedPath: []
};

const byId = (id) => document.getElementById(id);
const defaultAvatar = "https://images.unsplash.com/photo-1517841905240-472988babdf9?auto=format&fit=crop&w=300&q=80";

function showToast(message, type = "success") {
    const toast = byId("toast");
    toast.textContent = message;
    toast.className = `toast ${type} show`;
    window.clearTimeout(showToast.timer);
    showToast.timer = window.setTimeout(() => toast.classList.remove("show"), 2600);
}

async function api(url, options = {}) {
    const response = await fetch(url, options);
    const data = await response.json();
    if (!response.ok || data.success === false) throw new Error(data.message || "Request failed");
    return data;
}

function isAdmin() {
    return state.role === "admin";
}

function getUser(userId) {
    return state.users.find((user) => user.userId === userId);
}

function userName(userId) {
    return getUser(userId)?.name || userId;
}

function visibleName(userId) {
    return getUser(userId)?.name || "Unknown User";
}

function avatarUrl(user) {
    const picture = user?.profile_picture;
    if (!picture || picture === "default.png") return defaultAvatar;
    return picture;
}

function initials(name) {
    return (name || "?").split(/\s+/).filter(Boolean).slice(0, 2).map((part) => part[0].toUpperCase()).join("") || "?";
}

function setCurrentUser(user, role = "user") {
    state.currentUser = user;
    state.role = role;
    localStorage.setItem("socialGraphUserId", user.userId);
    localStorage.setItem("socialGraphRole", role);
    byId("authScreen").classList.add("hidden");
    byId("mainApp").classList.remove("hidden");
    applyRoleVisibility();
    renderAccount();
    showView(isAdmin() ? "dashboardView" : "userHomeView");
}

function showAuth(mode = "login") {
    byId("mainApp").classList.add("hidden");
    byId("authScreen").classList.remove("hidden");
    toggleAuthMode(mode);
}

function toggleAuthMode(mode) {
    const isLoginMode = mode === "login";
    byId("showLogin").classList.toggle("active", isLoginMode);
    byId("showSignup").classList.toggle("active", !isLoginMode);
    byId("loginForm").classList.toggle("hidden", !isLoginMode);
    byId("signupForm").classList.toggle("hidden", isLoginMode);
}

function applyRoleVisibility() {
    document.querySelectorAll(".admin-only").forEach((item) => item.classList.toggle("role-hidden", !isAdmin()));
    document.querySelectorAll(".user-only").forEach((item) => item.classList.toggle("role-hidden", isAdmin()));
    byId("topId").textContent = isAdmin() ? "Admin account" : "User account";
}

function showView(viewId) {
    if (!isAdmin() && ["dashboardView", "graphView"].includes(viewId)) {
        viewId = "userHomeView";
    }
    document.querySelectorAll(".app-view").forEach((view) => view.classList.toggle("active", view.id === viewId));
    document.querySelectorAll(".tab-button").forEach((button) => button.classList.toggle("active", button.dataset.view === viewId));
    if (viewId === "graphView") window.setTimeout(renderGraph, 50);
}

function renderAccount() {
    const user = isAdmin() ? state.currentUser : (getUser(state.currentUser?.userId) || state.currentUser);
    if (!user) return;

    state.currentUser = user;
    byId("topName").textContent = user.name;
    byId("topAvatar").src = avatarUrl(user);
    byId("profileAvatar").src = avatarUrl(user);
    byId("profileName").textContent = user.name;
    byId("profileMeta").textContent = isAdmin()
        ? "Administrator account"
        : `${user.email || "No email"} | ${user.friendCount} friend${user.friendCount === 1 ? "" : "s"}`;
    byId("profileNameInput").value = user.name || "";
    byId("profileEmailInput").value = user.email || "";
    byId("profilePictureInput").value = user.profile_picture === "default.png" ? "" : user.profile_picture || "";
    byId("requestFromText").textContent = isAdmin() ? "" : `Request will be sent from your account: ${user.name}`;
}

async function refreshApp() {
    const [usersData, graphData, requestData] = await Promise.all([
        api("/users"),
        api("/graph"),
        api(isAdmin() || !state.currentUser ? "/friend-requests" : `/friend-requests?userId=${encodeURIComponent(state.currentUser.userId)}`)
    ]);

    state.users = usersData.users;
    state.graph = graphData;
    state.requests = requestData.requests;

    if (state.currentUser && !isAdmin()) {
        state.currentUser = getUser(state.currentUser.userId) || state.currentUser;
    }

    applyRoleVisibility();
    renderAccount();
    renderStats();
    renderSelects();
    renderUsers();
    renderUserHome();
    renderRequests();
    if (isAdmin()) renderGraph();
}

function renderStats() {
    const totalUsers = state.users.length;
    const totalFriendRefs = state.users.reduce((sum, user) => sum + user.friendCount, 0);
    const friendships = Math.floor(totalFriendRefs / 2);
    const mostConnected = [...state.users].sort((a, b) => b.friendCount - a.friendCount)[0];

    byId("totalUsers").textContent = totalUsers;
    byId("totalFriendships").textContent = friendships;
    byId("averageDegree").textContent = totalUsers ? (totalFriendRefs / totalUsers).toFixed(1) : "0";
    byId("mostConnected").textContent = mostConnected && mostConnected.friendCount ? mostConnected.name : "-";
}

function optionLabel(user) {
    return isAdmin() ? `${user.name} (${user.userId})` : user.name;
}

function selectOptions(users, placeholder = "Select user") {
    return `<option value="">${placeholder}</option>${users.map((user) => `<option value="${user.userId}">${optionLabel(user)}</option>`).join("")}`;
}

function availableRequestTargets() {
    if (isAdmin() || !state.currentUser) return state.users;
    const current = getUser(state.currentUser.userId);
    const friendIds = new Set(current?.friends || []);
    return state.users.filter((user) => user.userId !== state.currentUser.userId && !friendIds.has(user.userId));
}

function renderSelects() {
    const allOptions = selectOptions(state.users);
    ["friendUserOne", "friendUserTwo", "pathFrom", "pathTo"].forEach((id) => {
        const element = byId(id);
        const current = element.value;
        element.innerHTML = allOptions;
        if (current && getUser(current)) element.value = current;
    });

    byId("requestFrom").innerHTML = allOptions;
    byId("requestTo").innerHTML = selectOptions(availableRequestTargets());
    byId("recommendUser").innerHTML = isAdmin() ? allOptions : selectOptions([state.currentUser].filter(Boolean));
    byId("mutualUserOne").innerHTML = isAdmin() ? allOptions : selectOptions([state.currentUser].filter(Boolean));
    byId("mutualUserTwo").innerHTML = selectOptions(state.users.filter((user) => !state.currentUser || user.userId !== state.currentUser.userId));

    if (state.currentUser) {
        ["requestFrom", "recommendUser", "mutualUserOne", "pathFrom"].forEach((id) => {
            byId(id).value = state.currentUser.userId;
        });
    }
}

function renderUsers() {
    const grid = byId("usersGrid");
    if (!isAdmin()) {
        grid.innerHTML = "";
        return;
    }

    const searchTerm = byId("searchUsers").value.trim().toLowerCase();
    const sortMode = byId("sortUsers").value;
    let users = [...state.users];

    if (searchTerm) users = users.filter((user) => `${user.name} ${user.userId}`.toLowerCase().includes(searchTerm));
    users.sort((a, b) => sortMode === "friends" ? b.friendCount - a.friendCount || a.name.localeCompare(b.name) : a.name.localeCompare(b.name));

    grid.innerHTML = users.length ? users.map((user) => {
        const friends = user.friends.map((id) => `<span class="chip">${userName(id)} (${id})</span>`).join("") || `<span class="muted">No friends yet</span>`;
        return `
            <article class="user-card">
                <div class="user-card-header">
                    <div class="avatar">${initials(user.name)}</div>
                    <div><div class="user-name">${user.name}</div><div class="user-id">${user.userId} | ${user.friendCount} friend${user.friendCount === 1 ? "" : "s"}</div></div>
                </div>
                <div class="friend-chips">${friends}</div>
                <div class="actions">
                    <button class="button secondary small" type="button" data-recommend="${user.userId}">Recommend</button>
                    <button class="button danger small" type="button" data-delete="${user.userId}">Delete</button>
                </div>
            </article>`;
    }).join("") : `<div class="empty">No users match this view yet.</div>`;
}

function renderUserHome() {
    if (isAdmin() || !state.currentUser) return;
    const current = getUser(state.currentUser.userId);
    byId("homeWelcome").textContent = `Welcome, ${current?.name || state.currentUser.name}`;
    const friends = current?.friends || [];
    byId("myFriendsList").innerHTML = `
        <div class="result-card">
            <strong>My Friends</strong>
            <div class="friend-chips">
                ${friends.map((id) => `<span class="chip">${visibleName(id)}</span>`).join("") || "<span class=\"muted\">You do not have friends yet. Send a request to connect.</span>"}
            </div>
        </div>`;
}

function renderRequests() {
    const pending = state.requests.filter((request) => request.status === "pending");
    const visible = isAdmin()
        ? pending
        : pending.filter((request) => request.from === state.currentUser?.userId || request.to === state.currentUser?.userId);

    byId("requestList").innerHTML = visible.length ? `
        <div class="result-card">
            ${visible.map((request) => {
                const incoming = request.to === state.currentUser?.userId || isAdmin();
                return `
                    <div class="request-row">
                        <span><strong>${request.fromName}</strong> wants to connect with <strong>${request.toName}</strong></span>
                        <span class="actions">
                            ${incoming ? `<button class="button primary small" data-accept-from="${request.from}" data-accept-to="${request.to}" type="button">Accept</button>
                            <button class="button danger small" data-reject-from="${request.from}" data-reject-to="${request.to}" type="button">Reject</button>` : `<span class="chip">Pending</span>`}
                        </span>
                    </div>`;
            }).join("")}
        </div>` : `<div class="empty">No pending friend requests.</div>`;
}

function recommendationScores(userId, recommendedIds) {
    const user = getUser(userId);
    const directFriends = new Set(user?.friends || []);
    const scores = {};
    for (const friendId of directFriends) {
        const friend = getUser(friendId);
        for (const potentialId of friend?.friends || []) {
            if (potentialId !== userId && !directFriends.has(potentialId)) scores[potentialId] = (scores[potentialId] || 0) + 1;
        }
    }
    return recommendedIds.map((id) => ({ id, score: scores[id] || 1 }));
}

async function login(event) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    try {
        const response = await api("/login", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ userId: data.get("userId"), password: data.get("password") })
        });
        state.role = response.role || "user";
        state.currentUser = response.user;
        await refreshApp();
        setCurrentUser(response.user, response.role || "user");
        showToast(response.role === "admin" ? "Admin login successful" : "Login successful");
    } catch (error) {
        showToast(error.message, "error");
    }
}

async function signup(event) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    try {
        const response = await api("/signup", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                userId: data.get("userId"),
                name: data.get("name"),
                email: data.get("email"),
                password: data.get("password"),
                profile_picture: data.get("profile_picture") || "default.png"
            })
        });
        state.role = "user";
        state.currentUser = response.user;
        await refreshApp();
        setCurrentUser(response.user, "user");
        event.currentTarget.reset();
        showToast("Signup complete");
    } catch (error) {
        showToast(error.message, "error");
    }
}

async function addUser(event) {
    event.preventDefault();
    if (!isAdmin()) return;
    const data = new FormData(event.currentTarget);
    try {
        await api("/signup", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ userId: data.get("userId"), name: data.get("name"), email: data.get("email") })
        });
        event.currentTarget.reset();
        await refreshApp();
        showToast("User added");
    } catch (error) {
        showToast(error.message, "error");
    }
}

async function updateProfile(event) {
    event.preventDefault();
    if (isAdmin()) {
        showToast("Admin profile is fixed for this project", "error");
        return;
    }
    const data = new FormData(event.currentTarget);
    try {
        const response = await api(`/users/${encodeURIComponent(state.currentUser.userId)}/profile`, {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                name: data.get("name"),
                email: data.get("email"),
                password: data.get("password"),
                profile_picture: data.get("profile_picture") || "default.png"
            })
        });
        state.currentUser = response.user;
        await refreshApp();
        showToast("Profile updated");
    } catch (error) {
        showToast(error.message, "error");
    }
}

async function addFriendship(user1Id = byId("friendUserOne").value, user2Id = byId("friendUserTwo").value) {
    if (!isAdmin()) throw new Error("Only admin can create direct friendships");
    if (user1Id === user2Id) throw new Error("Choose two different users");
    await api("/friendship", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ user1Id, user2Id })
    });
    await refreshApp();
}

async function submitFriendship(event) {
    event.preventDefault();
    try {
        await addFriendship();
        showToast("Friendship added");
    } catch (error) {
        showToast(error.message, "error");
    }
}

async function removeFriendship(user1Id, user2Id) {
    if (!isAdmin()) throw new Error("Only admin can remove direct graph edges");
    await api("/friendship", {
        method: "DELETE",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ user1Id, user2Id })
    });
    await refreshApp();
    showSelectedUser(user1Id);
}

async function sendRequest(event, fromId = isAdmin() ? byId("requestFrom").value : state.currentUser?.userId, toId = byId("requestTo").value) {
    event?.preventDefault();
    try {
        await api("/friend-requests", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ fromId, toId })
        });
        await refreshApp();
        showToast("Friend request sent");
    } catch (error) {
        showToast(error.message, "error");
    }
}

async function respondRequest(fromId, toId, action) {
    await api("/friend-requests/respond", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ fromId, toId, action })
    });
    await refreshApp();
    showToast(action === "accept" ? "Request accepted" : "Request rejected");
}

async function findMutualFriends(event) {
    event.preventDefault();
    const user1Id = isAdmin() ? byId("mutualUserOne").value : state.currentUser?.userId;
    const user2Id = byId("mutualUserTwo").value;
    try {
        const data = await api(`/mutual-friends?user1Id=${encodeURIComponent(user1Id)}&user2Id=${encodeURIComponent(user2Id)}`);
        const friends = data.mutualFriends.map((id) => `<span class="chip">${visibleName(id)}</span>`).join("");
        byId("mutualResult").innerHTML = `<div class="result-card"><strong>${data.mutualFriends.length} mutual friend${data.mutualFriends.length === 1 ? "" : "s"}</strong><div class="friend-chips">${friends || "<span class=\"muted\">No common friends found.</span>"}</div></div>`;
    } catch (error) {
        showToast(error.message, "error");
    }
}

async function recommendFriends(event, presetUserId = "") {
    event?.preventDefault();
    const userId = isAdmin() ? (presetUserId || byId("recommendUser").value) : state.currentUser?.userId;
    if (!userId) return;
    try {
        const data = await api(`/users/${encodeURIComponent(userId)}/recommendations`);
        const scored = recommendationScores(userId, data.recommendations);
        byId("recommendUser").value = userId;
        byId("recommendResult").innerHTML = `<div class="result-card"><strong>Recommendations for ${visibleName(userId)}</strong>${scored.length ? scored.map((item, index) => `<div class="recommend-row"><span class="chip score">#${index + 1} | ${item.score} mutual</span><span>${visibleName(item.id)}</span><button class="button primary small" type="button" data-request-one="${userId}" data-request-two="${item.id}">Send Request</button></div>`).join("") : "<span class=\"muted\">No recommendations available yet.</span>"}</div>`;
        showView("recommendView");
    } catch (error) {
        showToast(error.message, "error");
    }
}

function graphPositions(width, height) {
    const radius = Math.max(120, Math.min(width, height) / 2 - 76);
    const centerX = width / 2;
    const centerY = height / 2;
    const count = Math.max(state.graph.nodes.length, 1);
    return Object.fromEntries(state.graph.nodes.map((node, index) => {
        const angle = (Math.PI * 2 * index) / count - Math.PI / 2;
        return [node.id, { x: centerX + Math.cos(angle) * radius, y: centerY + Math.sin(angle) * radius }];
    }));
}

function renderGraph() {
    const svg = byId("graphSvg");
    if (!svg || !isAdmin()) return;
    const width = svg.clientWidth || 800;
    const height = svg.clientHeight || 520;
    const positions = graphPositions(width, height);
    const pathPairs = new Set();
    for (let index = 0; index < state.highlightedPath.length - 1; index += 1) {
        pathPairs.add([state.highlightedPath[index], state.highlightedPath[index + 1]].sort().join("|"));
    }

    svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
    svg.innerHTML = `
        <g>${state.graph.edges.map((edge) => {
            const from = positions[edge.source];
            const to = positions[edge.target];
            const isPath = pathPairs.has([edge.source, edge.target].sort().join("|"));
            return `<line class="edge ${isPath ? "path" : ""}" x1="${from.x}" y1="${from.y}" x2="${to.x}" y2="${to.y}"></line>`;
        }).join("")}</g>
        <g>${state.graph.nodes.map((node) => {
            const point = positions[node.id];
            const isPath = state.highlightedPath.includes(node.id);
            return `<g class="node ${isPath ? "path" : ""}" data-node="${node.id}" transform="translate(${point.x}, ${point.y})"><circle r="31"></circle><text>${initials(node.name)}</text></g>`;
        }).join("")}</g>`;
}

function showSelectedUser(userId) {
    if (!isAdmin()) return;
    const user = getUser(userId);
    if (!user) return;
    const friends = user.friends.map((id) => `<span class="chip">${userName(id)} (${id}) <button class="button danger small" type="button" data-remove-one="${user.userId}" data-remove-two="${id}">Remove</button></span>`).join("");
    byId("selectedUser").classList.remove("muted");
    byId("selectedUser").innerHTML = `<p><strong>${user.name}</strong><br><span class="muted">${user.userId}</span></p><div class="friend-chips">${friends || "<span class=\"muted\">No friends yet.</span>"}</div>`;
}

async function findShortestPath() {
    if (!isAdmin()) return;
    const fromId = byId("pathFrom").value;
    const toId = byId("pathTo").value;
    try {
        const data = await api(`/shortest-path?fromId=${encodeURIComponent(fromId)}&toId=${encodeURIComponent(toId)}`);
        state.highlightedPath = data.path;
        byId("pathResult").classList.remove("muted");
        byId("pathResult").innerHTML = `<p>${data.path.length - 1} connection${data.path.length === 2 ? "" : "s"}</p><div class="path-steps">${data.path.map((id) => `<span class="chip">${userName(id)} (${id})</span>`).join("<span>to</span>")}</div>`;
        renderGraph();
    } catch (error) {
        state.highlightedPath = [];
        renderGraph();
        showToast(error.message, "error");
    }
}

async function deleteUser(userId) {
    if (!isAdmin()) throw new Error("Only admin can delete users");
    if (!window.confirm(`Delete ${userName(userId)} from the network?`)) return;
    await api(`/users/${encodeURIComponent(userId)}`, { method: "DELETE" });
    await refreshApp();
}

function logout() {
    localStorage.removeItem("socialGraphUserId");
    localStorage.removeItem("socialGraphRole");
    state.currentUser = null;
    state.role = "user";
    showAuth("login");
}

document.addEventListener("DOMContentLoaded", async () => {
    byId("showLogin").addEventListener("click", () => toggleAuthMode("login"));
    byId("showSignup").addEventListener("click", () => toggleAuthMode("signup"));
    byId("loginForm").addEventListener("submit", login);
    byId("signupForm").addEventListener("submit", signup);
    byId("addUserForm").addEventListener("submit", addUser);
    byId("profileForm").addEventListener("submit", updateProfile);
    byId("addFriendForm").addEventListener("submit", submitFriendship);
    byId("requestForm").addEventListener("submit", sendRequest);
    byId("mutualForm").addEventListener("submit", findMutualFriends);
    byId("recommendForm").addEventListener("submit", recommendFriends);
    byId("findPathButton").addEventListener("click", findShortestPath);
    byId("searchUsers").addEventListener("input", renderUsers);
    byId("sortUsers").addEventListener("change", renderUsers);
    byId("logoutButton").addEventListener("click", logout);

    document.body.addEventListener("click", async (event) => {
        const target = event.target.closest("button, .node");
        if (!target) return;
        try {
            if (target.dataset.view) showView(target.dataset.view);
            if (target.dataset.node) showSelectedUser(target.dataset.node);
            if (target.dataset.delete) await deleteUser(target.dataset.delete);
            if (target.dataset.recommend) await recommendFriends(null, target.dataset.recommend);
            if (target.dataset.requestOne) await sendRequest(null, target.dataset.requestOne, target.dataset.requestTwo);
            if (target.dataset.acceptFrom) await respondRequest(target.dataset.acceptFrom, target.dataset.acceptTo, "accept");
            if (target.dataset.rejectFrom) await respondRequest(target.dataset.rejectFrom, target.dataset.rejectTo, "reject");
            if (target.dataset.removeOne) {
                await removeFriendship(target.dataset.removeOne, target.dataset.removeTwo);
                showToast("Friendship removed");
            }
        } catch (error) {
            showToast(error.message, "error");
        }
    });

    window.addEventListener("resize", renderGraph);

    try {
        state.role = localStorage.getItem("socialGraphRole") || "user";
        const savedUserId = localStorage.getItem("socialGraphUserId");
        if (savedUserId === "admin" && state.role === "admin") {
            setCurrentUser({
                userId: "admin",
                user_id: "admin",
                name: "Administrator",
                email: "admin@socialgraph.local",
                profile_picture: "default.png",
                friends: [],
                friendCount: 0
            }, "admin");
            await refreshApp();
        } else {
            await refreshApp();
            const savedUser = getUser(savedUserId);
            if (savedUser) setCurrentUser(savedUser, "user");
            else showAuth("login");
        }
    } catch (error) {
        showToast(error.message, "error");
        showAuth("login");
    }
});
