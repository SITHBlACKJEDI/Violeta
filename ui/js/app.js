const chatMessages = document.getElementById('chat-messages');
const userInput = document.getElementById('user-input');
const sendBtn = document.getElementById('send-btn');
const backendSelect = document.getElementById('backend-select');
const modelSelect = document.getElementById('model-select');
const statusDot = document.getElementById('status-dot');
const sessionsList = document.getElementById('sessions-list');
const btnNewChat = document.getElementById('btn-new-chat');
const btnEditName = document.getElementById('btn-edit-name');
const currentSessionName = document.getElementById('current-session-name');
const memoryList = document.getElementById('memory-list');
const memoryKey = document.getElementById('memory-key');
const memoryValue = document.getElementById('memory-value');
const btnAddMemory = document.getElementById('btn-add-memory');
const btnSettings = document.getElementById('btn-settings');

let currentSession = null;
let sessions = [];
let isProcessing = false;
let renamingSessionId = null;
let deletingSessionId = null;
let memoryTab = 'all';

const BACKEND_MODELS = {
    ollama_local: ['dolphin-llama3:latest', 'ornith:latest', 'carstenuhlig/omnicoder-9b:latest'],
    ollama_cloud: ['deepseek-v4-flash:cloud', 'deepseek-v3.2:cloud', 'deepseek-v4-pro:cloud', 'minimax-m2.5:cloud', 'glm-5.2:cloud', 'qwen3-coder:480b-cloud', 'mistral-large-3:675b-cloud', 'gemma4:31b-cloud', 'gemini-3-flash-preview:cloud', 'devstral-2:123b-cloud', 'kimi-k2.6:cloud', 'qwen3.5:397b-cloud'],
    llamacpp: ['qwen3.6-35b-a3b'],
};

// --- INIT ---
async function init() {
    const needsName = await checkUserSetup();
    if (needsName) {
        showNameModal();
    }
    await loadSessions();
    await loadMemory();
    await loadPersonality();
    await loadGreeting();
    updateModelOptions();
    checkHealth();
    setupResizers();
}

async function checkUserSetup() {
    try {
        const resp = await fetch('/api/user/setup');
        const data = await resp.json();
        return data.needs_name;
    } catch (e) {
        return false;
    }
}

function showNameModal() {
    const modal = document.getElementById('name-modal');
    modal.classList.add('active');
    document.getElementById('name-input').focus();
}

document.getElementById('btn-confirm-name').addEventListener('click', async () => {
    const name = document.getElementById('name-input').value.trim();
    if (!name) return;
    try {
        await fetch('/api/user/setup', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name }),
        });
        document.getElementById('name-modal').classList.remove('active');
        await loadGreeting();
    } catch (e) {
        console.error('Error setting user name:', e);
    }
});

document.getElementById('name-input').addEventListener('keydown', (e) => {
    if (e.key === 'Enter') document.getElementById('btn-confirm-name').click();
});

async function loadGreeting() {
    try {
        const resp = await fetch('/api/greeting');
        const data = await resp.json();
        const text = data.content || data.greeting;
        if (text) {
            chatMessages.innerHTML = '';
            addMessage('assistant', text, false);
        }
    } catch (e) {
        console.error('Error loading greeting:', e);
    }
}

// --- SESSIONS ---
async function loadSessions() {
    try {
        const resp = await fetch('/api/sessions');
        sessions = await resp.json();
        renderSessions();
        if (sessions.length > 0 && !currentSession) {
            switchToSession(sessions[0].id);
        }
    } catch (e) {
        console.error('Error loading sessions:', e);
    }
}

function renderSessions() {
    sessionsList.innerHTML = '';
    sessions.forEach(s => {
        const div = document.createElement('div');
        div.className = `session-item ${currentSession && currentSession.id === s.id ? 'active' : ''}`;
        div.dataset.id = s.id;

        const time = new Date(s.updated || s.created);
        const timeStr = time.toLocaleDateString('es', { day: '2-digit', month: 'short' });

        div.innerHTML = `
            <span class="session-name">${escapeHtml(s.name)}</span>
            <span class="session-time">${timeStr}</span>
            <div class="session-actions">
                <button class="btn-rename-session" title="Renombrar">
                    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>
                </button>
                <button class="btn-delete-session" title="Eliminar">
                    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 6h18M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
                </button>
            </div>
        `;

        div.addEventListener('click', (e) => {
            if (e.target.closest('.session-actions')) return;
            switchToSession(s.id);
        });

        const nameEl = div.querySelector('.session-name');
        nameEl.addEventListener('dblclick', (e) => {
            e.stopPropagation();
            startRename(s.id, nameEl);
        });

        div.querySelector('.btn-rename-session').addEventListener('click', (e) => {
            e.stopPropagation();
            startRename(s.id, nameEl);
        });

        div.querySelector('.btn-delete-session').addEventListener('click', (e) => {
            e.stopPropagation();
            showDeleteModal(s.id);
        });

        sessionsList.appendChild(div);
    });
}

async function switchToSession(sessionId) {
    if (currentSession && currentSession.id !== sessionId) {
        try { await fetch('/api/session/end', { method: 'POST' }); } catch (e) {}
    }
    try {
        const resp = await fetch(`/api/sessions/${sessionId}`);
        currentSession = await resp.json();
        currentSessionName.textContent = currentSession.name;
        renderSessions();
        renderMessages(currentSession.messages || []);
    } catch (e) {
        console.error('Error switching session:', e);
    }
}

async function createNewSession() {
    try {
        const resp = await fetch('/api/sessions', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({}) });
        const session = await resp.json();
        sessions.unshift(session);
        renderSessions();
        switchToSession(session.id);
    } catch (e) {
        console.error('Error creating session:', e);
    }
}

function startRename(sessionId, nameEl) {
    renamingSessionId = sessionId;
    const session = sessions.find(s => s.id === sessionId);
    const input = document.createElement('span');
    input.className = 'session-name editing';
    input.contentEditable = true;
    input.textContent = session.name;
    nameEl.replaceWith(input);
    input.focus();

    const range = document.createRange();
    range.selectNodeContents(input);
    const sel = window.getSelection();
    sel.removeAllRanges();
    sel.addRange(range);

    const finishRename = async () => {
        const newName = input.textContent.trim() || session.name;
        try {
            await fetch(`/api/sessions/${sessionId}/rename`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ name: newName }),
            });
            session.name = newName;
            if (currentSession && currentSession.id === sessionId) {
                currentSession.name = newName;
                currentSessionName.textContent = newName;
            }
        } catch (e) {
            console.error('Error renaming:', e);
        }
        renderSessions();
    };

    input.addEventListener('blur', finishRename);
    input.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') { e.preventDefault(); input.blur(); }
        if (e.key === 'Escape') { input.textContent = session.name; input.blur(); }
    });
}

function showDeleteModal(sessionId) {
    deletingSessionId = sessionId;
    document.getElementById('delete-modal').classList.add('active');
}

document.getElementById('btn-confirm-delete').addEventListener('click', async () => {
    if (!deletingSessionId) return;
    try {
        await fetch(`/api/sessions/${deletingSessionId}`, { method: 'DELETE' });
        sessions = sessions.filter(s => s.id !== deletingSessionId);
        if (currentSession && currentSession.id === deletingSessionId) {
            currentSession = null;
            currentSessionName.textContent = 'Sin sesion';
            chatMessages.innerHTML = '';
            if (sessions.length > 0) switchToSession(sessions[0].id);
        }
        renderSessions();
    } catch (e) {
        console.error('Error deleting:', e);
    }
    document.getElementById('delete-modal').classList.remove('active');
    deletingSessionId = null;
});

document.getElementById('btn-cancel-delete').addEventListener('click', () => {
    document.getElementById('delete-modal').classList.remove('active');
    deletingSessionId = null;
});

document.getElementById('btn-close-delete').addEventListener('click', () => {
    document.getElementById('delete-modal').classList.remove('active');
    deletingSessionId = null;
});

// --- MESSAGES ---
function renderMessages(messages) {
    chatMessages.innerHTML = '';
    if (messages.length === 0) {
        loadGreeting();
        return;
    }
    messages.forEach(m => addMessage(m.role, m.content, false));
}

function addMessage(role, content, animate = true) {
    if (role === 'user' && chatMessages.querySelector('.welcome-msg')) {
        chatMessages.innerHTML = '';
    }
    const div = document.createElement('div');
    div.className = `message ${role}`;
    if (!animate) div.style.animation = 'none';
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    contentDiv.textContent = content;
    div.appendChild(contentDiv);
    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
    return div;
}

function addTypingIndicator() {
    const div = document.createElement('div');
    div.className = 'message assistant';
    div.id = 'typing';
    div.innerHTML = '<div class="typing-indicator"><span></span><span></span><span></span></div>';
    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function removeTypingIndicator() {
    const t = document.getElementById('typing');
    if (t) t.remove();
}

// --- CHAT ---
async function sendMessage() {
    const message = userInput.value.trim();
    if (!message || isProcessing) return;

    if (!currentSession) {
        await createNewSession();
    }

    isProcessing = true;
    sendBtn.disabled = true;
    userInput.value = '';
    userInput.style.height = 'auto';

    addMessage('user', message);
    addTypingIndicator();

    try {
        const resp = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                message,
                backend: backendSelect.value,
                model: modelSelect.value,
                session_id: currentSession.id,
            }),
        });

        removeTypingIndicator();

        if (!resp.ok) {
            const err = await resp.json();
            addMessage('assistant', `Error: ${err.detail || 'No se pudo obtener respuesta'}`);
        } else {
            const data = await resp.json();
            addMessage('assistant', data.content);

            if (currentSession) {
                currentSession.messages = currentSession.messages || [];
                currentSession.messages.push({ role: 'user', content: message });
                currentSession.messages.push({ role: 'assistant', content: data.content });
            }

            loadMemory();
        }
    } catch (e) {
        removeTypingIndicator();
        addMessage('assistant', `Error de conexion: ${e.message}`);
    }

    isProcessing = false;
    sendBtn.disabled = false;
    userInput.focus();
}

// --- BACKEND/MODEL ---
function updateModelOptions() {
    const backend = backendSelect.value;
    const models = BACKEND_MODELS[backend] || [];
    modelSelect.innerHTML = '';
    models.forEach(m => {
        const opt = document.createElement('option');
        opt.value = m;
        opt.textContent = m.split(':')[0].replace(/-cloud$/, '');
        modelSelect.appendChild(opt);
    });
}

backendSelect.addEventListener('change', updateModelOptions);

async function checkHealth() {
    try {
        const resp = await fetch('/api/backends/health');
        const data = await resp.json();
        statusDot.className = data[backendSelect.value] ? 'status-dot online' : 'status-dot offline';
    } catch {
        statusDot.className = 'status-dot offline';
    }
}

// --- MEMORY ---
async function loadMemory() {
    try {
        const resp = await fetch('/api/memory');
        const data = await resp.json();
        renderMemory(data);
    } catch (e) {
        console.error('Error loading memory:', e);
    }
}

function renderMemory(data) {
    memoryList.innerHTML = '';

    const tabs = document.createElement('div');
    tabs.className = 'memory-tabs';
    tabs.innerHTML = `
        <button class="mem-tab ${memoryTab === 'all' ? 'active' : ''}" data-tab="all">Todo</button>
        <button class="mem-tab ${memoryTab === 'user' ? 'active' : ''}" data-tab="user">Usuario</button>
        <button class="mem-tab ${memoryTab === 'learning' ? 'active' : ''}" data-tab="learning">Aprendizaje</button>
        <button class="mem-tab ${memoryTab === 'episodes' ? 'active' : ''}" data-tab="episodes">Bitácora</button>
        <button class="mem-tab ${memoryTab === 'projects' ? 'active' : ''}" data-tab="projects">Proyectos</button>
    `;
    memoryList.appendChild(tabs);

    tabs.querySelectorAll('.mem-tab').forEach(tab => {
        tab.addEventListener('click', () => {
            memoryTab = tab.dataset.tab;
            renderMemory(data);
        });
    });

    const content = document.createElement('div');
    content.className = 'memory-content';

    const items = [];

    if (memoryTab === 'user' || memoryTab === 'all') {
        const userName = data.identity?.user_name || '';
        if (userName) {
            const profile = data.users?.[userName] || {};
            items.push({ category: 'user', index: 0, key: 'Nombre', value: userName, apiCategory: 'user', noDelete: true });
            if (profile.first_seen) {
                items.push({ category: 'user', index: 1, key: 'Primera vez', value: profile.first_seen.substring(0, 10), apiCategory: 'user', noDelete: true });
            }
            if (profile.session_count) {
                items.push({ category: 'user', index: 2, key: 'Sesiones', value: `${profile.session_count} sesiones`, apiCategory: 'user', noDelete: true });
            }
            if (profile.communication_style) {
                items.push({ category: 'user', index: 3, key: 'Estilo', value: profile.communication_style, apiCategory: 'user' });
            }
            if (profile.notes) {
                profile.notes.slice(-3).forEach((note, i) => {
                    items.push({ category: 'user', index: 10 + i, key: 'Nota', value: note.note || note, apiCategory: 'user' });
                });
            }
        }
    }

    if (memoryTab === 'learning' || memoryTab === 'all') {
        const learnings = (data.learning || []).slice(-8).reverse();
        learnings.forEach((item, i) => {
            items.push({ category: 'learning', index: i, key: item.category || 'general', value: item.observation || '', apiCategory: 'learning' });
        });
    }

    if (memoryTab === 'episodes' || memoryTab === 'all') {
        const episodes = (data.episodes || []).slice(-5).reverse();
        episodes.forEach((item, i) => {
            items.push({ category: 'episodes', index: i, key: item.timestamp?.substring(0, 10) || '?', value: item.summary || '', apiCategory: 'episode' });
        });
    }

    if (memoryTab === 'projects' || memoryTab === 'all') {
        const projects = (data.projects || []).slice(-5);
        projects.forEach((item, i) => {
            items.push({ category: 'projects', index: i, key: item.name || '', value: item.description || 'Sin descripción', apiCategory: 'project' });
        });
    }

    if (memoryTab === 'all') {
        const facts = (data.facts || []).slice(-5);
        facts.forEach((item, i) => {
            items.push({ category: 'facts', index: i, key: item.key || '', value: item.value || '', apiCategory: 'fact' });
        });
        const prefs = (data.preferences || []).slice(-5);
        prefs.forEach((item, i) => {
            items.push({ category: 'preferences', index: i, key: item.key || '', value: item.value || '', apiCategory: 'preference' });
        });
    }

    if (items.length === 0) {
        const userName = data.identity?.user_name;
        if (!userName) {
            content.innerHTML = '<div class="memory-empty">Dime tu nombre para empezar a conocerte.</div>';
        } else {
            content.innerHTML = '<div class="memory-empty">Sin registros aún. Chatea conmigo para que aprenda.</div>';
        }
        memoryList.appendChild(content);
        return;
    }

    const catColors = {
        user: '#05d9e8', episodes: '#05d9e8', projects: '#f5f532', learning: '#01ff70',
        facts: '#ff2a6d', preferences: '#d300c5', skills: '#ff6b35', daily_log: '#7a7a9a'
    };

    items.forEach(item => {
        const div = document.createElement('div');
        div.className = 'memory-item';
        const color = catColors[item.category] || '#7a7a9a';
        const deleteBtn = item.noDelete ? '' : `
            <button class="mem-delete" data-cat="${item.apiCategory}" data-idx="${item.index}" title="Eliminar">
                <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 6L6 18M6 6l12 12"/></svg>
            </button>`;
        div.innerHTML = `
            <span class="mem-key" style="color:${color}">${escapeHtml(item.key.substring(0, 18))}</span>
            <span class="mem-value">${escapeHtml(item.value.substring(0, 60))}</span>
            ${deleteBtn}
        `;
        content.appendChild(div);
    });

    memoryList.appendChild(content);

    content.querySelectorAll('.mem-delete').forEach(btn => {
        btn.addEventListener('click', async () => {
            const cat = btn.dataset.cat;
            const idx = btn.dataset.idx;
            try {
                await fetch(`/api/memory/${cat}/${idx}`, { method: 'DELETE' });
                loadMemory();
            } catch (e) {
                console.error('Error deleting memory:', e);
            }
        });
    });
}

btnAddMemory.addEventListener('click', async () => {
    const key = memoryKey.value.trim();
    const value = memoryValue.value.trim();
    if (!key || !value) return;
    try {
        await fetch('/api/memory', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ category: 'fact', key, value }),
        });
        memoryKey.value = '';
        memoryValue.value = '';
        loadMemory();
    } catch (e) {
        console.error('Error adding memory:', e);
    }
});

// --- SETTINGS ---
async function loadPersonality() {
    try {
        const resp = await fetch('/api/personality');
        const data = await resp.json();
        document.getElementById('cfg-name').value = data.name || '';
        document.getElementById('cfg-profession').value = data.profession || '';
        document.getElementById('cfg-backstory').value = data.backstory || '';
        document.getElementById('cfg-tone').value = data.tone || '';
        document.getElementById('cfg-traits').value = (data.traits || []).join(', ');
        document.getElementById('cfg-values').value = (data.values || []).join(', ');
    } catch (e) {
        console.error('Error loading personality:', e);
    }
}

btnSettings.addEventListener('click', () => {
    document.getElementById('settings-modal').classList.add('active');
});

document.getElementById('btn-close-settings').addEventListener('click', () => {
    document.getElementById('settings-modal').classList.remove('active');
});

document.getElementById('btn-save-config').addEventListener('click', async () => {
    const updates = {
        name: document.getElementById('cfg-name').value,
        profession: document.getElementById('cfg-profession').value,
        backstory: document.getElementById('cfg-backstory').value,
        tone: document.getElementById('cfg-tone').value,
        traits: document.getElementById('cfg-traits').value.split(',').map(s => s.trim()).filter(Boolean),
        values: document.getElementById('cfg-values').value.split(',').map(s => s.trim()).filter(Boolean),
    };

    for (const [key, value] of Object.entries(updates)) {
        await fetch('/api/personality', {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ key, value: Array.isArray(value) ? value.join(', ') : value }),
        });
    }

    document.getElementById('settings-modal').classList.remove('active');
});

// --- RENAME MODAL ---
btnEditName.addEventListener('click', () => {
    if (!currentSession) return;
    document.getElementById('rename-input').value = currentSession.name;
    document.getElementById('rename-modal').classList.add('active');
    document.getElementById('rename-input').focus();
});

document.getElementById('btn-close-rename').addEventListener('click', () => {
    document.getElementById('rename-modal').classList.remove('active');
});

document.getElementById('btn-confirm-rename').addEventListener('click', async () => {
    const newName = document.getElementById('rename-input').value.trim();
    if (!newName || !currentSession) return;
    try {
        await fetch(`/api/sessions/${currentSession.id}/rename`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name: newName }),
        });
        currentSession.name = newName;
        currentSessionName.textContent = newName;
        const s = sessions.find(s => s.id === currentSession.id);
        if (s) s.name = newName;
        renderSessions();
    } catch (e) {
        console.error('Error renaming:', e);
    }
    document.getElementById('rename-modal').classList.remove('active');
});

document.getElementById('rename-input').addEventListener('keydown', (e) => {
    if (e.key === 'Enter') document.getElementById('btn-confirm-rename').click();
});

// --- RESIZERS ---
function setupResizers() {
    const resizerLeft = document.getElementById('resizer-left');
    const resizerRight = document.getElementById('resizer-right');
    const sidebarLeft = document.getElementById('sidebar-left');
    const sidebarRight = document.getElementById('sidebar-right');

    let isResizing = false;
    let currentResizer = null;
    let startX = 0;
    let startWidth = 0;

    function onMouseDown(e, resizer, sidebar, isLeft) {
        isResizing = true;
        currentResizer = resizer;
        startX = e.clientX;
        startWidth = sidebar.offsetWidth;
        resizer.classList.add('active');
        document.body.style.cursor = 'col-resize';
        document.body.style.userSelect = 'none';

        function onMouseMove(e) {
            if (!isResizing) return;
            const dx = e.clientX - startX;
            let newWidth;
            if (isLeft) {
                newWidth = startWidth + dx;
            } else {
                newWidth = startWidth - dx;
            }
            newWidth = Math.max(200, Math.min(500, newWidth));
            sidebar.style.width = newWidth + 'px';
        }

        function onMouseUp() {
            isResizing = false;
            currentResizer.classList.remove('active');
            document.body.style.cursor = '';
            document.body.style.userSelect = '';
            document.removeEventListener('mousemove', onMouseMove);
            document.removeEventListener('mouseup', onMouseUp);
        }

        document.addEventListener('mousemove', onMouseMove);
        document.addEventListener('mouseup', onMouseUp);
    }

    resizerLeft.addEventListener('mousedown', (e) => onMouseDown(e, resizerLeft, sidebarLeft, true));
    resizerRight.addEventListener('mousedown', (e) => onMouseDown(e, resizerRight, sidebarRight, false));
}

// --- INPUT ---
sendBtn.addEventListener('click', sendMessage);
userInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMessage(); }
});
userInput.addEventListener('input', () => {
    userInput.style.height = 'auto';
    userInput.style.height = Math.min(userInput.scrollHeight, 150) + 'px';
});

btnNewChat.addEventListener('click', createNewSession);

// --- UTILS ---
function escapeHtml(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

// --- START ---
init();
setInterval(checkHealth, 30000);
