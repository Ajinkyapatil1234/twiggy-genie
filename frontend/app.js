const API = "";

const state = {
    token: localStorage.getItem("twiggy_token"),
    sessionId: null,
    confirmationId: null,
    requiresApproval: false,
    busy: false
};

const $ = (id) => document.getElementById(id);

async function api(path, options = {}) {
    const headers = {
        "Content-Type": "application/json",
        ...(state.token ? { Authorization: `Bearer ${state.token}` } : {}),
        ...options.headers
    };

    const response = await fetch(`${API}${path}`, {
        ...options,
        headers
    });

    const contentType = response.headers.get("content-type") || "";
    const data = contentType.includes("application/json")
        ? await response.json()
        : await response.text();

    if (!response.ok) {
        const message = typeof data === "object"
            ? data.detail || data.message || JSON.stringify(data)
            : data || `Request failed (${response.status})`;

        const error = new Error(message);
        error.status = response.status;
        throw error;
    }

    return data;
}

function friendlyError(error) {
    if (error.status === 429) {
        return "Genie is receiving too many requests right now. Please wait a little and try again.";
    }

    if (error.status === 401) {
        return "Your session has expired. Please sign in again.";
    }

    if (error.status >= 500) {
        return "Genie is temporarily unavailable. Please try again shortly.";
    }

    return error.message || "Something went wrong. Please try again.";
}

function setBusy(value) {
    state.busy = value;
    $("auth-submit").disabled = value;
    $("send-button").disabled = value;
    $("chat-input").disabled = value;
    $("preview-button").disabled = value || Number($("cart-count").textContent) === 0;
}

let authMode = "login";

function setAuthMode(mode) {
    authMode = mode;

    document.querySelectorAll(".auth-tab").forEach(tab => {
        tab.classList.toggle("active", tab.dataset.mode === mode);
    });

    const registering = mode === "register";

    $("auth-heading").textContent = registering ? "Create your account" : "Welcome back";
    $("auth-subheading").textContent = registering
        ? "Tell us a little about yourself."
        : "Sign in to continue your food journey.";

    $("name-field").classList.toggle("hidden", !registering);
    $("profile-fields").classList.toggle("hidden", !registering);
    $("full-name").required = registering;
    $("address").required = registering;
    $("city").required = registering;
    $("auth-submit").textContent = registering ? "Create account" : "Sign in";
    $("auth-error").textContent = "";
}

document.querySelectorAll(".auth-tab").forEach(tab => {
    tab.addEventListener("click", () => setAuthMode(tab.dataset.mode));
});

$("auth-form").addEventListener("submit", async event => {
    event.preventDefault();

    const form = new FormData(event.currentTarget);
    const credentials = {
        email: form.get("email"),
        password: form.get("password")
    };

    const payload = authMode === "register"
        ? {
            ...credentials,
            full_name: form.get("full_name"),
            address: form.get("address"),
            city: form.get("city"),
            diet: form.get("diet"),
            allergens: String(form.get("allergens") || "")
                .split(",")
                .map(value => value.trim())
                .filter(Boolean),
            default_budget: Number(form.get("default_budget"))
        }
        : credentials;

    $("auth-error").textContent = "";
    $("auth-submit").disabled = true;

    try {
        const result = await api(
            authMode === "register" ? "/api/auth/register" : "/api/auth/login",
            {
                method: "POST",
                body: JSON.stringify(payload)
            }
        );

        state.token = result.token;
        localStorage.setItem("twiggy_token", result.token);
        await openApplication();
    } catch (error) {
        $("auth-error").textContent = error.message;
    } finally {
        $("auth-submit").disabled = false;
    }
});

async function openApplication() {
    const profile = await api("/api/auth/me");

    $("auth-screen").classList.add("hidden");
    $("app-screen").classList.remove("hidden");

    $("user-greeting").textContent = `Hello, ${(profile.full_name || profile.email).split(" ")[0]}`;

    await refreshCart();
}

function logout() {
    state.token = null;
    state.sessionId = null;
    state.confirmationId = null;
    state.requiresApproval = false;

    localStorage.removeItem("twiggy_token");

    $("app-screen").classList.add("hidden");
    $("auth-screen").classList.remove("hidden");
    $("chat-messages").innerHTML = "";
    $("chat-input").value = "";

    setAuthMode("login");
}

$("logout-button").addEventListener("click", logout);

function addMessage(role, message) {
    const wrapper = document.createElement("div");
    wrapper.className = `message ${role === "user" ? "user-message" : "genie-message"}`;

    const avatar = document.createElement("div");
    avatar.className = "message-avatar";
    avatar.textContent = role === "user" ? "Y" : "G";

    const content = document.createElement("div");
    content.className = "message-content";

    const author = document.createElement("span");
    author.className = "message-author";
    author.textContent = role === "user" ? "You" : "Genie";

    const paragraph = document.createElement("p");
    paragraph.textContent = message;

    content.append(author, paragraph);
    wrapper.append(avatar, content);

    $("chat-messages").appendChild(wrapper);
    $("chat-messages").scrollTop = $("chat-messages").scrollHeight;

    return paragraph;
}

async function sendMessage(message, retry = false, existingPending = null) {
    if (!message.trim() || state.busy) return;

    if (!retry) {
        addMessage("user", message);
        $("chat-input").value = "";
    }

    setBusy(true);

    const pending = existingPending || addMessage("genie", "Genie is thinking...");
    const wrapper = pending.parentElement;
    wrapper.classList.add("pending-message");

    const oldRetry = wrapper.querySelector(".retry-button");
    if (oldRetry) oldRetry.remove();

    pending.textContent = "Genie is thinking...";

    try {
        const result = await api("/api/genie/chat", {
            method: "POST",
            body: JSON.stringify({
                message,
                session_id: state.sessionId
            })
        });

        state.sessionId = result.session_id;
        pending.textContent = result.response || "I couldn't generate a response.";

        if (result.order) {
            const orderId = result.order.order_id || result.order.id;
            if (orderId) {
                pending.textContent += `\n\nOrder placed successfully! Order #${orderId}.`;
            }
        }

        if (result.metrics) {
            console.info("Genie request metrics:", result.metrics);
        }

        await refreshCart();
    } catch (error) {
        pending.textContent = friendlyError(error);

        if (error.status !== 401) {
            const retryButton = document.createElement("button");
            retryButton.type = "button";
            retryButton.className = "retry-button";
            retryButton.textContent = "Try again";
            retryButton.addEventListener("click", () => {
                sendMessage(message, true, pending);
            });
            wrapper.querySelector(".message-content").appendChild(retryButton);
        }

        if (error.status === 401) {
            setTimeout(logout, 1800);
        }
    } finally {
        wrapper.classList.remove("pending-message");
        setBusy(false);
        $("chat-input").focus();
    }
}

$("chat-form").addEventListener("submit", event => {
    event.preventDefault();
    sendMessage($("chat-input").value);
});

$("chat-input").addEventListener("keydown", event => {
    if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        $("chat-form").requestSubmit();
    }
});

async function refreshCart() {
    try {
        const cart = await api("/api/cart");

        $("cart-count").textContent = cart.total_items ?? 0;
        $("cart-total").textContent = formatRupees(cart.total_amount);
        $("preview-button").disabled = state.busy || !cart.items?.length;

        $("cart-restaurant").textContent = cart.restaurant
            ? cart.restaurant.name
            : "Your cart is waiting for something delicious.";

        const container = $("cart-items");
        container.innerHTML = "";

        if (!cart.items || cart.items.length === 0) {
            const empty = document.createElement("div");
            empty.className = "empty-cart";
            empty.innerHTML = `
                <div class="empty-cart-icon">🥡</div>
                <p>Your cart is empty</p>
                <span>Ask Genie to find your next meal.</span>
            `;
            container.appendChild(empty);
            return;
        }

        cart.items.forEach(item => {
            const row = document.createElement("div");
            row.className = "cart-item";

            const details = document.createElement("div");
            const name = document.createElement("div");
            name.className = "cart-item-name";
            name.textContent = item.dish_name;

            const quantity = document.createElement("div");
            quantity.className = "cart-item-details";
            quantity.textContent =
                `${item.quantity} × ${formatRupees(item.unit_price)}`;

            details.append(name, quantity);

            const price = document.createElement("div");
            price.className = "cart-item-price";
            price.textContent = formatRupees(item.subtotal);

            row.append(details, price);
            container.appendChild(row);
        });
    } catch (error) {
        console.error("Cart loading failed:", error);
    }
}

function formatRupees(amount) {
    return `₹${Number(amount || 0).toLocaleString("en-IN", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    })}`;
}

$("preview-button").addEventListener("click", async () => {
    $("preview-button").disabled = true;
    $("order-modal-error").textContent = "";

    try {
        const preview = await api("/api/orders/preview", {
            method: "POST"
        });

        state.confirmationId = preview.confirmation_id;
        state.requiresApproval = Boolean(
            preview.requires_additional_confirmation
        );

        renderOrderPreview(preview);
        $("order-modal").classList.remove("hidden");
    } catch (error) {
        $("order-modal-error").textContent = error.message;
    } finally {
        $("preview-button").disabled = false;
    }
});

function renderOrderPreview(preview) {
    const summary = $("order-summary");
    summary.innerHTML = "";

    const data = [
        ["Restaurant", (typeof preview.restaurant === "string" ? preview.restaurant : preview.restaurant?.name) || preview.restaurant_name || "—"],
        ["Items", preview.total_items ?? preview.items?.length ?? "—"],
        ["Total", formatRupees(preview.total_amount)]
    ];

    data.forEach(([label, value]) => {
        const row = document.createElement("div");
        row.className = "cart-item";

        const key = document.createElement("span");
        key.textContent = label;

        const val = document.createElement("strong");
        val.textContent = value;

        row.append(key, val);
        summary.appendChild(row);
    });

    if (preview.items?.length) {
        preview.items.forEach(item => {
            const row = document.createElement("div");
            row.className = "cart-item";

            const name = document.createElement("span");
            name.textContent = `${item.dish_name || item.name || "Item"} × ${item.quantity}`;

            const amount = document.createElement("strong");
            amount.textContent = formatRupees(item.subtotal);

            row.append(name, amount);
            summary.appendChild(row);
        });
    }

    const message = document.createElement("p");
    message.className = "muted";
    message.style.marginTop = "15px";
    message.style.fontSize = "12px";
    message.textContent = preview.message ||
        (state.requiresApproval
            ? "This order needs additional approval because it exceeds ₹2,000."
            : "Please review your order before confirming.");

    summary.appendChild(message);

    $("confirm-order").textContent = state.requiresApproval
        ? "Approve additional amount"
        : "Confirm and place order";
}

$("confirm-order").addEventListener("click", async () => {
    if (!state.confirmationId) return;

    $("confirm-order").disabled = true;
    $("order-modal-error").textContent = "";

    try {
        if (state.requiresApproval) {
            await api("/api/orders/approve", {
                method: "POST",
                body: JSON.stringify({
                    confirmation_id: state.confirmationId
                })
            });

            state.requiresApproval = false;
            $("confirm-order").textContent = "Place order now";

            const message = document.createElement("p");
            message.className = "muted";
            message.style.marginTop = "12px";
            message.textContent =
                "Additional approval recorded. Review once more, then confirm placement.";

            $("order-summary").appendChild(message);
            return;
        }

        const result = await api("/api/orders/place", {
            method: "POST",
            body: JSON.stringify({
                confirmation_id: state.confirmationId
            })
        });

        const orderId = result.order_id || result.id;

        $("order-modal-title").textContent = "Order placed!";
        $("order-summary").innerHTML = "";

        const success = document.createElement("p");
        success.textContent =
            `Your order #${orderId} has been placed successfully.`;
        $("order-summary").appendChild(success);

        const status = document.createElement("p");
        status.style.marginTop = "12px";
        status.textContent = `Status: ${result.status || "PLACED"}`;
        $("order-summary").appendChild(status);

        $("confirm-order").classList.add("hidden");
        $("cancel-preview").textContent = "Done";

        state.confirmationId = null;
        await refreshCart();

        if (orderId) {
            addMessage("genie", `Your order #${orderId} has been placed. You can track its status from the order details.`);
        }
    } catch (error) {
        $("order-modal-error").textContent = error.message;
    } finally {
        $("confirm-order").disabled = false;
    }
});

function closeOrderModal() {
    $("order-modal").classList.add("hidden");
    $("confirm-order").classList.remove("hidden");
    $("confirm-order").disabled = false;
    $("cancel-preview").textContent = "Back";
    $("order-modal-title").textContent = "Review your order";
    $("order-modal-error").textContent = "";
}

$("close-modal").addEventListener("click", closeOrderModal);
$("cancel-preview").addEventListener("click", closeOrderModal);

$("order-modal").addEventListener("click", event => {
    if (event.target === $("order-modal")) closeOrderModal();
});

async function initialise() {
    if (!state.token) return;

    try {
        await openApplication();
    } catch (error) {
        console.warn("Saved session is no longer valid:", error.message);
        logout();
    }
}

initialise();
