// app/static/app.js
// 챗봇 화면 동작 및 회원 인증 로직을 담당하는 파일입니다.

// ── DOM 요소 참조 ────────────────────────────────────────────────

const chatWindow      = document.getElementById("chatWindow");
const chatForm        = document.getElementById("chatForm");
const messageInput    = document.getElementById("messageInput");
const topKSelect      = document.getElementById("topK");
const submitButton    = document.getElementById("submitButton");
const serverStatus    = document.getElementById("serverStatus");
const intentText      = document.getElementById("intentText");
const confidenceText  = document.getElementById("confidenceText");
const confidenceBar   = document.getElementById("confidenceBar");
const recommendList   = document.getElementById("recommendList");
const cartList        = document.getElementById("cartList");
const totalPrice      = document.getElementById("totalPrice");
const clearCartButton = document.getElementById("clearCartButton");
const checkoutButton  = document.getElementById("checkoutButton");

// 인증 관련 요소입니다.
const authBar         = document.getElementById("authBar");
const userBar         = document.getElementById("userBar");
const loginBtn        = document.getElementById("loginBtn");
const registerBtn     = document.getElementById("registerBtn");
const usernameDisplay = document.getElementById("usernameDisplay");
const ordersBtn       = document.getElementById("ordersBtn");
const logoutBtn       = document.getElementById("logoutBtn");

// 로그인/회원가입 모달 요소입니다.
const authModal       = document.getElementById("authModal");
const closeAuthModal  = document.getElementById("closeAuthModal");
const tabLogin        = document.getElementById("tabLogin");
const tabRegister     = document.getElementById("tabRegister");
const loginForm       = document.getElementById("loginForm");
const registerForm    = document.getElementById("registerForm");
const loginError      = document.getElementById("loginError");
const registerError   = document.getElementById("registerError");

// 주문 내역 모달 요소입니다.
const ordersModal     = document.getElementById("ordersModal");
const closeOrdersModal = document.getElementById("closeOrdersModal");
const ordersList      = document.getElementById("ordersList");


// ── 인증 상태 관리 ───────────────────────────────────────────────

// JWT 토큰을 localStorage에 저장·조회·삭제하는 유틸리티입니다.
const Auth = {
    getToken: () => localStorage.getItem("coffee_token"),
    setToken: (token) => localStorage.setItem("coffee_token", token),
    removeToken: () => localStorage.removeItem("coffee_token"),
    getUsername: () => localStorage.getItem("coffee_username"),
    setUsername: (name) => localStorage.setItem("coffee_username", name),
    removeUsername: () => localStorage.removeItem("coffee_username"),
    isLoggedIn: () => !!localStorage.getItem("coffee_token"),
};

// 로그인 상태에 따라 헤더 UI를 전환합니다.
function updateAuthUI() {
    if (Auth.isLoggedIn()) {
        authBar.classList.add("hidden");
        userBar.classList.remove("hidden");
        usernameDisplay.textContent = `👤 ${Auth.getUsername()}`;
    } else {
        authBar.classList.remove("hidden");
        userBar.classList.add("hidden");
    }
}

// API 호출 시 공통으로 사용할 헤더를 반환합니다.
// 로그인 상태이면 Authorization 헤더를 포함합니다.
function getHeaders() {
    const headers = { "Content-Type": "application/json" };
    const token = Auth.getToken();
    if (token) headers["Authorization"] = `Bearer ${token}`;
    return headers;
}


// ── 인증 모달 제어 ───────────────────────────────────────────────

// 모달을 열면서 초기 탭을 설정합니다.
function openAuthModal(tab = "login") {
    authModal.classList.remove("hidden");
    switchTab(tab);
}

function closeAuthModalFn() {
    authModal.classList.add("hidden");
    loginForm.reset();
    registerForm.reset();
    loginError.classList.add("hidden");
    registerError.classList.add("hidden");
}

// 로그인 탭과 회원가입 탭을 전환합니다.
function switchTab(tab) {
    if (tab === "login") {
        tabLogin.classList.add("active");
        tabRegister.classList.remove("active");
        loginForm.classList.remove("hidden");
        registerForm.classList.add("hidden");
    } else {
        tabRegister.classList.add("active");
        tabLogin.classList.remove("active");
        registerForm.classList.remove("hidden");
        loginForm.classList.add("hidden");
    }
}

loginBtn.addEventListener("click", () => openAuthModal("login"));
registerBtn.addEventListener("click", () => openAuthModal("register"));
closeAuthModal.addEventListener("click", closeAuthModalFn);
tabLogin.addEventListener("click", () => switchTab("login"));
tabRegister.addEventListener("click", () => switchTab("register"));

// 모달 바깥 영역 클릭 시 닫습니다.
authModal.addEventListener("click", (e) => {
    if (e.target === authModal) closeAuthModalFn();
});


// ── 로그인 처리 ──────────────────────────────────────────────────

loginForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const username = loginForm.username.value.trim();
    const password = loginForm.password.value;

    const response = await fetch("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
    });
    const data = await response.json();

    if (!response.ok) {
        loginError.textContent = data.detail || "로그인에 실패했습니다.";
        loginError.classList.remove("hidden");
        return;
    }

    // 토큰과 사용자명을 localStorage에 저장합니다.
    Auth.setToken(data.access_token);
    Auth.setUsername(data.user.username);
    updateAuthUI();
    closeAuthModalFn();
    appendMessage("bot", `${data.user.username}님, 환영합니다! ☕`);
});


// ── 회원가입 처리 ────────────────────────────────────────────────

registerForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const username = registerForm.username.value.trim();
    const email    = registerForm.email.value.trim();
    const password = registerForm.password.value;

    const response = await fetch("/api/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, email, password }),
    });
    const data = await response.json();

    if (!response.ok) {
        registerError.textContent = data.detail || "회원가입에 실패했습니다.";
        registerError.classList.remove("hidden");
        return;
    }

    Auth.setToken(data.access_token);
    Auth.setUsername(data.user.username);
    updateAuthUI();
    closeAuthModalFn();
    appendMessage("bot", `${data.user.username}님, 회원가입을 환영합니다! ☕`);
});


// ── 로그아웃 처리 ────────────────────────────────────────────────

logoutBtn.addEventListener("click", () => {
    Auth.removeToken();
    Auth.removeUsername();
    updateAuthUI();
    appendMessage("bot", "로그아웃되었습니다.");
});


// ── 주문 내역 모달 ───────────────────────────────────────────────

ordersBtn.addEventListener("click", async () => {
    ordersModal.classList.remove("hidden");
    ordersList.textContent = "불러오는 중...";

    const response = await fetch("/api/orders", { headers: getHeaders() });

    if (!response.ok) {
        ordersList.textContent = "주문 내역을 불러오지 못했습니다.";
        return;
    }

    const orders = await response.json();
    renderOrders(orders);
});

closeOrdersModal.addEventListener("click", () => ordersModal.classList.add("hidden"));
ordersModal.addEventListener("click", (e) => {
    if (e.target === ordersModal) ordersModal.classList.add("hidden");
});

// 주문 내역 목록을 화면에 렌더링하는 함수입니다.
function renderOrders(orders) {
    ordersList.innerHTML = "";

    if (!orders || orders.length === 0) {
        ordersList.textContent = "주문 내역이 없습니다.";
        return;
    }

    orders.forEach((order) => {
        const card = document.createElement("div");
        card.className = "order-card";

        // 주문 번호와 날짜를 표시하는 헤더입니다.
        const header = document.createElement("div");
        header.className = "order-card-header";
        const date = new Date(order.created_at).toLocaleString("ko-KR");
        header.innerHTML = `<strong>주문 #${order.id}</strong><span>${date}</span>`;

        // 주문 항목 목록입니다.
        const itemsDiv = document.createElement("div");
        itemsDiv.className = "order-items";
        order.items.forEach((item) => {
            const row = document.createElement("div");
            row.className = "order-item-row";
            row.textContent = `${item.menu_name} / ${item.temperature.toUpperCase()} / ${item.quantity}개 / ${formatWon(item.subtotal)}`;
            itemsDiv.appendChild(row);
        });

        // 합계 행입니다.
        const total = document.createElement("div");
        total.className = "order-total-row";
        total.innerHTML = `<span>합계</span><strong>${formatWon(order.total_amount)}</strong>`;

        card.appendChild(header);
        card.appendChild(itemsDiv);
        card.appendChild(total);
        ordersList.appendChild(card);
    });
}


// ── 유틸리티 함수 ────────────────────────────────────────────────

function formatWon(value) {
    return new Intl.NumberFormat("ko-KR").format(value) + "원";
}

function appendMessage(role, text) {
    const messageDiv = document.createElement("div");
    messageDiv.className = `message ${role}`;
    if (role === "bot") {
        const avatar = document.createElement("div");
        avatar.className = "avatar";
        avatar.textContent = "🤖";
        messageDiv.appendChild(avatar);
    }
    const bubble = document.createElement("div");
    bubble.className = "bubble";
    bubble.textContent = text;
    messageDiv.appendChild(bubble);
    if (role === "user") {
        const avatar = document.createElement("div");
        avatar.className = "avatar";
        avatar.textContent = "👤";
        messageDiv.appendChild(avatar);
    }
    chatWindow.appendChild(messageDiv);
    chatWindow.scrollTop = chatWindow.scrollHeight;
}

function updateAnalysis(intent, confidence) {
    intentText.textContent = intent;
    const percent = Math.round(confidence * 100);
    confidenceText.textContent = `${percent}%`;
    confidenceBar.style.width = `${percent}%`;
}

function renderRecommendations(items, temperature, quantity) {
    recommendList.innerHTML = "";
    if (!items || items.length === 0) {
        recommendList.textContent = "추천 메뉴가 없습니다.";
        return;
    }
    items.forEach((item) => {
        const card = document.createElement("article");
        card.className = "menu-card";
        const titleRow = document.createElement("div");
        titleRow.className = "menu-card-title";
        const name = document.createElement("span");
        name.textContent = item.name;
        const price = document.createElement("span");
        price.textContent = formatWon(item.price);
        titleRow.appendChild(name);
        titleRow.appendChild(price);
        const desc = document.createElement("p");
        desc.className = "menu-desc";
        desc.textContent = item.description;
        const tagRow = document.createElement("div");
        tagRow.className = "tag-row";
        item.taste_tags.forEach((tag) => {
            const tagSpan = document.createElement("span");
            tagSpan.className = "tag";
            tagSpan.textContent = tag;
            tagRow.appendChild(tagSpan);
        });
        const addButton = document.createElement("button");
        addButton.className = "add-button";
        addButton.type = "button";
        addButton.textContent = `${temperature.toUpperCase()} ${quantity}개 담기`;
        addButton.addEventListener("click", () => addToCart(item.id, temperature, quantity));
        card.appendChild(titleRow);
        card.appendChild(desc);
        card.appendChild(tagRow);
        card.appendChild(addButton);
        recommendList.appendChild(card);
    });
}

function renderCart(cart, total) {
    cartList.innerHTML = "";
    if (!cart || cart.length === 0) {
        cartList.textContent = "담긴 메뉴가 없습니다.";
    } else {
        cart.forEach((item) => {
            const row = document.createElement("div");
            row.className = "cart-item";
            row.textContent = `${item.name} / ${item.temperature.toUpperCase()} / ${item.quantity}개 / ${formatWon(item.subtotal)}`;
            cartList.appendChild(row);
        });
    }
    totalPrice.textContent = formatWon(total || 0);
}


// ── 장바구니 / 챗봇 API 호출 ─────────────────────────────────────

async function addToCart(menuId, temperature, quantity) {
    const response = await fetch("/api/cart/add", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ menu_id: menuId, temperature, quantity, option_note: "" }),
    });
    const data = await response.json();
    if (data.ok) {
        appendMessage("bot", `${data.item.name} ${data.item.quantity}개를 장바구니에 담았습니다.`);
        renderCart(data.cart, data.total);
    } else {
        appendMessage("bot", data.message || "장바구니에 담지 못했습니다.");
    }
}

async function sendChat(message) {
    submitButton.disabled = true;
    submitButton.textContent = "처리 중...";
    appendMessage("bot", "주문 의도를 분석하고 메뉴를 찾고 있습니다...");
    const response = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message, top_k: Number(topKSelect.value) }),
    });
    const data = await response.json();
    updateAnalysis(data.intent, data.confidence);
    renderRecommendations(data.recommendations, data.temperature, data.quantity);
    renderCart(data.cart, data.total);
    appendMessage("bot", data.message);
    submitButton.disabled = false;
    submitButton.textContent = "☕ 전송";
}

chatForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const message = messageInput.value.trim();
    if (!message) return;
    appendMessage("user", message);
    messageInput.value = "";
    await sendChat(message);
});

document.querySelectorAll(".chip").forEach((button) => {
    button.addEventListener("click", () => {
        messageInput.value = button.dataset.example;
        messageInput.focus();
    });
});

clearCartButton.addEventListener("click", async () => {
    const response = await fetch("/api/cart/clear", { method: "POST" });
    const data = await response.json();
    renderCart(data.cart, data.total);
    appendMessage("bot", "장바구니를 비웠습니다.");
});

// 결제 버튼입니다. 로그인 상태이면 Authorization 헤더를 포함합니다.
checkoutButton.addEventListener("click", async () => {
    const response = await fetch("/api/checkout", {
        method: "POST",
        headers: getHeaders(),
    });
    const data = await response.json();
    appendMessage("bot", data.message + (data.ok ? `\n총 결제 금액: ${formatWon(data.total)}` : ""));
    if (data.ok) renderCart([], 0);
});

async function checkHealth() {
    const response = await fetch("/api/health");
    const data = await response.json();
    serverStatus.textContent = data.openai_ready ? "OpenAI 연결됨" : "로컬 모드";
}

// 페이지 로드 시 서버 상태 확인 및 인증 UI 초기화를 실행합니다.
checkHealth();
updateAuthUI();
