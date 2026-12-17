
(function () {
  const script = document.currentScript
  const botId = script.dataset.bot
  const origin = new URL(script.src).origin

  const CHAT_ICON = '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>'

  const button = document.createElement('button')
  button.innerHTML = CHAT_ICON
  button.setAttribute('aria-label', 'Open chat')
  Object.assign(button.style, {
    position: 'fixed',
    bottom: '20px',
    right: '20px',
    width: '60px',
    height: '60px',
    borderRadius: '50%',
    border: 'none',
    background: '#2563eb',
    color: 'white',
    display: 'grid',
    placeItems: 'center',
    boxShadow: '0 8px 24px rgba(15, 23, 42, 0.25)',
    cursor: 'pointer',
    zIndex: '2147483647',
  })
  document.body.appendChild(button)

  const frame = document.createElement('iframe')
  frame.src = `${origin}/chat/${botId}`
  frame.title = 'Chat'
  Object.assign(frame.style, {
    position: 'fixed',
    bottom: '90px',
    right: '20px',
    width: '370px',
    height: '540px',
    maxWidth: 'calc(100vw - 40px)',
    maxHeight: 'calc(100vh - 110px)',
    border: 'none',
    borderRadius: '16px',
    boxShadow: '0 16px 40px rgba(15, 23, 42, 0.22)',
    background: 'white',
    zIndex: '2147483647',
    display: 'none',
  })
  document.body.appendChild(frame)

  // the icon stays the chat bubble; only the label for screen readers changes
  button.addEventListener('click', () => {
    const isOpen = frame.style.display !== 'none'
    frame.style.display = isOpen ? 'none' : ''
    button.setAttribute('aria-label', isOpen ? 'Open chat' : 'Close chat')
  })

  // the chat page inside the iframe tells us the bot's color (saved in the dashboard)
  window.addEventListener('message', (event) => {
    if (event.origin !== origin || event.source !== frame.contentWindow) return
    const data = event.data
    if (data && data.type === 'zruyc:color' && /^#[0-9a-fA-F]{6}$/.test(data.color)) {
      button.style.background = data.color
    }
  })
})()