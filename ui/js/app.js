// Violeta Frontend — App principal
// Panel derecho con 9 categorías de memoria, editables, con personalidad evolutiva.

const chatMessages = document.getElementById('chat-messages');
const userInput = document.getElementById('user-input');
const sendBtn = document.getElementById('send-btn');
const backendSelect = document.getElementById('backend-select');
const modelSelect = document.getElementById('model-select');
const agentBackendSelect = document.getElementById('agent-backend-select');
const agentModelSelect = document.getElementById('agent-model-select');
const statusDot = document.getElementById('status-dot');
const sessionsList = document.getElementById('sessions-list');
const btnNewChat = document.getElementById('btn-new-chat');
const btnEditName = document.getElementById('btn-edit-name');
const currentSessionName = document.getElementById('current-session-name');
const memoryList = document.getElementById('memory-list');
const btnSettings = document.getElementById('btn-settings');

let currentSession = null;
let sessions = [];
let isProcessing = false;
// Visible para la burbuja de pensamientos: interrumpirla con una nota suya
// mientras escribe la respuesta es competir consigo misma.
Object.defineProperty(window, 'isProcessing', { get: () => isProcessing });

// EL BOTON DE ENVIAR SE CONVIERTE EN EL DE PARAR.
//
// Alfa, 10 de septiembre: «un boton de STOP para cuando ya le he dicho que
// hacer y esta procesando, y quizas hay veces que como humanos se nos olvido
// escribir algo».
//
// Un boton nuevo al lado seria un cuarto boton en una barra que acabamos de
// ordenar, y ademas estaria apagado el 95% del tiempo. Transformar el de
// enviar es lo que hace todo el mundo y funciona por un motivo: mientras algo
// corre, enviar NO se puede hacer —ya hay un `if (isProcessing) return`— asi
// que el sitio esta libre.
function modoParar(si) {
    const b = document.getElementById('send-btn');
    if (!b) return;
    b.classList.toggle('parando', !!si);
    b.title = si ? 'Parar lo que esta haciendo  ·  Esc' : 'Enviar  ·  Enter';
    b.setAttribute('aria-label', si ? 'Parar' : 'Enviar');
    b.innerHTML = si
        ? '<svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">'
          + '<rect x="6" y="6" width="12" height="12" rx="2"/></svg>'
        : '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor"'
          + ' stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
          + '<path d="M22 2L11 13M22 2L15 22L11 13M22 2L2 9L11 13"/></svg>';
}

async function pedirParar() {
    // El avatar lo dice. Antes seguia «pensando» despues de que Alfa parara,
    // que es contarle una cosa distinta de la que pasó.
    if (typeof avatarSet === 'function') avatarSet('parada', 2200);
    // El navegador dejando de escuchar NO es parar: el modelo sigue
    // generando y el agente sigue escribiendo en el disco. La bandera vive en
    // el servidor y la miran los dos bucles.
    try {
        await fetch('/api/parar', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ cual: '' }),
        });
    } catch (e) { /* si no llega, el boton ya volvio a su sitio */ }
}
let renamingSessionId = null;
let deletingSessionId = null;
let memoryTab = 'all';
// Repinta la pildora de modelos de la barra. La define el bloque cerebros()
// mas abajo; declarada aqui para no depender del orden de ejecucion.
let refrescarCerebros = () => {};

let memoryData = {};
let agentMemoryData = {};

// VACIAS LAS TRES. Los modelos los sabe Ollama, no este archivo.
//
// Aqui habia doce nombres de modelos de nube escritos a mano, y
// `fetchBackendModels()` solo los pisa `if (models.length > 0)`. Como el
// backend de nube devolvia [] --iba a api.ollama.com sin llave-- esta lista no
// se pisaba NUNCA. Para octubre de 2026, siete de esos doce modelos ya no
// existian: elegir uno era elegir un 410. El Ollama de Alfa sirve 30.
//
// Un nombre escrito aqui es una foto de un dia que envejece sin que nadie se
// entere. Si manana vuelve a verse el selector vacio, el fallo esta en quien
// lista los modelos, no aqui.
let BACKEND_MODELS = {
    ollama_local: [],
    ollama_cloud: [],
    llamacpp: [],
    anthropic: [],
};

// Los modelos que se pueden ELEGIR aunque su motor este apagado, con el
// estado de cada uno. {alias: {motor, nombre, encendido, aviso}}
let MODELOS_ESTADO = {};

// Como se ENSEÑA cada motor. Esto es un diccionario de nombres bonitos, NO la
// lista de los que hay: `ollama_local` en un desplegable es feo y nada mas.
// Quien existe lo decide el servidor, y un motor que no este aqui aparece
// igual, con su clave por nombre. Esa es toda la diferencia entre traducir y
// decidir, y confundirlas nos costo once veces la misma pieza.
const NOMBRE_MOTOR = {
    ollama_local: 'Ollama Local',
    ollama_cloud: 'Ollama Cloud',
    llamacpp: 'llama.cpp',
    anthropic: 'Anthropic · Claude',
};

// LOS MOTORES SALEN DEL SERVIDOR. Estaban escritos a mano en index.html, en
// dos `<select>` con tres `<option>` fijos, asi que el 13 de octubre de 2026
// registre el motor de Anthropic, las pruebas pasaron, el endpoint lo devolvia
// --y Alfa abrio el selector y seguia viendo tres--.
//
// Es el mismo fallo que la lista de modelos de nube de este mismo archivo,
// arreglado el dia ANTES, un piso mas abajo. Se corrigio el nivel de los
// modelos y nadie miro el de encima.
function pintarMotores(backends) {
    const nombres = Object.keys(backends || {});
    if (!nombres.length) return;      // sin datos, se deja lo que hubiera
    for (const sel of [backendSelect, agentBackendSelect]) {
        if (!sel) continue;
        const elegido = sel.value;
        sel.innerHTML = '';
        nombres.forEach((clave) => {
            const opt = document.createElement('option');
            opt.value = clave;
            opt.textContent = NOMBRE_MOTOR[clave] || clave;
            sel.appendChild(opt);
        });
        if (elegido && nombres.includes(elegido)) sel.value = elegido;
    }
}

async function fetchBackendModels() {
    try {
        const resp = await fetch('/api/backends/models');
        const data = await resp.json();
        // Primero los motores: si el desplegable no tiene la opcion, elegir su
        // modelo no sirve de nada.
        pintarMotores(data);
        for (const [key, models] of Object.entries(data)) {
            if (models && models.length > 0) {
                BACKEND_MODELS[key] = models;
            }
        }
    } catch (e) {
        console.error('fetchBackendModels', e);
    }
    await refrescarEstadoModelos();
}

// Para que al pegar la llave de Anthropic en Config aparezcan sus modelos sin
// recargar la pagina. Ver ui/js/telegram.js.
window.refrescarModelos = fetchBackendModels;

async function refrescarEstadoModelos() {
    try {
        MODELOS_ESTADO = await (await fetch('/api/modelos/estado')).json();
    } catch (e) { MODELOS_ESTADO = {}; return; }
    // Repintar los dos desplegables sin perder lo elegido.
    try {
        updateModelOptions(modelSelect.value);
        updateAgentModelOptions(agentModelSelect.value);
    } catch (e) {}
}

// Elegir un modelo cuyo motor esta apagado no es un error: es una eleccion
// que necesita un arranque. Antes ese modelo ni siquiera salia en la lista,
// asi que Alfa no podia volver a ponerlo sin tocar archivos.
//
// Con llama.cpp en modo router hay TRES estados y solo uno pide permiso:
//   apagado    no hay servidor -> hay que arrancarlo, y eso se pregunta
//   disponible el servidor lo sirve; se carga solo en el primer mensaje
//   cargado    esta dentro ahora mismo
async function arrancarSiHaceFalta(modelo) {
    const info = MODELOS_ESTADO[modelo];
    if (!info || info.estado !== 'apagado') return;
    const texto = info.aviso
        ? `${info.nombre} esta apagado. ${info.aviso}

¿Lo arranco?`
        : `${info.nombre} esta apagado. ¿Lo arranco?`;
    if (!confirm(texto)) return;
    try {
        const r = await (await fetch(`/api/motores/${info.motor}/arrancar`,
                                     { method: 'POST' })).json();
        if (window.Avisos) {
            Avisos.poner(r.mensaje || r.error || 'Arrancando…',
                         r.success ? 'violeta' : 'error', info.nombre,
                         `motor-${info.motor}`);
        }
        // El motor tarda en abrir el puerto. Sin esto, el desplegable seguia
        // diciendo "apagado" hasta que Alfa recargara la pagina.
        if (r.success) setTimeout(refrescarEstadoModelos, 4000);
    } catch (e) { console.error('arrancar', e); }
}

// Categorías disponibles con su configuración
const MEMORY_CATEGORIES = {
    user: { label: 'Usuario', apiDelete: null, color: '#05d9e8', icon: '👤' },
    agent_memory: { label: 'Agente', apiDelete: null, color: '#05d9e8', icon: '🤖' },
    projects: { label: 'Proyectos', apiDelete: 'project', apiEdit: 'project', color: '#f5f532', icon: '📁' },
    learning: { label: 'Aprendizaje', apiDelete: 'learning', apiEdit: 'learning', color: '#01ff70', icon: '🧠' },
    episodes: { label: 'Episodios', apiDelete: 'episode', apiEdit: 'episode', color: '#05d9e8', icon: '📔' },
    facts: { label: 'Hechos', apiDelete: 'fact', apiEdit: 'fact', color: '#ff2a6d', icon: '📌' },
    preferences: { label: 'Preferencias', apiDelete: 'preference', apiEdit: 'preference', color: '#d300c5', icon: '⚙️' },
    skills: { label: 'Habilidades', apiDelete: 'skill', apiEdit: 'skill', color: '#ff6b35', icon: '🎯' },
    daily_log: { label: 'Bitácora', apiDelete: 'daily_log', apiEdit: 'daily_log', color: '#7a7a9a', icon: '🗓️' },
    personality_evolution: { label: 'Personalidad', apiDelete: 'personality_evolution', apiEdit: 'personality_evolution', color: '#ff79c6', icon: '✨' },
};

// --- INIT ---
async function init() {
    // Se pregunta el nombre si el SERVIDOR no lo sabe (instalacion nueva) o
    // si ESTE NAVEGADOR no lo sabe. Lo segundo es lo del 3-dic-2026: el ASUS
    // de su hija entra a una Violeta que ya conocia a Alfa, asi que el
    // servidor no necesitaba nada y a ella no se le habria preguntado nunca
    // --y habria quedado etiquetada como el--.
    const needsName = await checkUserSetup();
    const sinNombreAqui = !(window.VioletaQuien && window.VioletaQuien.soy());
    if (needsName || sinNombreAqui) showNameModal();
    // La barra, PRIMERO. /api/model-selections es instantaneo; en cambio
    // /api/backends/models le pregunta a Ollama cloud y a un llama.cpp que
    // suele estar apagado, y tarda cinco segundos. La pildora iba detras de
    // eso: durante cinco segundos ponia "— · —" y parecia que no habia ningun
    // modelo elegido. El desplegable se pinta con lo guardado aunque la lista
    // completa no haya llegado.
    await loadModelSelections();
    await loadSessions();
    await loadMemory();
    await loadPersonality();
    await loadGreeting();
    // Y ahora lo lento, que solo añade opciones a listas que ya son correctas.
    await fetchBackendModels();
    await syncBackendAndModel();
    await loadModelSelections();
    checkHealth();
    setupResizers();
}

// Cargar selecciones de modelo guardadas
async function loadModelSelections() {
    try {
        const resp = await fetch('/api/model-selections');
        const data = await resp.json();
        if (data.chat_backend) backendSelect.value = data.chat_backend;
        if (data.chat_model) updateModelOptions(data.chat_model);
        if (data.agent_backend) agentBackendSelect.value = data.agent_backend;
        if (data.agent_model) updateAgentModelOptions(data.agent_model);
        // La pildora de arriba se pintaba ANTES de esto y no se volvia a
        // pintar: por eso salia vacia hasta que abrias el selector.
        refrescarCerebros();
    } catch (e) {
        // Primera vez, usar valores por defecto
    }
}

// Guardar selecciones de modelo
async function saveModelSelections() {
    try {
        await fetch('/api/model-selections', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                chat_backend: backendSelect.value,
                chat_model: modelSelect.value,
                agent_backend: agentBackendSelect.value,
                agent_model: agentModelSelect.value,
            }),
        });
    } catch (e) { console.error('saveModelSelections', e); }
}

// Sincroniza los selectores con el backend activo real (el servidor es la verdad).
async function syncBackendAndModel() {
    try {
        const resp = await fetch('/api/backends');
        const backends = await resp.json();
        const active = backends.find(b => b.active) || backends[0];
        if (!active) {
            updateModelOptions();
            updateAgentModelOptions();
            return;
        }
        backendSelect.value = active.name;
        updateModelOptions();
        // Seleccionar el modelo activo del backend (o el modelo guardado en el backend)
        if (active.model) {
            const exists = Array.from(modelSelect.options).some(o => o.value === active.model);
            if (exists) {
                modelSelect.value = active.model;
            } else if (BACKEND_MODELS[active.name]?.length > 0) {
                // Si el modelo activo no esta en la lista visible, usar el primero disponible
                modelSelect.value = BACKEND_MODELS[active.name][0];
                await fetch('/api/backends/select', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ backend: active.name, model: modelSelect.value }),
                });
            }
        }
        // Configurar selector de agente por defecto
        updateAgentModelOptions();
    } catch (e) {
        console.error('syncBackendAndModel', e);
        updateModelOptions();
        updateAgentModelOptions();
    }
}

async function checkUserSetup() {
    try {
        const resp = await fetch('/api/user/setup');
        const data = await resp.json();
        return data.needs_name;
    } catch (e) { return false; }
}

function showNameModal() {
    document.getElementById('name-modal').classList.add('active');
    document.getElementById('name-input').focus();
}

document.getElementById('btn-confirm-name').addEventListener('click', async () => {
    const name = document.getElementById('name-input').value.trim();
    if (!name) return;
    // ANTES del fetch: el envoltorio de quien.js lee esto para poner la
    // cabecera, asi que si se guardara despues, la primera peticion --y la
    // sesion que se cree con ella-- saldria sin dueno.
    if (window.VioletaQuien) window.VioletaQuien.meLlamo(name);
    try {
        await fetch('/api/user/setup', {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name }),
        });
        document.getElementById('name-modal').classList.remove('active');
        await loadGreeting();
        await loadMemory();
    } catch (e) { console.error(e); }
});

document.getElementById('name-input').addEventListener('keydown', (e) => {
    if (e.key === 'Enter') document.getElementById('btn-confirm-name').click();
});

async function loadGreeting() {
    try {
        const resp = await fetch('/api/greeting');
        const data = await resp.json();
        if (data.content) {
            chatMessages.innerHTML = '';
            addMessage('assistant', data.content, false);
        }
    } catch (e) { console.error(e); }
}

// --- SESSIONS ---
async function loadSessions() {
    try {
        const resp = await fetch('/api/sessions');
        sessions = await resp.json();
        renderSessions();
        if (sessions.length > 0 && !currentSession) switchToSession(sessions[0].id);
    } catch (e) { console.error(e); }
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
            </div>`;
        div.addEventListener('click', (e) => { if (!e.target.closest('.session-actions')) switchToSession(s.id); });
        const nameEl = div.querySelector('.session-name');
        nameEl.addEventListener('dblclick', (e) => { e.stopPropagation(); startRename(s.id, nameEl); });
        div.querySelector('.btn-rename-session').addEventListener('click', (e) => { e.stopPropagation(); startRename(s.id, nameEl); });
        div.querySelector('.btn-delete-session').addEventListener('click', (e) => { e.stopPropagation(); showDeleteModal(s.id); });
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
    } catch (e) { console.error(e); }
}

async function createNewSession() {
    try {
        const resp = await fetch('/api/sessions', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({}) });
        const session = await resp.json();
        sessions.unshift(session);
        renderSessions();
        switchToSession(session.id);
    } catch (e) { console.error(e); }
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
                method: 'PUT', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ name: newName }),
            });
            session.name = newName;
            if (currentSession && currentSession.id === sessionId) {
                currentSession.name = newName;
                currentSessionName.textContent = newName;
            }
        } catch (e) { console.error(e); }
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
    } catch (e) { console.error(e); }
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
    if (messages.length === 0) { loadGreeting(); return; }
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
    // Lo que escribe Violeta se compone; lo que escribe Alfa va tal cual.
    // Un mensaje suyo con asteriscos es un mensaje con asteriscos, no negrita.
    if (role === 'assistant' && typeof MD !== 'undefined') {
        contentDiv.innerHTML = MD.render(content);
        // Los botones de copiar. Se le pasa el markdown ORIGINAL: copiar lo
        // que se ve pierde las barras de las tablas. Ver ui/js/copiar.js.
        if (window.Copiar) Copiar.marcar(contentDiv, content);
        // Este es el camino del historial: al recargar la conversacion, la
        // parada se ve igual que cuando ocurrio.
        if (typeof marcarParada === 'function') marcarParada(contentDiv);
    } else {
        contentDiv.textContent = content;
    }
    div.appendChild(contentDiv);

    // EL LAPIZ, solo en los mensajes de Alfa.
    //
    // Alfa, 10 de septiembre: «para no tener que volver a escribir todo
    // deberia haber un boton al lado del prompt ya enviado donde pueda
    // devolverlo al promptiador para editarlo».
    //
    // Va junto con el STOP y no es casualidad: el caso real es que para
    // porque se le olvido algo, y ahora mismo eso significa volver a escribir
    // cuatrocientas palabras.
    if (role === 'user') {
        const lapiz = document.createElement('button');
        lapiz.className = 'msg-editar';
        lapiz.type = 'button';
        lapiz.title = 'Devolverlo al promptiador para editarlo y reenviarlo';
        lapiz.setAttribute('aria-label', 'Editar y reenviar');
        lapiz.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor"'
            + ' stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
            + '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/></svg>';
        lapiz.addEventListener('click', function () { editarYReenviar(div, content); });
        div.appendChild(lapiz);
    }

    chatMessages.appendChild(div);
    // Si es de Alfa, SIEMPRE abajo: acaba de darle a enviar y quiere ver su
    // mensaje. Si es de Violeta, solo si ya estabas abajo.
    //
    // Esto faltaba. La proteccion de «no arrastrarte mientras lees» se puso en
    // el tecleo en vivo y aqui se quedo un `scrollTop = scrollHeight` a pelo,
    // asi que cada mensaje ENTERO —los del agente, los de recargar la
    // conversacion— seguia devolviendo a Alfa al final. Medido: subir arriba,
    // llegar un mensaje, y el scroll saltaba 2.982px.
    irAbajo(chatMessages, role === 'user');
    return div;
}

// Devolver un mensaje al promptiador, con lo que llevaba adjunto.
//
// SE BORRA LO DE DESPUES, y eso es una decision, no un efecto secundario. Si
// se quedara la respuesta vieja debajo, la conversacion contaria dos veces la
// misma pregunta con dos respuestas distintas, y eso es exactamente lo que se
// le vuelve a inyectar al modelo como historial en la vuelta siguiente. Es lo
// que hace Claude Code y por eso lo hace.
function editarYReenviar(div, texto) {
    if (isProcessing) { pedirParar(); }

    userInput.value = texto;
    userInput.focus();
    // El cursor al final, que es donde va a escribir lo que se le olvido.
    try { userInput.setSelectionRange(texto.length, texto.length); } catch (e) {}
    userInput.dispatchEvent(new Event('input'));

    // Los adjuntos que llevaba, ya leidos: no hay que volver a elegirlos del
    // disco. El objeto File se perdio al mandarlo, pero el contenido no.
    if (div.__adjuntos && window.reponerAdjuntos) {
        window.reponerAdjuntos(div.__adjuntos);
    }

    // Fuera este mensaje y todo lo que vino despues.
    let n = div.nextElementSibling;
    while (n) { const sig = n.nextElementSibling; n.remove(); n = sig; }
    div.remove();

    if (window.Avisos) {
        Avisos.poner('Lo tienes otra vez en el cuadro de escribir. Añade lo que '
                     + 'falte y vuelve a enviarlo.', 'violeta', 'Editar', 'editar');
    }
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
    // PROCESANDO = el boton es el de parar. Aqui y no en un escucha aparte:
    // probandolo salio que un escucha en captura sobre el mismo boton compite
    // con el de enviar y no se dispara. Este `return` ya existia y es el
    // camino por el que pasa el clic de verdad.
    if (isProcessing) { pedirParar(); return; }
    if (!message) return;
    if (!currentSession) await createNewSession();

    isProcessing = true;
    modoParar(true);
    // NO SE DESHABILITA, y ese era el fallo entero del boton de parar: un
    // boton deshabilitado NO emite clics, asi que la guarda de arriba
    // —«si esta procesando, para»— no podia ejecutarse nunca. Media hora
    // buscandolo en el servidor cuando estaba en esta linea.
    // El doble envio ya lo impide esa misma guarda; lo unico que hacia el
    // `disabled` era apagar el boton, y ahora lo que hace falta es lo
    // contrario: que se vea encendido y en naranja, porque ES pulsable.
    userInput.value = '';
    userInput.style.height = 'auto';

    addMessage('user', message);
    addTypingIndicator();
    avatarSet('pensando');
    // El reloj de la barra de indicadores arranca AQUI, en el sitio donde
    // pasa, no adivinandolo del estado del avatar. Ver ui/js/indicadores.js.
    if (window.Indicadores) Indicadores.empezar();
    // El cronometro de ESTA respuesta. La barra lleva un reloj en vivo, pero
    // se reinicia con la siguiente; esto se queda escrito debajo de la
    // burbuja, que es lo que permite comparar la de ahora con la de ayer.
    const arrancoTurno = Date.now();
    if (window.Tablero) Tablero.fase('esperando');

    try {
        // Se pide por streaming: el texto se escribe delante de Alfa en vez de
        // aparecer entero cuando el modelo termina, que con 60-140s de espera
        // era insoportable.
        // Los archivos puestos en la barra, leídos justo antes de mandar.
        // El recorte a lo que quepa lo hace el servidor: es el único que sabe
        // qué modelo hay y cuánta ventana tiene.
        const adjuntos = window.leerAdjuntos ? await window.leerAdjuntos() : null;
        // SE CUELGA DEL MENSAJE QUE YA ESTA PINTADO, no de una variable que
        // `addMessage` recogeria: los archivos se leen DESPUES de pintar la
        // burbuja (la lectura es asincrona), asi que cuando se pinto todavia
        // no habia nada que colgar. Probandolo salio que el lapiz devolvia el
        // texto y perdia los adjuntos.
        if (adjuntos && adjuntos.length) {
            const suyos = chatMessages.querySelectorAll('.message.user');
            const mio = suyos[suyos.length - 1];
            if (mio) mio.__adjuntos = adjuntos;
        }

        let data = await chatStream({
            message,
            backend: backendSelect.value,
            model: modelSelect.value,
            agent_backend: agentBackendSelect.value,
            agent_model: agentModelSelect.value,
            session_id: currentSession.id,
            adjuntos,
        });
        removeTypingIndicator();
        // Se vacían al llegar la respuesta, no al mandar: si falla, siguen
        // puestos y no hay que volver a elegirlos.
        if (adjuntos && data && !data.error && window.limpiarAdjuntos) {
            window.limpiarAdjuntos();
        }
        if (!data || data.error) {
            addMessage('assistant', `Error: ${data?.error || 'No se pudo obtener respuesta'}`);
            avatarSet('error', 3000);
        } else {
            let yaEscrito = true;   // el texto ya salió por el stream

            // Si el agente pausa pidiendo confirmación, mostrar preview y pedir OK
            if (data.agent_status === 'needs_confirm' && data.agent_pending_step) {
                addMessage('assistant', data.content);

                // Mostrar preview del paso pendiente
                const step = data.agent_pending_step;
                showChatPreview(step);

                // Pedir confirmación
                const confirmed = await chatConfirm('¿Apruebas esta acción?');

                if (confirmed) {
                    avatarSet('pensando');
                    addTypingIndicator();
                    data = await chatStream({
                        message,
                        backend: backendSelect.value,
                        model: modelSelect.value,
                        agent_backend: agentBackendSelect.value,
                        agent_model: agentModelSelect.value,
                        session_id: currentSession.id,
                        auto_confirm: true,
                        history: data.agent_history,
                        approved_step: step,
                    });
                    removeTypingIndicator();
                } else {
                    addMessage('assistant', 'Acción cancelada.');
                    isProcessing = false;
                    if (window.Indicadores) Indicadores.terminar();
                    if (window.Tablero) Tablero.fase(null);
                    modoParar(false);
                    sendBtn.disabled = false;
                    userInput.focus();
                    avatarSet('reposo');
                    return;
                }
            }

            // Notas de memoria: se añaden al mensaje que ya se escribió en vivo.
            let extra = '';
            if (data.memory_actions_count > 0) {
                const actionWords = data.memory_actions
                    .map(a => a.replace('[memoria] ', ''))
                    .filter(Boolean);
                if (actionWords.length > 0) extra = `\n\n💾 ${actionWords.join(' · ')}`;
            }
            if (yaEscrito && burbujaViva) {
                // El texto ya salió letra a letra: solo se remata, con la
                // versión limpia que devuelve el servidor.
                cerrarBurbuja(extra, data.content);
            } else {
                addMessage('assistant', (data.content || '') + extra);
            }
            // Mostrar qué backend/modelo respondió
            const modelInfo = data.active_model
                ? ` <span class="model-badge">${data.active_backend}/${data.active_model.split(':')[0]}</span>`
                : '';
            const lastMsg = chatMessages.querySelector('.message.assistant:last-child .message-content');
            if (lastMsg && modelInfo) lastMsg.insertAdjacentHTML('beforeend', modelInfo);
            // Si el agente ejecutó pasos, mostrar qué modelo planificó
            if (data.agent_model_used && data.agent_status && lastMsg) {
                lastMsg.insertAdjacentHTML('beforeend',
                    `<span class="model-badge model-badge-agent">agente: ${data.agent_model_used.split(':')[0]}</span>`);
            }
            // Mostrar aviso de fallback si hubo degradación
            if (data.fallback_notice && lastMsg) {
                lastMsg.insertAdjacentHTML('beforeend',
                    `<div class="fallback-notice">⚠️ ${data.fallback_notice}</div>`);
                avatarSet('error', 3000);
            } else {
                avatarSet('hablando', 2500);
            }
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
        avatarSet('error', 3000);
    }
    isProcessing = false;
    modoParar(false);
    sendBtn.disabled = false;
    userInput.focus();
    if (window.Indicadores) Indicadores.terminar();
    sellarTiempo(arrancoTurno);
    if (window.Tablero) Tablero.fase(null);
    // Y que los pensamientos miren: al acabar una vuelta es cuando mas
    // probable es que haya algo nuevo que decir.
    if (window.Pensamientos) setTimeout(Pensamientos.mirar, 1500);
}

// Muestra preview del paso pendiente en el chat
function showChatPreview(step) {
    const a = step.args || {};
    let html = '';
    if (step.action === 'fs_write') {
        const lines = String(a.content ?? '').split('\n');
        const shown = lines.slice(0, 10).join('\n');
        const more = lines.length > 10 ? `\n… (+${lines.length - 10} líneas)` : '';
        html = `<div class="chat-preview"><strong>Escribirá en ${escapeHtml(a.path || '?')}:</strong><pre>${escapeHtml(shown + more)}</pre></div>`;
    } else if (step.action === 'fs_edit') {
        html = `<div class="chat-preview"><strong>En ${escapeHtml(a.path || '?')} reemplazará:</strong><pre class="old">- ${escapeHtml(String(a.old_text ?? ''))}</pre><pre class="new">+ ${escapeHtml(String(a.new_text ?? ''))}</pre></div>`;
    } else if (step.action === 'shell_run') {
        html = `<div class="chat-preview"><strong>Ejecutará:</strong><pre>${escapeHtml(String(a.command ?? ''))}</pre></div>`;
    } else if (step.action === 'fs_mkdir') {
        html = `<div class="chat-preview"><strong>Creará carpeta:</strong> ${escapeHtml(a.path || '?')}</div>`;
    } else if (step.action === 'fs_delete') {
        html = `<div class="chat-preview chat-preview-danger"><strong>BORRARÁ (irreversible):</strong> ${escapeHtml(a.path || '?')}</div>`;
    } else {
        html = `<div class="chat-preview"><strong>${escapeHtml(step.action)}:</strong> ${escapeHtml(JSON.stringify(a))}</div>`;
    }
    addMessage('assistant', html, true);
}

// Confirmación en el chat (estilo modal)
function chatConfirm(message) {
    return new Promise((resolve) => {
        const bar = document.createElement('div');
        bar.className = 'chat-confirm-bar';
        bar.innerHTML = `
            <span>⚠ ${message}</span>
            <button class="chat-confirm-yes">SÍ, APROBAR</button>
            <button class="chat-confirm-no">CANCELAR</button>
        `;
        chatMessages.appendChild(bar);
        chatMessages.scrollTop = chatMessages.scrollHeight;
        const yes = bar.querySelector('.chat-confirm-yes');
        const no = bar.querySelector('.chat-confirm-no');
        const done = (v) => { bar.remove(); resolve(v); };
        yes.onclick = () => done(true);
        no.onclick = () => done(false);
    });
}

// --- BACKEND/MODEL ---
// Rellena un desplegable de modelos. `elegido` es el que hay guardado: si el
// motor esta apagado no aparece en la lista que devuelve el servidor, y sin
// esto el desplegable sale VACIO —que es lo que le pasaba a Alfa con el modelo
// del agente cuando llama.cpp no estaba levantado—.
function pintarModelos(select, backend, elegido) {
    const models = (BACKEND_MODELS[backend] || []).slice();
    if (elegido && !models.includes(elegido)) models.unshift(elegido);
    select.innerHTML = '';
    models.forEach(m => {
        const opt = document.createElement('option');
        opt.value = m;
        // Las dos familias que corren fuera de esta maquina. Un
        // `claude-opus-5-5` no lleva sufijo `:cloud`, y es justo el que mas
        // hay que marcar: sale de aqui Y se paga por token. Espejo de
        // `es_de_nube()` en backends/ollama_backend.py.
        const nube = /(:cloud|-cloud)$/i.test(m) || /^claude-/i.test(m);
        let nombre = m.split('/').pop().split(':')[0].replace(/-cloud$/, '');
        // Que se VEA lo que va a costar. Los tres estados no son lo mismo:
        // uno ya esta dentro, otro cuesta una carga de 20 GB, y el tercero ni
        // siquiera tiene servidor. Un desplegable que los pinta iguales miente
        // sobre cuanto va a tardar el siguiente mensaje.
        const info = MODELOS_ESTADO[m];
        // Y QUE SE VEA SI SALE DE LA MAQUINA. Las dos lineas de arriba quitan
        // el sufijo que distingue un modelo que corre en los servidores de
        // Ollama, asi que `glm-5.2` y `ornith-1.5` salian pintados igual. Eso
        // es lo que mantuvo escondido una semana el par imposible del 11 de
        // octubre: la barra enseñaba el modelo y callaba el resto. Un coste de
        // 20 GB se avisa; que los datos salgan de casa, mas.
        if (nube) nombre += ' · nube';
        else if (info && info.estado === 'apagado') nombre += ' · apagado';
        else if (info && info.estado === 'disponible') nombre += ' · sin cargar';
        opt.textContent = nombre;
        select.appendChild(opt);
    });
    if (elegido) select.value = elegido;
}

function updateModelOptions(elegido) {
    pintarModelos(modelSelect, backendSelect.value, elegido || modelSelect.value);
}

function updateAgentModelOptions(elegido) {
    pintarModelos(agentModelSelect, agentBackendSelect.value,
                  elegido || agentModelSelect.value);
}

backendSelect.addEventListener('change', async () => {
    updateModelOptions();
    // Persistir el cambio inmediatamente
    if (modelSelect.value) {
        try {
            await fetch('/api/backends/select', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ backend: backendSelect.value, model: modelSelect.value }),
            });
        } catch (e) { console.error(e); }
    }
    saveModelSelections();
    checkHealth();
});
modelSelect.addEventListener('change', async () => {
    await arrancarSiHaceFalta(modelSelect.value);
    // Persistir el cambio de modelo inmediatamente
    try {
        await fetch('/api/backends/select', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ backend: backendSelect.value, model: modelSelect.value }),
        });
    } catch (e) { console.error(e); }
    saveModelSelections();
});
agentBackendSelect.addEventListener('change', async () => {
    updateAgentModelOptions();
    saveModelSelections();
});
agentModelSelect.addEventListener('change', async () => {
    saveModelSelections();
    // Se guarda SIEMPRE, arranque o no. La eleccion es de Alfa; encender el
    // motor es una consecuencia, no una condicion.
    await arrancarSiHaceFalta(agentModelSelect.value);
});

async function checkHealth() {
    try {
        const resp = await fetch('/api/backends/health');
        const data = await resp.json();
        statusDot.className = data[backendSelect.value] ? 'status-dot online' : 'status-dot offline';
    } catch { statusDot.className = 'status-dot offline'; }
}

// === MEMORIA — panel derecho completo ===
async function loadMemory() {
    try {
        const resp = await fetch('/api/memory');
        memoryData = await resp.json();
        window.memoryData = memoryData;
        await loadAgentMemory();
        window.agentMemoryData = agentMemoryData;
        renderMemory();
        // Si la vista del centro esta abierta, se repinta: editar un dato y
        // no verlo cambiar es lo que hace dudar de si se guardo.
        if (window.Vistas && Vistas.actual() === 'memoria' && window.VistaMemoria) {
            VistaMemoria.pintar();
        }
    } catch (e) { console.error(e); }
}

async function loadAgentMemory() {
    try {
        const resp = await fetch('/api/agent/memory');
        agentMemoryData = await resp.json();
    } catch (e) {
        agentMemoryData = {};
    }
}

function renderMemory() {
    memoryList.innerHTML = '';
    const data = memoryData;
    const content = document.createElement('div');
    content.className = 'memory-content';

    // Build pill-row list
    const pillsContainer = document.createElement('div');
    pillsContainer.className = 'memory-pills';

    // Category order for pills
    const categories = [
        { key: 'user', icon: '👤', label: 'Usuario', editable: false },
        { key: 'agent_memory', icon: '🤖', label: 'Agente', editable: false },
        { key: 'facts', icon: '📌', label: 'Hechos', editable: true },
        { key: 'preferences', icon: '⚙️', label: 'Preferencias', editable: true },
        { key: 'projects', icon: '📁', label: 'Proyectos', editable: true },
        { key: 'skills', icon: '🎯', label: 'Habilidades', editable: true },
        { key: 'learning', icon: '🧠', label: 'Aprendizaje', editable: true },
        { key: 'episodes', icon: '📔', label: 'Episodios', editable: true },
        { key: 'daily_log', icon: '🗓️', label: 'Bitácora', editable: true },
        { key: 'personality_evolution', icon: '✨', label: 'Personalidad', editable: true },
    ];

    // El orden, visible para la vista del centro: sus pestañas tienen que
    // salir en el mismo orden que las pildoras, o son dos listas distintas de
    // lo mismo.
    window.MEMORY_ORDEN = categories.map(function (c) { return c.key; });
    // Y los nombres bonitos con ellos: sin esto la vista del centro pintaba
    // las pestañas con la clave interna —«facts», «personality_evolution»— que
    // es el nombre del campo, no el que Alfa reconoce.
    window.MEMORY_NOMBRES = {};
    categories.forEach(function (c) { window.MEMORY_NOMBRES[c.key] = c.label; });

    // Track which pill is open (accordion)
    let openPill = null;

    categories.forEach(cat => {
        const cfg = MEMORY_CATEGORIES[cat.key] || {};
        const count = getItemCount(cat.key, data);
        const isDisabled = count === 0 && cat.key !== 'user' && cat.key !== 'agent_memory';

        // Create pill row
        const pill = document.createElement('button');
        pill.className = `memory-pill${isDisabled ? ' memory-pill--disabled' : ''}`;
        pill.setAttribute('aria-expanded', 'false');
        pill.setAttribute('role', 'button');
        pill.dataset.category = cat.key;
        pill.innerHTML = `
            <span class="memory-pill__icon">${iconoSvg(cat.key) || cat.icon}</span>
            <span class="memory-pill__label">${cat.label}</span>
            <span class="memory-pill__count">${count}</span>
            <span class="memory-pill__chevron">▸</span>
        `;

        // Create entries container
        const entries = document.createElement('div');
        entries.className = 'memory-entries';
        entries.dataset.entriesFor = cat.key;

        // Populate entries
        if (cat.key === 'daily_log') {
            populateBitacoraEntries(entries, data);
        } else if (cat.key === 'user') {
            populateUserEntries(entries, data);
        } else if (cat.key === 'agent_memory') {
            populateAgentEntries(entries);
        } else {
            populateListEntries(entries, cat.key, data);
        }

        // Accordion click handler
        pill.addEventListener('click', () => {
            if (isDisabled) return;

            const wasOpen = pill.getAttribute('aria-expanded') === 'true';

            // Close all pills
            pillsContainer.querySelectorAll('.memory-pill').forEach(p => {
                p.setAttribute('aria-expanded', 'false');
            });
            pillsContainer.querySelectorAll('.memory-entries').forEach(e => {
                e.classList.remove('memory-entries--open');
            });

            // Toggle current pill
            if (!wasOpen) {
                pill.setAttribute('aria-expanded', 'true');
                entries.classList.add('memory-entries--open');
                openPill = cat.key;
            } else {
                openPill = null;
            }
        });

        // Keyboard support
        pill.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault();
                pill.click();
            }
        });

        // AÑADIR DENTRO DE SU CATEGORIA, al final de lo que ya hay.
        //
        // Alfa, 11 de septiembre: «si aparece como boton suelto pareceria que
        // es una opcion de cualquier opcion de memoria persistente; entonces
        // deberia uno poder escoger a que pertenece el dato, o si pertenece
        // solo a Hechos deberia desplegarse debajo de los hechos».
        //
        // Tenia razon en que era incoherente: el boton estaba FUERA, asi que
        // no se sabia a que categoria iba, y encima el modal por dentro si
        // dejaba elegir. Ahora cada categoria tiene el suyo, dice a cual
        // añade, y sale al desplegarla. Lo que se ve es lo que hace.
        if (cat.editable) {
            const anadir = document.createElement('button');
            anadir.className = 'memory-anadir';
            anadir.textContent = '+ Añadir a ' + cat.label;
            anadir.title = 'Guardar algo nuevo en ' + cat.label;
            anadir.addEventListener('click', function (e) {
                e.stopPropagation();
                showEditModal({ mode: 'add', category: cat.key });
            });
            entries.appendChild(anadir);
        }

        pillsContainer.appendChild(pill);
        pillsContainer.appendChild(entries);
    });

    content.appendChild(pillsContainer);

    // Y uno general al final, para cuando no sabes en cual va.
    //
    // Se queda porque responde a la otra mitad de la pregunta de Alfa —«¿cual
    // es la logica de enseñarle un dato?»—: los de cada categoria son para
    // cuando ya sabes donde; este es para cuando no, y abre el modal con el
    // selector para que lo decidas ahi. Pero ahora DICE que pregunta, en vez
    // de entrar por Hechos sin avisar.
    const addBtn = document.createElement('button');
    addBtn.className = 'memory-add-pill';
    addBtn.innerHTML = '<span>+</span> Enseñarle un dato…';
    addBtn.title = 'Si no sabes en cuál va: te deja elegir la categoría';
    addBtn.addEventListener('click', () => {
        showEditModal({ mode: 'add', category: 'facts' });
    });
    content.appendChild(addBtn);

    memoryList.appendChild(content);
}

function getItemCount(category, data) {
    if (category === 'user') {
        return data.identity?.user_name ? 1 : 0;
    }
    if (category === 'agent_memory') {
        const am = agentMemoryData || {};
        let count = 0;
        if (am.files_read) count += am.files_read.length;
        if (am.files_edited) count += am.files_edited.length;
        if (am.decisions) count += am.decisions.length;
        if (am.open_tasks) count += am.open_tasks.length;
        if (am.discovered_bugs) count += am.discovered_bugs.length;
        return count;
    }
    return (data[category] || []).length;
}

function populateUserEntries(container, data) {
    const userName = data.identity?.user_name || '';
    if (!userName) {
        container.innerHTML = '<div class="memory-entry"><span class="memory-entry__value" style="color:var(--text-dim)">Sin nombre aún</span></div>';
        return;
    }
    const profile = data.users?.[userName] || {};
    const items = [
        { key: 'Nombre', value: userName },
        { key: 'Sesiones', value: `${profile.session_count || 0}` },
    ];
    if (profile.first_seen) items.push({ key: 'Primera vez', value: profile.first_seen.substring(0, 10) });
    if (profile.communication_style) items.push({ key: 'Estilo', value: profile.communication_style });

    items.forEach(item => {
        container.insertAdjacentHTML('beforeend', `
            <div class="memory-entry">
                <span class="memory-entry__key">${escapeHtml(item.key)}</span>
                <span class="memory-entry__value">${escapeHtml(item.value)}</span>
            </div>
        `);
    });
}

function populateAgentEntries(container) {
    const am = agentMemoryData || {};
    const items = [];
    if (am.files_read) am.files_read.slice(-5).forEach(f => items.push({ key: 'Leído', value: f }));
    if (am.files_edited) am.files_edited.slice(-5).forEach(f => items.push({ key: 'Editado', value: f }));
    if (am.decisions) am.decisions.slice(-3).forEach(d => items.push({ key: 'Decisión', value: d.decision || d }));
    if (am.open_tasks) am.open_tasks.slice(-3).forEach(t => items.push({ key: 'Tarea', value: t }));
    if (am.discovered_bugs) am.discovered_bugs.slice(-3).forEach(b => items.push({ key: 'Bug', value: b }));

    if (items.length === 0) {
        container.innerHTML = '<div class="memory-entry"><span class="memory-entry__value" style="color:var(--text-dim)">Sin actividad</span></div>';
        return;
    }

    items.forEach(item => {
        container.insertAdjacentHTML('beforeend', `
            <div class="memory-entry">
                <span class="memory-entry__key">${escapeHtml(item.key)}</span>
                <span class="memory-entry__value">${escapeHtml(item.value)}</span>
            </div>
        `);
    });
}

function populateListEntries(container, category, data) {
    const items = (data[category] || []).slice().reverse();
    const cfg = MEMORY_CATEGORIES[category] || {};

    if (items.length === 0) {
        container.innerHTML = '<div class="memory-entry"><span class="memory-entry__value" style="color:var(--text-dim)">vacío</span></div>';
        return;
    }

    items.forEach((item, i) => {
        const realIndex = (data[category] || []).length - 1 - i;
        const { key, value, editField } = getItemFields(category, item);
        const entry = document.createElement('div');
        entry.className = 'memory-entry';
        entry.dataset.cat = cfg.apiEdit;
        entry.dataset.idx = realIndex;
        entry.innerHTML = `
            <span class="memory-entry__key">${escapeHtml(key.substring(0, 22))}</span>
            <span class="memory-entry__value">${escapeHtml(value.substring(0, 80))}</span>
            <div class="memory-entry__actions">
                <button class="memory-entry__btn mem-edit" data-cat="${cfg.apiEdit}" data-idx="${realIndex}" data-field="${editField}" title="Editar">✏️</button>
                <button class="memory-entry__btn mem-delete" data-cat="${cfg.apiDelete}" data-idx="${realIndex}" title="Eliminar">🗑️</button>
            </div>
        `;
        container.appendChild(entry);
    });

    // Wire edit buttons
    container.querySelectorAll('.mem-edit').forEach(btn => {
        btn.addEventListener('click', () => {
            showEditModal({
                mode: 'edit',
                category: btn.dataset.cat,
                index: parseInt(btn.dataset.idx),
                field: btn.dataset.field || 'value',
            });
        });
    });

    // Wire delete buttons with inline confirmation
    container.querySelectorAll('.mem-delete').forEach(btn => {
        btn.addEventListener('click', () => {
            const entry = btn.closest('.memory-entry');
            showInlineDeleteConfirm(entry, btn.dataset.cat, parseInt(btn.dataset.idx));
        });
    });
}

function populateBitacoraEntries(container, data) {
    const items = (data.daily_log || []).slice().reverse();
    if (items.length === 0) {
        container.innerHTML = '<div class="memory-entry"><span class="memory-entry__value" style="color:var(--text-dim)">vacío</span></div>';
        return;
    }

    // Group by day
    const groups = {};
    items.forEach((item, i) => {
        const date = (item.timestamp || '').substring(0, 10) || 'Sin fecha';
        if (!groups[date]) groups[date] = [];
        const realIndex = (data.daily_log || []).length - 1 - i;
        groups[date].push({ item, realIndex });
    });

    const dates = Object.keys(groups).sort().reverse();

    dates.forEach((date, di) => {
        const group = document.createElement('div');
        group.className = 'memory-day-group';

        const header = document.createElement('button');
        header.className = 'memory-day-header';
        header.setAttribute('aria-expanded', di === 0 ? 'true' : 'false');
        header.innerHTML = `
            <span>📅 ${date}</span>
            <span class="memory-day-header__count">${groups[date].length} registros</span>
        `;

        const entries = document.createElement('div');
        entries.className = `memory-day-entries${di === 0 ? ' memory-day-entries--open' : ''}`;

        groups[date].forEach(({ item, realIndex }) => {
            const entry = document.createElement('div');
            entry.className = 'memory-entry';
            entry.dataset.cat = 'daily_log';
            entry.dataset.idx = realIndex;
            entry.innerHTML = `
                <span class="memory-entry__key">${escapeHtml((item.category || 'general').substring(0, 22))}</span>
                <span class="memory-entry__value">${escapeHtml((item.entry || '').substring(0, 80))}</span>
                <div class="memory-entry__actions">
                    <button class="memory-entry__btn mem-edit" data-cat="daily_log" data-idx="${realIndex}" data-field="entry" title="Editar">✏️</button>
                    <button class="memory-entry__btn mem-delete" data-cat="daily_log" data-idx="${realIndex}" title="Eliminar">🗑️</button>
                </div>
            `;
            entries.appendChild(entry);
        });

        // Day header toggle
        header.addEventListener('click', () => {
            const wasOpen = header.getAttribute('aria-expanded') === 'true';
            header.setAttribute('aria-expanded', wasOpen ? 'false' : 'true');
            entries.classList.toggle('memory-day-entries--open');
        });

        header.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault();
                header.click();
            }
        });

        group.appendChild(header);
        group.appendChild(entries);
        container.appendChild(group);
    });

    // Wire edit/delete buttons in bitácora
    container.querySelectorAll('.mem-edit').forEach(btn => {
        btn.addEventListener('click', () => {
            showEditModal({
                mode: 'edit',
                category: btn.dataset.cat,
                index: parseInt(btn.dataset.idx),
                field: btn.dataset.field || 'value',
            });
        });
    });

    container.querySelectorAll('.mem-delete').forEach(btn => {
        btn.addEventListener('click', () => {
            const entry = btn.closest('.memory-entry');
            showInlineDeleteConfirm(entry, btn.dataset.cat, parseInt(btn.dataset.idx));
        });
    });
}

function getItemFields(category, item) {
    let key = '', value = '', editField = 'value';

    if (category === 'projects') {
        key = item.name || '';
        value = item.description || 'Sin descripción';
        editField = 'description';
    } else if (category === 'learning') {
        key = item.category || 'general';
        value = item.observation || '';
    } else if (category === 'episodes') {
        key = (item.timestamp || '').substring(0, 10);
        value = item.summary || '';
    } else if (category === 'facts' || category === 'preferences') {
        key = item.key || '';
        value = item.value || '';
    } else if (category === 'skills') {
        key = item.name || '';
        value = item.description || '';
    } else if (category === 'daily_log') {
        key = item.category || 'general';
        value = item.entry || '';
    } else if (category === 'personality_evolution') {
        key = `[${item.source || 'system'}]`;
        value = item.trait || '';
        editField = 'trait';
    }

    return { key, value, editField };
}

function showInlineDeleteConfirm(entryEl, category, index) {
    entryEl.classList.add('memory-entry--confirming');
    const originalContent = entryEl.innerHTML;
    entryEl.innerHTML = `
        <div class="memory-entry__confirm">
            <span>¿Borrar?</span>
            <button class="memory-entry__confirm-btn memory-entry__confirm-btn--yes" data-action="confirm">Sí</button>
            <button class="memory-entry__confirm-btn memory-entry__confirm-btn--no" data-action="cancel">No</button>
        </div>
    `;

    entryEl.querySelector('[data-action="confirm"]').addEventListener('click', async () => {
        try {
            await fetch(`/api/memory/${category}/${index}`, { method: 'DELETE' });
            loadMemory();
        } catch (e) { console.error(e); }
    });

    entryEl.querySelector('[data-action="cancel"]').addEventListener('click', () => {
        entryEl.classList.remove('memory-entry--confirming');
        entryEl.innerHTML = originalContent;
        // Re-wire buttons
        const editBtn = entryEl.querySelector('.mem-edit');
        const deleteBtn = entryEl.querySelector('.mem-delete');
        if (editBtn) {
            editBtn.addEventListener('click', () => {
                showEditModal({
                    mode: 'edit',
                    category: editBtn.dataset.cat,
                    index: parseInt(editBtn.dataset.idx),
                    field: editBtn.dataset.field || 'value',
                });
            });
        }
        if (deleteBtn) {
            deleteBtn.addEventListener('click', () => {
                showInlineDeleteConfirm(entryEl, category, index);
            });
        }
    });
}

// === MODAL DE EDICIÓN REUTILIZABLE ===
function showEditModal({ mode, category, index, field }) {
    const modal = document.getElementById('edit-memory-modal');
    const title = document.getElementById('edit-memory-title');
    const fieldKey = document.getElementById('edit-field-key');
    const fieldValue = document.getElementById('edit-field-value');
    const fieldContext = document.getElementById('edit-field-context');
    const fieldSource = document.getElementById('edit-field-source');
    const fieldName = document.getElementById('edit-field-name');
    const fieldDescription = document.getElementById('edit-field-description');

    // Reset all rows
    [fieldKey, fieldValue, fieldContext, fieldSource, fieldName, fieldDescription].forEach(el => {
        if (el) el.closest('.edit-row').style.display = 'none';
    });

    const catLabel = MEMORY_CATEGORIES[category]?.label || category;
    title.textContent = mode === 'add' ? `+ Añadir a ${catLabel}` : `✏️ Editar ${catLabel}`;

    // Normalize category to plural for field display (singular → plural)
    const catPlural = category.endsWith('s') ? category : 
        (category === 'fact' ? 'facts' : 
         category === 'preference' ? 'preferences' :
         category === 'skill' ? 'skills' :
         category === 'project' ? 'projects' :
         category === 'episode' ? 'episodes' :
         category);

    // Show fields based on category
    if (catPlural === 'facts' || catPlural === 'preferences') {
        fieldKey.closest('.edit-row').style.display = 'flex';
        fieldValue.closest('.edit-row').style.display = 'flex';
    } else if (catPlural === 'skills') {
        fieldName.closest('.edit-row').style.display = 'flex';
        fieldDescription.closest('.edit-row').style.display = 'flex';
    } else if (catPlural === 'learning') {
        fieldValue.closest('.edit-row').style.display = 'flex';
        fieldContext.closest('.edit-row').style.display = 'flex';
    } else if (catPlural === 'projects') {
        fieldName.closest('.edit-row').style.display = 'flex';
        fieldDescription.closest('.edit-row').style.display = 'flex';
    } else if (catPlural === 'daily_log') {
        fieldValue.closest('.edit-row').style.display = 'flex';
        fieldContext.closest('.edit-row').style.display = 'flex';
    } else if (catPlural === 'personality_evolution') {
        fieldValue.closest('.edit-row').style.display = 'flex';
        fieldSource.closest('.edit-row').style.display = 'flex';
    }

    // Pre-fill if editing (use plural for memoryData lookup)
    if (mode === 'edit' && memoryData[catPlural] && memoryData[catPlural][index]) {
        const item = memoryData[catPlural][index];
        if (catPlural === 'facts' || catPlural === 'preferences') {
            fieldKey.value = item.key || '';
            fieldValue.value = item.value || '';
        } else if (catPlural === 'skills') {
            fieldName.value = item.name || '';
            fieldDescription.value = item.description || '';
        } else if (category === 'learning') {
            fieldValue.value = item.observation || '';
            fieldContext.value = item.category || '';
        } else if (category === 'projects') {
            fieldName.value = item.name || '';
            fieldDescription.value = item.description || '';
        } else if (category === 'daily_log') {
            fieldValue.value = item.entry || '';
            fieldContext.value = item.category || '';
        } else if (category === 'personality_evolution') {
            fieldValue.value = item.trait || '';
            fieldSource.value = item.source || 'system';
        }
    } else {
        fieldKey.value = ''; fieldValue.value = ''; fieldContext.value = '';
        fieldSource.value = 'system'; fieldName.value = ''; fieldDescription.value = '';
    }

    // El selector de categoria solo tiene sentido al ANADIR: al editar, la
    // categoria ya la decidio el sitio desde donde se abrio, y ofrecer
    // cambiarla prometeria un movimiento entre categorias que el servidor no
    // sabe hacer.
    const filaCat = document.getElementById('edit-row-categoria');
    const selCat = document.getElementById('edit-field-categoria');
    if (filaCat && selCat) {
        filaCat.style.display = mode === 'add' ? 'flex' : 'none';
        if (mode === 'add') {
            selCat.value = catPlural;
            // Al cambiar de categoria cambian los campos: una habilidad pide
            // nombre y descripcion, un hecho pide clave y valor. Se vuelve a
            // abrir el modal en vez de duplicar la tabla de campos aqui.
            selCat.onchange = function () {
                showEditModal({ mode: 'add', category: selCat.value });
            };
        }
    }

    modal.dataset.mode = mode;
    modal.dataset.category = category;
    modal.dataset.index = index || '';
    modal.dataset.field = field || '';
    modal.classList.add('active');
    // El foco al primer campo que se ve: si no, hay que ir a buscarlo con el
    // raton cada vez.
    const primero = modal.querySelector('.edit-row:not([style*="none"]) input, '
                                        + '.edit-row:not([style*="none"]) textarea');
    if (primero) setTimeout(function () { primero.focus(); }, 30);
}

document.getElementById('btn-close-edit-memory')?.addEventListener('click', () => {
    document.getElementById('edit-memory-modal').classList.remove('active');
});

// Esc y clic fuera cierran. Alfa del formulario viejo: «no tiene un boton de
// cerrar o devolverse o salir de esa seleccion». La X ya existe en el modal,
// pero estas dos son las que se prueban ANTES de buscar la X.
(function cerrarModalMemoria() {
    const modal = document.getElementById('edit-memory-modal');
    if (!modal) return;
    modal.addEventListener('mousedown', function (e) {
        // Solo el fondo: un clic que empieza DENTRO y arrastra fuera —lo que
        // pasa al seleccionar texto de un campo— no debe cerrar nada.
        if (e.target === modal) modal.classList.remove('active');
    });
    document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape' && modal.classList.contains('active')) {
            modal.classList.remove('active');
            e.stopPropagation();
        }
    });
})();

document.getElementById('btn-save-edit-memory')?.addEventListener('click', async () => {
    const modal = document.getElementById('edit-memory-modal');
    const mode = modal.dataset.mode;
    // Al anadir manda lo que eligio Alfa en el selector, no con lo que se
    // abrio el modal.
    const selCat = document.getElementById('edit-field-categoria');
    const category = (mode === 'add' && selCat && selCat.value)
        ? selCat.value : modal.dataset.category;
    const index = modal.dataset.index;
    const fieldKey = document.getElementById('edit-field-key').value.trim();
    const fieldValue = document.getElementById('edit-field-value').value.trim();
    const fieldContext = document.getElementById('edit-field-context').value.trim();
    const fieldSource = document.getElementById('edit-field-source').value;
    const fieldName = document.getElementById('edit-field-name').value.trim();
    const fieldDescription = document.getElementById('edit-field-description').value.trim();

    try {
        if (mode === 'add') {
            let resp;
            if (category === 'facts') {
                resp = await fetch('/api/facts', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ key: fieldKey || 'hecho', value: fieldValue }) });
            } else if (category === 'preferences') {
                resp = await fetch('/api/preferences', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ key: fieldKey || 'pref', value: fieldValue }) });
            } else if (category === 'skills') {
                resp = await fetch('/api/skills', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name: fieldName || 'habilidad', description: fieldDescription }) });
            } else if (category === 'learning') {
                resp = await fetch('/api/learning', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ observation: fieldValue, category: fieldContext || 'general', about_user: true }) });
            } else if (category === 'projects') {
                resp = await fetch('/api/projects', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name: fieldName || 'proyecto', description: fieldDescription }) });
            } else if (category === 'daily_log') {
                resp = await fetch('/api/daily-log', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ entry: fieldValue, category: fieldContext || 'general' }) });
            } else if (category === 'personality_evolution') {
                resp = await fetch('/api/personality/evolution', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ trait: fieldValue, source: fieldSource, context: fieldContext }) });
            }
        } else {
            // edit
            const field = modal.dataset.field || 'value';
            let editValue = fieldValue;
            if (category === 'projects' && field === 'description') editValue = fieldDescription;
            if (category === 'personality_evolution' && field === 'trait') editValue = fieldValue;
            if (category === 'skills' && field === 'value') editValue = fieldDescription;
            await fetch(`/api/memory/${category}/${index}`, {
                method: 'PUT', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ category, index: parseInt(index), field, value: editValue }),
            });
        }
        modal.classList.remove('active');
        loadMemory();
        // QUE SE VEA QUE SE GUARDO. Antes el modal se cerraba y ya: no habia
        // forma de saber si habia entrado o si se habia perdido, y el
        // formulario viejo era peor todavia —se quedaba abierto con los campos
        // llenos, que se lee como «no ha hecho nada»—.
        if (window.Avisos) {
            const nombre = (MEMORY_CATEGORIES[category] || {}).label || category;
            Avisos.poner('Guardado en ' + nombre + '. Lo recordara en todas las '
                         + 'conversaciones.', 'violeta', 'Memoria', 'mem');
        }
    } catch (e) {
        console.error(e);
        if (window.Avisos) {
            Avisos.poner('No se pudo guardar: ' + e.message, 'violeta', 'Memoria', 'mem');
        }
    }
});

// Mantener compatibilidad con botón viejo "Agregar" del footer del sidebar

// --- PERSONALITY (settings) ---
async function loadPersonality() {
    try {
        const resp = await fetch('/api/personality/full');
        const data = await resp.json();
        const base = data.base || {};
        document.getElementById('cfg-name').value = base.name || '';
        document.getElementById('cfg-profession').value = base.profession || '';
        document.getElementById('cfg-backstory').value = base.backstory || '';
        document.getElementById('cfg-tone').value = base.tone || '';
        // traits/values pueden venir como array o como string con comas (personality.json).
        const asList = (v) => (Array.isArray(v) ? v.join(', ') : String(v || ''));
        document.getElementById('cfg-traits').value = asList(base.traits);
        document.getElementById('cfg-values').value = asList(base.values);
        renderEvolutionList(data.evolution || []);
    } catch (e) { console.error(e); }
}

function renderEvolutionList(evolution) {
    const list = document.getElementById('evolution-list');
    if (!list) return;
    list.innerHTML = '';
    if (evolution.length === 0) {
        list.innerHTML = '<div class="evolution-empty">Aún no he aprendido rasgos evolutivos. Aparecerán aquí cuando aprenda algo nuevo.</div>';
        return;
    }
    evolution.slice().reverse().forEach((item) => {
        const realIndex = evolution.indexOf(item);
        const div = document.createElement('div');
        div.className = 'evolution-item';
        div.innerHTML = `
            <div class="evolution-trait">${escapeHtml(item.trait || '')}</div>
            <div class="evolution-meta">
                <span class="evolution-source">[${escapeHtml(item.source || 'system')}]</span>
                ${item.context ? `<span class="evolution-context">${escapeHtml(item.context)}</span>` : ''}
            </div>
            <div class="evolution-actions">
                <button class="evo-edit" data-idx="${realIndex}">✏️</button>
                <button class="evo-delete" data-idx="${realIndex}">🗑️</button>
            </div>`;
        list.appendChild(div);
    });
    list.querySelectorAll('.evo-edit').forEach(btn => {
        btn.addEventListener('click', () => {
            const idx = parseInt(btn.dataset.idx);
            showEditModal({ mode: 'edit', category: 'personality_evolution', index: idx, field: 'trait' });
            document.getElementById('edit-memory-modal').classList.add('active');
        });
    });
    list.querySelectorAll('.evo-delete').forEach(btn => {
        btn.addEventListener('click', async () => {
            if (!confirm('¿Eliminar este rasgo?')) return;
            try {
                await fetch(`/api/personality/evolution/${btn.dataset.idx}`, { method: 'DELETE' });
                loadPersonality();
            } catch (e) { console.error(e); }
        });
    });
}

btnSettings?.addEventListener('click', () => {
    document.getElementById('settings-modal').classList.add('active');
    loadPersonality();
});

document.getElementById('btn-close-settings')?.addEventListener('click', () => {
    document.getElementById('settings-modal').classList.remove('active');
});

// ESC Y CLIC FUERA CIERRAN CUALQUIER MODAL.
//
// La X existia en todos, pero es lo ULTIMO que se busca: primero se pulsa Esc,
// luego se hace clic fuera, y solo si nada de eso funciona se va uno a buscar
// el aspa. Se hace aqui una vez para todos en vez de modal por modal, que es
// como se acaba teniendo uno que se cierra distinto que los demas.
(function cerrarModales() {
    document.addEventListener('keydown', function (e) {
        if (e.key !== 'Escape') return;
        const abierto = document.querySelector('.modal-overlay.active');
        if (!abierto) return;
        abierto.classList.remove('active');
        e.stopPropagation();
    });
    document.addEventListener('mousedown', function (e) {
        // Solo el fondo. Un clic que EMPIEZA dentro y arrastra fuera —lo que
        // pasa al seleccionar el texto de un campo— no debe cerrar nada.
        if (!e.target.classList || !e.target.classList.contains('modal-overlay')) return;
        if (!e.target.classList.contains('active')) return;
        e.target.classList.remove('active');
    });
})();

document.getElementById('btn-save-config')?.addEventListener('click', async () => {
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
            method: 'PUT', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ key, value: Array.isArray(value) ? value.join(', ') : value }),
        });
    }
    document.getElementById('settings-modal').classList.remove('active');
    loadPersonality();
});

document.getElementById('btn-add-evolution')?.addEventListener('click', () => {
    showEditModal({ mode: 'add', category: 'personality_evolution' });
    document.getElementById('edit-memory-modal').classList.add('active');
});

// --- RENAME MODAL ---
btnEditName?.addEventListener('click', () => {
    if (!currentSession) return;
    document.getElementById('rename-input').value = currentSession.name;
    document.getElementById('rename-modal').classList.add('active');
    document.getElementById('rename-input').focus();
});

document.getElementById('btn-close-rename')?.addEventListener('click', () => {
    document.getElementById('rename-modal').classList.remove('active');
});

document.getElementById('btn-confirm-rename')?.addEventListener('click', async () => {
    const newName = document.getElementById('rename-input').value.trim();
    if (!newName || !currentSession) return;
    try {
        await fetch(`/api/sessions/${currentSession.id}/rename`, {
            method: 'PUT', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name: newName }),
        });
        currentSession.name = newName;
        currentSessionName.textContent = newName;
        const s = sessions.find(s => s.id === currentSession.id);
        if (s) s.name = newName;
        renderSessions();
    } catch (e) { console.error(e); }
    document.getElementById('rename-modal').classList.remove('active');
});

document.getElementById('rename-input')?.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') document.getElementById('btn-confirm-rename').click();
});

// --- RESIZERS ---
// PLEGAR EL PANEL IZQUIERDO ENTERO.
//
// Alfa, 11 de septiembre: «si el panel izquierdo de conversaciones se repliega
// todo completo junto con herramientas y config, todo ese panel deberia
// replegarse hacia la izquierda y darle espacio a un visualizador de las
// notas; ya si necesito algo del panel deberia poderle dar a un pequeño boton
// de despliegue».
//
// Se distingue quien lo plego. Si lo plego la ficha de una tarea, al cerrarla
// se devuelve; si lo plego Alfa a mano, se queda plegado. Quitarle un plegado
// que hizo el seria decidir por el.
(function panelIzquierdo() {
    const panel = document.getElementById('sidebar-left');
    const pestana = document.getElementById('abrir-izq');
    const resizer = document.getElementById('resizer-left');
    if (!panel || !pestana) return;

    let porFicha = false;

    function pintar(plegado) {
        panel.classList.toggle('plegado', plegado);
        pestana.hidden = !plegado;
        if (resizer) resizer.hidden = plegado;
    }

    window.PanelIzq = {
        plegar: function () { porFicha = false; pintar(true); },
        desplegar: function () { porFicha = false; pintar(false); },
        plegarPorFicha: function () {
            if (panel.classList.contains('plegado')) return;   // ya estaba
            porFicha = true;
            pintar(true);
        },
        plegadoPorFicha: function () { return porFicha; },
        plegado: function () { return panel.classList.contains('plegado'); },
    };

    pestana.addEventListener('click', function () { window.PanelIzq.desplegar(); });
})();

function setupResizers() {
    const resizerLeft = document.getElementById('resizer-left');
    const resizerRight = document.getElementById('resizer-right');
    const sidebarLeft = document.getElementById('sidebar-left');
    const sidebarRight = document.getElementById('sidebar-right');
    let isResizing = false, currentResizer = null, startX = 0, startWidth = 0;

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
            const newWidth = isLeft ? startWidth + dx : startWidth - dx;
            sidebar.style.width = Math.max(200, Math.min(500, newWidth)) + 'px';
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
    resizerLeft?.addEventListener('mousedown', (e) => onMouseDown(e, resizerLeft, sidebarLeft, true));
    resizerRight?.addEventListener('mousedown', (e) => onMouseDown(e, resizerRight, sidebarRight, false));
}

// --- INPUT ---
sendBtn?.addEventListener('click', sendMessage);
userInput?.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMessage(); }
});
userInput?.addEventListener('input', () => {
    // Si Alfa la ha estirado tirando del borde, manda el. El autoajuste le
    // devolvia la caja a 150px en cuanto escribia una letra mas.
    if (userInput.dataset.estirada) return;
    userInput.style.height = 'auto';
    userInput.style.height = Math.min(userInput.scrollHeight, 150) + 'px';
});
btnNewChat?.addEventListener('click', createNewSession);

// === TERMINAL CLI — MODO AGENTE ===
// Escribes en lenguaje natural, Violeta planifica, ejecuta paso a paso con confirmación.

const cliPanel = document.getElementById('cli-panel');
const cliOutput = document.getElementById('cli-output');
const cliInput = document.getElementById('cli-input');
const cliCwdEl = document.getElementById('cli-cwd');
const cliPromptEl = document.getElementById('cli-prompt');
const btnToggleCli = document.getElementById('btn-toggle-cli');
const btnCliClear = document.getElementById('btn-cli-clear');
const btnCliClose = document.getElementById('btn-cli-close');
const btnSelectProject = document.getElementById('btn-select-project');

let agentCwd = 'C:/AI/ESCARLATIA';
// Visible para la barra de indicadores: es su equivalente honesto del
// «PR #407» de la captura de Marc, y hoy no se ve en ninguna parte.
Object.defineProperty(window, 'agentCwd', { get: () => agentCwd });
let agentHistory = [];
let agentHistIdx = -1;
let currentPlan = null;  // plan pendiente de ejecutar

// === SELECTOR DE PROYECTO (al abrir la CLI) ===
const QUICK_PROJECTS = [
    { label: '📁 Violeta (aquí)', path: 'C:/AI/ESCARLATIA' },
    { label: '📁 C:\\AI (raíz)', path: 'C:/AI' },
    { label: '📁 C:\\DISCOPLUTON', path: 'C:/DISCOPLUTON' },
    { label: '📁 Documents', path: 'C:/Users/USUARIO/Documents' },
    { label: '✏️ Personalizado...', path: null },
];

async function selectProject() {
    return new Promise((resolve) => {
        const bar = document.createElement('div');
        bar.className = 'cli-confirm-bar';
        bar.innerHTML = `
            <span class="cli-warn">¿Desde qué proyecto lanzamos el agente?</span>
        `;
        const list = document.createElement('div');
        list.className = 'cli-project-list';
        QUICK_PROJECTS.forEach(p => {
            const btn = document.createElement('button');
            btn.className = 'cli-project-btn';
            btn.textContent = p.label;
            btn.onclick = () => {
                bar.remove(); list.remove();
                if (p.path === null) {
                    const input = prompt('Path del proyecto (debe estar en sandbox):');
                    if (input) resolve(input);
                    else resolve(agentCwd);
                } else {
                    resolve(p.path);
                }
            };
            list.appendChild(btn);
        });
        cliOutput.appendChild(bar);
        cliOutput.appendChild(list);
        irAbajo(cliOutput);
    });
}

// === UI HELPERS ===
// EL BOTON DEL TERMINAL ES UN INTERRUPTOR Y AHORA LO DICE. Se quedaba igual
// con el panel abierto que cerrado, asi que la unica forma de saber en que
// posicion estaba era mirar si habia panel debajo. `aria-pressed` lo cuenta a
// los lectores de pantalla y le da al CSS el gancho para dejarlo encendido.
function marcarCli(abierto) {
    btnToggleCli?.setAttribute('aria-pressed', String(!!abierto));
}

function openCli() {
    cliPanel.classList.add('open');
    marcarCli(true);
    setTimeout(() => cliInput.focus(), 50);
}
function closeCli() {
    cliPanel.classList.remove('open');
    marcarCli(false);
    userInput.focus();
}
function toggleCli() {
    if (cliPanel.classList.contains('open')) closeCli();
    else openCliWithProjectPicker();
}

async function openCliWithProjectPicker() {
    openCli();
    // Si es la primera vez en esta sesión, preguntamos proyecto
    if (!sessionStorage.getItem('agent_project_set')) {
        const proj = await selectProject();
        await setAgentCwd(proj);
        sessionStorage.setItem('agent_project_set', '1');
        cliPrint(`✓ Proyecto activo: ${agentCwd.replace(/\//g, '\\')}`, 'cli-ok');
        cliPrint(`💬 Escribe en lenguaje natural lo que quieres que haga.`, 'cli-dim');
        cliPrint(`   Ej: "lista los archivos del proyecto y dime qué hace"`, 'cli-dim');
        cliPrint(`   Ctrl+L: limpia · Esc: cierra · ↑/↓: historial`, 'cli-dim');
        cliPrint(``, 'cli-dim');
    }
}

function cliPrint(text, cls = 'cli-out', banda = '') {
    const div = document.createElement('div');
    div.className = `cli-line ${cls}` + (banda ? ' ' + banda : '');
    if (typeof text === 'string' && text.includes('\n')) {
        const pre = document.createElement('pre');
        pre.textContent = text;
        div.appendChild(pre);
    } else {
        div.textContent = text;
    }
    cliOutput.appendChild(div);
    irAbajo(cliOutput);
    return div;
}

function cliPrintHtml(html, banda = '') {
    const div = document.createElement('div');
    div.className = 'cli-line' + (banda ? ' ' + banda : '');
    div.innerHTML = html;
    cliOutput.appendChild(div);
    irAbajo(cliOutput);
    return div;
}

function cliConfirm(message) {
    return new Promise((resolve) => {
        const bar = document.createElement('div');
        bar.className = 'cli-confirm-bar';
        bar.innerHTML = `
            <span class="cli-err">⚠ ${message}</span>
            <button class="cli-confirm-yes">SÍ, EJECUTAR</button>
            <button class="cli-confirm-no">CANCELAR</button>
        `;
        cliOutput.appendChild(bar);
        irAbajo(cliOutput);
        const yes = bar.querySelector('.cli-confirm-yes');
        const no = bar.querySelector('.cli-confirm-no');
        const done = (v) => { bar.remove(); cliInput.disabled = false; cliInput.focus(); resolve(v); };
        yes.onclick = () => done(true);
        no.onclick = () => done(false);
        cliInput.disabled = true;
    });
}

function copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(() => {
        cliPrint('📋 Copiado al portapapeles', 'cli-ok');
    }).catch(() => {
        // fallback
        const ta = document.createElement('textarea');
        ta.value = text;
        document.body.appendChild(ta);
        ta.select();
        try { document.execCommand('copy'); cliPrint('📋 Copiado', 'cli-ok'); }
        catch (e) { cliPrint('❌ No se pudo copiar', 'cli-err'); }
        document.body.removeChild(ta);
    });
}

function updateAgentCwdDisplay() {
    // Sin el emoji de carpeta: el icono ya va en SVG dentro del boton, y los
    // emoji no comparten trazo con el resto: es lo que delata un prototipo.
    cliCwdEl.textContent = agentCwd.replace(/\//g, '\\');
    cliPromptEl.textContent = `Violeta@${agentCwd.split('/').pop() || 'agent'}`;
}

async function setAgentCwd(path) {
    try {
        const resp = await fetch('/api/agent/cwd', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ cwd: path }),
        });
        const data = await resp.json();
        if (data.success) {
            agentCwd = data.cwd;
            updateAgentCwdDisplay();
        } else {
            cliPrint(`❌ ${data.detail || 'error'}`, 'cli-err');
        }
    } catch (e) {
        cliPrint(`❌ ${e.message}`, 'cli-err');
    }
}

// === MODO AGENTE: instrucción → ejecución iterativa ===
// El backend itera: el modelo planifica 1-3 steps, ejecuta el primero, ve el resultado,
// y decide el siguiente. Como Claude Code. La UI solo muestra el progreso.

// Máximo de pausas por confirmación en una misma instrucción (freno anti-bucle).
const MAX_CONFIRM_LEGS = 20;

// Una sola línea que se va reescribiendo con lo que Violeta está haciendo
// ahora mismo. Sin esto, los estados transitorios se acumulan como basura.
let lineaViva = null;
function vivo(texto, cls = 'cli-dim', banda = '') {
    if (lineaViva) lineaViva.remove();
    lineaViva = cliPrint(texto, cls, banda);
}
function matarLineaViva() {
    if (lineaViva) { lineaViva.remove(); lineaViva = null; }
}

// Consume /api/agent/stream y va llamando a onEvento con cada evento según
// llega. Devuelve el evento terminal ("estado"), que lleva lo necesario para
// reanudar si el loop se paró a pedir permiso.
async function callAgentStream(instruction, history, approvedStep, onEvento) {
    // Se leen ANTES de la peticion, no dentro del cuerpo: `leerAdjuntosAgente`
    // es asincrona —abre los archivos— y meterla en el objeto dejaria una
    // promesa donde tiene que ir una lista.
    const adjuntosAgente = window.leerAdjuntosAgente
        ? await window.leerAdjuntosAgente() : null;
    const resp = await fetch('/api/agent/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            instruction,
            cwd: agentCwd,
            // Este endpoint ES el agente: usa el selector de AGENTE, no el de
            // chat. Mandar aquí el modelo de chat hacía que el selector de
            // agente no sirviera para nada.
            backend: agentBackendSelect.value || backendSelect.value,
            model: agentModelSelect.value || modelSelect.value,
            max_steps: 15,
            auto_confirm: false,   // el permiso se pide por paso, más abajo
            history: history || null,
            approved_step: approvedStep || null,
            // Lo que Alfa haya soltado en la ventana del agente. Va aqui y no
            // en el chat: son dos conversaciones distintas que pueden estar a
            // medias a la vez. Ver ui/js/adjuntos_agente.js.
            adjuntos: adjuntosAgente || null,
        }),
    });
    if (!resp.ok || !resp.body) {
        throw new Error(`el servidor respondió ${resp.status}`);
    }

    const lector = resp.body.getReader();
    const dec = new TextDecoder();
    let buffer = '';
    let terminal = null;

    while (true) {
        const { done, value } = await lector.read();
        if (done) break;
        buffer += dec.decode(value, { stream: true });

        // Los eventos SSE se separan por línea en blanco.
        let corte;
        while ((corte = buffer.indexOf('\n\n')) !== -1) {
            const bruto = buffer.slice(0, corte);
            buffer = buffer.slice(corte + 2);
            const linea = bruto.split('\n').find(l => l.startsWith('data: '));
            if (!linea) continue;
            let ev;
            try { ev = JSON.parse(linea.slice(6)); }
            catch { continue; }   // un evento ilegible no tumba el resto
            if (ev.tipo === 'estado') terminal = ev;
            onEvento(ev);
        }
    }
    return terminal;
}

// ---- Escritura acompasada al modelo -------------------------------------
// El modelo escupe a tirones: 40 caracteres de golpe, pausa, 12 mas. Pintarlo
// tal cual se ve como una maquina, asi que los fragmentos entran a una cola.
//
// La velocidad NO es fija, y ese fue el error anterior. Puesta a 900 c/s, el
// teclado vaciaba la cola al instante y se quedaba parado esperando al modelo:
// cuanto mas rapido escribia, MAS se veian los huecos. Correr mas no arregla
// una pausa causada por ir por delante.
//
// Ahora se acompasa: cada paso escribe la fraccion de cola que toca para
// vaciarla en HORIZONTE_MS. Si el modelo va rapido, la cola crece y se escribe
// rapido; si va lento, se escribe lento y siempre queda algo por delante. El
// texto va medio segundo por detras de la generacion, y a cambio no se para.
const HORIZONTE_MS = 450;   // el colchon que se mantiene por delante
const CPS_MAX = 2000;       // techo: que ni el modelo mas rapido salga de golpe
const CPS_MIN = 40;         // suelo: un goteo lento tampoco se queda congelado
const PASO_MS = 16;         // ~60 pasos por segundo

// Cuantos caracteres tocan, dado lo que hay en cola y el tiempo transcurrido.
//
// Va por TIEMPO y no por numero de pasos a proposito: el navegador estrangula
// los temporizadores de las pestañas en segundo plano a uno por segundo, y
// contando pasos la escritura se arrastraria. Contando tiempo, ese paso largo
// escribe lo que le corresponde a un segundo y se pone al dia.
function cuantosToca(cola, msTranscurridos) {
    // Velocidad para vaciar la cola en HORIZONTE_MS: si el modelo acelera, la
    // cola crece y esto acelera solo. Es lo que mantiene el paso.
    const cps = Math.min(CPS_MAX, Math.max(CPS_MIN, cola / (HORIZONTE_MS / 1000)));
    return Math.min(cola, Math.max(1, Math.round((cps * msTranscurridos) / 1000)));
}

let colaTexto = '', destinoTexto = null, tecleando = null;

function empezarAEscribir() {
    if (destinoTexto) return;
    matarLineaViva();
    // EN SU FRANJA. Aqui nace la burbuja de la respuesta cuando llega
    // escribiendose, que es el camino de todos los dias; el otro --de
    // golpe, en `case 'fin'`-- solo corre si el texto no vino por trozos.
    // La franja se puso en el segundo y se olvido en el primero, asi que en
    // la pantalla de Alfa la respuesta no llevaba rail.
    destinoTexto = cliPrint('', 'cli-ok', FRANJA_RESPUESTA);
    destinoTexto.dataset.escrito = '';
    const cursor = document.createElement('span');
    cursor.className = 'cli-cursor';
    cursor.textContent = '▌';
    destinoTexto.appendChild(cursor);

    let anterior = performance.now();
    tecleando = setInterval(function () {
        const ahora = performance.now();
        const ms = ahora - anterior;
        anterior = ahora;
        if (!destinoTexto || !colaTexto.length) return;
        const cuantos = cuantosToca(colaTexto.length, ms);
        destinoTexto.dataset.escrito += colaTexto.slice(0, cuantos);
        colaTexto = colaTexto.slice(cuantos);
        destinoTexto.firstChild
            ? destinoTexto.firstChild.textContent = destinoTexto.dataset.escrito
            : destinoTexto.insertBefore(
                document.createTextNode(destinoTexto.dataset.escrito), cursor);
        irAbajo(cliOutput);
    }, PASO_MS);
}

function escribirTrozo(txt) {
    empezarAEscribir();
    colaTexto += txt;
}

function terminarDeEscribir() {
    if (!destinoTexto) return;
    const el = destinoTexto, pendiente = colaTexto;
    colaTexto = '';
    clearInterval(tecleando);
    tecleando = null;
    destinoTexto = null;
    // Lo que quedara en la cola se vuelca: nunca perder texto por la animación.
    const texto = (el.dataset.escrito || '') + pendiente;
    el.textContent = texto ? `${marcaCli('texto')} ${texto}` : '';
    if (!texto) el.remove();
}

// LA MARCA DE CADA MOMENTO SALE DEL ESTILO PUESTO.
//
// Estaban escritos a mano dentro de cada `case` de `pintarEvento`, y por eso
// llevaban ahi desde el principio: cambiarlos pedia editar el codigo del
// terminal. Alfa: «esos iconos se ven como muy crayola, como muy primaria...
// hagamos algo mas de desarrollador, de programador real».
//
// Si el modulo de estilos no cargo, se cae al emoji de siempre: prefiero el
// terminal con los iconos viejos a un terminal sin marcas.
const MARCAS_POR_DEFECTO = {
    pensando: '\u{1F9E0}', plan: '\u{1F9E0}', ejecutando: '\u2699\uFE0F',
    repetido: '\u21A9\uFE0F', ver: '\u{1F4D6}',
    ok: '\u2713', mal: '\u2717', texto: '\u{1F4AC}', fin: '\u{1F3C1}',
    escribiendo: '\u270D\uFE0F',
};
// LAS TRES FRANJAS. Ver el porqué en ui/css/style.css, «LAS TRES FRANJAS DEL
// TERMINAL DEL AGENTE»: peticion de Alfa / proceso de Violeta / respuesta.
// El mapa vive aqui y no dentro del switch para que anadir un evento nuevo
// obligue a decidir a que franja pertenece.
const FRANJA_PETICION = 'cli-b-peticion';
const FRANJA_PROCESO = 'cli-b-proceso';
const FRANJA_RESPUESTA = 'cli-b-respuesta';

// EL ICONO, UNA VEZ. El 21 de septiembre el terminal ensenaba «⚙️ 🧠 Buscar en
// la memoria»: el del terminal y el de la herramienta, pegados. El que dice
// algo es el de la herramienta —cada una tiene el suyo— asi que si la linea ya
// trae uno, el del terminal no se pone. Se mira si el primer caracter no es
// ASCII, que es lo que distingue un emoji o un glifo de la palabra «EXEC» del
// estilo Bitacora, donde SI hace falta el prefijo.
function conMarca(que, linea) {
    const l = String(linea || '');
    const primero = l.trim().charCodeAt(0);
    if (primero > 127) return l;           // ya trae su icono
    const m = marcaCli(que);
    return m ? m + ' ' + l : l;
}

function marcaCli(que) {
    if (window.EstiloTerminal) {
        const m = EstiloTerminal.marca(que);
        if (m) return m;
    }
    return MARCAS_POR_DEFECTO[que] || '';
}

// Pinta cada evento en cuanto llega. Esto es lo que convierte una espera
// ciega de dos minutos en algo que se puede mirar.
function pintarEvento(ev) {
    try { bancoDesdeEvento(ev); } catch { /* el banco nunca tumba la conversación */ }
    switch (ev.tipo) {
        // LO QUE SE RECORTO SE DICE ANTES DE LA TANDA, no al terminarla. Si de
        // un log de 4.000 lineas el modelo solo vio 199, Alfa tiene que
        // saberlo antes de creerse lo que salga. Igual que en el chat.
        case 'adjuntos':
            (ev.avisos || []).forEach(function (a) {
                cliPrint('📎 ' + a, 'cli-warn');
            });
            return;
        case 'pensando':
            vivo(`${marcaCli('pensando')} pensando… (paso ${ev.paso}/${ev.de})`,
                 'cli-dim', FRANJA_PROCESO);
            avatarSet('pensando');
            break;
        case 'plan':
            matarLineaViva();
            cliPrint(`${marcaCli('plan')} ${ev.texto}`, 'cli-dim', FRANJA_PROCESO);
            break;
        case 'ejecutando':
            matarLineaViva();
            cliPrintHtml(`<span class="cli-out">${escapeHtml(conMarca('ejecutando', ev.humano))}</span>`,
                         FRANJA_PROCESO);
            avatarSet('ejecutando');
            break;
        case 'resultado': {
            const marca = marcaCli(ev.ok ? 'ok' : 'mal');
            const cls = ev.ok ? 'cli-ok' : 'cli-err';
            cliPrintHtml(`<span class="${cls}">   ${marca} ${escapeHtml(ev.detalle || '')}</span>`,
                         FRANJA_PROCESO);
            // EL FICHERO QUE ALFA PIDIO VER, entero y sin pasar por el modelo.
            //
            // Alfa, 13 de octubre de 2026: «si le pido un archivo no me esta
            // mostrando el archivo... el humano abriria el explorador, ubica
            // el archivo, le da abrir con Visual Studio Code y lo observa. La
            // idea es que Violeta le de una linda salida para todo ese trabajo
            // rapidamente».
            //
            // Se pinta con la cabecera que tendria un editor --nombre, lineas,
            // tamaño-- y el cuerpo con su resaltado. Un recorte se DICE en la
            // cabecera: media verdad que parece entera es peor que nada.
            if (ev.mostrar && ev.mostrar.contenido) {
                const m = ev.mostrar;
                const kb = Math.max(1, Math.round((m.bytes || 0) / 1024));
                let cab = `${m.nombre} · ${m.lineas} lineas · ${kb} KB`;
                if (m.cortado) cab += ' · CORTADO por tamaño, no esta entero';
                cliPrintHtml(
                    `<div class="cli-archivo">`
                    + `<div class="cli-archivo-cab">${marcaCli('ver')} ${escapeHtml(cab)}</div>`
                    + `<pre class="cli-archivo-cuerpo"><code>${escapeHtml(m.contenido)}</code></pre>`
                    + `</div>`, FRANJA_RESPUESTA);
            }
            break;
        }
        // UN PASO SALTADO LO DICE. Hasta el 21 de septiembre esta rama del
        // bucle hacia `continue` sin emitir nada, y Alfa leyo «Ejecutar
        // memoria_buscar» tres veces creyendo que lo habia hecho tres veces.
        case 'repetido':
            matarLineaViva();
            cliPrintHtml(`<span class="cli-dim">${escapeHtml(conMarca('repetido', ev.humano))}`
                + ` — ya lo hice con los mismos datos, no lo repito</span>`,
                FRANJA_PROCESO + ' cli-saltado');
            break;
        // Y SI NO HACE CASO, SE CORTA. El aviso de arriba entraba en el
        // historial y nemotron-3-super lo ignoro ocho veces seguidas: 26 pasos
        // y 5:28 releyendo el mismo fichero, el 12 de octubre de 2026. Sin
        // esta linea la tanda se parara igual, pero en pantalla pareceria que
        // termino sola y Alfa no sabria por que.
        case 'repitiendose':
            matarLineaViva();
            cliPrint(`⏹ Paro: se estaba repitiendo (${ev.veces} veces «${ev.humano}»)`,
                     'cli-warn', FRANJA_PROCESO);
            avatarSet('parada', 3000);
            break;
        case 'redactando':
            vivo(`${marcaCli('escribiendo')} escribiendo…`, 'cli-dim', FRANJA_RESPUESTA);
            avatarSet('hablando');
            break;
        case 'texto':                      // llega escribiéndose, no de golpe
            escribirTrozo(ev.fragmento);
            avatarSet('hablando');
            break;
        case 'fin':
            matarLineaViva();
            if (destinoTexto) {
                terminarDeEscribir();      // ya se escribió en vivo
            } else if (ev.respuesta) {
                cliPrint(`${marcaCli('texto')} ${ev.respuesta}`, 'cli-ok', FRANJA_RESPUESTA);
            }
            avatarSet('hablando', 2500);
            break;
        case 'error':
            terminarDeEscribir();
            matarLineaViva();
            cliPrint(`❌ ${ev.error}`, 'cli-err');
            avatarSet('error', 3000);
            break;
    }
}

// Muestra QUÉ va a pasar antes de pedir el OK. Apruebas el cambio, no el permiso.
function previewPendingStep(step) {
    const a = step.args || {};
    if (step.action === 'fs_write') {
        const lines = String(a.content ?? '').split('\n');
        const shown = lines.slice(0, 20).join('\n');
        const more = lines.length > 20 ? `\n… (+${lines.length - 20} líneas)` : '';
        cliPrintHtml(`<span class="cli-dim">Contenido que escribirá en ${escapeHtml(a.path || '?')}:</span>`);
        cliPrintHtml(`<pre class="agent-preview">${escapeHtml(shown + more)}</pre>`);
    } else if (step.action === 'fs_edit') {
        cliPrintHtml(`<span class="cli-dim">En ${escapeHtml(a.path || '?')} reemplazará:</span>`);
        cliPrintHtml(`<pre class="agent-preview agent-preview-old">- ${escapeHtml(String(a.old_text ?? ''))}</pre>`);
        cliPrintHtml(`<pre class="agent-preview agent-preview-new">+ ${escapeHtml(String(a.new_text ?? ''))}</pre>`);
    } else if (step.action === 'shell_run') {
        cliPrintHtml(`<pre class="agent-preview">${escapeHtml(String(a.command ?? ''))}</pre>`);
    } else if (step.action === 'fs_delete') {
        cliPrintHtml(`<span class="cli-err">BORRARÁ (irreversible): ${escapeHtml(a.path || '?')}</span>`);
    }
}

// Comandos del terminal que NO pasan por el modelo: son instantáneos y no
// pueden fallar por culpa de una alucinación.
const COMANDOS = {
    '/deshacer': {
        ayuda: 'devuelve el último archivo tocado a como estaba',
        async run() {
            const r = await (await fetch('/api/deshacer', { method: 'POST' })).json();
            if (r.success) cliPrint(`↩️ ${r.mensaje}`, 'cli-ok');
            else cliPrint(`⚠ ${r.error}`, 'cli-warn');
        },
    },
    '/historial': {
        ayuda: 'qué ha tocado Violeta, lo más reciente primero',
        async run() {
            const r = await (await fetch('/api/deshacer/historial')).json();
            if (!r.versiones?.length) return cliPrint('(no ha tocado nada todavía)', 'cli-dim');
            cliPrint(`📜 ${r.versiones.length} cambio(s):`, 'cli-warn');
            r.versiones.forEach((v, i) => {
                const cuando = (v.timestamp || '').slice(11, 19);
                cliPrintHtml(`<span class="cli-dim">   ${i === 0 ? '→' : ' '} ${cuando}  ${escapeHtml(v.humano || v.path)}</span>`);
            });
        },
    },
    // DIMENSIÓN V desde el terminal (17 de septiembre de 2026). Una corrida
    // autónoma acotada en C:\AI\GAUNTLETS: objetivo | listón, y minutos.
    // Arranca en el servidor y devuelve el id; el estado se pregunta aparte.
    '/gauntlet': {
        ayuda: '<minutos> <objetivo> | <listón> — una corrida autónoma en C:\\AI\\GAUNTLETS',
        async run(linea) {
            // /gauntlet 30 Construir una app de notas | todos los tests pasan y GET /notas da 200
            const resto = linea.replace(/^\/gauntlet\s*/i, '');
            const m = resto.match(/^(\d+)\s+([^|]+)\|(.+)$/);
            if (!m) { cliPrint('Forma: /gauntlet 30 objetivo | listón', 'cli-warn'); return; }
            const resp = await fetch('/api/gauntlet', {
                method: 'POST', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ duracion_min: parseInt(m[1], 10),
                                       objetivo: m[2].trim(), liston: m[3].trim() }),
            });
            const r = await resp.json();
            if (!resp.ok) { cliPrint('❌ ' + (r.detail || resp.status), 'cli-err'); return; }
            cliPrint(`🏁 Gauntlet ${r.id} en marcha · ${r.workspace} · mira /gauntlet-estado ${r.id}`, 'cli-ok');
        },
    },
    '/gauntlet-estado': {
        ayuda: '<id> — tareas y estado de una corrida (p. ej. /gauntlet-estado G000)',
        async run(linea) {
            const id = (linea.split(/\s+/)[1] || '').toUpperCase();
            if (!id) { cliPrint('Forma: /gauntlet-estado G000', 'cli-warn'); return; }
            const e = await (await fetch('/api/gauntlet/' + id)).json();
            if (!e.existe) { cliPrint(`No hay un Gauntlet ${id}.`, 'cli-warn'); return; }
            cliPrint(`${id} · ${e.corriendo ? 'corriendo' : 'terminado'} · ${e.manifiesto.objetivo}`, 'cli-warn');
            (e.tareas || []).forEach(t => cliPrint(
                `  ${t.id} ${String(t.estado).padEnd(11)} ${t.objetivo}`
                + (t.checkpoint ? `  [${t.checkpoint}]` : '')
                + (t.fallo ? `  ✗ ${String(t.fallo).split('\n')[0]}` : ''),
                t.estado === 'verificada' ? 'cli-ok' : (t.estado === 'abandonada' ? 'cli-err' : 'cli-dim')));
        },
    },
    '/limpiar': { ayuda: 'vacía el terminal', run: async () => { cliOutput.innerHTML = ''; } },
    '/ayuda': {
        ayuda: 'esta lista',
        async run() {
            cliPrint('Comandos:', 'cli-warn');
            Object.entries(COMANDOS).forEach(([k, c]) =>
                cliPrintHtml(`<span class="cli-dim">   ${k.padEnd(12)} ${escapeHtml(c.ayuda)}</span>`));
            cliPrint('Cualquier otra cosa se la pides en lenguaje natural.', 'cli-dim');
        },
    },
};

async function comandoCli(linea) {
    const nombre = linea.split(/\s+/)[0].toLowerCase();
    cliPrintHtml(`<span class="cli-cmd">$&gt; ${escapeHtml(linea)}</span>`,
                 FRANJA_PETICION);
    const cmd = COMANDOS[nombre];
    if (!cmd) {
        cliPrint(`No conozco ${nombre}. Prueba /ayuda.`, 'cli-warn');
        return;
    }
    try { await cmd.run(linea); }
    catch (e) { cliPrint(`❌ ${e.message}`, 'cli-err'); }
}

// Enseña o esconde el botón de parar del terminal. Se llama SIEMPRE en
// pareja: el `finally` de abajo lo apaga pase lo que pase —error, cancelación
// o final normal—, porque un botón de parar que se queda encendido cuando ya
// no hay nada corriendo es peor que no tenerlo: se pulsa, no pasa nada, y deja
// de creerse.
function agenteTrabajando(si) {
    const b = document.getElementById('cli-parar');
    if (!b) return;
    b.hidden = !si;
    b.disabled = false;
    b.querySelector('span').textContent = 'Parar';
}

async function runAgentInstruction(instruction) {
    agentHistory.push(instruction);
    agentHistIdx = agentHistory.length;
    cliPrintHtml(`<span class="cli-cmd">$&gt; ${escapeHtml(instruction)}</span>`,
                 FRANJA_PETICION);
    agenteTrabajando(true);
    // EL CRONOMETRO DE LA TANDA. Alfa lo pidio el 15 de septiembre: «una
    // miniatura contando el tiempo en que dio la respuesta, para tener esa
    // referencia». La barra de arriba ya lleva un reloj EN VIVO, pero se
    // reinicia con la siguiente: lo que faltaba es que el numero se quede
    // escrito junto a la respuesta, para poder comparar dos tandas de ayer.
    const arrancoTanda = Date.now();

    // Si el motor de agente está caído, ofrecer arrancarlo en vez de degradar
    // en silencio a un modelo peor.
    try { await asegurarMotor(); } catch { /* no bloquear por esto */ }

    avatarSet('pensando');

    let priorHistory = null;
    let approvedStep = null;

    try {
        for (let leg = 0; leg < MAX_CONFIRM_LEGS; leg++) {
            // Los pasos se van pintando solos según ocurren; aquí solo
            // esperamos al evento terminal.
            let pendiente = null;
            const data = await callAgentStream(
                instruction, priorHistory, approvedStep,
                (ev) => {
                    if (ev.tipo === 'necesita_confirmacion') {
                        pendiente = ev;
                        // Al banco SÍ va: es justo cuando quieres ver el cambio
                        // antes de aprobarlo.
                        try { bancoDesdeEvento(ev); } catch { /* no tumba nada */ }
                    } else {
                        pintarEvento(ev);
                    }
                },
            );
            matarLineaViva();

            if (!data) {
                cliPrint('❌ El servidor cortó el stream sin decir cómo acabó.', 'cli-err');
                avatarSet('error', 3000);
                return;
            }

            // Fallo: se dice el motivo y se acaba. `error` y `parse_failed`
            // van juntos porque para Alfa son lo mismo: no salio.
            if (data.status === 'parse_failed' || data.status === 'error') {
                cliPrint(`❌ ${data.error || 'terminó sin decir por qué'}`, 'cli-err');
                avatarSet('error', 3000);
                return;
            }

            // El backend terminó: nada más que aprobar.
            // Sin los `??` salia "🏁 Terminado · undefined pasos · undefined"
            // cuando el bucle moria por una salida que no rellenaba los
            // campos. El backend ya los rellena siempre; esto es el cinturon.
            if (data.status !== 'needs_confirm') {
                const pasos = data.steps_executed ?? 0;
                const modelo = data.model_used || 'modelo desconocido';
                cliPrint(`${marcaCli('fin')} Terminado · ${pasos} paso${pasos === 1 ? '' : 's'} · ${modelo} · ${relojCorto(Date.now() - arrancoTanda)}`, 'cli-dim');
                // Y en el escritorio, si Alfa esta en otra ventana. Doce pasos
                // son minutos y nadie se queda mirando: sin esto, una tanda que
                // termina no se entera nadie hasta que vuelve a mirar.
                document.dispatchEvent(new CustomEvent('violeta:agente-fin', {
                    detail: { pasos, tiempo: relojCorto(Date.now() - arrancoTanda) },
                }));
                return;
            }

            // Pausó pidiendo permiso: enseñamos el cambio y preguntamos.
            const step = data.pending_step;
            if (pendiente?.motivo) cliPrint(`${marcaCli('plan')} ${pendiente.motivo}`, 'cli-dim');
            previewPendingStep(step);
            avatarSet('ejecutando');   // esperando tu OK — NO volver a reposo
            // Si Alfa no esta delante, la tanda se queda congelada esperando
            // un clic que nadie va a dar.
            document.dispatchEvent(new CustomEvent('violeta:agente-pregunta', {
                detail: { que: step.human },
            }));
            const approved = await cliConfirm(`Violeta quiere: ${step.human}`);
            if (!approved) {
                cliPrint('⛔ Cancelado. No se ejecutó nada.', 'cli-warn');
                avatarSet('reposo');
                return;
            }

            priorHistory = data.agent_history;
            approvedStep = step;
        }
        cliPrint('⚠ Demasiadas confirmaciones seguidas, me detengo por seguridad.', 'cli-warn');
        avatarSet('error', 3000);
    } catch (e) {
        matarLineaViva();
        cliPrint(`❌ Error: ${e.message}`, 'cli-err');
        avatarSet('error', 3000);
    } finally {
        // En `finally` y no al final del `try`: hay un `return` temprano
        // cuando Alfa cancela una confirmación, y por ahí el botón se quedaría
        // encendido para siempre.
        agenteTrabajando(false);
        // Lo adjuntado se suelta DESPUES de la tanda, no antes: si la peticion
        // falla, los archivos siguen puestos y Alfa no vuelve a arrastrarlos.
        if (window.limpiarAdjuntosAgente) limpiarAdjuntosAgente();
    }
}

// === WIRE UP ===
document.getElementById('cli-parar')?.addEventListener('click', async function () {
    const b = this;
    // Se avisa en el acto aunque el servidor tarde: entre pulsar y que el
    // bucle mire la bandera puede pasar un paso entero, y sin esto parece que
    // el botón no hizo nada. Lo mismo que aprendimos con el stop del chat.
    b.disabled = true;
    b.querySelector('span').textContent = 'Parando…';
    cliPrint('⏸ Parando… el agente se detiene al terminar el paso que tiene entre manos.', 'cli-warn');
    try {
        await fetch('/api/parar', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ cual: 'agente' }),
        });
    } catch (e) {
        cliPrint('❌ No pude avisar al servidor de que pare.', 'cli-err');
        b.disabled = false;
        b.querySelector('span').textContent = 'Parar';
    }
});

btnToggleCli?.addEventListener('click', toggleCli);
btnToggleCli?.setAttribute('aria-pressed', 'false');
btnCliClose?.addEventListener('click', closeCli);
btnCliClear?.addEventListener('click', () => { cliOutput.innerHTML = ''; });
btnSelectProject?.addEventListener('click', async () => {
    const proj = await selectProject();
    if (proj) await setAgentCwd(proj);
});

cliInput?.addEventListener('keydown', (e) => {
    if (cliInput.disabled) return;
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        const v = cliInput.value.trim();
        cliInput.value = '';
        if (!v) return;
        if (v.startsWith('/')) comandoCli(v);
        else runAgentInstruction(v);
    } else if (e.key === 'ArrowUp') {
        if (agentHistIdx > 0) { agentHistIdx--; cliInput.value = agentHistory[agentHistIdx] || ''; e.preventDefault(); }
    } else if (e.key === 'ArrowDown') {
        if (agentHistIdx < agentHistory.length) { agentHistIdx++; cliInput.value = agentHistory[agentHistIdx] || ''; e.preventDefault(); }
    } else if (e.key === 'Escape') {
        // Si está trabajando, Esc PARA; si no, cierra, que es lo de siempre.
        // «Es la tecla que todo el mundo prueba primero» —lo escribimos para
        // el chat y aquí no valía: cerrar el panel no para nada, el modelo
        // sigue generando y el agente sigue escribiendo en el disco.
        const parar = document.getElementById('cli-parar');
        if (parar && !parar.hidden && !parar.disabled) {
            e.preventDefault();
            parar.click();
        } else {
            closeCli();
        }
    } else if (e.key === 'l' && e.ctrlKey) {
        e.preventDefault();
        cliOutput.innerHTML = '';
    }
});

// Sugerencia: "/" en chat vacío abre CLI
userInput?.addEventListener('keydown', (e) => {
    if (e.key === '/' && userInput.value === '' && !cliPanel.classList.contains('open')) {
        e.preventDefault();
        openCli();
    }
});

// Init: cargar cwd del servidor
(async () => {
    try {
        const resp = await fetch('/api/agent/state');
        const data = await resp.json();
        agentCwd = data.cwd || agentCwd;
        updateAgentCwdDisplay();
    } catch (e) {
        updateAgentCwdDisplay();
    }
})();

// --- UTILS ---
function escapeHtml(str) {
    const div = document.createElement('div');
    div.textContent = str;
    // innerHTML no escapa comillas, y esto se interpola dentro de atributos.
    return div.innerHTML.replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

// --- AVATAR (cableado) ---
// Helper de cableado al avatar procedural. Si avatar.js aún no cargó,
// intentamos encolar la llamada hasta que exista la API.
// El estado sube a la barra superior: es donde miras mientras esperas.
// OJO CON LA PALABRA "REPOSO": en este proyecto significa DOS COSAS.
//
//   core/reposo.py  ->  modo DORMIDA: suelta los modelos y libera la RAM
//   este estado     ->  quieta, esperando a que Alfa escriba
//
// La barra decia "en reposo" para lo segundo, y cualquiera —yo incluida, el
// 2026-09-06 mirando la interfaz— lo lee como lo primero. Se llama "lista",
// que es lo que es. La otra sigue diciendo DORMIDA.
const TEXTO_ESTADO = {
    reposo: 'lista', pensando: 'pensando…', ejecutando: 'ejecutando',
    hablando: 'escribiendo…', error: 'algo falló',
};
let volverAReposo = null;

function pintarEstadoBarra(estado, msVolver) {
    const el = document.getElementById('estado-vivo');
    if (!el) return;
    el.dataset.estado = estado;
    el.querySelector('.estado-txt').textContent = TEXTO_ESTADO[estado] || estado;
    clearTimeout(volverAReposo);
    if (msVolver) volverAReposo = setTimeout(() => pintarEstadoBarra('reposo'), msVolver);
}

function avatarSet(estado, msVolver) {
    pintarEstadoBarra(estado, msVolver);
    const tryCall = () => {
        if (window.violetaAvatar?.setEstado) {
            window.violetaAvatar.setEstado(estado, msVolver);
            return true;
        }
        return false;
    };
    if (!tryCall()) {
        let tries = 0;
        const id = setInterval(() => {
            if (tryCall() || ++tries > 40) clearInterval(id);
        }, 50);
    }
}

// --- START ---
init();
setInterval(checkHealth, 30000);

// --- Selector de modelos plegado -----------------------------------------
// Cuatro desplegables ocupaban la barra principal y la hacían parecer una
// pantalla de ajustes. Ahora viven detrás de un botón que resume la elección.
(function cerebros() {
    const btn = document.getElementById('btn-cerebros');
    const panel = document.getElementById('panel-cerebros');
    const resumen = document.getElementById('cerebros-resumen');
    if (!btn || !panel) return;

    const corto = (v) => (v || '').split('/').pop().split(':')[0] || '—';
    const refrescar = () => {
        resumen.textContent = `${corto(modelSelect?.value)} · ${corto(agentModelSelect?.value)}`;
    };
    refrescarCerebros = refrescar;   // para poder repintarla cuando cambien

    const abrir = (si) => {
        panel.hidden = !si;
        btn.setAttribute('aria-expanded', String(si));
    };

    btn.addEventListener('click', (e) => {
        e.stopPropagation();
        abrir(panel.hidden);
    });
    panel.addEventListener('click', (e) => e.stopPropagation());
    document.addEventListener('click', () => abrir(false));
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape') abrir(false); });

    [backendSelect, modelSelect, agentBackendSelect, agentModelSelect]
        .forEach(s => s?.addEventListener('change', () => setTimeout(refrescar, 60)));

    // Los selects se rellenan por fetch; esperamos a que tengan opciones.
    const esperar = setInterval(() => {
        if (modelSelect?.options.length || agentModelSelect?.options.length) {
            refrescar();
            clearInterval(esperar);
        }
    }, 300);
    setTimeout(() => clearInterval(esperar), 12000);
    refrescar();
})();

// --- Iconos SVG en vez de emoji ------------------------------------------
// Los emoji como iconos son la señal más clara de "esto es un prototipo":
// cada sistema los dibuja distinto y no comparten trazo ni peso.
const TRAZOS = {
    user: '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 4-6 8-6s8 2 8 6"/>',
    agent_memory: '<rect x="4" y="8" width="16" height="12" rx="2"/><path d="M12 4v4M9 14h.01M15 14h.01"/>',
    projects: '<path d="M3 7h6l2 2h10v10H3z"/>',
    learning: '<path d="M12 4a4 4 0 0 0-4 4v1a3 3 0 0 0 0 6v1a4 4 0 0 0 8 0v-1a3 3 0 0 0 0-6V8a4 4 0 0 0-4-4z"/>',
    episodes: '<path d="M4 4h13a3 3 0 0 1 3 3v13H7a3 3 0 0 1-3-3z"/><path d="M8 4v16"/>',
    facts: '<path d="M12 2l2.4 7.4H22l-6 4.4 2.3 7.2L12 16.4 5.7 21l2.3-7.2-6-4.4h7.6z"/>',
    preferences: '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2"/>',
    skills: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4"/><circle cx="12" cy="12" r="1"/>',
    daily_log: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
    personality_evolution: '<path d="M12 3l1.8 5.6L19 10l-5.2 1.4L12 17l-1.8-5.6L5 10l5.2-1.4z"/><path d="M19 16l.7 2.3L22 19l-2.3.7L19 22l-.7-2.3L16 19l2.3-.7z"/>',
    library: '<path d="M4 5h6v14H4z"/><path d="M11 5h4v14h-4z"/><path d="M16.5 5.7l3.3 13.6"/>',
};

function iconoSvg(clave) {
    const t = TRAZOS[clave];
    if (!t) return '';
    return `<svg class="ico-svg" viewBox="0 0 24 24" aria-hidden="true">${t}</svg>`;
}

// ==========================================================================
// BANCO DE TRABAJO — lo que Violeta está tocando ahora
// Antes el panel derecho era un archivador: datos guardados que miras de vez
// en cuando. Aquí aparece el archivo que lee, el cambio que propone y la
// salida del comando que corre. Apruebas mirando, no fiándote de una frase.
// ==========================================================================
const bancoCuerpo = document.getElementById('banco-cuerpo');
const MAX_PIEZAS = 8;

function bancoVaciar() {
    if (!bancoCuerpo) return;
    bancoCuerpo.innerHTML = '<div class="banco-vacio">Aquí verás lo que Violeta toque: '
        + 'archivos que lea, cambios que proponga, comandos que ejecute.</div>';
}
document.getElementById('banco-limpiar')?.addEventListener('click', bancoVaciar);

function bancoAnadir(sello, ruta, cuerpoHtml) {
    if (!bancoCuerpo) return;
    bancoCuerpo.querySelector('.banco-vacio')?.remove();
    const pieza = document.createElement('div');
    pieza.className = 'pieza';
    pieza.innerHTML =
        `<div class="pieza-cab">
            <span class="ruta">${escapeHtml(ruta)}</span>
            <span class="sello ${sello.clase}">${escapeHtml(sello.txt)}</span>
         </div>${cuerpoHtml}`;
    bancoCuerpo.prepend(pieza);
    while (bancoCuerpo.children.length > MAX_PIEZAS) bancoCuerpo.lastElementChild.remove();
    bancoCuerpo.scrollTop = 0;
}

const soloNombre = (p) => String(p || '?').split(/[\/]/).pop() || String(p || '?');

function pintarDiff(viejo, nuevo) {
    const linea = (t, cls) => `<span class="dif-linea ${cls}">${escapeHtml(t)}</span>`;
    const menos = String(viejo ?? '').split('\n').map(l => linea(l, 'dif-menos')).join('');
    const mas = String(nuevo ?? '').split('\n').map(l => linea(l, 'dif-mas')).join('');
    return `<pre>${menos}${mas}</pre>`;
}

function recorta(txt, lineas = 24) {
    const l = String(txt ?? '').split('\n');
    const corte = l.slice(0, lineas).join('\n');
    return l.length > lineas ? `${corte}\n… (+${l.length - lineas} líneas)` : corte;
}

// Alimenta el banco desde los eventos del agente.
function bancoDesdeEvento(ev) {
    const a = ev.args || {};
    if (ev.tipo === 'plan') return bancoPlan(ev.plan || ev.texto || ev.detalle);
    if (ev.tipo === 'ejecutando' || ev.tipo === 'necesita_confirmacion') {
        switch (ev.accion) {
            case 'fs_write':
                return bancoAnadir({ clase: 'crear', txt: 'escribir' }, soloNombre(a.path),
                    `<pre>${escapeHtml(recorta(a.content))}</pre>`);
            case 'fs_edit':
                return bancoAnadir({ clase: 'editar', txt: 'editar' }, soloNombre(a.path),
                    pintarDiff(recorta(a.old_text, 12), recorta(a.new_text, 12)));
            case 'shell_run':
                return bancoAnadir({ clase: 'correr', txt: 'comando' }, soloNombre(a.cwd || '·'),
                    `<pre>$ ${escapeHtml(String(a.command ?? ''))}</pre>`);
            case 'fs_delete':
                return bancoAnadir({ clase: 'borrar', txt: 'borrar' }, soloNombre(a.path),
                    `<pre class="salida-mal">Se va a borrar.</pre>`);
            default:
                return bancoGenerico(ev);
        }
    }
    if (ev.tipo === 'resultado') {
        // Lo que devolvió: contenido leído, listado, o salida del comando.
        const cls = ev.ok ? 'salida-ok' : 'salida-mal';
        const bonitos = ['fs_read', 'fs_list', 'fs_search', 'shell_run', 'fs_cwd'];
        const sello = ev.accion === 'shell_run'
            ? { clase: 'correr', txt: 'salida' }
            : bonitos.includes(ev.accion)
                ? { clase: 'leer', txt: 'leído' }
                : { clase: ev.ok ? 'leer' : 'borrar', txt: ev.ok ? 'hecho' : 'falló' };
        const rotulo = (ev.humano || ev.accion || '·').replace(/^[^\s]+\s/, '');
        const cuerpo = ev.detalle
            ? `<pre class="${ev.ok ? '' : cls}">${escapeHtml(recorta(ev.detalle))}</pre>`
            : `<pre class="${ev.ok ? '' : cls}">${ev.ok ? 'sin salida' : 'sin detalle'}</pre>`;
        return bancoAnadir(sello, rotulo || ev.accion, cuerpo);
    }
}

// EL BANCO SE QUEDABA VACIO CON 20 DE LAS 28 HERRAMIENTAS.
//
// Alfa, 6 de septiembre: "el BANCO DE TRABAJO de Violeta aun no veo que haga
// nada... cuando se pone una tarea se deberia visualizar cosas especiales en
// el banco".
//
// Y estaba cableado: reaccionaba a fs_write, fs_edit, shell_run, fs_delete,
// fs_read, fs_list, fs_search y fs_cwd. Ocho. Las otras veinte --web_buscar,
// python_run, biblio_guardar, tareas_crear, las de MCP-- no dejaban rastro,
// asi que una tarea que buscara en internet dejaba el panel en blanco y
// parecia roto aunque el agente estuviera trabajando.
//
// Un panel que no dice nada durante veinte de cada veintiocho acciones no
// esta a medias: esta mal. Todo lo que el agente haga deja rastro; lo que
// tiene pintura propia la conserva, y lo que no, sale generico pero SALE.
function bancoGenerico(ev) {
    const a = ev.args || {};
    const claves = Object.keys(a);
    // Los argumentos, compactos. Un `content` de 5.000 tokens no cabe en una
    // pieza del banco y tampoco aporta: se recorta como todo lo demas.
    const resumen = claves.length
        ? claves.map(function (k) {
            const v = a[k];
            const txt = typeof v === 'string' ? v : JSON.stringify(v);
            return k + ': ' + recorta(String(txt ?? ''), 3);
          }).join('\n')
        : '(sin argumentos)';
    bancoAnadir({ clase: 'correr', txt: (ev.accion || 'paso').split('_')[0] },
        soloNombre(a.path || a.ruta || a.query || a.nombre || ev.accion || '·'),
        `<pre>${escapeHtml(resumen)}</pre>`);
}

// El plan, arriba del todo, cuando el modelo lo anuncia. Es lo que convierte
// el banco en algo que se mira MIENTRAS trabaja y no solo despues.
function bancoPlan(texto) {
    if (!texto) return;
    bancoAnadir({ clase: 'editar', txt: 'plan' }, 'lo que va a hacer',
        `<div class="banco-plan">${escapeHtml(String(texto))}</div>`);
}

// ==========================================================================
// MOTORES — que Violeta arranque sola lo que necesita
// Antes, si llama.cpp estaba caído, el modelo de agente cambiaba EN SILENCIO
// a otro de Ollama. Alfa veía "dolphin-llama3" sin haberlo pedido y sin saber
// por qué. Ahora se dice, y se ofrece arrancarlo.
// ==========================================================================
let motoresCache = {};

async function cargarMotores() {
    try {
        motoresCache = await (await fetch('/api/motores')).json();
    } catch { motoresCache = {}; }
    return motoresCache;
}

// ¿El backend de agente elegido necesita un motor que está caído?
function motorQueFalta() {
    const backend = agentBackendSelect?.value;
    const m = motoresCache[backend];
    return (m && !m.vivo) ? { clave: backend, ...m } : null;
}

async function arrancarMotor(clave) {
    const m = motoresCache[clave] || {};
    cliPrint(`⚙️ Arrancando ${m.nombre || clave}…`, 'cli-warn');
    if (m.aviso) cliPrint(`   ${m.aviso}`, 'cli-dim');
    avatarSet('ejecutando');

    const r = await (await fetch(`/api/motores/${encodeURIComponent(clave)}/arrancar`,
                                 { method: 'POST' })).json();
    if (!r.success) {
        cliPrint(`❌ ${r.error}`, 'cli-err');
        avatarSet('error', 3000);
        return false;
    }
    if (r.ya_estaba) {
        cliPrint(`✓ ${r.mensaje}`, 'cli-ok');
        avatarSet('reposo');
        return true;
    }

    // Esperar a que responda, contando el tiempo para que la espera no
    // parezca un cuelgue.
    const t0 = Date.now();
    const linea = cliPrint('   cargando… 0s', 'cli-dim');
    for (let i = 0; i < 90; i++) {
        await new Promise(r => setTimeout(r, 2000));
        const seg = Math.round((Date.now() - t0) / 1000);
        linea.textContent = `   cargando… ${seg}s`;
        await cargarMotores();
        if (motoresCache[clave]?.vivo) {
            linea.remove();
            cliPrint(`✓ ${m.nombre || clave} listo en ${seg}s`, 'cli-ok');
            avatarSet('reposo');
            await fetchBackendModels?.();
            return true;
        }
    }
    linea.remove();
    cliPrint('⚠ El motor tarda más de lo normal. Sigue cargando en segundo plano.', 'cli-warn');
    avatarSet('reposo');
    return false;
}

// Antes de lanzar una instrucción agéntica, asegurarse de que hay motor.
async function asegurarMotor() {
    await cargarMotores();
    const falta = motorQueFalta();
    if (!falta) return true;
    cliPrint(`⚠ ${falta.nombre} no está en marcha.`, 'cli-warn');
    const arrancar = await cliConfirm(`¿Arranco ${falta.nombre}?`);
    if (!arrancar) {
        cliPrint('Sin ese motor usaré el modelo de chat, que es menos capaz.', 'cli-dim');
        return false;
    }
    return await arrancarMotor(falta.clave);
}

// Comando para arrancar motores a mano, sin esperar a necesitarlos.
COMANDOS['/motor'] = {
    ayuda: 'arranca el modelo pesado (o dime /motor para ver el estado)',
    async run(linea) {
        await cargarMotores();
        const claves = Object.keys(motoresCache);
        if (!claves.length) return cliPrint('No hay motores declarados en data/motores.json', 'cli-warn');

        const pedido = linea.split(/\s+/)[1];
        if (!pedido) {
            cliPrint('Motores:', 'cli-warn');
            claves.forEach(k => {
                const m = motoresCache[k];
                cliPrintHtml(`<span class="cli-dim">   ${m.vivo ? '●' : '○'} ${escapeHtml(k)}  ${escapeHtml(m.nombre || '')}  ${m.vivo ? 'en marcha' : 'parado'}</span>`);
            });
            cliPrint('Usa /motor <clave> para arrancar uno.', 'cli-dim');
            return;
        }
        if (!motoresCache[pedido]) return cliPrint(`No conozco el motor "${pedido}".`, 'cli-warn');
        await arrancarMotor(pedido);
    },
};

// ==========================================================================
// ESCRITURA EN VIVO EN EL CHAT
// El modelo escupe a tirones: 40 caracteres de golpe, pausa, 12 mas. Pintarlo
// tal cual se ve como una maquina. Los fragmentos entran a una cola y salen a
// ritmo constante, como escribe una persona rapida. Si la cola se acumula,
// acelera: nunca vamos por detras del modelo.
// ==========================================================================
let burbujaViva = null, colaChat = '', tecleoChat = null, textoChat = '';

// AUTO-DESPLAZARSE SOLO SI YA ESTABAS ABAJO.
//
// Cada tic de la escritura en vivo hacia `scrollTop = scrollHeight`. Si Alfa
// subia a leer mientras Violeta seguia escribiendo --una tabla larga tarda
// minutos-- lo devolvia abajo cada pocos milisegundos. Su conclusion fue que
// la aplicacion se bugueaba y no le dejaba desplazarse, y tenia razon.
//
// Ahora: si estas abajo, te sigue; si has subido, te deja en paz y aparece un
// boton para volver cuando quieras.
const MARGEN_ABAJO = 60;

// El tiempo, en la unidad que se lee de un vistazo. Segundos por debajo del
// minuto («18 s»), minutos y segundos por encima («2:41»). Un «161 s» hay que
// dividirlo mentalmente, y esto es una referencia para comparar, no un dato
// que nadie vaya a sumar.
// Deja el tiempo escrito en la ULTIMA burbuja de Violeta.
//
// Se busca al final y no se guarda una referencia a proposito: entre que
// empieza el turno y termina pueden haber pasado un aviso de adjuntos, una
// confirmacion o un error, y cualquiera de esos habria dejado la referencia
// apuntando a la burbuja equivocada. La ultima que hay al acabar es, por
// definicion, la que acaba de terminar.
function sellarTiempo(desde) {
    if (!desde) return;
    const burbujas = document.querySelectorAll('#chat-messages .message.assistant');
    const ultima = burbujas[burbujas.length - 1];
    if (!ultima || ultima.querySelector('.msg-tiempo')) return;
    const s = document.createElement('span');
    s.className = 'msg-tiempo';
    s.textContent = relojCorto(Date.now() - desde);
    s.title = 'Lo que tardo esta respuesta, de punta a punta';
    ultima.appendChild(s);
}

function relojCorto(ms) {
    const s = Math.round(ms / 1000);
    if (s < 60) return s + ' s';
    return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0');
}

function pegadoAbajo(el) {
    return el.scrollHeight - el.scrollTop - el.clientHeight < MARGEN_ABAJO;
}

// Sirve para CUALQUIER scroller, y no por gusto de generalizar: el terminal
// del agente tenia los dos mismos problemas que tenia el chat —`scrollTop =
// scrollHeight` en cada linea impresa, y ningun boton para volver— y es donde
// mas texto corre, porque una tanda de doce pasos escribe sin parar. Copiar
// las tres funciones habria dejado dos versiones que se separan en cuanto se
// toque una.
function irAbajo(el, forzar) {
    if (forzar || pegadoAbajo(el)) {
        el.scrollTop = el.scrollHeight;
        botonVolverAbajo(false, el);
    } else {
        botonVolverAbajo(true, el);
    }
}

function botonVolverAbajo(mostrar, scroller) {
    const cual = scroller || chatMessages;
    if (!cual) return;
    const id = 'volver-abajo-' + (cual.id || 'chat');
    let b = document.getElementById(id);
    if (!b && mostrar) {
        b = document.createElement('button');
        b.id = id;
        b.className = 'volver-abajo';
        b.title = 'Volver al último mensaje';
        b.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M12 5v14M19 12l-7 7-7-7"/></svg> <span class="va-txt">volver al final</span>';
        b.addEventListener('click', () => {
            // Aqui SI suave: es un gesto deliberado de Alfa, no el
            // seguimiento automatico.
            cual.scrollTo({ top: cual.scrollHeight, behavior: 'smooth' });
            botonVolverAbajo(false, cual);
        });
        // DENTRO del scroller, no al lado. Como `sticky` solo funciona
        // dentro del elemento que hace scroll, colgarlo del padre obligaba a
        // colocarlo a ojo, y el ojo se quedo viejo cuando el promptiador
        // crecio.
        cual.appendChild(b);
    }
    if (b) {
        b.hidden = !mostrar;
        // EL RÓTULO DEPENDE DE QUÉ ESTÁ PASANDO, y no es un adorno.
        //
        // Ponía siempre «sigue escribiendo», que describe UN caso: Violeta
        // está generando y Alfa se ha ido hacia arriba. Pero el caso que él
        // pidió el 15 de septiembre es el otro y es el más frecuente: subió a
        // releer algo con la conversación quieta, y ahí «sigue escribiendo» no
        // significa nada. Es volver al presente.
        const txt = b.querySelector('.va-txt');
        if (txt) {
            txt.textContent = (typeof isProcessing !== 'undefined' && isProcessing)
                ? 'sigue escribiendo' : 'volver al final';
        }
        // Siempre el ultimo: si llegan lineas nuevas despues, el boton se
        // quedaria en medio de la conversacion.
        if (mostrar && b.nextSibling) cual.appendChild(b);
    }
}

// QUE APAREZCA TAMBIÉN AL SUBIR CON LA RUEDA, no sólo cuando llega texto.
//
// Hasta el 15 de septiembre de 2026 `botonVolverAbajo` sólo se llamaba desde
// `irAbajo()`, y eso se dispara cuando LLEGA contenido nuevo. O sea que en el
// caso de Alfa —subir a releer con la conversación parada— no aparecía nunca:
// no llegaba nada que lo encendiera. Tenía botón y no había forma de verlo.
//
// El listener es `passive` y se desactiva solo entre cuadros: `scroll` dispara
// decenas de veces por gesto y aquí se toca el DOM.
function vigilarScroll(el) {
    if (!el || el.dataset.vigilado) return;
    el.dataset.vigilado = '1';
    let pedido = false;
    el.addEventListener('scroll', function () {
        if (pedido) return;
        pedido = true;
        requestAnimationFrame(function () {
            pedido = false;
            botonVolverAbajo(!pegadoAbajo(el), el);
        });
    }, { passive: true });
}

// LA MARCA DE PARADA.
//
// El texto `_[parado por ti]_` viaja dentro de la respuesta —y se GUARDA en
// la conversacion— porque es lo unico que explica el hueco cuando Alfa
// recarga y ve su mensaje sin respuesta debajo. Pero en cursiva, al final de
// un parrafo, se pierde: parecia parte de lo que estaba diciendo Violeta.
//
// Asi que se convierte aqui, despues de componer el markdown, en una marca de
// verdad. Se hace en UN sitio y sobre el HTML ya pintado, que es lo que hace
// que en vivo y al recargar se vea exactamente igual: los dos caminos pasan
// por aqui.
// Se busca el CORCHETE, no una cursiva. Lo escribi buscando un `<em>` dando
// por hecho que `_esto_` era cursiva, y al probarlo en el navegador resulto
// que nuestro markdown no hace cursiva con guiones bajos: `MD.render` devolvia
// «_[parado por ti]_» tal cual, con los guiones a la vista. O sea que la marca
// no se pintaba nunca Y ademas Alfa llevaba viendo los guiones desde ayer.
// Por eso el aviso ya no lleva guiones: no vale la pena fingir un formato que
// el renderizador no entiende.
const RE_PARADA = /^\s*\[\s*(parado\b[^\]]*)\]\s*$/i;

function marcarParada(el) {
    if (!el) return el;
    el.querySelectorAll('p, div, span, em, i').forEach(function (n) {
        // Solo nodos de texto puro: si tiene hijos con contenido, el corchete
        // es parte de algo mas y no se toca.
        if (n.children.length) return;
        const m = RE_PARADA.exec(n.textContent || '');
        if (!m) return;
        const marca = document.createElement('div');
        marca.className = 'parada-marca';
        marca.innerHTML =
            '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">'
            + '<rect x="6" y="6" width="12" height="12" rx="2"/></svg>'
            + '<span></span>';
        // El texto tal cual lo mando el servidor: es el que distingue «parado
        // por ti» de «parado antes de que llegara a escribir nada», y esa
        // diferencia es justo la que Alfa necesita para saber si le falta
        // media respuesta o si no llego a haber ninguna.
        marca.querySelector('span').textContent = m[1].trim();
        n.replaceWith(marca);
    });
    return el;
}

function abrirBurbuja() {
    if (burbujaViva) return;
    const div = document.createElement('div');
    div.className = 'message assistant';
    div.innerHTML = '<div class="message-content"></div>';
    chatMessages.appendChild(div);
    burbujaViva = div.querySelector('.message-content');
    textoChat = '';

    let anterior = performance.now();
    tecleoChat = setInterval(function () {
        const ahora = performance.now();
        const ms = ahora - anterior;
        anterior = ahora;
        if (!burbujaViva || !colaChat.length) return;
        const cuantos = cuantosToca(colaChat.length, ms);
        textoChat += colaChat.slice(0, cuantos);
        colaChat = colaChat.slice(cuantos);
        burbujaViva.textContent = textoChat;
        irAbajo(chatMessages);
    }, PASO_MS);
}

function cerrarBurbuja(extra, limpio) {
    if (!burbujaViva) return;
    clearInterval(tecleoChat);
    tecleoChat = null;
    // Lo que quede en la cola se vuelca: jamas perder texto por la animacion.
    // Si el servidor manda el texto ya limpio (sin razonamiento, sin bucle),
    // ese manda: en vivo no se puede saber que un parrafo era pensamiento
    // hasta que llega el cierre, asi que al terminar se corrige.
    const enVivo = textoChat + colaChat;
    const completo = (limpio || enVivo) + (extra || '');
    // Mientras escribe va como TEXTO —una tabla a medias no se puede pintar—
    // y al terminar se compone: cabeceras, tablas, codigo. El markdown se
    // renderiza aqui y no antes por eso.
    if (typeof MD !== 'undefined') {
        burbujaViva.innerHTML = MD.render(completo);
        if (window.Copiar) Copiar.marcar(burbujaViva, completo);
        marcarParada(burbujaViva);
    } else {
        burbujaViva.textContent = completo;
    }
    colaChat = '';
    const el = burbujaViva;
    burbujaViva = null;
    irAbajo(chatMessages);
    return el;
}

// Consume /api/chat/stream y devuelve el resultado final.
// Esc para parar. Es la tecla que todo el mundo prueba primero, y hoy no
// hacia nada mientras Violeta trabajaba.
document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape' || !isProcessing) return;
    // Si hay un panel abierto, Esc es suyo: cerrarlo es lo que espera Alfa.
    if (document.querySelector('.modal-overlay.active')) return;
    if (document.getElementById('cli-panel')?.classList.contains('open')) return;
    pedirParar();
});

async function chatStream(cuerpo) {
    const resp = await fetch('/api/chat/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(cuerpo),
    });
    if (!resp.ok || !resp.body) return { error: 'el servidor respondio ' + resp.status };

    const lector = resp.body.getReader();
    const dec = new TextDecoder();
    let buffer = '', final = null, primerTexto = true;

    while (true) {
        const { done, value } = await lector.read();
        if (done) break;
        buffer += dec.decode(value, { stream: true });
        let corte;
        while ((corte = buffer.indexOf('\n\n')) !== -1) {
            const bruto = buffer.slice(0, corte);
            buffer = buffer.slice(corte + 2);
            const linea = bruto.split('\n').find(function (l) { return l.startsWith('data: '); });
            if (!linea) continue;
            let ev;
            try { ev = JSON.parse(linea.slice(6)); } catch { continue; }

            if (ev.tipo === 'texto') {
                if (primerTexto) {
                    removeTypingIndicator();
                    abrirBurbuja();
                    avatarSet('hablando');
                    // La frontera entre «esperando» y «escribiendo»: es la
                    // que separa los 20 s de leer el prompt de los 32 de
                    // generar, y la que contesta «esta rota o esta cargando».
                    if (window.Indicadores) Indicadores.primerToken();
                    if (window.Tablero) Tablero.fase('escribiendo');
                    primerTexto = false;
                }
                colaChat += ev.fragmento;
            } else if (ev.tipo === 'razonando') {
                // Lo único que llega mientras el modelo piensa. No es texto y
                // no entra en la burbuja: va a la barra, para que se vea que
                // está viva y cuánto lleva. Ver backends/ollama_backend.py.
                if (window.Indicadores) Indicadores.pensando(ev.tokens);
            } else if (ev.tipo === 'adjuntos') {
                // LO QUE SE RECORTO SE DICE ANTES DE LA RESPUESTA, no despues.
                // Si de un log de 4.000 lineas el modelo solo vio 199, Alfa
                // tiene que saberlo antes de creerse lo que lea, no al
                // terminar de leerlo.
                (ev.avisos || []).forEach(function (a) {
                    if (window.Avisos) Avisos.poner(a, 'violeta', 'Adjuntos', 'adj');
                });
            } else if (ev.tipo === 'fin') {
                final = ev;
                // EL ANIMO QUE ELLA DECLARO. Se enciende al terminar de leer
                // la respuesta, que es cuando Alfa la esta mirando. Y si no
                // declaro nada, el LED se queda como estaba: aqui NO se
                // inventa un animo, que es la mitad honesta de la idea.
                if (ev.animo && window.VioletaAnimo) VioletaAnimo.poner(ev.animo);
                // LOS TOKENS DE VERDAD, los que conto el motor. El contador
                // de contexto los prefiere a su propia estimacion. Ver
                // ui/js/cuentas.js y core/cuentas.py.
                if (ev.cuentas && window.VioletaCuentas) {
                    VioletaCuentas.poner(ev.cuentas, 'chat');
                }
            } else if (ev.tipo === 'error') {
                final = { error: ev.error };
            }
        }
    }
    return final || { error: 'el servidor corto el stream sin decir como acabo' };
}


// ==========================================================================
// EL TERMINAL SE ARRASTRA
// Era una franja fija de 380px. Alfa lo dijo claro: "que yo pueda ampliar la
// ventana del terminal". Se arrastra el separador, y ademas hay tres medidas
// de siempre para no tener que apuntar con el raton cada vez.
//
// La altura se recuerda: repartir la pantalla es una decision, y una decision
// que hay que repetir en cada arranque acaba siendo una molestia.
// ==========================================================================
(function repartirPantalla() {
    const sep = document.getElementById('cli-separador');
    const panel = document.getElementById('cli-panel');
    const centro = panel?.parentElement;
    if (!sep || !panel || !centro) return;

    const MINIMO = 120;
    const guardar = (px) => { try { localStorage.setItem('violeta.cli.alto', px); } catch (e) {} };
    // `main` devolvia 0 en getBoundingClientRect —es hijo flex sin altura
    // propia— y todo se quedaba clavado en el minimo. La ventana no miente.
    const disponible = () => {
        const alto = centro.getBoundingClientRect().height;
        return alto > 200 ? alto : window.innerHeight - 60;
    };

    // LO QUE NO ES TERMINAL SE MIDE, NO SE SUPONE.
    //
    // "Pantalla completa" restaba 140px fijos y las partes fijas del centro
    // --cabecera, barra de escribir, separador y el minimo de la zona de
    // mensajes-- suman 174 o mas segun el tema. El critico del 2026-09-07 lo
    // midio: panel de 810px correcto, borde inferior en y=1024 en un viewport
    // de 950. El prompt del terminal quedaba 74px fuera de la pantalla,
    // invisible e inaccesible. Un numero a mano que depende del CSS envejece
    // con el primer cambio de CSS; medirlo no.
    const reservado = () => {
        let total = 0;
        for (const el of centro.children) {
            if (el === panel || el === sep) continue;
            const cs = getComputedStyle(el);
            if (cs.display === 'none') continue;
            // La zona de mensajes se encoge hasta su minimo: se reserva ese.
            if (el.id === 'chat-messages' || el.classList.contains('chat-messages')) {
                total += Math.max(40, parseFloat(cs.minHeight) || 0);
                continue;
            }
            total += el.getBoundingClientRect().height;
        }
        total += sep.getBoundingClientRect().height || 6;
        return Math.max(140, Math.round(total));
    };

    // SOLO EL AGENTE: el chat se va del todo.
    //
    // Alfa: «al modo agente le falta un modo que diga pantalla completa y suba
    // hasta donde empieza la linea superior del espacio del chat, esto para
    // cuando no necesito ya manejar chat sino solo modo agente».
    //
    // Va como un modo MAS, no sustituyendo a «pantalla completa»: ese deja
    // 140px de chat a proposito —un terminal que tapa la conversacion entera
    // no deja ver de que se hablaba— y sigue siendo lo correcto casi siempre.
    // Lo que pide Alfa es poder pasarse ese tope cuando ya no quiere el chat,
    // y eso es decision suya, no del tope.
    function soloAgente(si) {
        const app = document.querySelector('.app');
        // SI SE OCULTA EL CHAT, EL TERMINAL TIENE QUE ESTAR ABIERTO.
        //
        // Sin esto el modo dejaba la pantalla EN NEGRO: oculta todo lo del
        // chat menos el terminal, y si el terminal estaba cerrado no quedaba
        // nada. Medido el 12 de septiembre, reproduciendo lo que le paso a
        // Alfa: cero elementos visibles y ningun boton que pulsar para salir.
        //
        // Y ademas se guardaba, asi que recargar no lo arreglaba. Un estado
        // roto que persiste es peor que uno roto: del segundo se sale
        // recargando, del primero no se sale.
        if (si) panel.classList.add('open');
        if (app) app.classList.toggle('solo-agente', si);
        document.getElementById('cli-solo')?.classList.toggle('activa', si);
        try { localStorage.setItem('violeta.cli.solo', si ? '1' : '0'); } catch (e) {}
        if (si) {
            panel.style.height = '';   // lo llena la CSS
        } else {
            poner(panel.getBoundingClientRect().height || disponible() / 2);
        }
    }

    // LA RED DE SEGURIDAD.
    //
    // Lo de arriba deberia bastar, pero el fallo de ayer no fue que faltara
    // una linea: fue que un modo se apoyaba en algo que nadie comprobaba. Esto
    // comprueba lo que importa de verdad —que se vea ALGO— y deshace el modo
    // si no. Vale para este caso y para el siguiente que se me ocurra.
    function comprobarQueSeVeAlgo() {
        const centro = document.querySelector('.chat-main');
        if (!centro) return;
        const app = document.querySelector('.app');
        if (!app || !app.classList.contains('solo-agente')) return;
        // ¿Alguna vista del centro ocupada? Si estamos en biblioteca o memoria,
        // el chat puede estar vacio con toda la razon.
        const otraVista = app.dataset.vista && app.dataset.vista !== 'chat';
        if (otraVista) return;
        const algo = [...centro.children].some(
            (el) => el.getBoundingClientRect().height > 5);
        if (algo) return;
        soloAgente(false);
        if (window.Avisos) {
            Avisos.poner('El modo «solo el agente» se quedaba sin nada que '
                + 'enseñar con el terminal cerrado, asi que te devuelvo el chat.',
                'violeta', 'Paneles', 'solo');
        }
    }
    // Al arrancar y cada vez que cambia la clase: es cuando puede romperse.
    setTimeout(comprobarQueSeVeAlgo, 800);
    document.addEventListener('click', function () {
        setTimeout(comprobarQueSeVeAlgo, 120);
    }, true);
    function estaSolo() {
        try { return localStorage.getItem('violeta.cli.solo') === '1'; }
        catch (e) { return false; }
    }

    function poner(px, recordar = true) {
        // Tocar el alto saca del modo «solo el agente»: si Alfa arrastra el
        // separador es que quiere volver a repartir.
        if (document.querySelector('.app.solo-agente')) soloAgente(false);
        // Al chat siempre le quedan 140px: un terminal a pantalla completa que
        // tapa la conversacion entera no deja ver de que se estaba hablando.
        // Para pasarse de ahi esta el modo de arriba, que es explicito.
        const alto = Math.max(MINIMO, Math.min(disponible() - reservado(), px));
        panel.style.height = alto + 'px';
        if (recordar) guardar(alto);
        marcar(alto);
    }

    function marcar(alto) {
        const h = disponible();
        const cerca = (a, b) => Math.abs(a - b) < 40;
        const medidas = {
            'cli-tercio': h / 3, 'cli-mitad': h / 2, 'cli-todo': h - reservado(),
        };
        for (const [id, valor] of Object.entries(medidas)) {
            document.getElementById(id)?.classList.toggle('activa', cerca(alto, valor));
        }
    }

    let arrastrando = false;
    sep.addEventListener('mousedown', function (e) {
        arrastrando = true;
        sep.classList.add('arrastrando');
        document.body.style.cursor = 'row-resize';
        document.body.style.userSelect = 'none';
        e.preventDefault();
    });
    document.addEventListener('mousemove', function (e) {
        if (!arrastrando) return;
        // Se mide desde ABAJO: el raton marca donde empieza el terminal.
        poner(centro.getBoundingClientRect().bottom - e.clientY, false);
    });
    document.addEventListener('mouseup', function () {
        if (!arrastrando) return;
        arrastrando = false;
        sep.classList.remove('arrastrando');
        document.body.style.cursor = '';
        document.body.style.userSelect = '';
        guardar(panel.getBoundingClientRect().height);
    });

    // Con el teclado tambien: las flechas mueven el separador de 40 en 40.
    sep.addEventListener('keydown', function (e) {
        const alto = panel.getBoundingClientRect().height;
        if (e.key === 'ArrowUp') { poner(alto + 40); e.preventDefault(); }
        if (e.key === 'ArrowDown') { poner(alto - 40); e.preventDefault(); }
    });

    document.getElementById('cli-tercio')?.addEventListener('click', () => poner(disponible() / 3));
    document.getElementById('cli-mitad')?.addEventListener('click', () => poner(disponible() / 2));
    document.getElementById('cli-todo')?.addEventListener('click', () => poner(disponible() - reservado()));
    document.getElementById('cli-solo')?.addEventListener('click', function () {
        soloAgente(!document.querySelector('.app.solo-agente'));
    });
    if (estaSolo()) soloAgente(true);
    // Para que el boton de Chat pueda sacar de aqui: ese boton significa
    // «quiero el chat», y tiene que cumplirlo aunque haya un modo puesto.
    window.violetaSoloAgente = soloAgente;

    // Lo que dejo puesto la ultima vez.
    try {
        const guardado = parseInt(localStorage.getItem('violeta.cli.alto'), 10);
        if (guardado > 0) panel.style.height = guardado + 'px';
    } catch (e) {}

    // El separador solo se ve con el terminal abierto: si no, es una franja
    // gris que no hace nada.
    const verSeparador = () => sep.classList.toggle('visible', panel.classList.contains('open'));
    new MutationObserver(verSeparador).observe(panel, { attributes: true,
                                                        attributeFilter: ['class'] });
    verSeparador();
})();


// ==========================================================================
// EL INTERRUPTOR DE LA RAM
// Alfa lo pidio el 2026-09-02 en mitad de una llamada: iba a cargar un modelo
// en LM Studio y Violeta tenia 19 GB ocupados con qwen3-coder. La unica forma
// de recuperarlos era matar el servidor, que es un martillazo -- se pierde la
// sesion y no sabes si quedo algo colgado.
//
// Dormida suelta TODOS los modelos de Ollama, los suyos y los que no, y deja
// de cargarlos. La aplicacion sigue en pie: el tablero, la biblioteca y la
// memoria no necesitan un modelo. Lo unico que no puede es pensar, y lo dice.
// ==========================================================================
(function interruptorDeRam() {
    const boton = document.getElementById('btn-reposo');
    const texto = document.getElementById('reposo-texto');
    const nota = document.getElementById('reposo-nota');
    const app = document.querySelector('.app');
    if (!boton) return;

    function pintar(e) {
        const durmiendo = !!e.dormida;
        // TRES ESTADOS, NO DOS. El interruptor puede estar puesto y Violeta
        // estar trabajando igual, porque el modelo elegido corre fuera de esta
        // maquina. El 12 de octubre de 2026 Alfa estaba en modo agente con
        // gpt-oss:120b-cloud --creando carpetas, escribiendo ficheros-- y este
        // panel decia DORMIDA en gris con un boton de DESPERTAR.
        //
        // Las dos frases eran verdad por separado y juntas mentian: el panel
        // contesta «¿puedo escribirle ahora?», y decia que no cuando era que si.
        const nube = !!e.nube;
        const quieta = durmiendo && !nube;

        boton.setAttribute('aria-pressed', durmiendo ? 'true' : 'false');
        texto.textContent = durmiendo ? 'Despertar' : 'Liberar RAM';
        boton.title = nube
            ? 'Violeta trabaja por la nube: no gasta ni RAM ni GPU de esta maquina'
            : durmiendo
            ? 'Violeta esta dormida: no cargara ningun modelo hasta que la despiertes'
            : 'Suelta los modelos y libera la RAM y la GPU';
        // La clase `dormida` lo pinta todo en gris. Solo cuando esta quieta de
        // verdad: si sigue puesta trabajando por la nube, da igual lo que diga
        // el rotulo, porque lo que Alfa mira es el color.
        app?.classList.toggle('dormida', quieta);
        app?.classList.toggle('en-nube', nube);

        const estado = document.getElementById('avatar-estado');
        if (estado) estado.textContent = nube ? 'NUBE' : durmiendo ? 'DORMIDA' : 'LISTA';
        window.violetaAvatar?.setEstado?.(nube ? 'nube' : durmiendo ? 'dormida' : 'reposo');

        // El numero es lo que Alfa mira cuando esta a punto de cargar otro
        // modelo. "Dormida" a secas no le dice si le cabe.
        const trozos = [];
        if (nube) trozos.push('Trabajando por la nube, sin gastar esta maquina');
        else if (durmiendo) trozos.push('No cargara ningun modelo');
        if (e.libre_gb != null) trozos.push(`${e.libre_gb} GB libres de ${e.total_gb}`);
        if (!durmiendo && e.modelos?.length) {
            trozos.push(e.modelos.map(m => `${m.nombre} (${m.gb} GB)`).join(', '));
        }
        nota.textContent = trozos.join(' · ');
        nota.hidden = !trozos.length;
    }

    async function mirar() {
        try { pintar(await (await fetch('/api/reposo')).json()); } catch (e) {}
    }

    boton.addEventListener('click', async function () {
        boton.disabled = true;
        const iba = boton.getAttribute('aria-pressed') === 'true';
        texto.textContent = iba ? 'Despertando…' : 'Soltando…';
        try {
            const r = await fetch('/api/reposo', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ dormir: !iba }),
            });
            const e = await r.json();
            pintar(e);
            if (e.dormida && e.soltados?.length) {
                nota.textContent = `Solte ${e.soltados.join(', ')} · `
                    + `${e.libre_gb} GB libres de ${e.total_gb}`;
                nota.hidden = false;
            }
        } catch (err) {
            nota.textContent = 'No pude hablar con el servidor.';
            nota.hidden = false;
        } finally {
            boton.disabled = false;
        }
    });

    mirar();
    // Cada medio minuto: si Alfa carga algo por fuera, el numero de GB libres
    // que ve aqui tiene que ser el de verdad y no el de hace diez minutos.
    setInterval(mirar, 30000);
})();

// Los dos scrollers que tienen historial que releer: el chat y el terminal del
// agente. Se engancha al final del archivo, cuando `cliOutput` ya existe.
vigilarScroll(chatMessages);
vigilarScroll(typeof cliOutput !== 'undefined' ? cliOutput : null);
