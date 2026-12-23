const assert = require('node:assert/strict')
const setup = require('../app/web/voice.js')
let fields = {}, session, spoken=[]
const doc = {getElementById: id => fields[id] ||= {
  value:'',maxLength:2000,focus(){},setAttribute(){},addEventListener(){}
}}
const browser = {addEventListener(){}}
setup(doc,browser)
assert.equal(fields.mic.disabled,true)
assert.equal(fields.read.disabled,true)
fields={}
browser.SpeechRecognition=class {
  start(){session=this}
  abort(){}
}
browser.SpeechSynthesisUtterance=class {constructor(text){this.text=text}}
browser.speechSynthesis={cancel(){},speak(item){spoken.push(item.text)}}
const voice=setup(doc,browser)
fields.language.value='hi-IN'
fields.mic.onclick()
assert.equal(session.lang,'hi-IN')
session.onresult({results:[[{transcript:'yes'}]]})
assert.equal(fields.message.value,'yes')
assert.match(fields.voiceHint.textContent,/press Send/)
fields.mic.onclick()
voice.cancel()
session.onresult({results:[[{transcript:'late'}]]})
assert.equal(fields.message.value,'yes')
fields.mic.onclick()
session.onerror({error:'not-allowed'})
assert.match(fields.voiceHint.textContent,/denied/)
voice.speak('private')
assert.equal(spoken.length,0)
fields.read.checked=true
voice.speak('**Total** ₹272')
assert.deepEqual(spoken,['Total rupees 272'])
console.log('Voice controls passed')
