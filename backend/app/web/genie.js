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
el("exit").onclick = () => { history.replaceState(null,"",location.pathname); location.reload() }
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
    await groupPanel()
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
    await groupPanel()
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

// Keep the invite out of request URLs and share only the restaurant menu.
let groupCode = new URLSearchParams(location.hash.slice(1)).get('group') || ''
const groupAction = (action, details={}) => api('groups', {action, code:groupCode, ...details})
function groupButton(label, action){
  const button=document.createElement('button')
  button.className='soft'
  button.type='button'
  button.textContent=label
  button.onclick=async()=>{
    button.disabled=true
    el('notice').textContent=''
    try { await action() } catch(error){ report(error) }
    finally { button.disabled=false }
  }
  el('groupBody').append(button)
}
function leaveGroup(){
  groupCode=''
  history.replaceState(null,'',location.pathname)
  groupPanel().catch(report)
}
async function groupPanel(){
  const box=el('groupBody')
  box.replaceChildren()
  const note=document.createElement('small')
  box.append(note)
  if(!groupCode){
    note.textContent='Add one dish to pick a restaurant. Invite guests to suggest one serving each. You approve each addition and check out.'
    groupButton('Create invite',async()=>{
      const result=await groupAction('create')
      groupCode=result.code
      history.replaceState(null,'','#group='+groupCode)
      await groupPanel()
    })
    return
  }
  el('group').open=true
  let room
  try { room=await groupAction('view') }
  catch(error){note.textContent=error.message;groupButton('Leave group',leaveGroup);return}
  note.textContent=room.restaurant+' · '+(room.host?'Share this link privately. It expires in 30 minutes.':'Choose one serving. The host reviews your suggestion and places the order.')
  if(room.host){
    const link=document.createElement('input')
    link.readOnly=true
    link.setAttribute('aria-label','Group invite link')
    link.value=location.href
    link.onclick=()=>link.select()
    box.append(link)
    groupButton('Copy link',async()=>{
      try { await navigator.clipboard.writeText(link.value);note.textContent='Invite copied.' }
      catch { link.select();note.textContent='Copy the selected link.' }
    })
    groupButton('Refresh picks',groupPanel)
    for(const pick of room.picks){
      groupButton('Add '+pick.name+' · ₹'+pick.price,async()=>{
        await groupAction('accept',{choice:pick.choice})
        conversation=null
        line('Added '+pick.name+'. Review the updated cart before confirming.')
        await refresh()
        await groupPanel()
      })
    }
    if(!room.picks.length)box.append('Waiting for guest picks.')
    groupButton('Close invite',async()=>{await groupAction('close');leaveGroup()})
  }else{
    if(room.menu.length){
      const menu=document.createElement('select')
      menu.setAttribute('aria-label','Guest dish')
      for(const dish of room.menu)menu.add(new Option(dish.name+' · ₹'+dish.price,dish.dish_id))
      box.append(menu)
      groupButton('Send suggestion',async()=>{
        await groupAction('suggest',{dish_id:menu.value})
        note.textContent='Sent to the host. A new suggestion replaces your pending pick.'
      })
    }else box.append('No eligible dishes right now.')
    groupButton('Leave group',leaveGroup)
  }
}
if(groupCode)el('inviteNotice').hidden=false
