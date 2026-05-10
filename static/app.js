const form = document.getElementById("composer");
const queryInput = document.getElementById("query");
const sendBtn = document.getElementById("send");
const hint = document.getElementById("hint");
const messages = document.getElementById("messages");
const finalOnlyToggle = document.getElementById("finalOnly");
const collapseAllToggle = document.getElementById("collapseAll");
const threadIdInput = document.getElementById("threadId");
const newSessionBtn = document.getElementById("newSession");
const logoutBtn = document.getElementById("logoutBtn");

const TOKEN_KEY = "deep-agent-auth-token";

let socket = null;
let isBusy = false;
let activeBlocks = new Map();
let activeGroup = null;
let finalBlockId = "";
let userScrolledUp = false;

const THREAD_ID_STORAGE_KEY = "deep-agent-thread-id";
const SCROLL_BOTTOM_THRESHOLD = 80;

function isNearBottom() {
  return messages.scrollHeight - messages.scrollTop - messages.clientHeight < SCROLL_BOTTOM_THRESHOLD;
}

function scrollToBottom() {
  userScrolledUp = false;
  messages.scrollTop = messages.scrollHeight;
}

messages.addEventListener("scroll", () => {
  if (!isBusy) return;
  userScrolledUp = !isNearBottom();
}, { passive: true });

function withScrollPreserved(fn) {
  const shouldFollow = !userScrolledUp && isNearBottom();

  if (shouldFollow) {
    fn();
    scrollToBottom();
    return;
  }

  // Pin a visible anchor element
  const containerTop = messages.getBoundingClientRect().top;
  let anchor = null;
  for (const child of messages.children) {
    const rect = child.getBoundingClientRect();
    if (rect.bottom > containerTop && rect.top < window.innerHeight) {
      anchor = { el: child, top: rect.top };
      break;
    }
  }

  fn();

  if (anchor) {
    const delta = anchor.el.getBoundingClientRect().top - anchor.top;
    if (Math.abs(delta) > 0.5) {
      messages.scrollTop += delta;
    }
    // Double-check after layout settles
    requestAnimationFrame(() => {
      const delta2 = anchor.el.getBoundingClientRect().top - anchor.top;
      if (Math.abs(delta2) > 0.5) {
        messages.scrollTop += delta2;
      }
    });
  }
}

marked.setOptions({
  breaks: true,
  gfm: true,
});

function generateThreadId() {
  const randomPart = Math.random().toString(36).slice(2, 10);
  const tsPart = Date.now().toString(36);
  return `session-${tsPart}-${randomPart}`;
}

function normalizeThreadId(raw) {
  return String(raw || "")
    .trim()
    .replace(/[^a-zA-Z0-9_-]/g, "")
    .slice(0, 64);
}

function setThreadId(nextThreadId) {
  const normalized = normalizeThreadId(nextThreadId);
  if (!normalized) {
    return "";
  }
  threadIdInput.value = normalized;
  window.localStorage.setItem(THREAD_ID_STORAGE_KEY, normalized);
  return normalized;
}

function ensureThreadId() {
  const fromInput = setThreadId(threadIdInput.value);
  if (fromInput) {
    return fromInput;
  }

  const fromStorage = setThreadId(
    window.localStorage.getItem(THREAD_ID_STORAGE_KEY),
  );
  if (fromStorage) {
    return fromStorage;
  }

  return setThreadId(generateThreadId());
}

function appendMessage(role, text) {
  const bubble = document.createElement("article");
  bubble.className = `bubble ${role}`;

  const meta = document.createElement("div");
  meta.className = "meta";
  meta.textContent = role === "user" ? "You" : "Agent";

  const content = document.createElement("div");
  content.textContent = text;

  bubble.appendChild(meta);
  bubble.appendChild(content);
  messages.appendChild(bubble);
  scrollToBottom();
  return content;
}

function createAssistantStream() {
  const bubble = document.createElement("article");
  bubble.className = "bubble assistant stream-group";

  const meta = document.createElement("div");
  meta.className = "meta";
  meta.textContent = "Agent Stream";

  const wrap = document.createElement("div");
  bubble.appendChild(meta);
  bubble.appendChild(wrap);
  messages.appendChild(bubble);
  scrollToBottom();
  activeGroup = wrap;
}

function applyBlockFilters() {
  const finalOnly = finalOnlyToggle.checked;
  const blocks = messages.querySelectorAll(".stream-block");
  blocks.forEach((block) => {
    const hidden = finalOnly && block.dataset.isFinal !== "true";
    block.classList.toggle("hidden-by-filter", hidden);
  });
}

function setAllBlocksCollapsed(collapsed) {
  const blocks = messages.querySelectorAll(".stream-block");
  blocks.forEach((block) => {
    block.open = !collapsed;
  });
}

function createBadge(text, className) {
  const badge = document.createElement("span");
  badge.className = className;
  badge.textContent = text;
  return badge;
}

function renderMarkdown(text) {
  const source = String(text || "");
  const rendered = marked.parse(source);
  if (window.DOMPurify) {
    return window.DOMPurify.sanitize(rendered);
  }
  return rendered;
}

function enhanceMarkdownContent(container) {
  if (!container) {
    return;
  }

  container.querySelectorAll("table").forEach((table) => {
    if (table.parentElement?.classList.contains("markdown-table-wrap")) {
      return;
    }

    const wrapper = document.createElement("div");
    wrapper.className = "markdown-table-wrap";
    table.parentNode.insertBefore(wrapper, table);
    wrapper.appendChild(table);
  });
}

function renderBlockContent(blockState) {
  if (!blockState || !blockState.el) {
    return;
  }

  if (blockState.kind === "assistant") {
    blockState.el.innerHTML = renderMarkdown(blockState.raw);
    enhanceMarkdownContent(blockState.el);
    return;
  }

  blockState.el.textContent = blockState.raw;
}

function summarizeToolArgs(raw) {
  const text = String(raw || "").trim();
  if (!text) {
    return "";
  }

  const clip = (value, max = 120) => {
    const stringified = String(value);
    return stringified.length > max
      ? `${stringified.slice(0, max - 1)}…`
      : stringified;
  };

  try {
    const parsed = JSON.parse(text);
    if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
      const entries = Object.entries(parsed);
      if (entries.length === 0) {
        return "{}";
      }

      const [key, value] = entries[0];
      const shown = typeof value === "string" ? value : JSON.stringify(value);
      if (entries.length === 1) {
        return clip(`${key}=${shown}`);
      }
      return clip(`${key}=${shown} (+${entries.length - 1})`);
    }

    if (Array.isArray(parsed)) {
      return `array(${parsed.length})`;
    }

    return clip(parsed);
  } catch (_) {
    return clip(text.split("\n")[0]);
  }
}

function createStreamBlock(data) {
  if (!activeGroup) {
    createAssistantStream();
  }

  const blockId = data.block_id;
  const details = document.createElement("details");
  details.className = "stream-block";
  details.dataset.blockId = blockId;
  details.dataset.kind = data.kind || "";
  details.dataset.source = data.source || "";
  details.dataset.label = data.label || "";
  details.dataset.isFinal = String(Boolean(data.is_final));
  const shouldOpen = !Boolean(data.collapsed);
  details.open = false;

  const summary = document.createElement("summary");
  const left = document.createElement("div");
  left.className = "summary-left";

  const title = document.createElement("span");
  title.className = "stream-title";
  title.textContent = data.title || "消息块";
  left.appendChild(title);

  const right = document.createElement("div");
  right.className = "summary-right";
  right.appendChild(createBadge(data.kind || "event", "stream-kind"));
  if (data.source) {
    right.appendChild(createBadge(data.source, "stream-source"));
  }
  if (data.label) {
    right.appendChild(createBadge(data.label, "stream-tool"));
  }
  if (data.is_final) {
    right.appendChild(createBadge("final", "stream-final"));
  }

  summary.appendChild(left);
  summary.appendChild(right);
  details.appendChild(summary);

  if (data.tool_args) {
    const argsSummaryText = summarizeToolArgs(data.tool_args);
    if (argsSummaryText) {
      const inlineSummary = document.createElement("div");
      inlineSummary.className = "stream-tool-args-summary";
      inlineSummary.textContent = `入参: ${argsSummaryText}`;
      details.appendChild(inlineSummary);
    }

    const argsDetails = document.createElement("details");
    argsDetails.className = "stream-args";
    argsDetails.open = false;

    const argsSummary = document.createElement("summary");
    argsSummary.textContent = "工具入参";

    const argsContent = document.createElement("pre");
    argsContent.textContent = data.tool_args;

    argsDetails.appendChild(argsSummary);
    argsDetails.appendChild(argsContent);
    details.appendChild(argsDetails);
  }

  const content = document.createElement(
    data.kind === "assistant" ? "div" : "pre",
  );
  content.className = "stream-content";
  if (data.kind === "assistant") {
    content.classList.add("markdown-content");
  }
  details.appendChild(content);

  activeBlocks.set(blockId, {
    el: content,
    kind: data.kind || "event",
    raw: "",
  });

  if (data.is_final) {
    finalBlockId = blockId;
  }

  withScrollPreserved(() => {
    activeGroup.appendChild(details);
    if (shouldOpen) details.open = true;
    applyBlockFilters();
  });
}

function appendAssistantChunk(blockId, text) {
  const blockState = activeBlocks.get(blockId);
  if (!blockState) {
    return;
  }

  blockState.raw += String(text || "");
  withScrollPreserved(() => renderBlockContent(blockState));
}

function endAssistantBlock(blockId) {
  activeBlocks.delete(blockId);
}

function markFinalBlock(blockId) {
  if (!blockId) {
    return;
  }

  finalBlockId = blockId;
  const block = messages.querySelector(
    `.stream-block[data-block-id="${CSS.escape(blockId)}"]`,
  );
  if (!block) {
    return;
  }

  block.dataset.isFinal = "true";
  const summaryRight = block.querySelector(".summary-right");
  if (summaryRight && !summaryRight.querySelector(".stream-final")) {
    summaryRight.appendChild(createBadge("final", "stream-final"));
  }
}

function setBusy(nextBusy, busyHint = "正在思考...") {
  isBusy = nextBusy;
  sendBtn.disabled = nextBusy;
  hint.textContent = nextBusy ? busyHint : "按 Ctrl/Cmd + Enter 发送";
}

function resetStreamState() {
  activeBlocks = new Map();
  activeGroup = null;
}

function ensureSocket() {
  if (socket && socket.readyState === WebSocket.OPEN) {
    return Promise.resolve(socket);
  }

  if (socket && socket.readyState === WebSocket.CONNECTING) {
    return new Promise((resolve, reject) => {
      socket.addEventListener("open", () => resolve(socket), { once: true });
      socket.addEventListener("error", (event) => reject(event), { once: true });
    });
  }

  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  const token = getAuthToken();
  const url = `${protocol}//${window.location.host}/ws/chat?token=${encodeURIComponent(token || "")}`;
  socket = new WebSocket(url);

  socket.addEventListener("message", (event) => {
    const data = JSON.parse(event.data);

    if (data.type === "start") {
      createAssistantStream();
      finalBlockId = "";
      return;
    }
    if (data.type === "block_start") {
      createStreamBlock(data);
      return;
    }
    if (data.type === "block_chunk") {
      appendAssistantChunk(data.block_id, data.content || "");
      return;
    }
    if (data.type === "block_end") {
      endAssistantBlock(data.block_id);
      return;
    }
    if (data.type === "done") {
      markFinalBlock(data.final_block_id || finalBlockId);
      applyBlockFilters();
      setBusy(false);
      resetStreamState();
      return;
    }
    if (data.type === "error") {
      appendMessage("assistant", data.error || "请求失败");
      setBusy(false);
      resetStreamState();
    }
  });

  socket.addEventListener("close", (event) => {
    socket = null;
    if (event.code === 4001) {
      window.localStorage.removeItem(TOKEN_KEY);
      window.location.href = "/login";
      return;
    }
    if (isBusy) {
      appendMessage("assistant", "连接中断，请重试。");
      setBusy(false);
      resetStreamState();
    }
  });

  return new Promise((resolve, reject) => {
    socket.addEventListener("open", () => resolve(socket), { once: true });
    socket.addEventListener("error", (event) => reject(event), { once: true });
  });
}

async function sendQuery() {
  const query = queryInput.value.trim();
  if (!query || isBusy) {
    return;
  }

  const threadId = ensureThreadId();
  appendMessage("user", query);
  queryInput.value = "";
  setBusy(true, "正在流式生成...");

  try {
    const ws = await ensureSocket();
    ws.send(JSON.stringify({ query, thread_id: threadId }));
  } catch (error) {
    appendMessage("assistant", `请求异常: ${error.message || error}`);
    setBusy(false);
    resetStreamState();
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  sendQuery();
});

queryInput.addEventListener("keydown", (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
    event.preventDefault();
    sendQuery();
  }
});

finalOnlyToggle.addEventListener("change", () => {
  applyBlockFilters();
});

collapseAllToggle.addEventListener("change", () => {
  setAllBlocksCollapsed(collapseAllToggle.checked);
});

threadIdInput.addEventListener("blur", () => {
  ensureThreadId();
});

function getAuthToken() {
  return window.localStorage.getItem(TOKEN_KEY);
}

function requireAuth() {
  if (!getAuthToken()) {
    window.location.href = "/login";
    return false;
  }
  return true;
}

newSessionBtn.addEventListener("click", () => {
  const nextThreadId = setThreadId(generateThreadId());
  messages.innerHTML = "";
  resetStreamState();
  finalBlockId = "";
  appendMessage("assistant", `已创建新会话: ${nextThreadId}`);
});

logoutBtn.addEventListener("click", () => {
  window.localStorage.removeItem(TOKEN_KEY);
  window.location.href = "/login";
});

requireAuth();
ensureThreadId();
