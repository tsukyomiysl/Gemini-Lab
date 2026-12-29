// Запуск фронта (из папки "gemini api"):
// python3 -m http.server 5500 --directory frontend
// Открыть в браузере: http://127.0.0.1:5500/ (обновить без кэша: Cmd + Shift + R)

const $ = id => document.getElementById(id);
const api = localStorage.getItem('gemini_api_url') || '/api';
let token = localStorage.getItem('gemini_token');
let currentChatId = null;
let register = false, historyVersion = 0, chatVersion = 0, toastTimer;
let currentUser = null;
let chatListCache = [];
const activeChats = new Map();
let selectedFiles = [];
const MAX_TOTAL_BYTES = 10 * 1024 * 1024;
const ALLOWED_TYPES = ['image/jpeg', 'image/png', 'image/webp'];
const input = $('prompt');
const markdown = window.markdownit({html: false, breaks: true}).disable('image');
markdown.validateLink = url => /^https?:\/\//i.test(url);

function renderModelText(content, text) {
  content.classList.add('model-text');
  content.innerHTML = markdown.render(text || '');
  for (const link of content.querySelectorAll('a')) {
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
  }
  decorateCodeBlocks(content);
}

function decorateCodeBlocks(container) {
  for (const pre of container.querySelectorAll('pre')) {
    if (pre.parentElement?.classList.contains('code-block')) continue;
    const code = pre.querySelector('code');
    const langMatch = code?.className.match(/language-([\w+-]+)/);
    const lang = langMatch ? langMatch[1] : 'code';

    const wrap = document.createElement('div');
    wrap.className = 'code-block';

    const head = document.createElement('div');
    head.className = 'code-block-head';

    const langEl = document.createElement('span');
    langEl.className = 'code-lang';
    langEl.textContent = lang;

    const copyBtn = document.createElement('button');
    copyBtn.type = 'button';
    copyBtn.className = 'code-copy';
    copyBtn.innerHTML = '<svg aria-hidden="true"><use href="#copy"/></svg><span>Копировать</span>';
    copyBtn.onclick = async () => {
      try {
        await navigator.clipboard.writeText(code?.textContent ?? pre.textContent ?? '');
        copyBtn.innerHTML = '<svg aria-hidden="true"><use href="#check"/></svg><span>Скопировано</span>';
        setTimeout(() => {
          copyBtn.innerHTML = '<svg aria-hidden="true"><use href="#copy"/></svg><span>Копировать</span>';
        }, 1800);
      } catch {
        notify('Не удалось скопировать код');
      }
    };

    head.append(langEl, copyBtn);
    pre.parentNode.insertBefore(wrap, pre);
    wrap.append(head, pre);
  }
}

function openLightbox(src, alt) {
  if (!src) return;
  $('lightboxImg').src = src;
  $('lightboxImg').alt = alt || 'Изображение';
  $('lightbox').showModal();
}

function notify(message) {
  $('toast').textContent = message;
  $('toast').hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { $('toast').hidden = true; }, 4500);
}

async function request(path, body, authenticated = true, method = body ? 'POST' : 'GET') {
  const headers = {};
  if (authenticated) headers.Authorization = `Bearer ${token}`;
  if (body && !(body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
    body = JSON.stringify(body);
  }
  const response = await fetch(api + path, {method, headers, body});
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = data?.detail;
    const message = Array.isArray(detail)
      ? detail.map(e => `${e.loc?.join('.')}: ${e.msg}`).join('; ')
      : detail || response.statusText;
    if (authenticated && response.status === 401 && headers.Authorization === `Bearer ${token}`) {
      resetSession();
      openAuth('Сессия истекла. Войди ещё раз.');
    }
    throw new Error(`${response.status} · ${message}`);
  }
  return data;
}

async function health() {
  let ok = false;
  try { ok = (await request('/health', null, false)).status === 'ok'; } catch {}
  $('health').classList.toggle('online', ok);
  $('health').textContent = ok ? 'API подключён' : 'API недоступен';
}

function showMode(signup) {
  register = signup;
  $('title').textContent = signup ? 'Новый аккаунт' : 'Вход в Gemini Lab';
  $('authSubtitle').textContent = signup
    ? 'Создайте аккаунт, чтобы сохранять историю диалогов.'
    : 'Сохраняйте историю диалогов и вложения в одном месте.';
  $('submitLogin').textContent = signup ? 'Зарегистрироваться' : 'Войти';
  $('switch').textContent = signup ? 'Уже есть аккаунт' : 'Создать аккаунт';
  $('password').autocomplete = signup ? 'new-password' : 'current-password';
  $('error').textContent = '';
}

function openAuth(message = '') {
  $('side').classList.remove('open');
  showMode(false);
  $('error').textContent = message;
  $('auth').showModal();
  $('username').focus();
}

function isChatBusy(chatId = currentChatId) {
  return chatId != null && activeChats.has(chatId);
}

function canSubmitComposer() {
  return Boolean(input.value.trim() || selectedFiles.length);
}

function syncComposerLock() {
  const locked = isChatBusy(currentChatId);
  [input, $('attach')].forEach(el => { el.disabled = locked; });
  $('send').disabled = locked || !canSubmitComposer();
  $('attachments').querySelectorAll('button').forEach(btn => { btn.disabled = locked; });
}

function setActiveHeaderTitle(title) {
  $('activeChatTitle').textContent = title || 'Новый диалог';
}

function markChatBusy(chatId, state) {
  const item = document.querySelector(`.chat-item[data-chat-id="${chatId}"]`);
  if (item) item.classList.toggle('busy', state);
}

function setProfileUi(user) {
  currentUser = user;
  const name = user?.user_name || (token ? 'Профиль' : 'Гость');
  $('name').textContent = name;
  $('avatar').textContent = $('profileAvatar').textContent = Array.from(name.trim())[0] || '?';
  $('profileBtn').disabled = !token;
}

function resetSession() {
  token = null;
  localStorage.removeItem('gemini_token');
  activeChats.clear();
  chatListCache = [];
  setProfileUi(null);
  $('login').textContent = 'Войти';
  $('mobileLogin').hidden = false;
  $('credentials').reset();
  clearView();
  loadHistory();
}

function signedIn(name) {
  setProfileUi({user_name: name});
  $('login').textContent = 'Выйти';
  $('mobileLogin').hidden = true;
  loadHistory();
}

$('credentials').onsubmit = async event => {
  event.preventDefault();
  const user = {user_name: $('username').value.trim(), user_password: $('password').value};
  $('submitLogin').disabled = $('switch').disabled = true;
  $('error').textContent = '';
  try {
    if (register) {
      await request('/users', user, false);
      showMode(false);
    }
    const result = await request('/users/login', user, false);
    if (typeof result?.access_token !== 'string' || !result.access_token.trim()) {
      throw new Error('Сервер не вернул токен доступа');
    }
    token = result.access_token;
    localStorage.setItem('gemini_token', token);
    $('password').value = '';
    $('auth').close();
    signedIn(user.user_name);
    request('/users').then(profile => {
      if (token) setProfileUi(profile);
    }).catch(() => {});
    input.focus();
  } catch (err) {
    $('error').textContent = err.message;
  } finally {
    $('submitLogin').disabled = $('switch').disabled = false;
  }
};

$('login').onclick = () => token ? resetSession() : openAuth();
$('mobileLogin').onclick = () => openAuth();
$('switch').onclick = () => showMode(!register);
$('close').onclick = () => $('auth').close();
$('auth').onclose = () => { $('password').value = ''; };
$('toggle').onclick = () => $('side').classList.add('open');
$('shade').onclick = () => $('side').classList.remove('open');

function resize() {
  $('count').textContent = input.value.length;
  input.style.height = 'auto';
  input.style.height = `${input.scrollHeight}px`;
  syncComposerLock();
}

function updatePhotos() {
  const box = $('attachments');
  box.querySelectorAll('img').forEach(img => URL.revokeObjectURL(img.src));
  box.replaceChildren();
  box.hidden = !selectedFiles.length;
  selectedFiles.forEach((photo, index) => {
    const item = document.createElement('div');
    item.className = 'attachment-item';
    const img = new Image();
    img.src = URL.createObjectURL(photo);
    img.width = 38;
    img.height = 38;
    img.alt = photo.name;
    const name = document.createElement('span');
    name.textContent = photo.name;
    name.title = photo.name;
    const remove = document.createElement('button');
    remove.type = 'button';
    remove.textContent = '×';
    remove.disabled = isChatBusy(currentChatId);
    remove.setAttribute('aria-label', `Убрать ${photo.name}`);
    remove.onclick = () => {
      selectedFiles.splice(index, 1);
      updatePhotos();
    };
    item.append(img, name, remove);
    box.append(item);
  });
  syncComposerLock();
}

async function addFiles(fileList) {
  const incoming = Array.from(fileList || []);
  let total = selectedFiles.reduce((sum, f) => sum + f.size, 0);
  let rejectedType = 0, rejectedSize = 0;
  const accepted = [];
  for (const photo of incoming) {
    if (!ALLOWED_TYPES.includes(photo.type) || !photo.size) {
      rejectedType++;
      continue;
    }
    if (total + photo.size > MAX_TOTAL_BYTES) {
      rejectedSize++;
      continue;
    }
    accepted.push(photo);
    total += photo.size;
  }
  const snapshots = await Promise.all(
    accepted.map(async photo => new File(
      [await photo.arrayBuffer()],
      photo.name || `image.${photo.type.split('/')[1] || 'png'}`,
      {type: photo.type, lastModified: photo.lastModified},
    ))
  );
  selectedFiles.push(...snapshots);
  $('file').value = '';
  updatePhotos();
  if (rejectedType) notify('Поддерживаются только непустые JPEG, PNG или WebP');
  else if (rejectedSize) notify('Общий размер файлов не должен превышать 10 МиБ');
}

function clearView() {
  chatVersion++;
  $('messages').querySelectorAll('img').forEach(img => {
    if (img.src.startsWith('blob:')) URL.revokeObjectURL(img.src);
  });
  $('messages').replaceChildren();
  $('feed').hidden = true;
  $('scrollBottom').hidden = true;
  $('topbar').classList.remove('scrolled');
  $('composer').reset();
  currentChatId = null;
  setActiveHeaderTitle('Новый диалог');
  selectedFiles = [];
  $('side').classList.remove('open');
  document.querySelector('nav .active')?.classList.remove('active');
  updatePhotos();
  resize();
  syncComposerLock();
}

function updateFeedChrome() {
  const feed = $('feed');
  if (feed.hidden) {
    $('topbar').classList.remove('scrolled');
    $('scrollBottom').hidden = true;
    return;
  }
  $('topbar').classList.toggle('scrolled', feed.scrollTop > 8);
  const distanceFromBottom = feed.scrollHeight - feed.scrollTop - feed.clientHeight;
  $('scrollBottom').hidden = distanceFromBottom < 140;
}

$('feed').onscroll = updateFeedChrome;
$('scrollBottom').onclick = () => {
  $('feed').scrollTo({top: $('feed').scrollHeight, behavior: 'smooth'});
};

async function fetchFileBlobUrl(fileId) {
  const headers = token ? {Authorization: `Bearer ${token}`} : {};
  const response = await fetch(`${api}/files/${encodeURIComponent(fileId)}`, {headers});
  if (!response.ok) return null;
  const blob = await response.blob();
  return URL.createObjectURL(blob);
}

async function openChat(chatId, row, title) {
  clearView();
  const version = ++chatVersion;
  currentChatId = chatId;
  row?.classList.add('active');
  const cached = chatListCache.find(c => c.chat_id === chatId);
  setActiveHeaderTitle(title || cached?.title || `Чат #${chatId}`);
  $('feed').hidden = false;
  syncComposerLock();
  const loading = message('Загрузка сообщений…');
  try {
    const messages = await request(`/chats/${encodeURIComponent(chatId)}/messages`);
    if (version !== chatVersion) return;
    $('messages').replaceChildren();
    if (!Array.isArray(messages) || !messages.length) {
      if (!isChatBusy(chatId)) message('В этом чате пока нет сообщений.');
      else attachPendingReply(chatId);
      updateFeedChrome();
      return;
    }
    for (const msg of messages) {
      const isUser = msg.role === 'user';
      const files = Array.isArray(msg.files) ? msg.files : [];
      const content = message(msg.text || '', isUser, [], {messageId: msg.message_id, hasFiles: files.length > 0});
      if (files.length) {
        const container = isUser ? document.createElement('div') : content;
        if (isUser) {
          container.className = 'user-images';
          content.parentElement.insertBefore(container, content);
        }
        for (const f of files) {
          const img = new Image();
          img.alt = f.original_name || 'Вложение';
          img.onclick = () => openLightbox(img.src, img.alt);
          container.append(img);
          fetchFileBlobUrl(f.file_id).then(url => {
            if (!url) return img.remove();
            if (version !== chatVersion) return URL.revokeObjectURL(url);
            img.src = url;
          }).catch(() => img.remove());
        }
      }
      if (!msg.text && !files.length) content.textContent = 'Пустое сообщение';
    }
    if (isChatBusy(chatId)) attachPendingReply(chatId);
    $('feed').scrollTop = $('feed').scrollHeight;
    updateFeedChrome();
  } catch (err) {
    if (version !== chatVersion) return;
    loading.textContent = `Не удалось загрузить чат: ${err.message}`;
  } finally {
    if (version === chatVersion) input.focus();
  }
}

function setThinkingText(el, seconds) {
  el.innerHTML = `<span class="thinking">Генерация… ${Math.floor(seconds)} с</span>`;
}

function attachPendingReply(chatId) {
  const job = activeChats.get(chatId);
  if (!job) return;
  const reply = message('');
  setThinkingText(reply, (performance.now() - job.start) / 1000);
  job.reply = reply;
}

function attachEditAction(row, content, messageId, hasFiles) {
  if (!row || messageId == null || row.querySelector('.msg-actions')) return;
  row.dataset.messageId = String(messageId);
  const actions = document.createElement('div');
  actions.className = 'msg-actions';
  const editBtn = document.createElement('button');
  editBtn.type = 'button';
  editBtn.className = 'msg-action';
  editBtn.title = 'Редактировать';
  editBtn.setAttribute('aria-label', 'Редактировать сообщение');
  editBtn.innerHTML = '<svg aria-hidden="true"><use href="#edit"/></svg>';
  editBtn.onclick = () => openEditMessageDialog(messageId, content.textContent, Boolean(hasFiles), row);
  actions.append(editBtn);
  row.append(actions);
}

function attachModelCopyAction(row, getRawText) {
  if (!row || row.querySelector('.msg-actions')) return;
  const actions = document.createElement('div');
  actions.className = 'msg-actions';
  const copyBtn = document.createElement('button');
  copyBtn.type = 'button';
  copyBtn.className = 'msg-action';
  copyBtn.title = 'Скопировать ответ';
  copyBtn.setAttribute('aria-label', 'Скопировать ответ');
  copyBtn.innerHTML = '<svg aria-hidden="true"><use href="#copy"/></svg>';
  copyBtn.onclick = async () => {
    const raw = getRawText();
    if (!raw) return;
    try {
      await navigator.clipboard.writeText(raw);
      copyBtn.innerHTML = '<svg aria-hidden="true"><use href="#check"/></svg>';
      setTimeout(() => {
        copyBtn.innerHTML = '<svg aria-hidden="true"><use href="#copy"/></svg>';
      }, 1500);
    } catch {
      notify('Не удалось скопировать ответ');
    }
  };
  actions.append(copyBtn);
  row.append(actions);
}

function message(text, user = false, photos = [], options = {}) {
  $('feed').hidden = false;
  const row = document.createElement('article');
  if (options.messageId != null) row.dataset.messageId = String(options.messageId);
  if (user) {
    row.className = 'user';
  } else {
    const label = document.createElement('div');
    label.className = 'msg-head';
    label.append($('home').querySelector('svg').cloneNode(true), 'Gemini');
    row.append(label);
  }
  if (photos.length) {
    const gallery = document.createElement('div');
    gallery.className = 'user-images';
    for (const photo of photos) {
      const img = new Image();
      img.src = URL.createObjectURL(photo);
      img.alt = photo.name;
      img.onclick = () => openLightbox(img.src, img.alt);
      gallery.append(img);
    }
    row.append(gallery);
  }
  const content = document.createElement('div');
  if (user) {
    content.className = 'msg-bubble';
    content.textContent = text;
  } else {
    content.dataset.rawText = text || '';
    renderModelText(content, text);
  }
  row.append(content);
  if (user && options.messageId != null) {
    attachEditAction(row, content, options.messageId, options.hasFiles);
  } else if (!user && text) {
    attachModelCopyAction(row, () => content.dataset.rawText || content.textContent || '');
  }
  $('messages').append(row);
  return content;
}

function answer(content, text, seconds, label, media = []) {
  const finalText = text || (media.length ? '' : 'Пустой ответ');
  content.dataset.rawText = text || '';
  renderModelText(content, finalText);
  for (const item of media) {
    if (!item?.data || !item?.mime_type) continue;
    const img = new Image();
    img.src = `data:${item.mime_type};base64,${item.data}`;
    img.alt = 'Сгенерированное изображение';
    img.onclick = () => openLightbox(img.src, img.alt);
    content.append(img);
  }
  if (Number.isFinite(seconds)) {
    const meta = document.createElement('span');
    meta.className = 'reply-meta';
    meta.textContent = `${label}: ${seconds.toFixed(2)} с`;
    content.append(meta);
  }
  if (text) {
    attachModelCopyAction(content.closest('article'), () => content.dataset.rawText || '');
  }
}

let renameTarget = null, deleteTarget = null, editMessageTarget = null;

function openEditMessageDialog(messageId, currentText, hasFiles, row) {
  if (isChatBusy(currentChatId)) return notify('Дождись завершения запроса в этом чате');
  if (!currentChatId) return;
  editMessageTarget = {chatId: currentChatId, messageId, hasFiles, row};
  $('editMessageInput').value = currentText || '';
  $('editMessageDialog').showModal();
  $('editMessageInput').focus();
  $('editMessageInput').select();
}

$('editMessageClose').onclick = $('editMessageCancel').onclick = () => $('editMessageDialog').close();
$('editMessageDialog').onclose = () => { editMessageTarget = null; };
$('editMessageInput').onkeydown = event => {
  if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    $('editMessageForm').requestSubmit();
  }
};

$('editMessageForm').onsubmit = async event => {
  event.preventDefault();
  if (!editMessageTarget || isChatBusy(editMessageTarget.chatId)) return;
  const {chatId, messageId, hasFiles, row} = editMessageTarget;
  const trimmed = $('editMessageInput').value.trim();
  if (!trimmed && !hasFiles) {
    notify('Сообщение без файлов не может быть пустым');
    return;
  }
  const contentEl = row?.querySelector('.msg-bubble');
  const prevText = contentEl?.textContent ?? '';
  const hiddenTail = [];
  if (row) {
    let next = row.nextElementSibling;
    while (next) {
      hiddenTail.push(next);
      next.hidden = true;
      next = next.nextElementSibling;
    }
  }
  if (contentEl) contentEl.textContent = trimmed;
  $('editMessageDialog').close();

  const reply = message('');
  const start = performance.now();
  const elapsed = () => (performance.now() - start) / 1000;
  const job = {start, reply};
  activeChats.set(chatId, job);
  markChatBusy(chatId, true);
  syncComposerLock();
  const tick = () => {
    if (currentChatId === chatId && job.reply?.isConnected) {
      setThinkingText(job.reply, elapsed());
    }
  };
  tick();
  const timer = setInterval(tick, 1000);
  $('feed').scrollTop = $('feed').scrollHeight;
  updateFeedChrome();

  try {
    const result = await request(
      `/chats/messages/${encodeURIComponent(messageId)}`,
      {chat_id: chatId, new_text: trimmed || null},
      true,
      'PATCH',
    );
    hiddenTail.forEach(el => {
      el.querySelectorAll('img').forEach(img => {
        if (img.src.startsWith('blob:')) URL.revokeObjectURL(img.src);
      });
      el.remove();
    });
    if (currentChatId === chatId && job.reply?.isConnected) {
      const modelAnswer = result?.model_answer;
      const replyText = typeof modelAnswer === 'string' ? modelAnswer : modelAnswer?.text ?? result?.text;
      const media = Array.isArray(modelAnswer?.media) ? modelAnswer.media : [];
      answer(job.reply, replyText, elapsed(), `Чат #${chatId} · Время`, media);
      $('feed').scrollTop = $('feed').scrollHeight;
      updateFeedChrome();
    } else {
      notify(`Ответ готов в чате #${chatId}`);
    }
  } catch (err) {
    if (currentChatId === chatId) {
      if (contentEl) contentEl.textContent = prevText;
      hiddenTail.forEach(el => { el.hidden = false; });
      job.reply?.closest('article')?.remove();
    }
    notify(`Не удалось изменить в чате #${chatId}: ${err.message}`);
  } finally {
    clearInterval(timer);
    activeChats.delete(chatId);
    markChatBusy(chatId, false);
    if ($('profileDialog').open) refreshProfile();
    syncComposerLock();
    if (currentChatId === chatId) input.focus();
  }
};

function openRenameDialog(item) {
  if (isChatBusy(item.chat_id)) return notify('Дождись завершения запроса в этом чате');
  renameTarget = item;
  $('renameInput').value = item.title || '';
  $('renameDialog').showModal();
  $('renameInput').focus();
  $('renameInput').select();
}

function openDeleteDialog(item) {
  if (isChatBusy(item.chat_id)) return notify('Дождись завершения запроса в этом чате');
  deleteTarget = item;
  const label = item.title || `Чат #${item.chat_id}`;
  $('deleteText').textContent = `Чат «${label}» и вся его переписка будут удалены без возможности восстановления.`;
  $('deleteDialog').showModal();
  $('deleteConfirm').focus();
}

$('renameClose').onclick = $('renameCancel').onclick = () => $('renameDialog').close();
$('deleteClose').onclick = $('deleteCancel').onclick = () => $('deleteDialog').close();
$('renameDialog').onclose = () => { renameTarget = null; };
$('deleteDialog').onclose = () => { deleteTarget = null; };

$('renameForm').onsubmit = async event => {
  event.preventDefault();
  if (!renameTarget) return;
  const item = renameTarget;
  const trimmed = $('renameInput').value.trim();
  if (!trimmed || trimmed === (item.title || '')) {
    $('renameDialog').close();
    return;
  }
  $('renameSubmit').disabled = true;
  try {
    const form = new FormData();
    form.append('new_title', trimmed);
    await request(`/chats/${encodeURIComponent(item.chat_id)}`, form, true, 'PATCH');
    $('renameDialog').close();
    if (currentChatId === item.chat_id) setActiveHeaderTitle(trimmed);
    notify('Чат переименован');
    loadHistory();
  } catch (err) {
    notify(`Не удалось переименовать: ${err.message}`);
  } finally {
    $('renameSubmit').disabled = false;
  }
};

$('deleteConfirm').onclick = async () => {
  if (!deleteTarget) return;
  const item = deleteTarget;
  $('deleteConfirm').disabled = true;
  try {
    await request(`/chats/${encodeURIComponent(item.chat_id)}`, null, true, 'DELETE');
    $('deleteDialog').close();
    if (currentChatId === item.chat_id) clearView();
    notify('Чат удалён');
    loadHistory();
  } catch (err) {
    notify(`Не удалось удалить: ${err.message}`);
  } finally {
    $('deleteConfirm').disabled = false;
  }
};

function renderHistoryList() {
  const list = $('recent');
  const query = $('chatSearch').value.trim().toLowerCase();
  const filtered = query
    ? chatListCache.filter(item => (item.title || `Чат #${item.chat_id}`).toLowerCase().includes(query))
    : chatListCache;

  $('chatTotal').textContent = chatListCache.length;
  list.replaceChildren();

  if (!token) {
    const note = document.createElement('p');
    note.textContent = 'Войдите, чтобы увидеть чаты';
    list.append(note);
    return;
  }
  if (!filtered.length) {
    const note = document.createElement('p');
    note.textContent = query ? 'Ничего не найдено' : 'Чатов пока нет';
    list.append(note);
    return;
  }

  for (const item of filtered) {
    const row = document.createElement('div');
    row.className = 'chat-item';
    row.dataset.chatId = String(item.chat_id);
    if (item.chat_id === currentChatId) row.classList.add('active');
    if (isChatBusy(item.chat_id)) row.classList.add('busy');

    const title = item.title || `Чат #${item.chat_id}`;
    const openBtn = document.createElement('button');
    openBtn.type = 'button';
    openBtn.className = 'chat-open';
    openBtn.title = `#${item.chat_id} · ${title}`;
    const label = document.createElement('span');
    label.className = 'chat-open-title';
    label.textContent = title;
    openBtn.append(label);
    openBtn.onclick = () => openChat(item.chat_id, row, title);

    const actions = document.createElement('div');
    actions.className = 'chat-actions';

    const editBtn = document.createElement('button');
    editBtn.type = 'button';
    editBtn.className = 'chat-action';
    editBtn.title = 'Переименовать';
    editBtn.setAttribute('aria-label', 'Переименовать чат');
    editBtn.innerHTML = '<svg aria-hidden="true"><use href="#edit"/></svg>';
    editBtn.onclick = event => {
      event.stopPropagation();
      openRenameDialog(item);
    };

    const delBtn = document.createElement('button');
    delBtn.type = 'button';
    delBtn.className = 'chat-action danger';
    delBtn.title = 'Удалить';
    delBtn.setAttribute('aria-label', 'Удалить чат');
    delBtn.innerHTML = '<svg aria-hidden="true"><use href="#trash"/></svg>';
    delBtn.onclick = event => {
      event.stopPropagation();
      openDeleteDialog(item);
    };

    actions.append(editBtn, delBtn);
    row.append(openBtn, actions);
    list.append(row);
  }
}

async function loadHistory() {
  const version = ++historyVersion;
  const list = $('recent');
  if (!token) {
    chatListCache = [];
    renderHistoryList();
    return;
  }
  if (!chatListCache.length) {
    const note = document.createElement('p');
    note.textContent = 'Загрузка…';
    list.replaceChildren(note);
  }
  try {
    const rows = await request('/chats');
    if (version !== historyVersion) return;
    chatListCache = Array.isArray(rows) ? rows : [];
    renderHistoryList();
  } catch (err) {
    if (version !== historyVersion) return;
    const note = document.createElement('p');
    note.textContent = `Чаты недоступны: ${err.message}`;
    list.replaceChildren(note);
  }
}

$('chatSearch').oninput = renderHistoryList;

$('composer').onsubmit = async event => {
  event.preventDefault();
  const text = input.value.trim();
  const photos = [...selectedFiles];
  if ((!text && !photos.length) || isChatBusy(currentChatId)) return;
  if (!token) return openAuth('Войди для отправки. Черновик сохранится.');

  const form = new FormData();
  if (text) form.append('text', text);
  for (const photo of photos) form.append('files', photo);

  let targetChatId = currentChatId;
  [input, $('send'), $('attach')].forEach(el => { el.disabled = true; });
  $('attachments').querySelectorAll('button').forEach(btn => { btn.disabled = true; });

  const userContent = message(text, true, photos);
  const userRow = userContent.closest('article');
  $('composer').reset();
  selectedFiles = [];
  updatePhotos();
  resize();

  const reply = message('');
  const start = performance.now();
  const elapsed = () => (performance.now() - start) / 1000;
  const job = {start, reply};
  const tick = () => {
    if ((targetChatId == null || currentChatId === targetChatId) && job.reply?.isConnected) {
      setThinkingText(job.reply, elapsed());
    }
  };
  tick();
  const timer = setInterval(tick, 1000);
  $('feed').scrollTop = $('feed').scrollHeight;
  updateFeedChrome();

  try {
    if (!targetChatId) {
      const chatTitle = (text || photos[0]?.name || 'Новый чат').slice(0, 30);
      const created = await request('/chats', {title: chatTitle});
      if (created?.chat_id) {
        targetChatId = created.chat_id;
        if (currentChatId === null) {
          currentChatId = targetChatId;
          setActiveHeaderTitle(created.title || chatTitle);
        }
      }
    }
    if (targetChatId != null) {
      activeChats.set(targetChatId, job);
      markChatBusy(targetChatId, true);
      if (token) loadHistory();
    }
    const path = targetChatId ? `/chats/messages?chat_id=${encodeURIComponent(targetChatId)}` : '/chats/messages';
    const result = await request(path, form);
    const resolvedChatId = result?.chat_id || targetChatId;
    if (result?.user_message_id != null && userRow?.isConnected) {
      attachEditAction(userRow, userContent, result.user_message_id, photos.length > 0);
    }
    if (currentChatId === resolvedChatId && job.reply?.isConnected) {
      const modelAnswer = result?.model_answer;
      const replyText = typeof modelAnswer === 'string' ? modelAnswer : modelAnswer?.text ?? result?.text;
      const media = Array.isArray(modelAnswer?.media) ? modelAnswer.media : [];
      answer(job.reply, replyText, elapsed(), `Чат #${resolvedChatId} · Время`, media);
      $('feed').scrollTop = $('feed').scrollHeight;
      updateFeedChrome();
    } else if (resolvedChatId) {
      notify(`Ответ готов в чате #${resolvedChatId}`);
    }
  } catch (err) {
    if ((targetChatId == null || currentChatId === targetChatId) && job.reply?.isConnected) {
      answer(job.reply, err.message, elapsed(), 'До ошибки');
    } else {
      notify(`Ошибка в чате #${targetChatId}: ${err.message}`);
    }
  } finally {
    clearInterval(timer);
    if (targetChatId != null) {
      activeChats.delete(targetChatId);
      markChatBusy(targetChatId, false);
      if ($('profileDialog').open) refreshProfile();
    }
    syncComposerLock();
    if (token) loadHistory();
  }
};

function renderProfileDialog(user) {
  const name = user?.user_name || 'Профиль';
  $('profileTitle').textContent = name;
  $('profileId').textContent = user?.user_id ? `ID: ${user.user_id.slice(0,8)}…${user.user_id.slice(-4)}` : 'Загрузка…';
  $('profileCopyId').disabled = !user?.user_id;
  $('profileCopyId').title = user?.user_id ? `Скопировать ID: ${user.user_id}` : '';
  $('profileRequests').textContent = user?.requests_count ?? 0;
  $('profileChats').textContent = chatListCache.length;
  $('profileBusy').textContent = activeChats.size;
}

$('profileClose').onclick = () => $('profileDialog').close();
$('profileLogout').onclick = () => {
  $('profileDialog').close();
  resetSession();
};
$('profileCopyId').onclick = async () => {
  const id = currentUser?.user_id;
  if (!id) return;
  try {
    await navigator.clipboard.writeText(id);
    $('profileId').textContent = 'ID скопирован';
  } catch {
    $('profileId').textContent = 'Не удалось скопировать ID';
  }
  setTimeout(() => { if (currentUser?.user_id === id) renderProfileDialog(currentUser); }, 1600);
};
$('profileBtn').onclick = async () => {
  if (!token) return;
  renderProfileDialog(currentUser);
  $('profileDialog').showModal();
  await refreshProfile();
};

let profileVersion = 0;
async function refreshProfile() {
  if (!token) return;
  const version = ++profileVersion;
  const sessionToken = token;
  $('profileBusy').textContent = activeChats.size;
  try {
    const user = await request('/users');
    if (token !== sessionToken || version !== profileVersion) return;
    setProfileUi(user);
    renderProfileDialog(user);
  } catch (err) {
    if (token !== sessionToken || version !== profileVersion) return;
    notify(`Не удалось загрузить профиль: ${err.message}`);
  }
}

$('lightboxClose').onclick = () => $('lightbox').close();
$('lightbox').onclick = event => {
  if (event.target === $('lightbox')) $('lightbox').close();
};

/* Drag & drop + clipboard image paste */
let dragDepth = 0;
const mainEl = $('main');
mainEl.addEventListener('dragenter', event => {
  if (!event.dataTransfer?.types?.includes('Files')) return;
  event.preventDefault();
  dragDepth++;
  $('dropOverlay').hidden = false;
});
mainEl.addEventListener('dragover', event => {
  if (!event.dataTransfer?.types?.includes('Files')) return;
  event.preventDefault();
});
mainEl.addEventListener('dragleave', event => {
  if (!event.dataTransfer?.types?.includes('Files')) return;
  dragDepth = Math.max(0, dragDepth - 1);
  if (dragDepth === 0) $('dropOverlay').hidden = true;
});
mainEl.addEventListener('drop', event => {
  if (!event.dataTransfer?.files?.length) return;
  event.preventDefault();
  dragDepth = 0;
  $('dropOverlay').hidden = true;
  if (isChatBusy(currentChatId)) return notify('Дождись завершения запроса в этом чате');
  addFiles(event.dataTransfer.files);
});

input.addEventListener('paste', event => {
  const items = Array.from(event.clipboardData?.items || []);
  const imageFiles = items
    .filter(item => item.kind === 'file' && item.type.startsWith('image/'))
    .map(item => item.getAsFile())
    .filter(Boolean);
  if (imageFiles.length) {
    event.preventDefault();
    addFiles(imageFiles);
  }
});

function applyTheme(mode) {
  document.documentElement.dataset.theme = mode;
  const dark = mode === 'dark';
  $('star').querySelector('path').setAttribute('fill', dark ? 'url(#brandMark)' : 'url(#dayMark)');
  const label = dark ? 'Включить светлую тему' : 'Включить тёмную тему';
  $('themeToggle').title = label;
  $('themeToggle').setAttribute('aria-label',label);
  $('themeToggle').querySelector('use').setAttribute('href',dark ? '#sun' : '#moon');
  for (const button of document.querySelectorAll('[data-mode]')) {
    button.setAttribute('aria-pressed',String(button.dataset.mode === mode));
  }
  document.querySelector('meta[name="theme-color"]').content = getComputedStyle(document.documentElement).getPropertyValue('--bg').trim();
  localStorage.setItem('gemini_theme',mode);
}
applyTheme(document.documentElement.dataset.theme);
$('themeToggle').onclick = () => applyTheme(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark');
for (const button of document.querySelectorAll('[data-mode]')) button.onclick = () => applyTheme(button.dataset.mode);
$('fold').onclick = () => $('fold').setAttribute('aria-expanded',String(!document.body.classList.toggle('folded')));
$('home').onclick = $('fresh').onclick = () => { clearView(); $('main').scrollTop = 0; input.focus(); };
$('refreshList').onclick = loadHistory;
$('attach').onclick = () => $('file').click();
$('file').onchange = () => addFiles($('file').files);
input.oninput = resize;
input.onkeydown = event => {
  if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    $('composer').requestSubmit();
  }
};
const ideas = [
  'Придумай детективную загадку из трёх улик. Дай мне шанс угадать разгадку.',
  'Как выглядел бы интернет, если бы его изобрели в XIX веке?',
  'Покажи оптическую иллюзию, которую можно нарисовать на Python.',
  'Расскажи про одну случайную ошибку, которая привела к научному открытию.'
];
let idea = Math.floor(Math.random()*ideas.length);
for (const button of $('examples').children) {
  button.onclick = () => {
    input.value = button.dataset.text ?? ideas[idea++ % ideas.length];
    resize();
    input.focus();
    if (button.dataset.photo === 'true' && !selectedFiles.length) $('file').click();
  };
}

syncComposerLock();
health();
setInterval(health, 30000);
if (token) {
  const initialToken = token;
  signedIn('Профиль');
  request('/users').then(user => {
    if (token === initialToken) setProfileUi(user);
  }).catch(err => {
    if (token === initialToken) notify(err.message);
  });
} else {
  loadHistory();
}
