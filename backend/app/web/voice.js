// Browser speech features are optional. Recognition only edits a draft.
function setupVoice(doc, browser) {
  const byId = id => doc.getElementById(id)
  const mic = byId('mic'), read = byId('read'), field = byId('message')
  const hint = byId('voiceHint'), language = byId('language')
  const Recognition = browser.SpeechRecognition || browser.webkitSpeechRecognition
  const synth = browser.speechSynthesis
  let active = null
  const speak = text => {
    if (!read.checked || !synth || active) return
    try {
      synth.cancel()
      const utterance = new browser.SpeechSynthesisUtterance(text.replaceAll('**','').replace(/₹|Rs\b/g,'rupees '))
      utterance.lang = 'en-IN'
      synth.speak(utterance)
    } catch { hint.textContent = 'Audio unavailable. Read the reply above.' }
  }
  if (!synth || !browser.SpeechSynthesisUtterance) read.disabled = true
  read.onchange = () => {
    if (!read.checked) synth?.cancel()
    else speak('Read aloud is on.')
  }
  function finish(session, message) {
    if (active !== session) return
    active = null
    mic.setAttribute('aria-pressed','false')
    mic.textContent = 'Dictate'
    hint.textContent = message
  }
  function cancel() {
    const session = active
    if (session) {
      finish(session, '')
      session.abort()
    }
    synth?.cancel()
  }
  browser.addEventListener('pagehide', cancel)
  field.addEventListener('input', () => { if (active) cancel() })
  if (!Recognition) {
    mic.disabled = language.disabled = true
    hint.textContent = 'Dictation unavailable in this browser. Type your request below.'
  }
  mic.onclick = () => {
    if (active) { cancel(); return }
    if (field.disabled) { hint.textContent = 'Wait for chat to be ready.'; return }
    synth?.cancel()
    try {
      const session = new Recognition()
      active = session
      session.lang = language.value
      session.continuous = session.interimResults = false
      session.onresult = event => {
        if (active !== session || field.disabled) return
        const words = event.results[0][0].transcript.trim()
        const draft = [field.value.trim(), words].filter(Boolean).join(' ')
        if (draft.length > field.maxLength) return finish(session, 'Too long. Try a shorter phrase.')
        field.value = draft
        finish(session, 'Review your words, then press Send.')
        field.focus()
      }
      session.onerror = event => finish(session, event.error === 'not-allowed' ?
        'Microphone access denied. You can still type.' : 'Could not hear that. Try again or type.')
      session.onend = () => finish(session, 'No speech detected. Try again or type.')
      mic.setAttribute('aria-pressed','true')
      mic.textContent = 'Stop'
      hint.textContent = 'Listening…'
      session.start()
    } catch { finish(active, 'Dictation unavailable. You can still type.') }
  }
  return { speak, cancel }
}
if (typeof module !== 'undefined') module.exports = setupVoice
