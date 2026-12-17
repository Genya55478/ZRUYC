import Logo from '../components/Logo'

const icon = {
  width: 26, height: 26, viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor',
  strokeWidth: 2, strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const, 'aria-hidden': true,
}

export default function LandingPage() {
  const embedCode = `<script src="${window.location.origin}/widget.js" data-bot="your-bot-id"></script>`

  return (
    <div className="landing">
      <header className="topbar">
        <div className="topbar-inner">
          <Logo />
          <nav className="landing-nav">
            <a href="#how">How it works</a>
            <a href="#features">Features</a>
            <a href="/login">Log in</a>
            <a className="btn btn-primary" href="/signup">Get started</a>
          </nav>
        </div>
      </header>

      <section className="hero">
        <div className="container hero-inner">
          <div className="hero-text">
            <span className="pill">Chatbots from your own documents</span>
            <h1>Your documents, answering your customers.</h1>
            <p className="lead">
              Upload your files, set a greeting and a color, and put the chatbot on your website with
              one line of code. You see every conversation and every question it couldn't answer.
            </p>
            <div className="row">
              <a className="btn btn-primary btn-lg" href="/signup">Create your chatbot</a>
              <a className="btn btn-outline btn-lg" href="#how">See how it works</a>
            </div>
          </div>

          {/* a picture of the chat, not a working one */}
          <div className="chat-panel chat-mock" aria-hidden="true">
            <header className="chat-header" style={{ background: 'var(--blue)' }}>
              <strong className="chat-title">Sunny Paws Pet Clinic</strong>
            </header>
            <div className="chat-messages">
              <div className="chat-bubble assistant">Hi! How can I help you today?</div>
              <div className="chat-bubble user" style={{ background: 'var(--blue)' }}>Are you open on Saturday?</div>
              <div className="chat-row assistant">
                <div className="chat-bubble assistant">Yes, on Saturdays we are open from 10:00 to 15:00.</div>
                <small className="chat-source">Source: opening_hours.txt</small>
              </div>
            </div>
            <div className="chat-input">
              <span className="input fake-input">Type a question...</span>
              <span className="btn btn-primary">Send</span>
            </div>
          </div>
        </div>
      </section>

      <section className="section" id="how">
        <div className="container">
          <h2 className="section-title">Three steps to your own chatbot</h2>
          <div className="grid-3">
            <div className="step">
              <span className="step-num">01</span>
              <h3>Upload your files</h3>
              <p>Prices, opening hours, policies. The bot reads them and answers only from what is there.</p>
            </div>
            <div className="step">
              <span className="step-num">02</span>
              <h3>Make it yours</h3>
              <p>Write a greeting, choose your brand color, and add instructions like “always answer politely”.</p>
            </div>
            <div className="step">
              <span className="step-num">03</span>
              <h3>Add one line to your site</h3>
              <p>Paste the script tag, and a chat button appears in the corner of every page.</p>
            </div>
          </div>
          <pre className="code code-lg">{embedCode}</pre>
        </div>
      </section>

      <section className="section section-alt" id="features">
        <div className="container">
          <h2 className="section-title">See what your customers ask</h2>
          <div className="grid-3">
            <div className="feature">
              <svg {...icon} className="icon-blue">
                <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
              </svg>
              <h3>Every conversation</h3>
              <p>Read each chat from start to finish. Only you can see your bot's conversations.</p>
            </div>
            <div className="feature">
              <svg {...icon} className="icon-orange">
                <circle cx="12" cy="12" r="10" />
                <path d="M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3" />
                <path d="M12 17h.01" />
              </svg>
              <h3>Unanswered questions</h3>
              <p>Questions the bot couldn't answer show you exactly which document is missing.</p>
            </div>
            <div className="feature">
              <svg {...icon} className="icon-blue">
                <path d="M6 20v-6" />
                <path d="M12 20V8" />
                <path d="M18 20V4" />
              </svg>
              <h3>Simple numbers</h3>
              <p>Conversations this week, questions asked, and how many went unanswered.</p>
            </div>
          </div>
        </div>
      </section>

      <footer className="footer">
        <div className="container footer-inner">
          <span>© 2026 Zruyc</span>
          <a href="/login">Log in</a>
        </div>
      </footer>
    </div>
  )
}
