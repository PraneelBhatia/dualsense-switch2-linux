const styles = `
:host{display:block;height:100%;overflow:auto;background:#101519;color:#f0f3f5;font:15px/1.5 var(--ha-font-family-body,"Inter",system-ui,sans-serif);color-scheme:dark}
*{box-sizing:border-box}main{max-width:1020px;margin:0 auto;padding:22px clamp(16px,4vw,48px) 48px}
header,.head,.title,.controls,.device{display:flex;align-items:center;gap:12px}header{justify-content:space-between;margin-bottom:24px;color:#b9c9cf;font-weight:600}.menu{border:0;background:transparent;color:inherit;padding:8px}.host{font:13px ui-monospace,monospace}
.hero,.card,.activity{border:1px solid #334249;border-radius:20px}.hero{position:relative;overflow:hidden;padding:clamp(22px,4vw,38px);background:linear-gradient(112deg,#18352f,#1a2c31 68%,#233341)}
.hero h1{font-size:clamp(30px,5vw,47px);letter-spacing:-.045em;line-height:1.04;margin:16px 0 10px}.hero p{max-width:570px}
p{margin:4px 0 18px;color:#becbcf}.tag{display:inline-flex;align-items:center;gap:8px;border:1px solid #56706d;border-radius:30px;padding:4px 12px;color:#dce7e7;font-size:13px}
.dot{width:9px;height:9px;border-radius:50%;background:#a5afb3}.tag[data-tone=on] .dot{background:#75e0bd}.tag[data-tone=wait] .dot{background:#f3c574}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;margin:16px 0}.card,.activity{background:#192126;padding:22px}.device{margin-bottom:19px}.icon{width:44px;height:44px;border-radius:13px;display:grid;place-items:center;background:#273f3a;color:#a6e7d0}.console .icon{background:#343248;color:#d1c9ff}
h2,h3{margin:0;line-height:1.25}h2{font-size:20px;letter-spacing:-.025em}h3{font-weight:500;font-size:14px;color:#b2bfc5}.status{font-size:21px;font-weight:650;margin-bottom:4px}.controls{flex-wrap:wrap;gap:8px}button{cursor:pointer;background:#2c383e;border:1px solid #43535a;border-radius:10px;padding:9px 14px;color:#f2f6f7;font:600 14px/1.4 inherit;font-family:inherit;font-weight:600;min-height:40px}
button.primary{background:#acebd4;color:#142c24;border-color:#acebd4}button:hover:enabled{filter:brightness(1.11)}button:focus-visible{outline:2px solid #b1d6ff;outline-offset:3px}button:disabled{opacity:.42;cursor:default}
.metrics{display:flex;gap:24px;flex-wrap:wrap;border-top:1px solid #344249;margin-top:18px;padding-top:14px}.metrics span,small{font-size:12px;color:#adbec3}.metrics strong{display:block;font-size:15px;font-variant-numeric:tabular-nums}
.activity{margin-top:16px}.activity h2{margin-bottom:12px}ul{margin:0;padding:0;list-style:none}li{display:flex;gap:18px;padding:8px 0;border-top:1px solid #303d43}li time{color:#99adb4;font:12px/1.9 ui-monospace,monospace}#feedback:not(:empty){border-left:3px solid #ecb873;background:#322d25;color:#fae3c2;padding:10px 12px;margin:12px 0}#guide{padding:14px;border:1px solid #65766c;border-radius:12px;margin:10px 0 16px}#guide p{color:#dae6df}
@media(max-width:670px){.grid{grid-template-columns:1fr}main{padding-top:10px}header{margin-bottom:10px}.card,.activity{padding:18px}}
`;
const markup = `
<header><div class="title"><button class="menu" id="menu" aria-label="Open Home Assistant navigation"><ha-icon icon="mdi:menu"></ha-icon></button>Controller Link</div></header>
<section class="hero"><span class="tag" id="badge"><i class="dot"></i><span id="phase">Checking bridge</span></span><h1>Controller connection</h1><p id="summary">Reading the receiver and console session.</p><div class="controls"><button id="refresh">Check connection</button></div></section>
<div id="feedback" role="status"></div>
<div class="grid">
<section class="card"><div class="device"><span class="icon"><ha-icon icon="mdi:sony-playstation"></ha-icon></span><div><h3>Controller input</h3><h2>Gamepad</h2></div></div><div class="status" id="pad">Checking…</div><p id="padHelp">Checking the input receiver.</p><div class="controls"><button id="receiver" disabled>Pair gamepad</button></div><div class="metrics"><div><span id="receiverLabel">Receiver</span><strong id="m5">N/A</strong></div><div><span>Last input</span><strong id="input">N/A</strong></div></div></section>
<section class="card console"><div class="device"><span class="icon"><ha-icon icon="mdi:nintendo-switch"></ha-icon></span><div><h3>Bluetooth output</h3><h2>Nintendo Switch 2</h2></div></div><div class="status" id="switch">Checking…</div><p id="switchHelp">Checking the Bluetooth radio on the Linux host.</p>
<div id="guide" hidden><p>On the Switch, open <b>Controllers → Change Grip/Order</b>. Starting the session temporarily restarts Bluetooth on the Linux host.</p><div class="controls"><button id="start" class="primary">Start pairing</button><button id="cancel">Cancel</button></div></div>
<div class="controls"><button id="pair" class="primary" disabled>Pair Switch</button><button id="reconnect" disabled>Reconnect</button><button id="stop" hidden>End session</button></div><div class="metrics"><div><span>Bluetooth radio</span><strong id="radio">N/A</strong></div><div><span>Reports sent / received</span><strong id="reports">N/A</strong></div></div></section></div>
<section class="card"><div class="device"><span class="icon"><ha-icon icon="mdi:gamepad-circle-outline"></ha-icon></span><div><h2>Button check</h2><h3 id="testText">Connect the Switch to send a single A press.</h3></div></div><div class="controls"><button id="test" disabled>Send A press</button><button id="confirm" hidden>I saw the press</button></div></section>
<section class="activity"><h2>Session activity</h2><ul id="events"></ul></section>`;
class ControllerLinkPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({mode:"open"});
    this.shadowRoot.innerHTML = '<style>'+styles+'</style><main>'+markup+'</main>';
    this.ui = Object.fromEntries([...this.shadowRoot.querySelectorAll("[id]")].map(el=>[el.id,el]));
    this.ui.menu.onclick = ()=>this.dispatchEvent(new CustomEvent("hass-toggle-menu",{bubbles:true,composed:true}));
    this.ui.pair.onclick = ()=>{this.ui.guide.hidden=false;this.ui.start.focus()};
    this.ui.cancel.onclick = ()=>{this.ui.guide.hidden=true;this.ui.pair.focus()};
    this.ui.refresh.onclick = ()=>this.request("status",true);
    for(const action of ["receiver","reconnect","stop","test","confirm","start"]){
      this.ui[action].onclick = ()=>this.request(action==="start"?"pair":action,true);
    }
  }
  set hass(value){this._hass=value;if(this.isConnected && !this.timer)this.begin()}
  connectedCallback(){if(this._hass)this.begin()}
  disconnectedCallback(){clearInterval(this.timer);this.timer=null}
  begin(){if(this.timer)return;this.request("status");this.timer=setInterval(()=>this.request("status"),1500)}
  async request(action,manual=false){
    if(!this._hass)return;
    if(this.busy){
      if(manual && this.polling)await this.busy;
      else return;
    }
    this.polling=!manual;
    let unlock,expiry;
    this.busy=new Promise(resolve=>{unlock=resolve});
    try{
      const timeout=new Promise((_,reject)=>{
        expiry=setTimeout(()=>reject(new Error("Connection check timed out. Refreshing status…")),6500);
      });
      const data=await Promise.race([this._hass.callWS({type:"controller_link/control",action}),timeout]);
      if(action==="pair")this.ui.guide.hidden=true;
      if(action==="test")this.awaiting=true;
      if(this.offline){this.ui.feedback.textContent="";this.offline=false}
      if(manual)this.ui.feedback.textContent=action==="status"?"Connection checked at "+new Date().toLocaleTimeString(): "";
      this.render(data);
    }catch(error){
      this.ui.feedback.textContent=error.message||"Unable to reach the host bridge.";
      if(action==="status"){this.offline=true;this.render(null)}
    }finally{clearTimeout(expiry);this.busy=null;unlock()}
  }
  render(s){
    const u=this.ui;
    const text=(key,value)=>{u[key].textContent=value};
    const connected=!!(s?.console_connected ?? (s?.phase==="Connected" && s?.peer));
    if(!connected)this.awaiting=false;
    text("phase",s ? (s.active ? s.phase : "No active session") : "Bridge offline");
    u.badge.dataset.tone=connected?"on":s?.active?"wait":"";
    text("summary",!s?"Home Assistant cannot reach the local bridge.":connected?
      (s.controller?"Gamepad input is being forwarded to the console.":"The Switch initialized the controller. Connect a gamepad to play."):
      s.phase==="Stopping"?"Ending the Switch session…":
      s.phase==="Reconnecting"?"Trying to reconnect to the saved Switch.":
      s.active?"Open Controllers → Change Grip/Order on the Switch.":
      s.controller?"Gamepad connected. The Switch is disconnected.":
      "Connect your gamepad and Switch to play.");
    text("pad",!s?"Unknown":s.controller?"Connected":s.receiver_pairing?"Pairing…":"Disconnected");
    text("padHelp",!s?"Receiver status unavailable.":s.receiver_error||(
      s.controller?"Move a stick or press a button to check live input.":s.receiver_can_pair===false?
      "Connect a gamepad by USB or pair it in the input computer’s Bluetooth settings.":s.receiver_pairing?"Hold Create + PS until the light bar flashes. The receiver is listening.":s.receiver_ready?
      "Hold Create + PS until the light bar flashes, then press Pair gamepad.":
      s.receiver_present?"USB detected. Waiting for receiver firmware.":"Plug the serial receiver into the Linux host with a USB data cable."));
    text("receiverLabel",s?.receiver_name||"Receiver");
    text("m5",!s?"Unknown":s.receiver_ready?"Online":s.receiver_present?"Detected":"Offline");
    text("input",s?.last_input||"None yet");
    text("switch",!s?"Unknown":connected?"Connected":
      s.phase==="Negotiating"?"Connecting…":"Disconnected");
    text("switchHelp",!s?"Console status unavailable.":!s.radio?"The Bluetooth adapter is missing.":!s.backend?
      "The console pairing service needs installation on the Linux host.":connected?
      "The Switch is receiving controller reports.":s.phase==="Stopping"?
      "Ending the session and returning the radio to normal.":s.phase==="Reconnecting"?
      "Looking for the saved Switch. You can end this attempt at any time.":s.active?
      "Pairing is open. Waiting for the console.":s.saved?
      "Session ended. Choose Reconnect when the Switch is awake.":"No session is running. Choose Pair Switch to start.");
    text("radio",!s?"Unknown":s.radio?(s.adapter || "Adapter")+" detected":"Missing");
    text("reports",s ? s.tx+" / "+s.rx:"N/A");
    u.pair.disabled=!s?.radio||!s?.backend||s.active;u.pair.hidden=!!s?.active;
    u.start.disabled=u.pair.disabled;
    u.reconnect.disabled=u.pair.disabled||!s?.saved;u.reconnect.hidden=!!s?.active;
    if(s?.active)u.guide.hidden=true;
    u.stop.hidden=!s?.active;u.stop.disabled=s?.phase==="Stopping";
    text("stop",s?.phase==="Stopping"?"Ending session…":"End session");
    u.reconnect.classList.toggle("primary",!!s?.saved);u.pair.classList.toggle("primary",!s?.saved);
    u.receiver.hidden=s?.receiver_can_pair===false;
    u.receiver.disabled=!s?.receiver_ready||s.controller||s.receiver_pairing;
    u.test.disabled=!connected;u.confirm.hidden=!connected||!this.awaiting||s.confirmed;
    text("testText",s?.confirmed?"Button press confirmed on the console.":connected?
      "Open the controller button test on your Switch, then send A and confirm what you see.":"Connect the Switch to send a single A press.");
    const entries=s?.events||[];
    const signature=JSON.stringify(entries);
    if(this.eventSignature!==signature){
      this.eventSignature=signature;
      u.events.replaceChildren(...entries.map(([when,what])=>{
        const row=document.createElement("li"),time=document.createElement("time");
        time.textContent=when;row.append(time,document.createTextNode(what));return row;
      }));
    }
  }
}
if(!customElements.get("controller-link-panel"))customElements.define("controller-link-panel",ControllerLinkPanel);
