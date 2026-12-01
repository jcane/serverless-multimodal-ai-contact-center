(function(){
  var CFG={
    apiUrl:'https://po5szfpzc5.execute-api.us-east-1.amazonaws.com/prod/chat',
    greeting:'Ask me anything about windshield repair or the Fixyachips Method \u2014 40+ years of master trade knowledge from the original 1982 lineage.'
  };
  var css=document.createElement('style');
  css.textContent='#fyc-btn{position:fixed;bottom:24px;right:24px;width:56px;height:56px;border-radius:50%;background:linear-gradient(135deg,#06b6d4,#3b82f6);border:none;cursor:pointer;box-shadow:0 4px 24px rgba(6,182,212,.4);z-index:9998;display:flex;align-items:center;justify-content:center;transition:transform .2s}#fyc-btn:hover{transform:scale(1.08)}#fyc-btn svg{width:24px;height:24px;fill:#fff}#fyc-win{position:fixed;bottom:92px;right:24px;width:360px;height:520px;background:#0f172a;border:1px solid #1e293b;border-radius:16px;box-shadow:0 8px 48px rgba(0,0,0,.6);z-index:9999;display:none;flex-direction:column;overflow:hidden;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}#fyc-win.open{display:flex}#fyc-hdr{background:linear-gradient(135deg,#06b6d4,#3b82f6);padding:16px 20px;display:flex;align-items:center;justify-content:space-between}#fyc-hdr h3{margin:0;color:#fff;font-size:15px;font-weight:700}#fyc-hdr p{margin:2px 0 0;color:rgba(255,255,255,.8);font-size:11px}#fyc-cls{background:none;border:none;color:#fff;cursor:pointer;font-size:20px;opacity:.8;padding:0}#fyc-cls:hover{opacity:1}#fyc-msgs{flex:1;overflow-y:auto;padding:16px;display:flex;flex-direction:column;gap:12px}#fyc-msgs::-webkit-scrollbar{width:4px}#fyc-msgs::-webkit-scrollbar-thumb{background:#334155;border-radius:4px}.fm{max-width:80%;padding:10px 14px;border-radius:12px;font-size:13px;line-height:1.5;word-wrap:break-word}.fm-bot{background:#1e293b;color:#cbd5e1;border-bottom-left-radius:4px;align-self:flex-start}.fm-usr{background:linear-gradient(135deg,#06b6d4,#3b82f6);color:#fff;border-bottom-right-radius:4px;align-self:flex-end}.fm-typ{background:#1e293b;color:#64748b;align-self:flex-start;font-style:italic}#fyc-iarea{padding:12px 16px;border-top:1px solid #1e293b;display:flex;gap:8px;align-items:flex-end}#fyc-inp{flex:1;background:#1e293b;border:1px solid #334155;border-radius:10px;padding:10px 14px;color:#e2e8f0;font-size:13px;resize:none;outline:none;font-family:inherit;min-height:40px;max-height:100px}#fyc-inp:focus{border-color:#06b6d4}#fyc-inp::placeholder{color:#475569}#fyc-snd{background:linear-gradient(135deg,#06b6d4,#3b82f6);border:none;border-radius:10px;width:40px;height:40px;cursor:pointer;display:flex;align-items:center;justify-content:center;flex-shrink:0}#fyc-snd svg{width:18px;height:18px;fill:#fff}';
  document.head.appendChild(css);
  var el=document.createElement('div');
  el.innerHTML='<button id="fyc-btn" aria-label="Open chat"><svg viewBox="0 0 24 24"><path d="M20 2H4c-1.1 0-2 .9-2 2v18l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2z"/></svg></button><div id="fyc-win"><div id="fyc-hdr"><div><h3>Fixyachips Method</h3><p>Powered by the original 1982 lineage</p></div><button id="fyc-cls">✕</button></div><div id="fyc-msgs"></div><div id="fyc-iarea"><textarea id="fyc-inp" placeholder="Ask about repair or training..." rows="1"></textarea><button id="fyc-snd"><svg viewBox="0 0 24 24"><path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z"/></svg></button></div></div>';
  document.body.appendChild(el);
  var btn=document.getElementById('fyc-btn'),
      win=document.getElementById('fyc-win'),
      cls=document.getElementById('fyc-cls'),
      inp=document.getElementById('fyc-inp'),
      snd=document.getElementById('fyc-snd'),
      msgs=document.getElementById('fyc-msgs'),
      open=false,started=false;
  function addMsg(t,type){
    var d=document.createElement('div');
    d.className='fm fm-'+type;
    d.textContent=t;
    msgs.appendChild(d);
    msgs.scrollTop=msgs.scrollHeight;
    return d;
  }
  function send(){
    var t=inp.value.trim();
    if(!t)return;
    inp.value='';
    inp.style.height='auto';
    addMsg(t,'usr');
    var typ=addMsg('Thinking\u2026','typ');
    fetch(CFG.apiUrl,{
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({userMessage:t})
    })
    .then(function(r){return r.json();})
    .then(function(d){
      typ.remove();
      var body=typeof d.body==='string'?JSON.parse(d.body):d;
      addMsg(body.answer||'I am not sure about that. Please call us directly.','bot');
    })
    .catch(function(){
      typ.remove();
      addMsg('Connection issue \u2014 please try again or call us directly.','bot');
    });
  }
  btn.addEventListener('click',function(){
    open=!open;
    win.classList.toggle('open',open);
    if(open&&!started){addMsg(CFG.greeting,'bot');started=true;inp.focus();}
  });
  cls.addEventListener('click',function(){open=false;win.classList.remove('open');});
  snd.addEventListener('click',send);
  inp.addEventListener('keydown',function(e){
    if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();send();}
  });
  inp.addEventListener('input',function(){
    this.style.height='auto';
    this.style.height=Math.min(this.scrollHeight,100)+'px';
  });
})();
