const voice = setupVoice(document, window)
const el = id => document.getElementById(id)
let token, conversation, timer
const headers = () => ({"Content-Type":"application/json", Authorization:"Bearer " + (token || "")})
async function api(path, body, method = body ? "POST" : "GET") {
  const res = await fetch("/api/" + path, {method, headers:headers(), body:JSON.stringify(body)})
  const data = await res.json()
  if (!res.ok) throw Error(data.error?.message || data.detail?.message || "Check your details and try again.")
  return data
}
function line(text, style="", tag="p") {
  const node = document.createElement(tag)
  node.textContent = text.replaceAll("**","")
  node.className = style
  el("log").append(node)
  el("log").scrollTop = el("log").scrollHeight
}
function showCart(c) {
  el("cart").textContent = c.is_empty ? "No items yet" :
    [c.restaurant_name, ...c.items.map(i => i.quantity+" × "+i.name+" · ₹"+i.line_total),
      "Total ₹"+c.total+" · "+c.eta_minutes+" min", ...c.warnings].join("\n")
}
let watch, refreshId = 0
const finished = o => ["CANCELLED","DELIVERED"].includes(o.status)
const seen = new Map()
function renderOrder(o){
  if(!o){ el("orders").textContent="No orders yet"; return }
  const status=o.status.replaceAll("_"," ")
  el("orders").textContent=o.order_id+" · ₹"+o.total+"\n"+status
  if(seen.get(o.order_id)!==o.status && (seen.has(o.order_id)||!finished(o)))
    line("Order "+o.order_id+" · "+status)
  seen.set(o.order_id,o.status)
}
async function followOrder(order,signal){
  try {
    const response=await fetch("/api/orders/"+encodeURIComponent(order.order_id)+"/events",{headers:headers(),signal})
    if(!response.ok) throw Error("Tracking unavailable")
    const reader=response.body.pipeThrough(new TextDecoderStream()).getReader()
    let buffer=""
    while(!signal.aborted){
      const {value,done}=await reader.read()
      if(done || signal.aborted) break
      buffer+=value
      const frames=buffer.split("\n\n")
      buffer=frames.pop()
      for(const frame of frames){
        if(!frame.startsWith("data: ")) continue
        const update=JSON.parse(frame.slice(6))
        if(update.order_id!==order.order_id) continue
        renderOrder(update)
        if(finished(update)) return
      }
    }
  }catch(error){
    if(signal.aborted) return
  }
  if(!signal.aborted) timer=setTimeout(()=>refresh().catch(report),8000)
}
async function refresh(){
  const id=++refreshId
  const [cart,orders] = await Promise.all([api("cart"),api("orders")])
  if(id!==refreshId) return
  showCart(cart)
  clearTimeout(timer)
  watch?.abort()
  const order=orders[0]
  renderOrder(order)
  if(order && !finished(order)){
    watch=new AbortController()
    followOrder(order,watch.signal)
  }
}
function report(error){el("notice").textContent=error.message}
el("exit").onclick = () => location.reload()
el("auth").onsubmit = async e => {
  e.preventDefault()
  try {
    const credentials = Object.fromEntries(new FormData(e.target))
    const {token:t,profile:p} = await api("auth/"+(e.submitter?.value || "login"),credentials)
    token=t
    e.target.reset()
    el("notice").textContent=""
    el("account").hidden=true
    el("exit").hidden=el("desk").hidden=false
    for(const f of el("prefs").elements) if(f.name && p[f.name]) f.value=p[f.name]
    el("settings").open=!p.address
    el("message").disabled=!p.address
    line(p.address ? "Tell me what you’d like to eat." : "Save your delivery address, diet and allergens before ordering.")
    await refresh()
  } catch(error){report(error)}
}
el("prefs").onsubmit = async e => {
  e.preventDefault()
  try {
    const data=Object.fromEntries(new FormData(e.target))
    data.allergens=data.allergens.split(",").map(s=>s.trim()).filter(Boolean)
    await api("me",data,"PUT")
    conversation=null
    el("settings").open=el("message").disabled=false
    el("notice").textContent=""
    line("Preferences saved. Ask for a fresh preview before confirming.")
    await refresh()
  } catch(error){report(error)}
}
for(const btn of document.querySelectorAll("[data-query]")) btn.onclick=()=>{
  if(!el("message").disabled){el("message").value=btn.dataset.query;el("send").requestSubmit()}
}
el("send").onsubmit=async e=>{
  e.preventDefault()
  const message=el("message").value.trim()
  if(!message || el("message").disabled)return
  el("message").value=""
  voice.cancel()
  line(message,"mine")
  el("notice").textContent=""
  el("progress").textContent="Checking with Genie…"
  el("message").disabled=el("prefs").querySelector("button").disabled=true
  try {
    const res=await fetch("/api/chat",{method:"POST",headers:headers(),body:JSON.stringify({message,conversation_id:conversation})})
    if(!res.ok) throw Error("Chat unavailable ("+res.status+"). Please try again.")
    const reader=res.body.pipeThrough(new TextDecoderStream()).getReader()
    let buffer="", complete=false
    while(true){
      const {done,value}=await reader.read()
      if(done)break
      buffer+=value
      const events=buffer.split("\n\n")
      buffer=events.pop()
      for(const raw of events){
        if(!raw.startsWith("data: "))continue
        const ev=JSON.parse(raw.slice(6))
        if(ev.type==="conversation")conversation=ev.id
        if(ev.type==="tool_call")el("progress").textContent=ev.name.replaceAll("_"," ")+"…"
        if(ev.type==="tool_result")line((ev.ok?"✓ ":"× ")+ev.name.replaceAll("_"," ")+" · "+ev.summary,"","small")
        if(ev.type==="cart")showCart(ev.cart)
        if(ev.type==="text"){ line(ev.text); voice.speak(ev.text) }
        if(ev.type==="done")complete=true
        if(ev.type==="error")throw Error("Genie could not finish. Check your cart and latest order before retrying.")
      }
    }
    if(!complete)throw Error("Chat interrupted. Check your latest order before retrying.")
  }catch(error){report(error)}
  finally{
    el("progress").textContent=""
    el("message").disabled=el("prefs").querySelector("button").disabled=false
    await refresh().catch(report)
  }
}
