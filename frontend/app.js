(() => {
  const ledger = document.getElementById("ledger");
  const form = document.getElementById("slip-form");
  const input = document.getElementById("question-input");
  const submitBtn = document.getElementById("submit-btn");
  const statusEl = document.getElementById("handbook-status");
  const stampTemplate = document.getElementById("stamp-template");

  const CITE_RE = /\(((?:Page \d+(?:,\s*)?)+)\)/g;

  function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
  }

  // Turns plain answer text (with "- " bullets and "(Page N)" citations)
  // into safe HTML: paragraphs, a bullet list where relevant, and inline
  // citation spans.
  function renderAnswerHtml(text) {
    const lines = text.split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
    let html = "";
    let inList = false;

    const withCites = (line) =>
      escapeHtml(line).replace(CITE_RE, (m) => `<span class="cite">${m}</span>`);

    for (const line of lines) {
      const isBullet = /^[-•]\s+/.test(line);
      const content = withCites(line.replace(/^[-•]\s+/, ""));

      if (isBullet) {
        if (!inList) { html += "<ul>"; inList = true; }
        html += `<li>${content}</li>`;
      } else {
        if (inList) { html += "</ul>"; inList = false; }
        html += `<p>${content}</p>`;
      }
    }
    if (inList) html += "</ul>";
    return html || `<p>${escapeHtml(text)}</p>`;
  }

  function scrollToBottom() {
    ledger.scrollTop = ledger.scrollHeight;
  }

  function addUserEntry(question) {
    const entry = document.createElement("div");
    entry.className = "entry entry-user";
    entry.innerHTML = `
      <div class="entry-label">You asked</div>
      <div class="entry-body"></div>
    `;
    entry.querySelector(".entry-body").textContent = question;
    ledger.appendChild(entry);
    scrollToBottom();
  }

  function addTypingEntry() {
    const entry = document.createElement("div");
    entry.className = "entry entry-assistant";
    entry.id = "typing-entry";
    entry.innerHTML = `
      <div class="entry-label">Handbook</div>
      <div class="entry-body">
        <div class="typing"><span></span><span></span><span></span></div>
      </div>
    `;
    ledger.appendChild(entry);
    scrollToBottom();
    return entry;
  }

  function buildStamps(sources) {
    if (!sources || sources.length === 0) return null;

    const wrap = document.createElement("div");
    wrap.className = "stamps";

    sources.forEach((source) => {
      const node = stampTemplate.content.cloneNode(true);
      const stampBtn = node.querySelector(".stamp");
      const pageEl = node.querySelector(".stamp-page");
      pageEl.textContent = source.page_number;

      const snippet = document.createElement("div");
      snippet.className = "snippet";
      snippet.textContent = source.snippet;

      stampBtn.addEventListener("click", () => {
        const isOpen = snippet.classList.toggle("open");
        stampBtn.classList.toggle("open", isOpen);
      });

      wrap.appendChild(stampBtn);
      wrap.appendChild(snippet);
    });

    return wrap;
  }

  function replaceTypingWithAnswer(typingEntry, data) {
    const body = typingEntry.querySelector(".entry-body");
    body.innerHTML = renderAnswerHtml(data.answer);

    const stamps = buildStamps(data.sources);
    if (stamps) body.appendChild(stamps);

    scrollToBottom();
  }

  function replaceTypingWithError(typingEntry) {
    const body = typingEntry.querySelector(".entry-body");
    body.innerHTML =
      '<p>Something went wrong reaching the handbook index. Please try again in a moment.</p>';
    scrollToBottom();
  }

  async function checkHealth() {
    try {
      const res = await fetch("/health");
      const data = await res.json();
      if (data.handbook_indexed) {
        statusEl.textContent = `${data.chunks_indexed} passages indexed — ready`;
        statusEl.classList.add("ready");
      } else {
        statusEl.textContent = "Handbook not indexed yet — check server logs";
        statusEl.classList.add("error");
      }
    } catch (e) {
      statusEl.textContent = "Can't reach the server";
      statusEl.classList.add("error");
    }
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const question = input.value.trim();
    if (!question) return;

    addUserEntry(question);
    input.value = "";
    input.disabled = true;
    submitBtn.disabled = true;

    const typingEntry = addTypingEntry();

    try {
      const res = await fetch("/query", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question }),
      });

      if (!res.ok) throw new Error("Request failed");

      const data = await res.json();
      replaceTypingWithAnswer(typingEntry, data);
    } catch (err) {
      replaceTypingWithError(typingEntry);
    } finally {
      input.disabled = false;
      submitBtn.disabled = false;
      input.focus();
    }
  });

  checkHealth();
})();
