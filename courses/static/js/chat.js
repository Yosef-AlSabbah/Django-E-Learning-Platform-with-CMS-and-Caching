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

const addMessage = (data) => {
  const mine = data.user === room.dataset.user;
  const atEnd = log.scrollHeight - log.scrollTop - log.clientHeight < 80;
  const message = template.content.firstElementChild.cloneNode(true);
  message.classList.toggle('me', mine);
  message.dataset.id = data.id;
  message.querySelector('[data-author]').textContent = mine ? texts.me : data.name || data.user;
  message.querySelector('[data-text]').textContent = data.message;
  message.querySelector('time').dateTime = data.datetime;
  formatDates(message);
  document.getElementById('chat-empty')?.remove();
  log.append(message);
  if (mine || atEnd) toEnd();
};

const connect = () => {
  const scheme = window.location.protocol === 'https:' ? 'wss' : 'ws';
  showStatus('connecting');
  socket = new WebSocket(`${scheme}://${window.location.host}${room.dataset.path}`);
  socket.addEventListener('open', () => {
    attempts = 0;
    showStatus('open');
  });
  socket.addEventListener('message', (event) => {
    const data = JSON.parse(event.data);
    if (data.type === 'chat_message') addMessage(data);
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
