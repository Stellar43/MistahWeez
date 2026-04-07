// ── Tab navigation ──────────────────────────────────────────────
document.querySelectorAll('.nav-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    const tab = btn.dataset.tab;
    document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById(`tab-${tab}`).classList.add('active');

    if (tab === 'history') loadHistory();
    if (tab === 'data') loadUploadHistory();
  });
});

// ── Simple markdown renderer ────────────────────────────────────
function renderMarkdown(text) {
  return text
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>')
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/^### (.+)$/gm, '<h4>$1</h4>')
    .replace(/^## (.+)$/gm, '<h3>$1</h3>')
    .replace(/^# (.+)$/gm, '<h2>$1</h2>')
    .replace(/^- (.+)$/gm, '<li>$1</li>')
    .replace(/(<li>.*<\/li>)/s, '<ul>$1</ul>')
    .replace(/\n{2,}/g, '</p><p>')
    .replace(/^(?!<[hulo]|<\/[hulo])(.+)$/gm, (m) => m.startsWith('<') ? m : `<p>${m}</p>`);
}

// ── Chat ────────────────────────────────────────────────────────
const messagesEl = document.getElementById('messages');
const chatInput = document.getElementById('chat-input');
const sendBtn = document.getElementById('send-btn');

// Conversation history for context
const conversationHistory = [];

function addMessage(role, text, streaming = false) {
  const div = document.createElement('div');
  div.className = `message ${role}`;

  const avatar = document.createElement('div');
  avatar.className = 'avatar';
  avatar.textContent = role === 'user' ? '👤' : '🌳';

  const bubble = document.createElement('div');
  bubble.className = 'bubble';

  if (streaming) {
    bubble.innerHTML = '<div class="typing-indicator"><span></span><span></span><span></span></div>';
    bubble.dataset.streaming = 'true';
  } else {
    bubble.innerHTML = renderMarkdown(text);
  }

  div.appendChild(avatar);
  div.appendChild(bubble);
  messagesEl.appendChild(div);
  messagesEl.scrollTop = messagesEl.scrollHeight;
  return bubble;
}

async function sendMessage() {
  const text = chatInput.value.trim();
  if (!text || sendBtn.disabled) return;

  chatInput.value = '';
  chatInput.style.height = 'auto';
  sendBtn.disabled = true;

  addMessage('user', text);
  conversationHistory.push({ role: 'user', content: text });

  const bubble = addMessage('assistant', '', true);

  let fullResponse = '';

  try {
    const response = await fetch('/api/chat/stream', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ messages: conversationHistory, save: true }),
    });

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    bubble.innerHTML = '';

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop();

      for (const line of lines) {
        if (!line.startsWith('data: ')) continue;
        try {
          const data = JSON.parse(line.slice(6));
          if (data.error) throw new Error(data.error);
          if (data.done) break;
          if (data.text) {
            fullResponse += data.text;
            bubble.innerHTML = renderMarkdown(fullResponse);
            messagesEl.scrollTop = messagesEl.scrollHeight;
          }
        } catch (e) {
          if (e.message !== 'JSON.parse error') throw e;
        }
      }
    }

    if (fullResponse) {
      conversationHistory.push({ role: 'assistant', content: fullResponse });
    }
  } catch (err) {
    bubble.innerHTML = `<span style="color:#f87171">Fout: ${err.message}</span>`;
  } finally {
    sendBtn.disabled = false;
    chatInput.focus();
  }
}

sendBtn.addEventListener('click', sendMessage);

chatInput.addEventListener('keydown', e => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
});

chatInput.addEventListener('input', () => {
  chatInput.style.height = 'auto';
  chatInput.style.height = Math.min(chatInput.scrollHeight, 160) + 'px';
});

// ── Data upload ─────────────────────────────────────────────────
const uploadZone = document.getElementById('upload-zone');
const fileInput = document.getElementById('file-input');
const uploadTriggerBtn = document.getElementById('upload-trigger-btn');
const uploadProgress = document.getElementById('upload-progress');
const analysisResult = document.getElementById('analysis-result');

uploadTriggerBtn.addEventListener('click', () => fileInput.click());
uploadZone.addEventListener('click', (e) => {
  if (e.target !== uploadTriggerBtn) fileInput.click();
});

fileInput.addEventListener('change', () => {
  if (fileInput.files[0]) uploadFile(fileInput.files[0]);
});

uploadZone.addEventListener('dragover', (e) => {
  e.preventDefault();
  uploadZone.classList.add('dragover');
});
uploadZone.addEventListener('dragleave', () => uploadZone.classList.remove('dragover'));
uploadZone.addEventListener('drop', (e) => {
  e.preventDefault();
  uploadZone.classList.remove('dragover');
  const file = e.dataTransfer.files[0];
  if (file) uploadFile(file);
});

async function uploadFile(file) {
  uploadProgress.classList.remove('hidden');
  analysisResult.classList.add('hidden');

  const formData = new FormData();
  formData.append('file', file);

  try {
    const res = await fetch('/api/data/upload', { method: 'POST', body: formData });
    const data = await res.json();

    if (!res.ok) throw new Error(data.detail || 'Upload mislukt');

    uploadProgress.classList.add('hidden');
    showAnalysis(data);
    loadUploadHistory();
  } catch (err) {
    uploadProgress.classList.add('hidden');
    analysisResult.innerHTML = `<div class="error-msg">❌ ${err.message}</div>`;
    analysisResult.classList.remove('hidden');
  }

  fileInput.value = '';
}

function showAnalysis(data) {
  analysisResult.innerHTML = `
    <div class="analysis-result">
      <h3>✅ Analyse: ${escapeHtml(data.filename)}</h3>
      <div class="stats-grid">
        <div class="stat-card">
          <div class="value">${data.rows.toLocaleString('nl-NL')}</div>
          <div class="label">Rijen</div>
        </div>
        <div class="stat-card">
          <div class="value">${data.columns}</div>
          <div class="label">Kolommen</div>
        </div>
      </div>
      <h4 style="font-size:13px; margin-bottom:8px; color: var(--text-muted);">💡 AI-Inzichten</h4>
      <div class="insights-box">${renderMarkdown(data.insights)}</div>
    </div>`;
  analysisResult.classList.remove('hidden');
  analysisResult.scrollIntoView({ behavior: 'smooth' });
}

async function loadUploadHistory() {
  const list = document.getElementById('upload-list');
  try {
    const res = await fetch('/api/data/history');
    const { uploads } = await res.json();
    if (!uploads.length) {
      list.innerHTML = '<p class="loading-msg">Nog geen uploads</p>';
      return;
    }
    list.innerHTML = uploads.map(u => `
      <div class="history-card">
        <div class="history-card-header">
          <span class="channel-badge badge-web">📊 Data</span>
          <span class="history-time">${formatDate(u.created_at)}</span>
        </div>
        <div class="history-preview">${escapeHtml(u.filename)}</div>
        <div class="history-response">${escapeHtml(u.insights.substring(0, 120))}...</div>
      </div>`).join('');
  } catch {
    list.innerHTML = '<p class="loading-msg">Kon uploads niet laden</p>';
  }
}

// ── History ─────────────────────────────────────────────────────
let allConversations = [];
let currentFilter = 'all';

async function loadHistory() {
  const list = document.getElementById('history-list');
  list.innerHTML = '<p class="loading-msg">Laden...</p>';
  try {
    const res = await fetch('/api/chat/history');
    const { conversations } = await res.json();
    allConversations = conversations;
    renderHistory();
  } catch {
    list.innerHTML = '<p class="loading-msg">Kon geschiedenis niet laden</p>';
  }
}

function renderHistory() {
  const list = document.getElementById('history-list');
  const filtered = currentFilter === 'all'
    ? allConversations
    : allConversations.filter(c => c.channel === currentFilter);

  if (!filtered.length) {
    list.innerHTML = '<p class="loading-msg">Geen berichten gevonden</p>';
    return;
  }

  list.innerHTML = filtered.map(c => {
    const badge = c.channel === 'whatsapp'
      ? '<span class="channel-badge badge-whatsapp">📱 WhatsApp</span>'
      : c.channel === 'email'
      ? '<span class="channel-badge badge-email">📧 E-mail</span>'
      : '<span class="channel-badge badge-web">💬 Chat</span>';
    return `
      <div class="history-card" onclick="this.classList.toggle('expanded')">
        <div class="history-card-header">
          ${badge}
          ${c.sender ? `<span class="history-sender">${escapeHtml(c.sender)}</span>` : ''}
          <span class="history-time">${formatDate(c.created_at)}</span>
        </div>
        <div class="history-preview"><strong>Vraag:</strong> ${escapeHtml(c.user_message)}</div>
        <div class="history-response"><strong>Antwoord:</strong> ${escapeHtml(c.ai_response)}</div>
      </div>`;
  }).join('');
}

document.querySelectorAll('.filter-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    currentFilter = btn.dataset.filter;
    renderHistory();
  });
});

// ── Helpers ─────────────────────────────────────────────────────
function escapeHtml(s) {
  return String(s || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

function formatDate(iso) {
  if (!iso) return '';
  const d = new Date(iso);
  const now = new Date();
  const diff = now - d;
  if (diff < 60000) return 'zojuist';
  if (diff < 3600000) return `${Math.floor(diff / 60000)} min geleden`;
  if (diff < 86400000) return `${Math.floor(diff / 3600000)} uur geleden`;
  return d.toLocaleDateString('nl-NL', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
}

// ── Init ────────────────────────────────────────────────────────
loadUploadHistory();
