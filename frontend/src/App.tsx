import { useEffect, useRef, useState, type ReactNode, type SubmitEvent } from 'react'
import SignupPage from './pages/SignupPage'
import LoginPage from './pages/LoginPage'
import LandingPage from './pages/LandingPage'
import Logo from './components/Logo'

type Message = {
  role: 'user' | 'assistant'
  content: string
  sources?: string[]
  id?: number
  rating?: 1 | -1
  comment?: string
}

type ChatResponse = {
  reply: string
  sources: string[]
  conversation_id: string
  message_id:number
}

type CreateBotResponse = {
  bot_id: string
  name: string
}

type UploadResponse = {
    saved: string[]
}

type BotInfo = {
  bot_id: string
  name: string
  greeting: string
  color: string
  suggestions: string[]
}

type MyBotInfo = BotInfo & {
  instructions: string
}


type ConversationSummary = {
  id: string
  created_at: string
  message_count: number
  first_question: string | null
}



type UnansweredQuestion = {
  question: string
  answer: string
  created_at: string
  conversation_id: string

}


type BotStats = {
  conversations: number
  last_7_days: number
  questions: number
  unanswered: number
}

type FeedbackItem = {
  rating: 1 | -1
  comment: string
  created_at: string
  question: string | null
  answer: string
  conversation_id: string
}

function ChatPage({botId} : {botId:string}) {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [botName, setBotName] = useState<string | null>(null)
  const [notFound, setNotFound] = useState(false)
  const [greeting, setGreeting] = useState('')
  const [botColor, setBotColor] = useState('#2563eb')
  const [suggestions, setSuggestions] = useState<string[]>([])
  const [conversationId, setConversationId] = useState<string | null>(null)
  const [commentIndex, setCommentIndex] = useState<number | null>(null)
  const [commentText, setCommentText] = useState('')





  useEffect(() => {
    async function loadBot(){
      const res = await fetch(`/api/bots/${botId}`)
      if (!res.ok) {
        if (res.status === 404) setNotFound(true)
        else setError(`Server error ${res.status}`)
        return
      }
      const data: BotInfo = await res.json()
      setBotName(data.name)
      setGreeting(data.greeting)
      setBotColor(data.color)
      setSuggestions(data.suggestions)
      // tell the page around us (widget.js) the bot's color, for the round chat button
      window.parent.postMessage({ type: 'zruyc:color', color: data.color }, '*')
    }
    loadBot()
  }, [botId])

  // the message list scrolls inside the panel, so jump to the newest message
  const messagesRef = useRef<HTMLDivElement>(null)
  useEffect(() => {
    messagesRef.current?.scrollTo({ top: messagesRef.current.scrollHeight })
  }, [messages, loading])

  function handleSubmit(e: SubmitEvent<HTMLFormElement>) {
    e.preventDefault()
    sendQuestion(input.trim())
  }

  // used by the text field (handleSubmit) and by the common-question buttons
  async function sendQuestion(question: string) {
    if (!question || loading) return

    // earlier turns only, without sources (server's Message has just role + content)
    const history = messages.map(({ role, content }) => ({ role, content }))
    setMessages([...messages, { role: 'user', content: question }])
    setInput('')
    setLoading(true)
    setError(null)

    try {
      const res = await fetch(`/api/bots/${botId}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question, history, conversation_id: conversationId }),
      })
      if (!res.ok) {
        const data = await res.json().catch(() => null)
        throw new Error(data?.detail ?? 'Something went wrong. Please try again.')
      }
      const data: ChatResponse = await res.json()
      setConversationId(data.conversation_id)
      // `prev`, not `messages`: after the await, `messages` is an old snapshot
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: data.reply, sources: data.sources, id: data.message_id},
      ])
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    } finally {
      setLoading(false)
    }
  }


  async function handleRate(index: number, rating: 1 | -1){
    const messageId = messages[index].id
    if (messageId === undefined || conversationId === null) return
    const res = await fetch(`/api/bots/${botId}/messages/${messageId}/feedback`, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({conversation_id: conversationId, rating, comment: messages[index].comment ?? ''}),
    })
    if (!res.ok) {
      setError('Could not save your feedback. Please try again.')
      return
    }
    // a new list with a copy of the clicked message, so React redraws
    setMessages((prev) => prev.map((m, i) => (i === index ? { ...m, rating } : m)))
    if (!messages[index].comment) setCommentIndex(index)
  }

  async function handleComment(e: SubmitEvent<HTMLFormElement>) {
    e.preventDefault()
    const text = commentText.trim()
    if (commentIndex === null || !text) return
    const message = messages[commentIndex]
    if (message.id === undefined || message.rating === undefined || conversationId === null) return
    // same request as handleRate, now with the comment: the server updates the same row
    const res = await fetch(`/api/bots/${botId}/messages/${message.id}/feedback`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ conversation_id: conversationId, rating: message.rating, comment: text }),
    })
    if (!res.ok) {
      setError('Could not save your comment. Please try again.')
      return
    }
    setMessages((prev) => prev.map((m, i) => (i === commentIndex ? { ...m, comment: text } : m)))
    setCommentIndex(null)
    setCommentText('')
  }




  // early return: after all hooks, so React sees the same hooks on every draw
  if (notFound) {
    return (
      <div className="chat-page">
        <div className="chat-panel chat-missing">
          <h1>Chatbot not found</h1>
          <p className="muted">There is no chatbot at this address. Check the link.</p>
        </div>
      </div>
    )
  }

  return (
    <div className="chat-page">
      <div className="chat-panel">
        <header className="chat-header" style={{ background: botColor }}>
          <h1>{botName ?? botId}</h1>
          <p>Answers in a few seconds</p>
        </header>

        <div className="chat-messages" ref={messagesRef}>
          {greeting && <div className="chat-bubble assistant">{greeting}</div>}
          {messages.map((m, i) => (
            <div key={i} className={`chat-row ${m.role}`}>
              <div
                className={`chat-bubble ${m.role}`}
                style={m.role === 'user' ? { background: botColor } : undefined}
              >
                {m.content}
              </div>
              {m.sources && m.sources.length > 0 && (
                <small className="chat-source">
                  {m.sources.length === 1 ? 'Source' : 'Sources'}: {m.sources.join(', ')}
                </small>
              )}
              {m.id !== undefined && (
                  <div className="chat-feedback">
                    <button type="button" className={`chat-rate ${m.rating === 1 ? 'active' : ''}`} aria-label="Helpful" onClick={() => handleRate(i, 1)}>👍</button>
                    <button type="button" className={`chat-rate ${m.rating === -1 ? 'active' : ''}`} aria-label="Not helpful" onClick={() => handleRate(i, -1)}>👎</button>

                  </div>
              )}
              {commentIndex === i && (
                <form className="chat-comment" onSubmit={handleComment}>
                  <input
                    className="input"
                    value={commentText}
                    onChange={(e) => setCommentText(e.target.value)}
                    placeholder="Want to tell us more? (optional)"
                    maxLength={1000}
                  />
                  <button
                    type="submit"
                    className="btn"
                    disabled={!commentText.trim()}
                    style={{ background: botColor, color: '#fff' }}
                  >
                    Send
                  </button>
                </form>
              )}
              {m.comment && <small className="chat-thanks">Thanks for your feedback!</small>}
            </div>
          ))}
          {loading && <div className="chat-bubble assistant thinking">Thinking…</div>}
          {error && <p className="alert">{error}</p>}
        </div>

        {suggestions.length > 0 && (
          <div className="chat-suggestions">
            {suggestions.map((s) => (
              <button
                key={s}
                type="button"
                className="chat-suggestion"
                style={{ borderColor: botColor, color: botColor }}
                disabled={loading}
                onClick={() => sendQuestion(s)}
              >
                {s}
              </button>
            ))}
          </div>
        )}

        <form className="chat-input" onSubmit={handleSubmit}>
          <input
            className="input"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Type a question..."
            disabled={loading}
          />
          <button
            type="submit"
            className="btn"
            disabled={loading || !input.trim()}
            style={{ background: botColor, color: '#fff' }}
          >
            Send
          </button>
        </form>
      </div>
    </div>
  )
}

// "2026-12-11 10:33:09" (UTC from SQLite) -> "11.12.2026, 14:33" in the owner's time zone
function formatTime(createdAt: string) {
  return new Date(createdAt.replace(' ', 'T') + 'Z').toLocaleString('de-DE', {
    day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit',
  })
}

// a window in the middle of the page; closes on a click outside, on × or on Esc
function Modal({ title, onClose, children, small = false }: { title: string; onClose: () => void; children: ReactNode; small?: boolean }) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') onClose() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  return (
    // the cover: a click here (outside the window) closes it
    <div className="modal-backdrop" onClick={onClose}>
      {/* a click inside the window stops here and doesn't reach the cover */}
      <div className={`modal ${small ? 'modal-small' : ''}`} role="dialog" aria-modal="true" aria-label={title} onClick={(e) => e.stopPropagation()}>
        <header className="modal-head">
          <h2>{title}</h2>
          <button type="button" className="modal-close" aria-label="Close" onClick={onClose}>×</button>
        </header>
        {children}
      </div>
    </div>
  )
}

function SetupPage(){
  const [name, setName] = useState('')
  const [botName, setBotName] = useState<string | null>(null)
  const [botId, setBotId] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [uploading, setUploading] = useState(false)
  const [saved, setSaved] = useState<string[]>([])
  const [email, setEmail] = useState<string | null>(null)
  const [greeting, setGreeting] = useState('')
  const [instructions, setInstructions] = useState('')
  const [color, setColor] = useState('#2563eb')
  const [suggestions, setSuggestions] = useState(['', '', ''])
  const [settingsSaved, setSettingsSaved] = useState(false)
  const [copied, setCopied] = useState(false)
  const [conversations, setConversations] = useState<ConversationSummary[]>([])
  const [unanswered, setUnanswered] = useState<UnansweredQuestion[]>([])
  const [documents, setDocuments] = useState<string[]>([])
  const [openFile, setOpenFile] = useState<{ name: string; text: string } | null>(null)
  const [openConversation, setOpenConversation] = useState<{ messages: Message[]; missed: string[] } | null>(null)
  // the "are you sure?" window: what to ask, and what to do on Yes
  const [confirmBox, setConfirmBox] = useState<{ title: string; message: string; yes: string; onYes: () => void } | null>(null)
  const [stats, setStats] = useState<BotStats | null>(null)
  const [feedback, setFeedback] = useState<FeedbackItem[]>([])




  useEffect(() => {
    async function loadMe(){
      const res = await fetch('/api/me')
      if (res.status === 401){
        window.location.href = '/login'
        return
      }
      if(!res.ok){
        setError(`Server error ${res.status}`)
        return
      }
      const data: {email: string} = await res.json()
      const botRes = await fetch('/api/my-bot')
      const bot: MyBotInfo | null = await botRes.json()
      if (bot) {

        setBotId(bot.bot_id)
        setBotName(bot.name)
        setGreeting(bot.greeting)
        setInstructions(bot.instructions)
        setColor(bot.color)
        // always 3 fields: the saved questions, then empty ones
        setSuggestions([0, 1, 2].map((i) => bot.suggestions[i] ?? ''))
        const convRes = await fetch(`/api/bots/${bot.bot_id}/conversations`)
        setConversations(await convRes.json())
        const unRes = await fetch(`/api/bots/${bot.bot_id}/unanswered`)
        setUnanswered(await unRes.json())
        const docRes = await fetch(`/api/bots/${bot.bot_id}/files`)
        setDocuments(await docRes.json())
        const statsRes = await fetch(`/api/bots/${bot.bot_id}/stats`)
        setStats(await statsRes.json())
        const fbRes = await fetch(`/api/bots/${bot.bot_id}/feedback`)
        setFeedback(await fbRes.json())

      }
      setEmail(data.email)
    }
    loadMe()
  }, [])


  async function handleCreate(e: SubmitEvent<HTMLFormElement>) {
    e.preventDefault()
    setError(null)
    try {
      const res = await fetch('/api/bots', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({name}),
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail)
      setBotId((data as CreateBotResponse).bot_id)
      setBotName((data as CreateBotResponse).name)
      setStats({ conversations: 0, last_7_days: 0, questions: 0, unanswered: 0 })
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    }
  }

  // runs as soon as files are chosen or dropped; the server saves them and rebuilds the bot
  async function uploadFiles(chosen: File[]) {
    if (chosen.length === 0) return
    setError(null)
    setUploading(true)
    const form = new FormData()
    for (const file of chosen) form.append('files', file)
    try {
      const res = await fetch(`/api/bots/${botId}/files`, { method: 'POST', body: form })
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail)
      setSaved((data as UploadResponse).saved)
      const listRes = await fetch(`/api/bots/${botId}/files`)
      setDocuments(await listRes.json())
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    } finally {
      setUploading(false)
    }
  }


  async function handleSave(e: SubmitEvent<HTMLFormElement>){
    e.preventDefault()
    setError(null)
    setSettingsSaved(false)

    try{
      const res = await fetch(`/api/bots/${botId}/settings`, {
        method: 'PUT',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({greeting, instructions, color, suggestions}),
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail)
      setSettingsSaved(true)
    }catch(err){
      setError(err instanceof Error ? err.message : String(err))
    }
  }

  async function handleLogout(){
    await fetch('/api/logout',
        {method: 'POST'}
        )
    window.location.href = '/login'
  }


  // opens a conversation in the window (used by Conversations → Open and by Unanswered questions)
  async function handleOpen(id: string) {
    const res = await fetch(`/api/bots/${botId}/conversations/${id}`)
    if (!res.ok) {
      setError('Could not open the conversation')
      return
    }
    // the bot's "I don't know" replies in this conversation, to highlight them
    const missed = unanswered.filter((u) => u.conversation_id === id).map((u) => u.answer)
    setOpenConversation({ messages: await res.json(), missed })
  }

  async function handleViewFile(name: string) {
    const res = await fetch(`/api/bots/${botId}/files/${encodeURIComponent(name)}`)
    if (!res.ok) {
      setError(`Could not open ${name}`)
      return
    }
    // plain text from the server (PlainTextResponse), not JSON
    setOpenFile({ name, text: await res.text() })
  }

  // asks first; removeFile only runs if the owner clicks Remove in the window
  function handleRemove(name: string) {
    setConfirmBox({
      title: 'Remove this file?',
      message: `${name} will be deleted, and the chatbot will stop using it.`,
      yes: 'Remove',
      onYes: () => removeFile(name),
    })
  }

  async function removeFile(name: string) {
    setError(null)
    const res = await fetch(`/api/bots/${botId}/files/${encodeURIComponent(name)}`, {method: 'DELETE'})
    if (!res.ok){
      const data = await res.json()
      setError(data.detail)
      return
    }
    setDocuments((prev) => prev.filter((d) => d !== name))
  }

  function handleDeleteBot() {
    setConfirmBox({
      title: 'Delete your bot?',
      message: `${botName ?? botId}, its documents and all conversations will be deleted. This can't be undone.`,
      yes: 'Delete bot',
      onYes: deleteBot,
    })
  }

  async function deleteBot() {
    setError(null)
    const res = await fetch(`/api/bots/${botId}`, { method: 'DELETE' })
    if (!res.ok) {
      const data = await res.json()
      setError(data.detail)
      return
    }
    window.location.reload()
  }

  if (email === null) {
    return <main className="center-msg"><p>{error ?? 'Loading...'}</p></main>
  }
  const embedCode = `<script src="${window.location.origin}/widget.js" data-bot="${botId}"></script>`

  async function handleCopy(){
    await navigator.clipboard.writeText(embedCode)
    setCopied(true)
  }

  return (
    <div className="dash">
      <header className="topbar">
        <div className="topbar-inner">
          <Logo />
          <div className="topbar-right">
            <span>{email}</span>
            <button className="btn btn-outline btn-sm" onClick={handleLogout}>Log out</button>
          </div>
        </div>
      </header>

      <main className="dash-main">
        {error && <p className="alert">{error}</p>}

        {botId ? (
          <>
            <div className="dash-head">
              <div>
                <h1>{botName ?? botId}</h1>
                <p className="dash-sub">{botId}</p>
              </div>
              <div className="dash-actions">
                <a className="btn btn-primary" href={`/chat/${botId}`}>Open the chat</a>
                <button className="btn btn-danger-outline" onClick={handleDeleteBot}>Delete my bot</button>
              </div>
            </div>

            {stats && (
              <div className="stats">
                <a className="stat" href="#conversations"><span>Conversations</span><strong>{stats.conversations}</strong></a>
                <a className="stat" href="#conversations"><span>Last 7 days</span><strong>{stats.last_7_days}</strong></a>
                <a className="stat" href="#conversations"><span>Questions</span><strong>{stats.questions}</strong></a>
                <a className="stat stat-warn" href="#unanswered"><span>Unanswered</span><strong>{stats.unanswered}</strong></a>
                <a className="stat stat-feedback" href="#feedback">
                  <span>Feedback</span>
                  <strong>👍 {feedback.filter((f) => f.rating === 1).length} · 👎 {feedback.filter((f) => f.rating === -1).length}</strong>
                </a>
              </div>
            )}

            <div className="dash-grid">
              <div className="dash-col">
                <section className="card" id="unanswered">
                  <div>
                    <h2>Unanswered questions</h2>
                    <p className="muted">The bot said “I don't know” to these. Add a document that answers them.</p>
                  </div>
                  {unanswered.length === 0 ? (
                    <p className="empty">No unanswered questions yet</p>
                  ) : (
                    <ul className="unanswered">
                      {unanswered.map((q, i) => (
                        <li key={i}>
                          <button type="button" className="unanswered-open" onClick={() => handleOpen(q.conversation_id)}>
                            <span>{q.question}</span>
                            <time>{formatTime(q.created_at)}</time>
                          </button>
                        </li>
                      ))}
                    </ul>
                  )}
                </section>

                <section className="card" id="feedback">
                  <div>
                    <h2>Visitor feedback</h2>
                    <p className="muted">What visitors thought of the answers. 👎 shows what to improve.</p>
                  </div>
                  {feedback.length === 0 ? (
                    <p className="empty">No feedback yet</p>
                  ) : (
                    <ul className="feedback-list">
                      {feedback.map((f, i) => (
                        <li key={i} className={f.rating === -1 ? 'bad' : 'good'}>
                          <div className="feedback-top">
                            <span>{f.rating === 1 ? '👍' : '👎'}</span>
                            <strong>{f.question}</strong>
                            <time>{formatTime(f.created_at)}</time>
                          </div>
                          <p className="feedback-answer">Bot: {f.answer}</p>
                          {f.comment && <p className="feedback-comment">“{f.comment}”</p>}
                        </li>
                      ))}
                    </ul>
                  )}
                </section>

                <section className="card" id="conversations">
                  <h2>Conversations</h2>
                  {conversations.length === 0 ? (
                    <p className="empty">No conversations yet</p>
                  ) : (
                    <div className="table-wrap">
                      <table className="table">
                        <thead>
                          <tr>
                            <th>First question</th>
                            <th>Messages</th>
                            <th>Started</th>
                            <th></th>
                          </tr>
                        </thead>
                        <tbody>
                          {conversations.map((c) => (
                            <tr key={c.id}>
                              <td>{c.first_question}</td>
                              <td>{c.message_count}</td>
                              <td className="time">{formatTime(c.created_at)}</td>
                              <td className="right">
                                <button className="btn btn-soft btn-sm" onClick={() => handleOpen(c.id)}>Open</button>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </section>
              </div>

              <div className="dash-col">
                <section className="card">
                  <h2>Documents</h2>
                  {documents.length === 0 ? (
                    <p className="empty">No documents yet</p>
                  ) : (
                    <ul className="docs">
                      {documents.map((d) => (
                        <li key={d}>
                          <button type="button" className="doc-name" onClick={() => handleViewFile(d)}>{d}</button>
                          <button className="link-danger" onClick={() => handleRemove(d)}>Remove</button>
                        </li>
                      ))}
                    </ul>
                  )}
                  <div className="dropzone">
                    <input
                      type="file"
                      multiple
                      accept=".txt"
                      aria-label="Choose .txt files to upload"
                      disabled={uploading}
                      onChange={(e) => {
                        uploadFiles(Array.from(e.target.files ?? []))
                        e.target.value = ''
                      }}
                    />
                    {uploading ? (
                      <span>Uploading and updating the chatbot…</span>
                    ) : (
                      <span>Drop .txt files here or <span className="dropzone-browse">browse</span></span>
                    )}
                  </div>
                  {saved.length > 0 && <p className="success">Uploaded {saved.join(', ')}. The chatbot is updated ✓</p>}
                </section>

                <section className="card">
                  <h2>Settings</h2>
                  <form className="form" onSubmit={handleSave}>
                    <label className="field">
                      <span>Greeting</span>
                      <input
                        className="input"
                        value={greeting}
                        onChange={(e) => setGreeting(e.target.value)}
                        maxLength={300}
                        placeholder="Hi! How can I help you?"
                      />
                    </label>
                    <label className="field">
                      <span>Instructions</span>
                      <textarea
                        className="input"
                        value={instructions}
                        onChange={(e) => setInstructions(e.target.value)}
                        maxLength={1000}
                        rows={3}
                        placeholder="e.g. Always answer in French."
                      />
                    </label>
                    <div className="field">
                      <span>Common questions (optional)</span>
                      {suggestions.map((s, i) => (
                        <input
                          key={i}
                          className="input"
                          aria-label={`Common question ${i + 1}`}
                          value={s}
                          onChange={(e) => setSuggestions((prev) => prev.map((old, j) => (j === i ? e.target.value : old)))}
                          maxLength={100}
                          placeholder={['e.g. What are your opening hours?', "e.g. What's on the menu?", 'e.g. Do you deliver?'][i]}
                        />
                      ))}
                      <small className="field-hint">Visitors see these as buttons in the chat and can ask them with one click.</small>
                    </div>
                    <label className="field">
                      <span>Color</span>
                      <input
                        type="color"
                        className="color-input"
                        value={color}
                        onChange={(e) => setColor(e.target.value)}
                      />
                    </label>
                    <div className="row">
                      <button type="submit" className="btn btn-primary">Save</button>
                      {settingsSaved && <span className="success">Saved ✓</span>}
                    </div>
                  </form>
                </section>

                <section className="card">
                  <div>
                    <h2>Add to your website</h2>
                    <p className="muted">Paste this line into your website's HTML.</p>
                  </div>
                  <pre className="code">{embedCode}</pre>
                  <div className="row">
                    <button className="btn btn-outline" onClick={handleCopy}>Copy</button>
                    {copied && <span className="success">Copied ✓</span>}
                  </div>
                </section>
              </div>
            </div>
          </>
        ) : (
          <section className="card create-card">
            <h1>Create your chatbot</h1>
            <p className="muted">Start with your company's name. Next you'll upload the documents it should answer from.</p>
            <form className="row" onSubmit={handleCreate}>
              <input
                className="input"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Company name"
              />
              <button type="submit" className="btn btn-primary" disabled={!name.trim()}>Create</button>
            </form>
          </section>
        )}
      </main>

      {openFile && (
        <Modal title={openFile.name} onClose={() => setOpenFile(null)}>
          <pre className="modal-body">{openFile.text}</pre>
        </Modal>
      )}

      {openConversation && (
        <Modal title="Conversation" onClose={() => setOpenConversation(null)}>
          <div className="modal-body transcript">
            {openConversation.messages.map((m, i) => (
              <p
                key={i}
                className={`bubble ${m.role} ${m.role === 'assistant' && openConversation.missed.includes(m.content) ? 'missed' : ''}`}
              >
                <strong>{m.role === 'user' ? 'Visitor' : 'Bot'}:</strong> {m.content}
              </p>
            ))}
          </div>
        </Modal>
      )}

      {confirmBox && (
        <Modal title={confirmBox.title} onClose={() => setConfirmBox(null)} small>
          <div className="modal-body confirm-body">
            <p>{confirmBox.message}</p>
            <div className="confirm-actions">
              {/* Cancel has the focus, so pressing Enter by accident doesn't delete anything */}
              <button type="button" className="btn btn-outline" onClick={() => setConfirmBox(null)} autoFocus>Cancel</button>
              <button
                type="button"
                className="btn btn-danger"
                onClick={() => {
                  confirmBox.onYes()
                  setConfirmBox(null)
                }}
              >
                {confirmBox.yes}
              </button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  )
}

function App() {
  const path = window.location.pathname
  if (path === '/signup') return <SignupPage/>
  if (path === '/login') return <LoginPage />
  const match = path.match(/^\/chat\/([^/]+)$/)
  if (match) return <ChatPage botId={match[1]} />
  if (path === '/dashboard') return <SetupPage/>
  return <LandingPage />
}

export default App
