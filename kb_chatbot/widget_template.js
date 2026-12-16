(function () {
  if (window.__kbChatbotLoaded) return;
  window.__kbChatbotLoaded = true;

  var API_KEY = __API_KEY__;
  var CHAT_URL = __CHAT_URL__;
  var HISTORY_URL = __HISTORY_URL__;
  var STORAGE_KEY = "kb_chat_conversation_id";
  var GREETING = "Hi! How can I help you?";

  var conversationId = null;
  var busy = false;

  try { conversationId = sessionStorage.getItem(STORAGE_KEY); } catch (e) {}

  function saveId(id) {
    try { sessionStorage.setItem(STORAGE_KEY, id); } catch (e) {}
  }

  function clearId() {
    try { sessionStorage.removeItem(STORAGE_KEY); } catch (e) {}
  }

  function errorText(status, code) {
    if (code === "pending_approval") return "This assistant is not available yet.";
    if (code === "message_too_long") return "Your message is too long. Please shorten it.";
    if (code === "invalid_api_key") return "The chat is not set up correctly.";
    if (code === "empty_message") return "Please type a message.";
    return "Something went wrong. Please try again.";
  }

  function init() {
    var host = document.createElement("div");
    host.id = "kb-chatbot-widget";
    document.body.appendChild(host);
    var root = host.attachShadow({ mode: "open" });

    var style = document.createElement("style");
    style.textContent = `
      :host { all: initial; --c: __COLOR__; }
      * { box-sizing: border-box; font-family: -apple-system, "Segoe UI", Roboto, Arial, sans-serif; }
      .btn { position: fixed; right: 20px; bottom: 20px; width: 56px; height: 56px; border-radius: 50%; border: 0; background: var(--c); color: #fff; cursor: pointer; box-shadow: 0 4px 14px rgba(0,0,0,.25); font-size: 26px; z-index: 2147483000; }
      .panel { position: fixed; right: 20px; bottom: 88px; width: 360px; max-width: calc(100vw - 24px); height: 500px; max-height: calc(100vh - 110px); background: #fff; border-radius: 14px; box-shadow: 0 8px 30px rgba(0,0,0,.25); display: flex; flex-direction: column; overflow: hidden; z-index: 2147483000; opacity: 0; transform: translateY(10px); pointer-events: none; transition: opacity 0.2s ease, transform 0.2s ease; }
      .panel.open { opacity: 1; transform: translateY(0); pointer-events: auto; }
      .head { padding: 12px 14px; background: var(--c); color: #fff; font-weight: 600; font-size: 15px; display: flex; justify-content: space-between; align-items: center; gap: 10px; }
      .actions { display: flex; align-items: center; gap: 8px; }
      .new-chat { background: rgba(255,255,255,.16); border: 1px solid rgba(255,255,255,.28); color: #fff; font-size: 12px; font-weight: 600; cursor: pointer; line-height: 1; padding: 7px 10px; border-radius: 999px; transition: background 0.15s ease; white-space: nowrap; }
      .new-chat:hover { background: rgba(255,255,255,.28); }
      .close { background: none; border: 0; color: #fff; font-size: 22px; cursor: pointer; line-height: 1; padding: 2px 0 2px 2px; }
      .msgs { flex: 1; overflow-y: auto; padding: 14px; display: flex; flex-direction: column; gap: 8px; background: #f7f8fa; }
      .msg { max-width: 82%; padding: 9px 12px; border-radius: 12px; font-size: 14px; line-height: 1.4; white-space: pre-wrap; overflow-wrap: anywhere; }
      .msg.bot { align-self: flex-start; background: #fff; color: #1f2937; border: 1px solid #e5e7eb; }
      .msg.user { align-self: flex-end; background: var(--c); color: #fff; }
      .msg.typing { display: inline-flex; align-items: center; gap: 5px; padding: 12px 14px; }
      .msg.typing span { width: 7px; height: 7px; border-radius: 50%; background: #374151; animation: pulseDot 1.2s infinite ease-in-out; }
      .msg.typing span:nth-child(2) { animation-delay: 0.2s; }
      .msg.typing span:nth-child(3) { animation-delay: 0.4s; }
      @keyframes pulseDot {
        0%, 80%, 100% { transform: scale(0.75); opacity: 0.35; }
        40% { transform: scale(1.15); opacity: 1; }
      }
      .row { display: flex; gap: 8px; padding: 10px; border-top: 1px solid #e5e7eb; background: #fff; }
      .row input { flex: 1; padding: 10px 12px; border: 1px solid #d1d5db; border-radius: 10px; font-size: 16px; outline: none; }
      .row input:focus { border-color: var(--c); }
      .row button { padding: 0 14px; border: 0; border-radius: 10px; background: var(--c); color: #fff; font-size: 14px; cursor: pointer; }
      .row button:disabled { opacity: .5; cursor: default; }
    `;
    root.appendChild(style);

    var btn = document.createElement("button");
    btn.className = "btn";
    btn.setAttribute("aria-label", "Open chat");
    btn.textContent = "\u{1F4AC}";

    var panel = document.createElement("div");
    panel.className = "panel";

    var head = document.createElement("div");
    head.className = "head";
    var title = document.createElement("span");
    title.textContent = "Chat with us";
    var actions = document.createElement("div");
    actions.className = "actions";
    var newChat = document.createElement("button");
    newChat.className = "new-chat";
    newChat.setAttribute("aria-label", "Start new chat");
    newChat.title = "Start a new chat";
    newChat.textContent = "New chat";
    var close = document.createElement("button");
    close.className = "close";
    close.setAttribute("aria-label", "Close chat");
    close.textContent = "\u00D7";
    actions.appendChild(newChat);
    actions.appendChild(close);
    head.appendChild(title);
    head.appendChild(actions);

    var msgs = document.createElement("div");
    msgs.className = "msgs";

    var row = document.createElement("div");
    row.className = "row";
    var input = document.createElement("input");
    input.type = "text";
    input.placeholder = "Type your message...";
    input.maxLength = 1000;
    var sendBtn = document.createElement("button");
    sendBtn.textContent = "Send";
    row.appendChild(input);
    row.appendChild(sendBtn);

    panel.appendChild(head);
    panel.appendChild(msgs);
    panel.appendChild(row);
    root.appendChild(panel);
    root.appendChild(btn);

    function scrollDown() { msgs.scrollTop = msgs.scrollHeight; }

    // textContent only, so a reply can never inject HTML into the page
    function addMessage(role, text) {
      var el = document.createElement("div");
      el.className = "msg " + role;
      el.textContent = text;
      msgs.appendChild(el);
      scrollDown();
      return el;
    }

    function loadHistory() {
      if (!conversationId) {
        addMessage("bot", GREETING);
        return;
      }

      var url = HISTORY_URL
        + "?api_key=" + encodeURIComponent(API_KEY)
        + "&conversation_id=" + encodeURIComponent(conversationId);

      fetch(url)
        .then(function (res) { return res.json(); })
        .then(function (data) {
          conversationId = data.conversation_id;
          saveId(conversationId);

          if (data.messages && data.messages.length > 0) {
            data.messages.forEach(function (m) {
              addMessage(m.sender, m.text);
            });
          } else {
            addMessage("bot", GREETING);
          }
        })
        .catch(function () {
          addMessage("bot", GREETING);
        });
    }

    function setBusy(value) {
      busy = value;
      sendBtn.disabled = value;
      input.disabled = value;
      if (!value) input.focus();
    }

    function send() {
      var text = input.value.trim();
      if (!text || busy) return;
      input.value = "";
      addMessage("user", text);
      var reply = addMessage("bot", "");
      reply.classList.add("typing");
      reply.innerHTML = "<span></span><span></span><span></span>";
      setBusy(true);

      fetch(CHAT_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "omit",
        body: JSON.stringify({ api_key: API_KEY, conversation_id: conversationId, message: text })
      })
        .then(function (res) {
          return res.json().catch(function () { return {}; }).then(function (data) {
            return { ok: res.ok, status: res.status, data: data };
          });
        })
        .then(function (r) {
          if (r.ok && r.data.reply) {
            conversationId = r.data.conversation_id;
            saveId(conversationId);
            reply.textContent = r.data.reply;
          } else {
            reply.textContent = errorText(r.status, r.data.error);
          }
        })
        .catch(function () {
          reply.textContent = "Connection problem. Please try again.";
        })
        .then(function () {
          reply.classList.remove("typing");
          setBusy(false);
          scrollDown();
        });
    }

    function toggle(open) {
      panel.classList.toggle("open", open);
      if (open) input.focus();
    }

    btn.addEventListener("click", function () { toggle(!panel.classList.contains("open")); });
    close.addEventListener("click", function () { toggle(false); });
    newChat.addEventListener("click", function () {
      conversationId = null;
      clearId();
      msgs.innerHTML = "";
      addMessage("bot", GREETING);
    });
    sendBtn.addEventListener("click", send);
    input.addEventListener("keydown", function (e) { if (e.key === "Enter") send(); });

    loadHistory();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();