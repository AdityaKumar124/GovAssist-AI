/* ============================================================
   GovAssist AI — script.js
   Pure JavaScript: no frameworks, no bundler, just fetch API
   ============================================================ */

// ── DOM References ──────────────────────────────────────────
const messagesEl   = document.getElementById('messages');
const chatInput    = document.getElementById('chatInput');
const sendBtn      = document.getElementById('sendBtn');
const profileBtn   = document.getElementById('profileBtn');
const profilePanel = document.getElementById('profilePanel');
const overlay      = document.getElementById('overlay');
const closeProfile = document.getElementById('closeProfile');
const saveProfile  = document.getElementById('saveProfile');
const topicChips   = document.getElementById('topicChips');
const chatWindow   = document.getElementById('chatWindow');
const emptyState   = document.getElementById('emptyState');
const toast        = document.getElementById('toast');
const toastMessage = document.getElementById('toastMessage');

// Profile form fields
const profileName       = document.getElementById('profileName');
const profileAge        = document.getElementById('profileAge');
const profileIncome     = document.getElementById('profileIncome');
const profileOccupation = document.getElementById('profileOccupation');

// ── State ────────────────────────────────────────────────────
let userProfile = {};
let isWaiting   = false;

// ── Keyword → Topic chip detection ──────────────────────────
const KEYWORD_MAP = {
  farmer: 'Agriculture', kisan: 'Agriculture', farming: 'Agriculture', crop: 'Agriculture',
  health: 'Health', hospital: 'Health', medical: 'Health', doctor: 'Health', sick: 'Health',
  house: 'Housing', home: 'Housing', housing: 'Housing', loan: 'Housing', shelter: 'Housing',
  education: 'Education', school: 'Education', student: 'Education', scholarship: 'Education',
  job: 'Employment', work: 'Employment', employment: 'Employment', labour: 'Employment',
  business: 'Finance', mudra: 'Finance', bank: 'Finance', savings: 'Finance',
};

const CATEGORY_ICONS = {
  agriculture: '🌿',
  health:      '❤',
  housing:     '🏠',
  employment:  '💼',
  education:   '📚',
  finance:     '💰',
};

// ── Helpers ──────────────────────────────────────────────────
function scrollToBottom() {
  chatWindow.scrollTop = chatWindow.scrollHeight;
}

function showToast(message, duration = 2000) {
  toastMessage.textContent = message;
  toast.classList.add('show');
  setTimeout(() => toast.classList.remove('show'), duration);
}

function copyToClipboard(text, label = 'Copied!') {
  navigator.clipboard.writeText(text).then(() => {
    showToast(label);
  }).catch(() => {
    showToast('Failed to copy');
  });
}

function setWaiting(val) {
  isWaiting = val;
  sendBtn.disabled = val || !chatInput.value.trim();
  chatInput.disabled = val;
}

// ── Render topic chips while typing ─────────────────────────
chatInput.addEventListener('input', () => {
  sendBtn.disabled = !chatInput.value.trim() || isWaiting;
  renderTopicChips(chatInput.value);
});

chatInput.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
});

function renderTopicChips(text) {
  const words = text.toLowerCase().split(/\W+/);
  const found = new Set();
  words.forEach(w => { if (KEYWORD_MAP[w]) found.add(KEYWORD_MAP[w]); });

  topicChips.innerHTML = '';
  if (found.size === 0) return;

  const label = document.createElement('span');
  label.className = 'topic-chip-label';
  label.innerHTML = '<svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"></polygon></svg> You might be asking about:';
  topicChips.appendChild(label);

  found.forEach(topic => {
    const chip = document.createElement('span');
    chip.className = 'topic-chip';
    chip.textContent = topic;
    topicChips.appendChild(chip);
  });
}

// ── Build message bubble HTML ─────────────────────────────────
function renderBotText(text) {
  // Handle line breaks and basic formatting
  return text
    .split('\n')
    .map(line => {
      if (line.startsWith('- ') || line.match(/^[•*]\s/)) {
        return `<div class="list-item">${line.replace(/^[-•*]\s/, '')}</div>`;
      }
      // Bold **text**
      line = line.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
      return line ? `<p>${line}</p>` : '';
    })
    .join('');
}

function createMessageEl(role, text, schemes) {
  const row = document.createElement('div');
  row.className = `message-row ${role}`;

  const content = document.createElement('div');
  content.className = 'message-content';

  const bubble = document.createElement('div');
  bubble.className = 'bubble';
  bubble.innerHTML = role === 'user'
    ? `<p>${escapeHtml(text)}</p>`
    : renderBotText(text);

  content.appendChild(bubble);

  // Render scheme cards below bot message
  if (schemes && schemes.length > 0) {
    const label = document.createElement('div');
    label.className = 'scheme-cards-label';
    label.textContent = 'Suggested Schemes';
    content.appendChild(label);

    const cardsContainer = document.createElement('div');
    cardsContainer.className = 'scheme-cards';
    schemes.forEach(scheme => cardsContainer.appendChild(createSchemeCard(scheme)));
    content.appendChild(cardsContainer);
  }

  row.appendChild(content);
  return row;
}

function createSchemeCard(scheme) {
  const cat = (scheme.category || '').toLowerCase();
  const badgeClass = `badge-${cat}`;
  const icon = CATEGORY_ICONS[cat] || '📄';

  const maxIncome = scheme.eligibility?.maxIncome;
  const metaTags = maxIncome
    ? `<span class="scheme-tag">Max Income: &#8377;${Number(maxIncome).toLocaleString('en-IN')}</span>`
    : '';

  const card = document.createElement('div');
  card.className = 'scheme-card';
  
  const schemeText = `${scheme.name}\n${scheme.description}\n\nBenefits: ${scheme.benefits}`;
  
  card.innerHTML = `
    <div class="scheme-card-body">
      <div class="scheme-card-top">
        <div class="scheme-name">${escapeHtml(scheme.name)}</div>
        <span class="scheme-badge ${badgeClass}">${icon} ${capitalize(scheme.category)}</span>
      </div>
      <p class="scheme-desc">${escapeHtml(scheme.description)}</p>
      <div class="scheme-benefits">
        <div class="scheme-benefits-label">Key Benefits</div>
        <div class="scheme-benefits-text">${escapeHtml(scheme.benefits)}</div>
      </div>
      ${metaTags ? `<div class="scheme-meta">${metaTags}</div>` : ''}
    </div>
    <div class="scheme-card-footer">
      <button class="copy-btn" data-scheme="${escapeHtml(schemeText)}" title="Copy scheme details">
        <svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><rect x="8" y="2" width="8" height="4" rx="1" ry="1"/></svg>
        Copy
      </button>
      ${scheme.applicationUrl ? `
      <a class="apply-btn" href="${escapeHtml(scheme.applicationUrl)}" target="_blank" rel="noopener">
        Apply Now
        <svg xmlns="http://www.w3.org/2000/svg" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>
      </a>` : ''}
    </div>
  `;
  
  const copyBtn = card.querySelector('.copy-btn');
  copyBtn.addEventListener('click', (e) => {
    e.preventDefault();
    copyToClipboard(schemeText, '✓ Scheme details copied!');
    copyBtn.classList.add('copied');
    setTimeout(() => copyBtn.classList.remove('copied'), 1500);
  });
  
  return card;
}

function showTypingIndicator() {
  const row = document.createElement('div');
  row.className = 'message-row bot typing-row';
  row.id = 'typing-indicator';
  row.innerHTML = `
    <div class="typing-bubble">
      <div class="typing-dot"></div>
      <div class="typing-dot"></div>
      <div class="typing-dot"></div>
    </div>`;
  messagesEl.appendChild(row);
  scrollToBottom();
}

function removeTypingIndicator() {
  const el = document.getElementById('typing-indicator');
  if (el) el.remove();
}

// ── Branding logo shown before first message ──────────────────
function showBranding() {
  const el = document.createElement('div');
  el.id = 'branding-logo';
  el.className = 'branding-logo';
  el.innerHTML = `
    <div class="brand-emblem">
      <span class="brand-ashoka">🔵</span>
    </div>
    <div class="brand-name">GovAssist AI</div>
  `;
  messagesEl.appendChild(el);
}

// ── Send message ─────────────────────────────────────────────
async function sendMessage(overrideText) {
  const logo = document.getElementById('branding-logo');
  if (logo) logo.remove();
  
  if (emptyState) emptyState.classList.add('hidden');

  const text = overrideText || chatInput.value.trim();
  if (!text || isWaiting) return;

  // Render user bubble
  messagesEl.appendChild(createMessageEl('user', text, null));
  chatInput.value = '';
  topicChips.innerHTML = '';
  scrollToBottom();

  // Show typing
  setWaiting(true);
  showTypingIndicator();

  try {
    const body = { message: text };
    if (Object.keys(userProfile).length > 0) body.userProfile = userProfile;

    const res = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });

    const data = await res.json();
    removeTypingIndicator();
    messagesEl.appendChild(createMessageEl('bot', data.reply, data.matchedSchemes));
  } catch (err) {
    removeTypingIndicator();
    messagesEl.appendChild(
      createMessageEl('bot', "I'm having trouble connecting right now. Please try again.", null)
    );
  } finally {
    setWaiting(false);
    scrollToBottom();
    chatInput.focus();
  }
}

sendBtn.addEventListener('click', () => sendMessage());

// ── Profile panel ─────────────────────────────────────────────
function openProfile() {
  profilePanel.classList.add('open');
  overlay.classList.add('active');
  // Restore saved profile values
  profileName.value       = userProfile.name       || '';
  profileAge.value        = userProfile.age        || '';
  profileIncome.value     = userProfile.income     || '';
  profileOccupation.value = userProfile.occupation || '';
}

function closeProfilePanel() {
  profilePanel.classList.remove('open');
  overlay.classList.remove('active');
}

function saveProfileData() {
  userProfile = {
    name:       profileName.value.trim()       || undefined,
    age:        profileAge.value               ? parseInt(profileAge.value)    : undefined,
    income:     profileIncome.value            ? parseInt(profileIncome.value) : undefined,
    occupation: profileOccupation.value        || undefined,
  };
  // Strip undefined keys
  Object.keys(userProfile).forEach(k => userProfile[k] === undefined && delete userProfile[k]);
  closeProfilePanel();

  // Update Profile button label to show name if available
  if (userProfile.name) {
    profileBtn.innerHTML = `
      <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="5"/><path d="M20 21a8 8 0 1 0-16 0"/></svg>
      ${escapeHtml(userProfile.name.split(' ')[0])}`;
  }
}

profileBtn.addEventListener('click', openProfile);
closeProfile.addEventListener('click', closeProfilePanel);
saveProfile.addEventListener('click', saveProfileData);
overlay.addEventListener('click', closeProfilePanel);

// ── Utilities ─────────────────────────────────────────────────
function escapeHtml(str) {
  if (typeof str !== 'string') return '';
  return str
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function capitalize(str) {
  if (!str) return '';
  return str.charAt(0).toUpperCase() + str.slice(1);
}

// ── Init ──────────────────────────────────────────────────────
showBranding();
chatInput.focus();

// Add event listeners for suggested questions
document.querySelectorAll('.suggestion-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    const question = btn.getAttribute('data-question');
    chatInput.value = question;
    sendBtn.disabled = false;
    sendMessage(question);
  });
});
