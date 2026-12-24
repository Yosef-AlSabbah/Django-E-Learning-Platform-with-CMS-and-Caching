// Live chat. The server renders the history; new messages are copied from the
// <template>, always as text, because they come from other people.

const room = document.getElementById('chat');
const log = document.getElementById('chat-log');
const form = document.getElementById('chat-form');
const input = form.elements.message;
const send = form.querySelector('button');
const status = document.getElementById('chat-status');
const error = document.getElementById('chat-error');
const template = document.getElementById('message-template');
const texts = JSON.parse(document.getElementById('chat-texts').textContent);

let socket;
let attempts = 0;
let connectedBefore = false;

const formatDates = (root) => {
  const format = new Intl.DateTimeFormat(document.documentElement.lang, {
    dateStyle: 'medium',
    timeStyle: 'short',
  });
  for (const time of root.querySelectorAll('time[datetime]')) {
    time.textContent = format.format(new Date(time.dateTime));
  }
};

const toEnd = () => {
  log.scrollTop = log.scrollHeight;
};

const showStatus = (state) => {
  status.dataset.state = state;
  status.textContent = texts[state];
  send.disabled = state !== 'open';
};

const showError = (code) => {
  error.textContent = code ? texts[code] || texts.invalid : '';
  error.hidden = !code;
};

const buildMessage = (data) => {
  const mine = data.user === room.dataset.user;
  const message = template.content.firstElementChild.cloneNode(true);
  message.classList.toggle('me', mine);
  message.dataset.id = data.id;
  message.querySelector('[data-author]').textContent = mine ? texts.me : data.name || data.user;
  message.querySelector('[data-text]').textContent = data.message;
  message.querySelector('time').dateTime = data.datetime;
  if (!mine && !('moderator' in room.dataset)) message.querySelector('[data-remove]').remove();
  formatDates(message);
  return message;
};

const known = (id) => log.querySelector(`[data-id="${id}"]`);

const addMessage = (data) => {
  if (known(data.id)) return;
  const atEnd = log.scrollHeight - log.scrollTop - log.clientHeight < 80;
  document.getElementById('chat-empty')?.remove();
  log.append(buildMessage(data));
  if (data.user === room.dataset.user || atEnd) toEnd();
};

const load = async (query) => {
  const response = await fetch(`${room.dataset.history}?${query}`);
  if (!response.ok) throw new Error(response.status);
  return response.json();
};

// Messages sent while the connection was down.
const catchUp = async () => {
  const last = [...log.querySelectorAll('.message')].at(-1);
  try {
    const { messages, more } = await load(last ? `after=${last.dataset.id}` : '');
    if (more) window.location.reload();
    else messages.forEach(addMessage);
  } catch {
    // The live connection still works; the next reconnect tries again.
  }
};

const earlier = document.getElementById('chat-earlier');
earlier?.addEventListener('click', async () => {
  const first = log.querySelector('.message');
  earlier.disabled = true;
  try {
    const { messages, more } = await load(first ? `before=${first.dataset.id}` : '');
    const height = log.scrollHeight - log.scrollTop;
    earlier.after(...messages.filter((data) => !known(data.id)).map(buildMessage));
    // Keep the message being read in place.
    log.scrollTop = log.scrollHeight - height;
    if (!more) {
      earlier.remove();
      log.focus();
    }
  } catch {
    showError('not_loaded');
  }
  earlier.disabled = false;
});

log.addEventListener('click', (event) => {
  const message = event.target.closest('[data-remove]')?.closest('.message');
  if (!message || socket.readyState !== WebSocket.OPEN) return;
  if (!window.confirm(texts.confirm_remove)) return;
  showError(null);
  socket.send(JSON.stringify({ remove: Number(message.dataset.id) }));
  log.focus();
});

const connect = () => {
  const scheme = window.location.protocol === 'https:' ? 'wss' : 'ws';
  showStatus('connecting');
  socket = new WebSocket(`${scheme}://${window.location.host}${room.dataset.path}`);
  socket.addEventListener('open', () => {
    attempts = 0;
    showStatus('open');
    if (connectedBefore) catchUp();
    connectedBefore = true;
  });
  socket.addEventListener('message', (event) => {
    const data = JSON.parse(event.data);
    if (data.type === 'chat_message') addMessage(data);
    else if (data.type === 'chat_removed') known(data.id)?.remove();
    else if (data.type === 'error') showError(data.code);
  });
  socket.addEventListener('close', (event) => {
    showStatus('closed');
    // 44xx: the server refused this person, so trying again is pointless.
    if (event.code >= 4400 && event.code < 4500) return;
    attempts += 1;
    setTimeout(connect, Math.min(1000 * 2 ** attempts, 30000));
  });
};

form.addEventListener('submit', (event) => {
  event.preventDefault();
  const message = input.value.trim();
  if (!message || socket.readyState !== WebSocket.OPEN) return;
  showError(null);
  socket.send(JSON.stringify({ message }));
  input.value = '';
  input.focus();
});

input.addEventListener('keydown', (event) => {
  if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    form.requestSubmit();
  }
});

formatDates(log);
toEnd();
connect();
