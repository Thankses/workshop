
var FACE="IMAGE_URL", KEYS=['landing','register','confirmation','appreciate'];
var here=(location.hash||'').slice(1);
var $=function(s){return document.querySelector(s)}, $$=function(s){return document.querySelectorAll(s)};
var fresh=function(){return {thanks:12840,user:null,signed:null}}, S=fresh(), current='', cameFrom='landing';
try{S=Object.assign(S,JSON.parse(localStorage.getItem('thx-proto-v4'))||{})}catch(e){}
function save(){try{localStorage.setItem('thx-proto-v4',JSON.stringify(S))}catch(e){}}
$$('[data-face]').forEach(function(i){i.src=FACE});
var LOGO="IMAGE_URL", LOGOIMG=new Image();LOGOIMG.src=LOGO;
$$('[data-logo]').forEach(function(i){i.src=LOGO});
(function(){var ic=document.createElement('link');ic.rel='icon';ic.href=LOGO;document.head.appendChild(ic)})();
function go(h){
  here=h;
  try{history.pushState(null,'','#'+h)}catch(e){}
  route();
}
function paint(){
  $$('[data-count]').forEach(function(e){e.textContent=S.thanks.toLocaleString('en-US')+' Thankses'});
  var u=S.user||{name:'Rohan Kulkarni',email:'rohan@studio.in',phone:'+91 98765 43210'};
  $$('[data-u]').forEach(function(e){e.textContent=u[e.dataset.u]});
  $('.signlabel').textContent=S.signed?'✓ Signed in':'Sign in';
  var sel=S.fee||DEFFEE, paid=S.paid||sel;
  $$('[data-amt]').forEach(function(e){e.textContent='₹'+(e.dataset.amt==='paid'?paid:sel)});
  $$('[data-price]').forEach(function(e){e.innerHTML=sel===199?'<s>₹249</s><span>₹199</span>':'<span>₹249</span>'});
  $$('[data-fee]').forEach(function(e){e.setAttribute('aria-pressed',+e.dataset.fee===sel)});
  $('#featureRow').hidden=sel!==199;
  $('#payBtn').textContent=S.user?'View your confirmation →':'Pay ₹'+sel+' via Razorpay';
  $('#payBtn').disabled=false; $('#payBtn').className='btn red';
  paintCert();
  if(S.user){$('#name').value=S.user.name;$('#mail').value=S.user.email;$('#phone').value=S.user.phone}
}
(function(){
  var c=$('#inside').cloneNode(true);c.removeAttribute('id');
  c.querySelector('[data-jump=terms]').remove();c.querySelector('[data-sec=terms]').remove();
  $('#landing').insertBefore(c,$('#landing .foot'));
})();
function jump(n){var t=$('#'+current+' [data-sec='+n+']');if(t)t.scrollIntoView({behavior:'smooth',block:'start'})}
function spy(){
  var sc=this, on='', secs=sc.querySelectorAll('[data-sec]'), top=sc.getBoundingClientRect().top;
  secs.forEach(function(x){if(x.getBoundingClientRect().top-top<200) on=x.dataset.sec});
  if(on&&sc.scrollTop+sc.clientHeight>=sc.scrollHeight-4) on=secs[secs.length-1].dataset.sec;
  sc.querySelectorAll('.jump button').forEach(function(x){x.setAttribute('aria-current',x.dataset.jump===on)});
}
['#landing','#register'].forEach(function(q){$(q).addEventListener('scroll',spy,{passive:true})});
function ctab(n){
  var ac=$('#acts');if(ac)ac.hidden=n==='cert';
  $$('[data-ctab]').forEach(function(b){b.setAttribute('aria-selected',b.dataset.ctab===n)});
  $$('[data-c]').forEach(function(v){v.hidden=v.dataset.c!==n});
}
var timers=[], FB=false, END=Date.parse('2026-12-14T13:00:00+05:30'), DEFFEE=Date.now()<Date.parse('2026-12-10T23:59:59+05:30')?199:249;
function route(){
  timers.forEach(clearTimeout);timers=[];
  if($('#saved'))$('#saved').remove();
  var p=here.split('/'), key=KEYS.indexOf(p[0])>-1?p[0]:'landing';
  if(current&&current!==key) cameFrom=current;
  current=key;
  KEYS.forEach(function(k){document.getElementById(k).hidden=k!==key});
  $('#register').classList.toggle('sheet',p[1]==='form'||p[1]==='early');
  if(key==='register'&&(p[1]==='form'||p[1]==='early')){S.fee=p[1]==='early'?199:249;save()}
  FB=key==='appreciate'&&p[1]==='feedback';
  ctab(key==='confirmation'&&p[1]==='certificate'?'cert':'pass');
  var to={details:'sessions',faq:'faq',terms:'terms',helps:'helps',share:'share'}[p[1]];
  if(key==='register'||key==='landing') $('#'+key).scrollTop=0;
  if((key==='register'||key==='landing')&&to) setTimeout(function(){jump(to)},60);
  $$('.veil').forEach(function(v){v.hidden=true});
  $$('[data-go]').forEach(function(b){b.setAttribute('aria-pressed',b.dataset.go===key)});
  $('#appBack').href='#'+(cameFrom==='appreciate'?'landing':cameFrom);
  if(key==='appreciate'){var s=$('#sendBtn');s.disabled=false;s.className='btn dark';s.textContent=FB?'Send feedback & unlock certificate':'Send Thanks';$('#fbnote').hidden=!FB;$('#thanksForm h2').textContent=FB?'Your feedback matters':'Appreciate Jobin';if(FB)$$('.stars button').forEach(function(x){x.classList.remove('on')})}
  paint();
}
function view(v){document.body.classList.toggle('phone',v==='phone');$$('[data-view]').forEach(function(b){b.setAttribute('aria-pressed',b.dataset.view===v)})}
function burst(el){
  var r=el.getBoundingClientRect();
  for(var i=0;i<14;i++){var h=document.createElement('span');h.className='burst';h.textContent='♥';
    h.style.left=r.left+r.width/2+'px';h.style.top=r.top+'px';
    h.style.setProperty('--x',Math.cos(i/14*6.283)*(90+i%3*40)+'px');h.style.setProperty('--y',(Math.sin(i/14*6.283)*80-60)+'px');
    document.body.appendChild(h);setTimeout(function(n){n.remove()},1100,h)}
}
document.addEventListener('click',function(e){
  var b=e.target.closest('button,[data-act]'); if(!b) return;
  var d=b.dataset;
  if(d.go) go(d.go);
  if(d.view) view(d.view);
  if(d.jump){$('#register').classList.remove('sheet');jump(d.jump)}
  if(d.sign){S.signed=d.sign;save();paint()}
  if(d.act==='reset'){S=fresh();save();$$('form').forEach(function(f){f.reset()});$$('[aria-pressed]:not(#bar button)').forEach(function(x){x.setAttribute('aria-pressed',false)});$$('.stars button').forEach(function(x){x.classList.remove('on')});go('landing')}
  if(d.ctab) ctab(d.ctab);
  if(d.sign){$('#signin').hidden=true}
  if(d.act==='signin') $('#signin').hidden=false;
  if(d.act==='email'){$('#emailForm').hidden=false;$('#email').focus()}
  if(d.act==='shut') b.closest('.veil').hidden=true;
  if(d.act==='open') $('#register').classList.add('sheet');
  if(d.act==='close') $('#register').classList.remove('sheet');
  if(d.act==='calendar'){
    var ics=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Thankses//Prototype//EN','BEGIN:VEVENT','UID:thx-ws-4082@thankses.com','DTSTAMP:20261205T000000Z',
      'DTSTART:20261214T043000Z','DTEND:20261214T073000Z','SUMMARY:Master Claude.ai\\, Claude Code & Claude Ship (Demo)','LOCATION:Indiranagar\\, BLR & Online','DESCRIPTION:With Jobin Selvanose. Language: Malayalam + English.','END:VEVENT','END:VCALENDAR'].join('\r\n');
    offer(new Blob([ics],{type:'text/calendar'}),'Thankses Workshop.ics');
    b.textContent='✓ Calendar file';b.className='btn done';
  }
  if(d.act==='share') share(b);
  if(b.closest('.stars')){var n=+d.star;$$('.stars button').forEach(function(x){x.classList.toggle('on',+x.dataset.star<=n)})}
  if(b.closest('.chips')) b.setAttribute('aria-pressed',b.getAttribute('aria-pressed')!=='true');
  if(b.closest('.tips')){$$('.tips button').forEach(function(x){x.setAttribute('aria-pressed',x===b)});$('#custom').hidden=!b.hasAttribute('data-custom')}
});
function sessionEnded(){return !!S.ended||Date.now()>END}
function paintCert(){
  var w=$('#certwrap'); if(!w) return;
  var em=(S.user&&S.user.email)||'rohan@studio.in', over=sessionEnded(), ok=!!S.feedback;
  w.classList.toggle('locked',!ok);
  $('#lockT').textContent=over?'Your feedback matters':'Certificate unlocks after the session';
  $('#lockP').textContent=over?'Thanks for joining! Share a quick appreciation for Jobin to unlock and download your certificate.':'We email your appreciation link automatically when the session ends. Your feedback is required to view and download your certificate.';
  $('#cAuto').className=over?'ok':'';
  $('#cAutoT').textContent=over?'Appreciation link emailed automatically to '+em:'Appreciation link goes to '+em+' automatically when the session ends';
  $('#cManual').className=S.linkSent?'ok':'';
  $('#cManualT').textContent=S.linkSent?'Link sent again on request ('+S.linkSent+'×)':'Need it again? Request the link yourself after the session';
  $('#cFb').className=ok?'ok':'';
  $('#cFbT').textContent=ok?'Feedback received. Certificate unlocked':'Feedback is compulsory to view or download your certificate';
  $('#cBtnFb').hidden=ok||!over; $('#cBtnLink').hidden=ok||!over; $('#cBtnDl').hidden=!ok; $('#cDemo').hidden=over||ok;
}
document.addEventListener('click',function(e){
  var b=e.target.closest('[data-act]'); if(!b) return; var a=b.dataset.act;
  if(a==='feedback') go('appreciate/feedback');
  if(a==='sendlink'){S.linkSent=(S.linkSent||0)+1;save();paintCert();toast('Appreciation link sent to '+((S.user&&S.user.email)||'rohan@studio.in'))}
  if(a==='endsession'){S.ended=true;save();paintCert();toast('Session ended · appreciation link emailed automatically')}
});
function toast(msg){
  var t=document.createElement('div');t.className='toast';t.setAttribute('role','status');t.textContent=msg;
  $('#app').appendChild(t);setTimeout(function(){t.remove()},3200);
}
var EVENT_URL='https://thankses.com/claude-workshop';
var EVENT_TEXT='Master Claude.ai, Claude Code & Claude Ship with Jobin Selvanose. Sat, 14 Dec, 10 AM – 1 PM. Indiranagar, BLR & Online. In Malayalam + English.';
(function(){
  var t=encodeURIComponent(EVENT_TEXT), u=encodeURIComponent(EVENT_URL), all=encodeURIComponent(EVENT_TEXT+' Register: '+EVENT_URL);
  var to={wa:'https://wa.me/?text='+all, li:'https://www.linkedin.com/feed/?shareActive=true&text='+all, x:'https://twitter.com/intent/tweet?text='+t+'&url='+u, fb:'https://www.facebook.com/sharer/sharer.php?u='+u};
  $$('[data-share]').forEach(function(a){a.href=to[a.dataset.share]});
})();
document.addEventListener('click',function(e){
  var f=e.target.closest('[data-fee]'); if(f){S.fee=+f.dataset.fee;save();paint()}
  if(e.target.closest('[data-act=copyev]')){
    var msg=EVENT_TEXT+' Register: '+EVENT_URL, no=function(){toast(EVENT_URL)};
    if(navigator.clipboard&&navigator.clipboard.writeText) navigator.clipboard.writeText(msg).then(function(){toast('Event details copied')},no); else no();
  }
});
/* paste the group invite link (https://chat.whatsapp.com/...) here */
var WA_GROUP='';
if(WA_GROUP) $$('[data-wagroup]').forEach(function(a){a.href=WA_GROUP});
document.addEventListener('click',function(e){
  if(!WA_GROUP&&e.target.closest('[data-wagroup]')){e.preventDefault();e.stopImmediatePropagation();toast('WhatsApp group link coming soon')}
},true);
function share(b){
  var url='https://thankses.com/pass/THX-WS-4082';
  function copy(){
    var ok=function(){toast('Pass link copied')}, no=function(){toast(url)};
    if(navigator.clipboard&&navigator.clipboard.writeText) navigator.clipboard.writeText(url).then(ok,no); else no();
  }
  if(navigator.share) navigator.share({title:'Entry pass',url:url}).catch(function(e){if(e.name!=='AbortError')copy()});
  else copy();
}
/* start the download, and for images also show it, in case the viewer blocks downloads */
function offer(blob,name,preview){
  var href=URL.createObjectURL(blob), a=document.createElement('a');a.href=href;a.download=name;
  document.body.appendChild(a);a.click();a.remove();
  if(!preview){toast('Calendar file ready');return}
  var v=document.createElement('div');v.className='veil';v.id='saved';
  v.innerHTML='<div class="dialog small"><b></b><img alt="Download preview"><a class="btn dark">Save image</a><span class="fine">If nothing saves, press and hold or right-click the image.</span><button type="button" class="text">Close</button></div>';
  v.querySelector('b').textContent=name.replace('.png','');
  v.querySelector('img').src=preview;
  var l=v.querySelector('a');l.href=preview;l.download=name;
  v.querySelector('button').onclick=function(){v.remove()};
  var old=$('#saved');if(old)old.remove();
  $('#app').appendChild(v);
}
var ctabNow=function(){return $('[data-ctab][aria-selected=true]').dataset.ctab};
function download(){
  var kind=ctabNow(), u=S.user||{name:'Rohan Kulkarni',email:'rohan@studio.in',phone:'+91 98765 43210'};
  var land=kind==='cert', W=land?1600:1080, H=land?1130:1440, dark=kind==='pass';
  var c=document.createElement('canvas');c.width=W;c.height=H;var g=c.getContext('2d');
  var ink=dark?'#FFFFFF':'#111114', mute=dark?'#A9A7AE':'#76767E';
  g.fillStyle=dark?'#121216':'#FDFCFA';g.fillRect(0,0,W,H);
  if(dark) [[W,0,'rgba(217,20,26,.42)'],[0,H,'rgba(0,102,214,.38)']].forEach(function(p){var gr=g.createRadialGradient(p[0],p[1],0,p[0],p[1],900);gr.addColorStop(0,p[2]);gr.addColorStop(1,'rgba(0,0,0,0)');g.fillStyle=gr;g.fillRect(0,0,W,H)});
  function text(t,x,y,size,weight,color,align,max,serif){
    g.font=(serif?'italic 400 ':weight+' ')+size+'px '+(serif?"'Instrument Serif', Georgia, serif":'Inter, system-ui, sans-serif');
    g.fillStyle=color;g.textAlign=align||'left';
    while(max&&g.measureText(t).width>max&&size>16){size-=2;g.font=g.font.replace(/\d+px/,size+'px')}
    g.fillText(t,x,y);
  }
  function rule(y){g.strokeStyle=dark?'rgba(255,255,255,.2)':'#E9E6E1';g.lineWidth=2;g.beginPath();g.moveTo(90,y);g.lineTo(W-90,y);g.stroke()}
  var title='Master Claude.ai, Claude Code & Claude Ship', when='Sat, 14 Dec · 10:00 AM – 1:00 PM IST';
  function strip(y){
    var x0=90, w=(W-180)/3;
    g.strokeStyle=dark?'rgba(255,255,255,.2)':'#E9E6E1';g.lineWidth=2;
    function ln(a,b2,c2,d2){g.beginPath();g.moveTo(a,b2);g.lineTo(c2,d2);g.stroke()}
    ln(x0,y,W-90,y);ln(x0,y+170,W-90,y+170);
    [['WHEN',['Sat, 14 Dec','10 AM – 1 PM']],['WHERE',['Indiranagar, BLR','& Online']],['LANGUAGE',['Malayalam','+ English']]].forEach(function(col,i){
      var x=x0+i*(land?(W-180)/3:w)+(i?28:0); if(i) ln(x-28,y,x-28,y+170);
      text(col[0],x,y+52,22,700,mute);
      col[1].forEach(function(t,j){text(t,x,y+100+j*40,31,600,ink,'left',w-44)});
    });
  }
  function rows(list,y){list.forEach(function(p){text(p[0],90,y,28,500,mute);text(p[1],W-90,y,30,600,ink,'right',620);rule(y+34);y+=94});return y}
  if(kind==='cert'){
    g.strokeStyle='#D9B36A';g.lineWidth=3;g.strokeRect(50,50,W-100,H-100);g.strokeRect(70,70,W-140,H-140);
    if(LOGOIMG.complete)g.drawImage(LOGOIMG,W/2-40,100,80,80);
    text('CERTIFICATE OF PARTICIPATION',W/2,250,34,700,'#D9141A','center');
    text('Presented to',W/2,370,30,400,mute,'center');
    text(u.name,W/2,520,120,400,ink,'center',W-260,true);
    text(title,W/2,660,40,700,ink,'center',W-240);
    text('with Jobin Selvanose · Malayalam + English',W/2,730,32,400,mute,'center');
    strip(790);
    text('Certificate ID: THX-CERT-4082 · Demo prototype, not a valid certificate',W/2,1020,24,600,'#D9141A','center',W-180);
  } else {
    if(LOGOIMG.complete)g.drawImage(LOGOIMG,90,84,60,60);text('Thankses',168,130,40,700,ink);
    text({pass:'ENTRY PASS · SEAT #42',receipt:'RECEIPT',join:'JOINING DETAILS'}[kind],W-90,128,24,700,dark?'#F3BE62':'#D9141A','right');
    text('Master',90,270,100,400,dark?'#FFFFFF':'#D9141A','left',null,true);
    text('Claude.ai, Claude Code',90,350,64,700,ink,'left',W-180);
    text('& Claude Ship',90,428,64,700,ink);
    text('with Jobin Selvanose',90,500,46,400,mute,'left',null,true);
    if(kind==='pass'){
      strip(560);
      rows([['Attendee',u.name],['Pass ID','THX-WS-4082']],810);
      g.fillStyle='#fff';g.fillRect(W/2-140,1075,280,280);
      $('[data-c=pass] svg.qr').querySelectorAll('rect').forEach(function(q){
        var k=240/36, a=function(n){return +q.getAttribute(n)};g.fillStyle=q.getAttribute('fill')||'#111114';
        g.fillRect(W/2-120+a('x')*k,1095+a('y')*k,a('width')*k,a('height')*k)});
    }
    if(kind==='receipt'){
      strip(560);
      var y=rows([['Billed to',u.name],['Email',u.email],['Phone',u.phone],['Item','Workshop seat'],['Reference','DEMO-4082']],810);
      text('Paid, incl. GST',90,y+40,40,600,ink);text('₹'+(S.paid||249),W-90,y+44,64,700,ink,'right');
    }
    if(kind==='join'){
      strip(560);
      rows([['Attendee',u.name],['Platform','Google Meet'],['Meet link','Not yet issued']],810);
      text('Your link will be emailed before the session.',90,1160,30,400,mute);
      text('Keep a laptop and stable internet ready.',90,1210,30,400,mute);
    }
    text('DEMO · Prototype, not a valid '+{pass:'entry pass',receipt:'receipt or tax invoice',join:'invitation'}[kind],W/2,H-45,24,600,mute,'center');
  }
  var name='Thankses '+{pass:'Entry Pass',receipt:'Receipt',join:'Joining Details',cert:'Certificate'}[kind]+'.png';
  c.toBlob(function(blob){offer(blob,name,c.toDataURL('image/png'))},'image/png');
}
document.addEventListener('click',function(e){
  if(!e.target.closest('[data-act=download]')) return;
  if(ctabNow()==='cert'&&!S.feedback){toast('Share your feedback to unlock your certificate');return}
  (document.fonts?document.fonts.ready:Promise.resolve()).then(download);
});
function submitted(e){
  if(e.target.id==='emailForm'){S.signed=$('#email').value.trim();e.target.hidden=true;$('#signin').hidden=true;save();paint()}
  if(e.target.id==='payForm'){
    if(S.user&&S.user.name===$('#name').value.trim()&&S.user.email===$('#mail').value.trim()&&S.user.phone===$('#phone').value.trim()){go('confirmation');return}
    S.user={name:$('#name').value.trim(),email:$('#mail').value.trim(),phone:$('#phone').value.trim()};S.paid=S.fee||DEFFEE;save();
    $('#payBtn').disabled=true;
    $('#paying').hidden=false;$('#payIcon').className='spin';$('#payIcon').textContent='';$('#payMsg').textContent='Confirming your ₹'+S.paid+' payment…';
    timers=[setTimeout(function(){$('#payIcon').className='tick';$('#payIcon').textContent='✓';$('#payMsg').textContent='Payment successful'},1300),
      setTimeout(function(){go('confirmation')},2400)];
  }
  if(e.target.id==='thanksForm'){
    var rated=$$('.stars button.on').length>0;
    if(FB&&!rated){toast('Please rate the session to unlock your certificate');return}
    var unlocked=rated&&(FB||S.user)&&!S.feedback;
    S.thanks++;if(rated&&(FB||S.user))S.feedback=true;save();paint();
    var s=$('#sendBtn');s.disabled=true;s.className='btn done';s.textContent=FB?'✓ Feedback sent. Unlocking certificate…':'✓ Thanks sent to Jobin!';burst(s);
    if(FB) timers=[setTimeout(function(){go('confirmation/certificate')},1600)]; else if(unlocked) toast('Certificate unlocked');
  }
}
document.addEventListener('submit',function(e){e.preventDefault();submitted(e)});
document.addEventListener('click',function(e){
  var btn=e.target.closest('[data-send]'); if(!btn||btn.disabled) return;
  var f=btn.closest('form'); if(f.reportValidity()) submitted({target:f});
});
document.addEventListener('keydown',function(e){
  if(e.key==='Enter'&&e.target.tagName==='INPUT'&&e.target.closest('form')){e.preventDefault();var x=e.target.closest('form').querySelector('[data-send]');if(x)x.click()}
});
function tick(){
  var d=Date.parse('2026-12-14T10:00:00+05:30')-Date.now(), p=function(n){return String(n).padStart(2,'0')};
  $('#countdown').textContent=d<=0?'Live now':d<=864e5?p(d/36e5|0)+':'+p(d/6e4%60|0)+':'+p(d/1e3%60|0)+' left':'Countdown opens 24h before';
}
tick();setInterval(tick,1000);
['popstate','hashchange'].forEach(function(n){addEventListener(n,function(){var h=location.hash.slice(1);if(h!==here){here=h;route()}})});
document.addEventListener('click',function(e){
  var a=e.target.closest('a[href^="#"]'); if(!a) return;
  e.preventDefault(); go(a.getAttribute('href').slice(1));
});
document.addEventListener('keydown',function(e){if(e.key==='Escape'){$$('#signin').forEach(function(v){v.hidden=true});$('#register').classList.remove('sheet')}});
/* ---------- hosting feature (added) ---------- */
KEYS.push('host','admin','event');
var _fresh=fresh;
fresh=function(){var o=_fresh();o.hosts=[{id:'h0',name:'Jobin Selvanose',role:'AI Expert Engineer',email:'jobin@thankses.com',phone:'+91 90000 00001',by:'Admin'},{id:'h1',name:'Meera Nair',role:'Product Designer',email:'meera@studio.in',phone:'+91 90000 00002',by:'Self'}];o.workshops=[{id:'w0',hostId:'h0',title:'Master Claude.ai, Claude Code & Claude Ship',date:'2026-12-14',from:'10:00',to:'13:00',mode:'Hybrid',venue:'Indiranagar, BLR',lang:'Malayalam + English',seats:100,price:249,early:199,status:'published',by:'Admin'}];o.hostMe=null;return o};
if(!S.hosts){var _d=fresh();S.hosts=_d.hosts;S.workshops=_d.workshops;S.hostMe=null}
var H={mode:'host',step:1,hid:'',isNew:false,host:{},ws:{}}, AT='hosts';
var esc=function(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})};
var hostOf=function(id){return S.hosts.filter(function(h){return h.id===id})[0]};
var wsOf=function(id){return S.workshops.filter(function(w){return w.id===id})[0]};
function fmtT(t){var a=t.split(':'),h=+a[0];return (h%12||12)+(a[1]==='00'?'':':'+a[1])+' '+(h<12?'AM':'PM')}
function fmtD(d){var x=new Date(d+'T00:00:00');return ['Sun','Mon','Tue','Wed','Thu','Fri','Sat'][x.getDay()]+', '+x.getDate()+' '+['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][x.getMonth()]}
function whereOf(w){return w.mode==='Online'?'Online · Google Meet':w.venue+(w.mode==='Hybrid'?' & Online':'')}
function fld(l,k,v,t,ph){return '<label class="field"><span>'+l+'</span><input data-h="'+k+'" type="'+(t||'text')+'" value="'+esc(v)+'" placeholder="'+(ph||'')+'"></label>'}
function chipsH(list,cur,att){return '<div class="hc">'+list.map(function(x){return '<button type="button" '+att+'="'+x[0]+'" aria-pressed="'+(cur===x[0])+'">'+x[1]+'</button>'}).join('')+'</div>'}
function hostFields(h){return '<div class="hfld">'+fld('Full name','host.name',h.name,'text','Meera Nair')+fld('Headline','host.role',h.role,'text','Product Designer')+'<div class="hgrid">'+fld('Email','host.email',h.email,'email','meera@studio.in')+fld('Phone','host.phone',h.phone,'tel','+91 98765 43210')+'</div>'+fld('LinkedIn (optional)','host.linkedin',h.linkedin,'text','linkedin.com/in/…')+'</div>'}
function hostInit(p){
  H.mode=p[1]==='admin'?'admin':'host'; H.step=1; H.hid=''; H.isNew=false;
  H.ws={mode:'In person',lang:'English',seats:50};
  if(H.mode==='admin'){H.host={}; if(p[2]==='new')H.isNew=true; else if(p[2]&&hostOf(p[2]))H.hid=p[2]}
  else{H.host=S.hostMe?Object.assign({},hostOf(S.hostMe)):{}; H.isNew=!S.hostMe}
  $('#hDone')&&$('#hDone').remove(); hCard();
}
function hCard(){
  var a=H.mode==='admin',h=H.host,w=H.ws,s=H.step,b='',T=['Host details','Workshop details','Review & publish'];
  if(s===1){
    if(a) b='<p class="fine">Select the host this workshop is for, or add a new one.</p>'+chipsH(S.hosts.map(function(x){return [x.id,esc(x.name)]}).concat([['new','+ Add new host']]),H.isNew?'new':H.hid,'data-hp')+(H.isNew?hostFields(h):'');
    else b='<p class="fine">'+(S.hostMe?'You’re registered as a host. Update your profile if needed.':'Register as a host. It takes a minute and is free.')+'</p>'+hostFields(h);
  }
  if(s===2) b='<div class="hfld">'+fld('Workshop title','ws.title',w.title,'text','Master Claude for your first job')+'<label class="field"><span>Description (optional)</span><textarea data-h="ws.desc" maxlength="240" placeholder="What attendees will learn">'+esc(w.desc)+'</textarea></label><div class="hgrid">'+fld('Date','ws.date',w.date,'date')+fld('Seats','ws.seats',w.seats,'number','50')+'</div><div class="hgrid">'+fld('Starts','ws.from',w.from,'time')+fld('Ends','ws.to',w.to,'time')+'</div>'+chipsH([['In person','In person'],['Online','Online'],['Hybrid','Hybrid']],w.mode,'data-wm')+(w.mode!=='Online'?fld('Venue','ws.venue',w.venue,'text','Indiranagar, Bengaluru'):'')+fld('Language','ws.lang',w.lang,'text','English')+'<div class="hgrid">'+fld('Standard price (₹)','ws.price',w.price,'number','249')+fld('Early bird (₹, optional)','ws.early',w.early,'number','199')+'</div></div>';
  if(s===4){
    var hn=a&&!H.isNew?(hostOf(H.hid)||{}).name:h.name;
    b=[['Host',hn],['Workshop',w.title],['When',fmtD(w.date)+' · '+fmtT(w.from)+' – '+fmtT(w.to)],['Where',whereOf(w)],['Language',w.lang],['Seats',w.seats],['Price','₹'+w.price+(w.early?' · early bird ₹'+w.early:'')],['Published by',a?'Admin':'Host']].map(function(r){return '<div class="item"><span>'+r[0]+'</span><b>'+esc(r[1])+'</b></div>'}).join('')+'<p class="fine">Publishing makes this workshop live on its own page (demo).</p>';
  }
  $('#hCard').innerHTML='<div class="head"><div><span class="over">'+(a?'Hosting as admin':'Host registration')+' · '+s+'/4</span><h2 style="margin-top:6px;font-size:20px">'+T[s-1]+'</h2></div></div>'
    +'<div class="tabs" role="tablist">'+T.map(function(x,i){return '<button type="button" role="tab" aria-selected="'+(s===i+1)+'" data-hs="'+(i+1)+'">'+x.split(' ')[0]+'</button>'}).join('')+'</div>'
    +b+'<button type="button" class="btn red" data-hn="'+(s<4?'next':'publish')+'">'+(s<4?'Continue':'Publish workshop')+'</button>'+(s>1?'<button type="button" class="text" data-hn="back" style="align-self:center">Back</button>':'');
}
function hValid(){
  var h=H.host,w=H.ws;
  if(H.step===1){
    if(H.mode==='admin'&&!H.isNew&&!H.hid)return 'Select a host or add a new one';
    if(H.mode==='host'||H.isNew){if(!h.name||!h.email||!h.phone)return 'Add the host’s name, email and phone';if(!/^\S+@\S+\.\S+$/.test(h.email))return 'Enter a valid email'}
  }
  if(H.step===2){
    if(!w.title||!w.date||!w.from||!w.to)return 'Add the title, date and timings';
    if(w.to<=w.from)return 'End time must be after the start';
    if(w.mode!=='Online'&&!w.venue)return 'Add the venue';
    if(!(+w.price>0))return 'Add the ticket price';
    if(w.early&&+w.early>=+w.price)return 'Early bird must be lower than standard';
  }
  return '';
}
function hPublish(){
  var h=H.host,hid=H.hid,a=H.mode==='admin';
  if(!a&&S.hostMe){hid=S.hostMe;Object.assign(hostOf(hid),{name:h.name,role:h.role||'Workshop Host',email:h.email,phone:h.phone,linkedin:h.linkedin||''})}
  else if(!a||H.isNew){hid='h'+Date.now();S.hosts.push({id:hid,name:h.name,role:h.role||'Workshop Host',email:h.email,phone:h.phone,linkedin:h.linkedin||'',by:a?'Admin':'Self'});if(!a)S.hostMe=hid}
  var w=Object.assign({},H.ws,{id:'w'+Date.now(),hostId:hid,status:'published',by:a?'Admin':'Host'});
  S.workshops.push(w);save();
  var v=document.createElement('div');v.className='veil';v.id='hDone';
  v.innerHTML='<div class="dialog small"><span class="tick"><svg width="26" height="26" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg></span><b>Workshop published</b><span class="fine">'+esc(w.title)+' is now live.<br>thankses.com/w/'+esc(w.title.toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'').slice(0,40))+'</span><a class="btn dark" href="#event/'+w.id+'">View workshop page</a><a class="text" href="#'+(a?'admin':'host')+'">'+(a?'Back to admin':'Done')+'</a></div>';
  $('#app').appendChild(v);
}
function adminPaint(){
  var hs=S.hosts,ws=S.workshops,live=ws.filter(function(w){return w.status==='published'}).length,rows;
  if(AT==='hosts') rows=hs.map(function(h){var n=ws.filter(function(w){return w.hostId===h.id}).length;return '<div class="item"><div class="who2"><b>'+esc(h.name)+'</b><span>'+esc(h.role)+' · '+n+' workshop'+(n===1?'':'s')+' · '+h.by+'</span></div><div class="end"><a class="text" href="#host/admin/'+h.id+'">Host →</a></div></div>'}).join('');
  else rows=ws.map(function(w){var h=hostOf(w.hostId)||{name:'Host'},on=w.status==='published';return '<div class="item"><div class="who2"><b>'+esc(w.title)+'</b><span>'+esc(h.name)+' · '+fmtD(w.date)+' · by '+w.by+'</span></div><div class="end"><i class="pill'+(on?' on':'')+'">'+(on?'Live':'Draft')+'</i><a class="text" href="'+(w.id==='w0'?'#landing':'#event/'+w.id)+'">View</a><button type="button" class="text" data-ha="toggle" data-id="'+w.id+'">'+(on?'Unpublish':'Publish')+'</button></div></div>'}).join('');
  $('#aMain').innerHTML='<div class="info"><div class="badge"><span class="over">Admin console</span></div><h1 class="hero"><em>Host</em><span>for any host,</span><span>in minutes</span></h1><dl class="facts"><div><dt>Hosts</dt><dd>'+hs.length+'</dd></div><div><dt>Live</dt><dd>'+live+'</dd></div><div><dt>Drafts</dt><dd>'+(ws.length-live)+'</dd></div></dl><div class="row"><a class="btn red" href="#host/admin">Host a workshop</a><a class="text" href="#host/admin/new">Add a new host</a></div></div>'
   +'<div class="vault"><div class="tabs" role="tablist"><button type="button" role="tab" aria-selected="'+(AT==='hosts')+'" data-at="hosts">Hosts</button><button type="button" role="tab" aria-selected="'+(AT==='workshops')+'" data-at="workshops">Workshops</button></div><div class="view">'+rows+'</div></div>';
}
function eventPaint(id){
  var w=wsOf(id),m=$('#eMain');
  if(!w){m.innerHTML='<div class="info"><h1 class="hero"><em>Not found</em></h1><a class="text" href="#admin">Back to admin</a></div>';return}
  var h=hostOf(w.hostId)||{name:'Host',role:'Workshop Host'},ws=w.title.split(' '),first=ws.shift(),on=w.status==='published';
  var ini=h.name.split(/\s+/).map(function(x){return x[0]}).slice(0,2).join('').toUpperCase();
  m.innerHTML='<div class="info"><div class="badge"><span class="over">'+(on?'Live workshop':'Draft · not public')+'</span></div><h1 class="hero"><em>'+esc(first)+'</em><span>'+esc(ws.join(' '))+'</span><small>with <b>'+esc(h.name)+'</b></small></h1>'
   +'<dl class="facts where"><div><dt>When</dt><dd>'+fmtD(w.date)+'<br>'+fmtT(w.from)+' – '+fmtT(w.to)+'</dd></div><div><dt>Where</dt><dd>'+esc(whereOf(w))+'</dd></div><div><dt>Language</dt><dd>'+esc(w.lang)+'</dd></div></dl>'
   +(w.desc?'<p class="fine" style="text-align:left">'+esc(w.desc)+'</p>':'')
   +'<div class="row buy"><button type="button" class="btn red" data-ha="reg">Register · ₹'+(w.early||w.price)+'</button></div></div>'
   +'<div class="stage"><div class="portrait">'+(h.id==='h0'?'<img alt="" src="'+FACE+'">':'<div class="ini">'+esc(ini)+'</div>')+'</div><div class="under"><div><b>'+esc(h.name)+'</b><span>'+esc(h.role)+' · Workshop Host</span></div></div></div>';
}
var _route=route;
route=function(){
  _route();var p=here.split('/'),d=$('#hDone');if(d)d.remove();
  if(current==='host')hostInit(p);
  if(current==='admin')adminPaint();
  if(current==='event')eventPaint(p[1]);
};
document.addEventListener('input',function(e){
  var k=e.target.dataset&&e.target.dataset.h;if(!k)return;var p=k.split('.');H[p[0]][p[1]]=e.target.value;
});
document.addEventListener('click',function(e){
  var b=e.target.closest('[data-hn],[data-hs],[data-hp],[data-wm],[data-at],[data-ha]');if(!b)return;var d=b.dataset;
  if(d.hs&&+d.hs<H.step){H.step=+d.hs;hCard()}
  if(d.hp){if(d.hp==='new'){H.isNew=true;H.hid=''}else{H.isNew=false;H.hid=d.hp}hCard()}
  if(d.wm){H.ws.mode=d.wm;hCard()}
  if(d.hn==='back'){H.step--;hCard()}
  if(d.hn==='next'){var m=hValid();if(m){toast(m);return}H.step++;hCard()}
  if(d.hn==='publish'){var m2=hValid();if(m2){toast(m2);return}hPublish()}
  if(d.at){AT=d.at;adminPaint()}
  if(d.ha==='toggle'){var w=wsOf(d.id);w.status=w.status==='published'?'draft':'published';save();adminPaint()}
  if(d.ha==='reg')toast('Demo: registration uses the same checkout as the main workshop');
});
/* ---------- hosting v2: preview, location map, linked interfaces (added) ---------- */
var CW=function(){return wsOf(S.cur)||wsOf('w0')};
var IDS=['landing','register','confirmation','appreciate'],ORIG={},APPLIED='w0',O_ET=EVENT_TEXT,O_EU=EVENT_URL,O_END=END,O_DF=DEFFEE;
IDS.forEach(function(k){ORIG[k]=document.getElementById(k).innerHTML});
var MON=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
var mapUrl=function(w){return w.mapLink||'https://www.google.com/maps/search/?api=1&query='+encodeURIComponent(w.venue||'')};
var slugOf=function(s){return s.toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'').slice(0,40)};
function pairs(w,q,pl){
  var h=hostOf(w.hostId)||{name:'Host',role:'Workshop Host'},f=h.name.split(' ')[0],x=new Date((w.ebEnds||w.date)+'T00:00:00'),y=new Date(w.date+'T00:00:00'),
      E=fmtD(w.ebEnds||w.date),ven=w.mode==='Online'?'Online':(w.venue||''),A=pl?'&':'&amp;';
  var P=[['Master Claude.ai, Claude Code '+A+' Claude Ship',w.title],['Jobin Selvanose',h.name],['jobinselvanose',h.name.toLowerCase().replace(/[^a-z]/g,'')],['Jobin’s',f+'’s'],['Jobin',f],['AI Expert Engineer',h.role],
   ['10:00 AM – 1:00 PM IST',fmtT(w.from)+' – '+fmtT(w.to)+' IST'],['14 Dec 2026',y.getDate()+' '+MON[y.getMonth()]+' '+y.getFullYear()],['Sat, 14 Dec',fmtD(w.date)],['10 AM – 1 PM',fmtT(w.from)+' – '+fmtT(w.to)],['10:00 AM IST',fmtT(w.from)+' IST'],[' · 10 AM',' · '+fmtT(w.from)],
   ['THU, 10 DEC',E.toUpperCase()],['Thu, 10 Dec',E],['Indiranagar, BLR '+A+' Online',whereOf(w)],['Indiranagar, BLR',ven],['Malayalam + English',w.lang],['A combination of Malayalam and English.','Taught in '+w.lang+'.'],
   ['A Claude account if you want to try things live.',''],['Claude accounts','Accounts'],['₹249','₹'+w.price],['₹199','₹'+w.early]];
  if(!pl)P.unshift(['https://www.google.com/maps/search/?api=1&amp;query=Indiranagar%2C+Bengaluru',mapUrl(w)]);
  return P.map(function(p){return [p[0],q(p[1])]});
}
var plainRep=function(s,w){return pairs(w,function(v){return v},1).reduce(function(a,p){return a.split(p[0]).join(p[1])},String(s))};
function tidy(s,w,h){
  var qa=function(x){return s.querySelectorAll(x)};
  qa('.why,.perks,.foot p,[data-sec=cover],[data-jump=cover]').forEach(function(e){e.remove()});
  qa('.badge .over').forEach(function(e){e.textContent='Workshop · With Certificate'});
  qa('details').forEach(function(d){var m=d.querySelector('summary');if(m&&/code/i.test(m.textContent))d.remove()});
  qa('li').forEach(function(l){var m=l.querySelector('h3');if(m&&m.textContent==='Tools and access')l.remove()});
  var tp=(w.topics||'').split('\n').map(function(x){return x.trim()}).filter(Boolean);
  qa('[data-sec=sessions]').forEach(function(b){
    b.lastElementChild.innerHTML=(w.desc?'<section><h3>About this workshop</h3>'+esc(w.desc)+'</section>':'')+tp.map(function(x,i){return '<section><h3>'+(i+1)+'. '+esc(x)+'</h3></section>'}).join('');
    if(w.mode!=='Online'&&w.venue) b.insertAdjacentHTML('afterend','<div class="block panel" data-sec="place"><h2>Location</h2><div><iframe class="map" title="Location map" loading="lazy" referrerpolicy="no-referrer-when-downgrade" src="https://www.google.com/maps?q='+encodeURIComponent(w.venue)+'&output=embed"></iframe><p class="note"><a class="tc" href="'+esc(mapUrl(w))+'" target="_blank" rel="noopener noreferrer">Open in Google Maps</a> · '+esc(w.venue)+'</p></div></div>');
  });
  qa('[data-jump=faq]').forEach(function(b){if(w.mode!=='Online'&&w.venue)b.insertAdjacentHTML('beforebegin','<button data-jump="place">Location</button>')});
  qa('.facts .place').forEach(function(e,i){if((w.mode==='In person'&&i===1)||(w.mode==='Online'&&i===0))e.remove()});
  if(h.id!=='h0'){var ini=h.name.split(/\s+/).map(function(x){return x[0]}).slice(0,2).join('').toUpperCase();qa('[data-face]').forEach(function(i){var d=document.createElement('div');d.className='ini';d.textContent=ini;i.replaceWith(d)})}
}
function applyWs(){
  var w=CW(),h=hostOf(w.hostId)||{name:'Host',role:'Workshop Host'},old=isOrig(w);
  IDS.forEach(function(k){
    var html=ORIG[k];
    if(!old){
      var ws=w.title.split(' '),fw=ws.shift();
      html=html.replace(/<h1 class="hero">[\s\S]*?<\/h1>/,'<h1 class="hero"><em>'+esc(fw)+'</em><span>'+esc(ws.join(' '))+'</span><small>with <b>'+esc(h.name)+'</b><span class="exp">'+expLine(h)+'</span></small></h1>');
      pairs(w,esc).forEach(function(p){html=html.split(p[0]).join(p[1])});
    }
    var s=document.getElementById(k);s.innerHTML=html;if(!old)tidy(s,w,h);
  });
  APPLIED=sig(w);
  if(old){EVENT_TEXT=O_ET;EVENT_URL=O_EU;END=O_END;DEFFEE=O_DF;return}
  EVENT_URL='https://thankses.com/w/'+slugOf(w.title);
  EVENT_TEXT=w.title+' with '+h.name+'. '+fmtD(w.date)+', '+fmtT(w.from)+' – '+fmtT(w.to)+'. '+whereOf(w)+'. In '+w.lang+'.';
  END=Date.parse(w.date+'T'+w.to+':00+05:30');DEFFEE=Date.now()<Date.parse((w.ebEnds||w.date)+'T23:59:59+05:30')?199:249;
  var t=encodeURIComponent(EVENT_TEXT),u=encodeURIComponent(EVENT_URL),all=encodeURIComponent(EVENT_TEXT+' Register: '+EVENT_URL);
  var to={wa:'https://wa.me/?text='+all,li:'https://www.linkedin.com/feed/?shareActive=true&text='+all,x:'https://twitter.com/intent/tweet?text='+t+'&url='+u,fb:'https://www.facebook.com/sharer/sharer.php?u='+u};
  $$('[data-share]').forEach(function(a){a.href=to[a.dataset.share]});
}
function fixPx(){
  var w=CW();if(isOrig(w))return;
  var P=function(n){return '₹'+(n===199?w.early:w.price)},sel=S.fee||DEFFEE,paid=S.paid||sel,f=(hostOf(w.hostId)||{name:'Host'}).name.split(' ')[0];
  $$('[data-amt]').forEach(function(e){e.textContent=P(e.dataset.amt==='paid'?paid:sel)});
  $$('[data-price]').forEach(function(e){e.innerHTML=sel===199?'<s>₹'+w.price+'</s><span>₹'+w.early+'</span>':'<span>₹'+w.price+'</span>'});
  if(!S.user)$('#payBtn').textContent='Pay '+P(sel)+' via Razorpay';
  var h2=$('#thanksForm h2'),lp=$('#lockP');if(h2)h2.textContent=h2.textContent.replace('Jobin',f);if(lp)lp.textContent=lp.textContent.replace('Jobin',f);
}
var _paint=paint;paint=function(){_paint();fixPx()};
var _offer=offer;offer=function(b,n,p){
  var w=CW();if(isOrig(w)||!/calendar/.test(b.type))return _offer(b,n,p);
  b.text().then(function(x){var z=function(d){return d.toISOString().replace(/[-:]|\.\d+/g,'')},c=function(s){return s.replace(/,/g,'\\,')};
    x=x.replace(/DTSTART:.*/,'DTSTART:'+z(new Date(w.date+'T'+w.from+':00+05:30'))).replace(/DTEND:.*/,'DTEND:'+z(new Date(w.date+'T'+w.to+':00+05:30'))).replace(/SUMMARY:.*/,'SUMMARY:'+c(w.title)+' (Demo)').replace(/LOCATION:.*/,'LOCATION:'+c(whereOf(w))).replace(/DESCRIPTION:.*/,'DESCRIPTION:With '+(hostOf(w.hostId)||{name:'Host'}).name+'. Language: '+w.lang+'.');
    _offer(new Blob([x],{type:b.type}),n,p)});
};
var _ft=CanvasRenderingContext2D.prototype.fillText;
CanvasRenderingContext2D.prototype.fillText=function(t,x,y,m){
  var w=CW();if(!isOrig(w)){var ws=w.title.split(' '),ex={'Master':ws[0],'Claude.ai, Claude Code':ws.slice(1).join(' '),'& Claude Ship':'','& Online':w.mode==='In person'?'':'& Online'};t=(t in ex)?ex[t]:plainRep(t,w)}
  return _ft.call(this,t,x,y,m);
};
/* wizard v2 */
hostInit=function(p){
  var d=$('#hDone');d&&d.remove();
  H.step=1;H.wid='';H.hid='';H.isNew=false;H.mode=p[1]==='admin'?'admin':'host';H.ws={mode:'In person',lang:'English',seats:50};H.host={};
  if(p[1]==='edit'&&wsOf(p[2])){var w=wsOf(p[2]);H.wid=w.id;H.ws=Object.assign({},w);H.hid=w.hostId;H.mode=w.by==='Admin'?'admin':'host';H.host=Object.assign({},hostOf(w.hostId));H.step=2}
  else if(H.mode==='admin'){if(p[2]==='new')H.isNew=true;else if(p[2]&&hostOf(p[2]))H.hid=p[2]}
  else{H.host=S.hostMe?Object.assign({},hostOf(S.hostMe)):{};H.isNew=!S.hostMe}
  hCard();
};
hCard=function(){
  var a=H.mode==='admin',h=H.host,w=H.ws,s=H.step,b='',T=['Host details','Workshop details','Content','Preview & publish'];
  if(s===1){
    if(a) b='<p class="fine">Select the host this workshop is for, or add a new one.</p>'+chipsH(S.hosts.map(function(x){return [x.id,esc(x.name)]}).concat([['new','+ Add new host']]),H.isNew?'new':H.hid,'data-hp')+(H.isNew?hostFields(h):'');
    else b='<p class="fine">'+(S.hostMe?'You’re registered as a host. Update your profile if needed.':'Register as a host. It takes a minute and is free.')+'</p>'+hostFields(h);
  }
  if(s===2) b='<div class="hfld">'+fld('Workshop title','ws.title',w.title,'text','Master Excel for your first job')+'<label class="field"><span>Description</span><textarea data-h="ws.desc" maxlength="240" placeholder="What attendees will learn">'+esc(w.desc)+'</textarea></label><label class="field"><span>What you’ll cover (one per line)</span><textarea data-h="ws.topics" maxlength="300" placeholder="Pivot tables&#10;Formulas that save time">'+esc(w.topics)+'</textarea></label><div class="hgrid">'+fld('Date','ws.date',w.date,'date')+fld('Seats','ws.seats',w.seats,'number','50')+'</div><div class="hgrid">'+fld('Starts','ws.from',w.from,'time')+fld('Ends','ws.to',w.to,'time')+'</div>'+chipsH([['In person','In person'],['Online','Online'],['Hybrid','Hybrid']],w.mode,'data-wm')+(w.mode!=='Online'?fld('Venue (shown on the map)','ws.venue',w.venue,'text','Indiranagar, Bengaluru')+fld('Map link (optional)','ws.mapLink',w.mapLink,'url','https://maps.app.goo.gl/…'):'')+fld('Language','ws.lang',w.lang,'text','English')+'<div class="hgrid">'+fld('Standard price (₹)','ws.price',w.price,'number','249')+fld('Early bird (₹)','ws.early',w.early,'number','199')+'</div>'+fld('Early bird ends','ws.ebEnds',w.ebEnds,'date')+'</div>';
  if(s===3) b=contentStep(w);
  if(s===4){
    var hn=a&&!H.isNew?(hostOf(H.hid)||{}).name:h.name,mp=w.mode!=='Online'&&w.venue;
    b=[['Host',hn],['Workshop',w.title],['When',fmtD(w.date)+' · '+fmtT(w.from)+' – '+fmtT(w.to)],['Where',whereOf(w)],['Language',w.lang],['Seats',w.seats],['Price','₹'+w.price+' · early bird ₹'+w.early+' till '+fmtD(w.ebEnds)],['Published by',a?'Admin':'Host']].map(function(r){return '<div class="item"><span>'+r[0]+'</span><b>'+esc(r[1])+'</b></div>'}).join('')
     +(mp?'<iframe class="map" title="Location map" loading="lazy" src="https://www.google.com/maps?q='+encodeURIComponent(w.venue)+'&output=embed"></iframe><a class="text" style="align-self:flex-start" href="'+esc(mapUrl(w))+'" target="_blank" rel="noopener noreferrer">Open map link</a>':'')
     +'<p class="fine">Open the full preview to see it on the same pages as every workshop: landing, register, pass and appreciation.</p>';
  }
  $('#hCard').innerHTML='<div class="head"><div><span class="over">'+(a?'Hosting as admin':'Host registration')+' · '+s+'/4</span><h2 style="margin-top:6px;font-size:20px">'+T[s-1]+'</h2></div></div>'
    +'<div class="tabs" role="tablist">'+T.map(function(x,i){return '<button type="button" role="tab" aria-selected="'+(s===i+1)+'" data-hs="'+(i+1)+'">'+x.split(' ')[0]+'</button>'}).join('')+'</div>'+b
    +(s<4?'<button type="button" class="btn red" data-hn="next">Continue</button>':'<button type="button" class="btn dark" data-hn="preview">Preview page</button><button type="button" class="btn red" data-hn="publish">Publish workshop</button>')
    +(s>1?'<button type="button" class="text" data-hn="back" style="align-self:center">Back</button>':'');
};
hValid=function(){
  var h=H.host,w=H.ws;
  if(H.step===1){
    if(H.mode==='admin'&&!H.isNew&&!H.hid)return 'Select a host or add a new one';
    if(H.mode==='host'||H.isNew){if(!h.name||!h.email||!h.phone)return 'Add the host’s name, email and phone';if(!/^\S+@\S+\.\S+$/.test(h.email))return 'Enter a valid email'}
  }
  if(H.step>=2){
    if(!w.title||!w.date||!w.from||!w.to)return 'Add the title, date and timings';
    if(w.to<=w.from)return 'End time must be after the start';
    if(w.mode!=='Online'&&!w.venue)return 'Add the venue';
    if(w.mapLink&&!/^https?:\/\//.test(w.mapLink))return 'Map link must start with https://';
    if(!(+w.price>0)||!(+w.early>0))return 'Add the standard and early bird prices';
    if(+w.early>=+w.price)return 'Early bird must be lower than standard';
    if(!w.ebEnds||w.ebEnds>w.date)return 'Early bird must end on or before the workshop date';
  }
  return '';
};
function hSave(st){
  var h=H.host,a=H.mode==='admin',row={name:h.name,role:h.role||'Workshop Host',email:h.email,phone:h.phone,linkedin:h.linkedin||''},id;
  if(!a){var o=hostOf(S.hostMe||H.hid);if(o)Object.assign(o,row);else{o=Object.assign({id:'h'+Date.now(),by:'Self'},row);S.hosts.push(o)}H.hid=S.hostMe=o.id}
  else if(H.isNew){id='h'+Date.now();S.hosts.push(Object.assign({id:id,by:'Admin'},row));H.hid=id;H.isNew=false}
  var d=Object.assign({},H.ws,{hostId:H.hid,status:st,by:a?'Admin':'Host'}),w=H.wid&&wsOf(H.wid);
  if(w)Object.assign(w,d);else{w=Object.assign(d,{id:'w'+Date.now()});S.workshops.push(w);H.wid=w.id}
  save();return w;
}
function showDone(w){
  var a=H.mode==='admin',v=document.createElement('div');v.className='veil';v.id='hDone';
  v.innerHTML='<div class="dialog small"><span class="tick"><svg width="26" height="26" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg></span><b>Workshop published</b><span class="fine">'+esc(w.title)+' is now live.<br>thankses.com/w/'+slugOf(w.title)+'</span><a class="btn dark" href="#event/'+w.id+'">View workshop page</a><a class="text" href="#'+(a?'admin':'host')+'">'+(a?'Back to admin':'Done')+'</a></div>';
  $('#app').appendChild(v);
}
hPublish=function(){showDone(hSave('published'))};
var pvShow=function(){$('#pvBar').hidden=!(CW().status==='draft'&&IDS.indexOf(current)>-1)};
var _ap=adminPaint;adminPaint=function(){
  _ap();
  $$('#aMain .end').forEach(function(e){var t=e.querySelector('[data-ha=toggle]');if(!t)return;var id=t.dataset.id;e.querySelector('a.text').href='#event/'+id;t.insertAdjacentHTML('beforebegin','<a class="text" href="#host/edit/'+id+'">Edit</a>')});
};
var _r2=route;route=function(){
  var q=here.split('/');
  if(q[0]==='event'&&q[1]){S.cur=q[1];save();here='landing';try{history.replaceState(null,'','#landing')}catch(e){}}
  if(sig(CW())!==APPLIED)applyWs();
  _r2();pvShow();
};
document.addEventListener('click',function(e){
  var b=e.target.closest('[data-hn]');if(!b)return;var d=b.dataset.hn;
  if(d==='preview'){var m=hValid();if(m){toast(m);return}go('event/'+hSave(H.wid&&wsOf(H.wid)?wsOf(H.wid).status:'draft').id)}
  if(d==='pvedit')go('host/edit/'+S.cur);
  if(d==='pvpub'){var w=CW();w.status='published';save();pvShow();showDone(w)}
});
/* ---------- manage v3: meeting link, edit anytime, cancel + notify (added) ---------- */
var isOrig=function(w){return w.id==='w0'&&!w.edited},sig=function(w){return JSON.stringify([w,hostOf(w.hostId)])};APPLIED='';
var platOf=function(w){return /zoom\./.test(w.meetLink||'')?'Zoom':'Google Meet'};
whereOf=function(w){return w.mode==='Online'?'Online · '+platOf(w):(w.venue||'')+(w.mode==='Hybrid'?' & Online':'')};
var W0DEF={desc:'Learn Claude.ai, Claude Code and Claude Ship in one morning. For college students from any stream.',topics:'Claude: prompts with context, your own files, checking answers\nClaude Code: project setup, planning, reviewing and testing\nClaude Ship: Code Review, PR Steward, approval policies',venue:'Indiranagar, BLR',ebEnds:'2026-12-10',mode:'Hybrid',lang:'Malayalam + English',seats:100,price:249,early:199,from:'10:00',to:'13:00',date:'2026-12-14'};
var _pairs=pairs;pairs=function(w,q,pl){var P=_pairs(w,q,pl);if(platOf(w)==='Zoom')P.push(['Google Meet',q('Zoom')],['https://meet.google.com/',q('https://zoom.us/')]);return P};
var _td=tidy;tidy=function(s,w,h){
  _td(s,w,h);var j=s.querySelector('[data-c=join]');if(!j)return;var bt=j.querySelector('button.btn');
  if(w.mode==='In person'){j.querySelector('.over').textContent='In person';j.querySelector('h2').textContent=w.venue||'Venue';j.querySelector('.fine').innerHTML='Show your pass at the entrance.';bt.outerHTML='<a class="btn dark" href="'+esc(mapUrl(w))+'" target="_blank" rel="noopener noreferrer">Get directions</a>'}
  else if(w.meetLink){j.querySelector('.fine').innerHTML='Your joining link is below and is also emailed before the session.';bt.outerHTML='<a class="btn dark" href="'+esc(w.meetLink)+'" target="_blank" rel="noopener noreferrer">Join on '+platOf(w)+'</a>'}
};
var _hi=hostInit;hostInit=function(p){_hi(p);if(p[1]==='edit'&&H.wid==='w0'){H.ws=Object.assign({},W0DEF,H.ws);hCard()}};
var _hc=hCard;hCard=function(){
  _hc();var w=H.ws,old=H.wid&&wsOf(H.wid),c=$('#hCard');
  if(H.step===2){var m=c.querySelector('[data-wm]');if(m&&w.mode!=='In person')m.parentNode.insertAdjacentHTML('afterend',fld('Meeting link · Google Meet or Zoom','ws.meetLink',w.meetLink,'url','https://meet.google.com/… or https://zoom.us/j/…'))}
  if(H.step===4){
    if(w.mode!=='In person'&&w.meetLink){var it=c.querySelectorAll('.item');it[it.length-1].insertAdjacentHTML('afterend','<div class="item"><span>Join link</span><b>'+platOf(w)+'</b></div>')}
    var pb=c.querySelector('[data-hn=publish]');if(pb&&old&&old.status==='published')pb.textContent='Save changes';
  }
  if(H.step===1&&H.mode==='host'&&S.hostMe){
    var l=S.workshops.filter(function(x){return x.hostId===S.hostMe});
    if(l.length)c.querySelector('.tabs').insertAdjacentHTML('afterend','<div><span class="over">Your workshops</span>'+l.map(wRow).join('')+'</div>');
  }
};
var _hv=hValid;hValid=function(){var m=_hv(),w=H.ws;if(m)return m;if(H.step>=2&&w.mode!=='In person'&&w.meetLink&&!/^https:\/\/([\w-]+\.)*(meet\.google\.com|zoom\.us|zoom\.com)\//.test(w.meetLink))return 'Use a Google Meet or Zoom link (https://…)';return ''};
var _hs=hSave;hSave=function(st){var w=_hs(st);if(st!=='cancelled')delete w.cancel;if(w.id==='w0')w.edited=true;save();return w};
hPublish=function(){var o=H.wid&&wsOf(H.wid);if(o&&o.status==='published'){var w=hSave('published');toast('Changes saved · the live page is updated');go('event/'+w.id)}else showDone(hSave('published'))};
var stLabel=function(w){return w.status==='published'?['Live','on']:w.status==='cancelled'?['Cancelled','x']:['Draft','']};
function wRow(w){
  var h=hostOf(w.hostId)||{name:'Host'},s=stLabel(w),c=w.status==='cancelled';
  return '<div class="item"><div class="who2"><b>'+esc(w.title)+'</b><span>'+esc(h.name)+' · '+fmtD(w.date)+' · by '+w.by+'</span></div><div class="end"><i class="pill '+s[1]+'">'+s[0]+'</i><a class="text" href="#event/'+w.id+'">View</a><a class="text" href="#host/edit/'+w.id+'">Edit</a>'
   +(c?'<button type="button" class="text" data-cx="reinstate" data-id="'+w.id+'">Reinstate</button>':w.status==='draft'?'<button type="button" class="text" data-ha="toggle" data-id="'+w.id+'">Publish</button>':'<button type="button" class="text" data-cx="open" data-id="'+w.id+'">Cancel</button>')+'</div></div>';
}
adminPaint=function(){
  var hs=S.hosts,ws=S.workshops,live=ws.filter(function(w){return w.status==='published'}).length,rows;
  if(AT==='hosts') rows=hs.map(function(h){var n=ws.filter(function(w){return w.hostId===h.id}).length;return '<div class="item"><div class="who2"><b>'+esc(h.name)+'</b><span>'+esc(h.role)+' · '+n+' workshop'+(n===1?'':'s')+' · '+h.by+'</span></div><div class="end"><a class="text" href="#host/admin/'+h.id+'">Host →</a></div></div>'}).join('');
  else rows=ws.map(wRow).join('');
  $('#aMain').innerHTML='<div class="info"><div class="badge"><span class="over">Admin console</span></div><h1 class="hero"><em>Host</em><span>for any host,</span><span>in minutes</span></h1><dl class="facts"><div><dt>Hosts</dt><dd>'+hs.length+'</dd></div><div><dt>Live</dt><dd>'+live+'</dd></div><div><dt>Other</dt><dd>'+(ws.length-live)+'</dd></div></dl><div class="row"><a class="btn red" href="#host/admin">Host a workshop</a><a class="text" href="#host/admin/new">Add a new host</a></div></div>'
   +'<div class="vault"><div class="tabs" role="tablist"><button type="button" role="tab" aria-selected="'+(AT==='hosts')+'" data-at="hosts">Hosts</button><button type="button" role="tab" aria-selected="'+(AT==='workshops')+'" data-at="workshops">Workshops</button></div><div class="view">'+rows+'</div></div>';
};
function cancelDlg(id){
  var w=wsOf(id),old=$('#cxDlg');old&&old.remove();
  var v=document.createElement('div');v.className='veil';v.id='cxDlg';v.dataset.id=id;
  v.innerHTML='<div class="dialog"><div class="dhead"><b>Cancel this event?</b><button type="button" class="close" data-cx="shut" aria-label="Close">×</button></div><p class="fine" style="text-align:left">'+esc(w.title)+' · '+fmtD(w.date)+'. Choose how attendees hear about it. You can reinstate the event later.</p><label class="field"><span>Reason (optional)</span><textarea id="cxWhy" maxlength="160" placeholder="e.g. The venue is unavailable. Refunds go out in 3 days."></textarea></label><div class="hc"><button type="button" data-cxc="mail" aria-pressed="true">Email attendees</button><button type="button" data-cxc="wa" aria-pressed="true">WhatsApp</button><button type="button" data-cxc="pub" aria-pressed="true">Announce on page</button></div><button type="button" class="btn red" data-cx="go">Cancel event &amp; notify</button><button type="button" class="text" data-cx="shut" style="align-self:center">Keep event</button></div>';
  $('#app').appendChild(v);
}
function cxGo(){
  var v=$('#cxDlg'),w=wsOf(v.dataset.id),on=function(k){return v.querySelector('[data-cxc='+k+']').getAttribute('aria-pressed')==='true'},why=$('#cxWhy').value.trim();
  w.status='cancelled';w.cancel={why:why,mail:on('mail'),wa:on('wa'),pub:on('pub'),at:Date.now()};save();
  var hn=(hostOf(w.hostId)||{name:'the host'}).name,msg='Update: "'+w.title+'" on '+fmtD(w.date)+' has been cancelled.'+(why?' '+why:'')+' – '+hn,c=w.cancel,L=[],A=[];
  if(c.mail){L.push('Email ready for registered attendees');A.push('<a class="btn dark" href="mailto:?bcc='+encodeURIComponent(S.user?S.user.email:'')+'&subject='+encodeURIComponent('Cancelled: '+w.title)+'&body='+encodeURIComponent(msg)+'">Open email draft</a>')}
  if(c.wa){L.push('WhatsApp message ready');A.push('<a class="btn line" href="https://wa.me/?text='+encodeURIComponent(msg)+'" target="_blank" rel="noopener noreferrer">Send on WhatsApp</a>')}
  if(c.pub)L.push('Announcement is live on the workshop page');
  v.innerHTML='<div class="dialog small"><span class="tick"><svg width="26" height="26" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg></span><b>Event cancelled</b><span class="fine">'+(L.join('<br>')||'Registrations are closed.')+'</span>'+A.join('')+'<button type="button" class="text" data-cx="done">Done</button></div>';
}
function paintNotice(){
  var w=CW(),x=w.status==='cancelled';$('#app').classList.toggle('cx',x);
  IDS.forEach(function(k){var s=document.getElementById(k),n=s.querySelector('.nbar');if(!n){n=document.createElement('div');n.className='nbar';n.setAttribute('role','status');s.insertBefore(n,s.firstChild)}
    n.hidden=!x;if(x)n.innerHTML='<b>Event cancelled</b> · '+(w.cancel&&w.cancel.pub?(w.cancel.why?esc(w.cancel.why):'Registered attendees have been notified.'):'Registrations are closed')});
}
var _r3=route;route=function(){var d=$('#cxDlg');d&&d.remove();_r3();paintNotice()};
document.addEventListener('click',function(e){
  var b=e.target.closest('[data-cx],[data-cxc]');if(!b)return;
  if(b.dataset.cxc){b.setAttribute('aria-pressed',b.getAttribute('aria-pressed')!=='true');return}
  var d=b.dataset.cx;
  if(d==='open')cancelDlg(b.dataset.id);
  if(d==='shut')$('#cxDlg').remove();
  if(d==='go')cxGo();
  if(d==='done'){$('#cxDlg').remove();route()}
  if(d==='reinstate'){var w=wsOf(b.dataset.id);w.status='published';delete w.cancel;save();toast('Event reinstated · registrations are open again');route()}
});
/* ---------- hero expertise + Why join / How it helps (added) ---------- */
var expLine=function(h){return esc(h.role&&h.role!=='Workshop Host'?h.role+' · Workshop Host':'Workshop Host')};
function ta(l,k,v,ph){return '<label class="field"><span>'+l+'</span><textarea data-h="'+k+'" maxlength="400" style="height:96px" placeholder="'+ph+'">'+esc(v)+'</textarea></label>'}
function contentStep(w){
  return '<p class="fine">These sections appear on your workshop page. Write one point per line as “Title: description”, up to 3. Leave a section blank to skip it.</p><div class="hfld"><span class="over">Why join</span>'
   +fld('Headline','ws.whyH',w.whyH,'text','Three tools. One morning.')+fld('Intro (optional)','ws.whyP',w.whyP,'text','For students from any stream')
   +ta('Reasons','ws.why',w.why,'Learn live: Ask your questions in the open Q&amp;A&#10;Take it with you: A starter kit to keep practising')
   +'<span class="over" style="margin-top:8px">How it helps</span>'
   +fld('Headline','ws.helpH',w.helpH,'text','Beyond the morning. Your next step.')+fld('Intro (optional)','ws.helpP',w.helpP,'text','Skills you can carry into what comes next')
   +ta('Outcomes','ws.help',w.help,'Build a portfolio piece: Finish one real project&#10;Interview ready: Explain what you built')+'</div>';
}
function whySecs(w,ic){
  var pts=function(x){return (x||'').split('\n').map(function(l){return l.trim()}).filter(Boolean).slice(0,3)};
  var hd=function(s){var i=s.indexOf('. ');return i>0?esc(s.slice(0,i+1))+' <em>'+esc(s.slice(i+2))+'</em>':esc(s)};
  var sec=function(cls,attr,over,H2,P,list,k,o){
    if(!list.length)return '';
    return '<div class="why'+cls+'"'+attr+'><div class="sec-head"><span class="over">'+over+'</span>'+(H2?'<h2>'+hd(H2)+'</h2>':'')+(P?'<p>'+esc(P)+'</p>':'')+'</div><div class="tools">'
     +list.map(function(l,i){var p=l.split(':'),ti=p.shift().trim(),de=p.join(':').trim();return '<article class="tool t'+(i+1)+'"><span class="ti">'+(ic[o+i]||'')+'</span><span class="k">'+k+' '+(i+1)+'</span><h3>'+esc(ti)+'</h3>'+(de?'<p>'+esc(de)+'</p>':'')+'</article>'}).join('')+'</div>'
     +(cls?'<p class="nopromise">This workshop builds skills only. It does not offer or guarantee an internship, job, interview or placement.</p>':'')+'</div>';
  };
  return sec('','','Why join',w.whyH,w.whyP,pts(w.why),'Reason',0)+sec(' helps',' data-sec="helps"','How it helps',w.helpH,w.helpP,pts(w.help),'Outcome',3);
}
var _td2=tidy;tidy=function(s,w,h){
  var ic=[].map.call(s.querySelectorAll('.why .ti'),function(e){return e.innerHTML}),pr=s.querySelector('.proof');
  _td2(s,w,h);
  if(pr)pr.insertAdjacentHTML('beforebegin',whySecs(w,ic));
};
Object.assign(W0DEF,{whyH:'Three Claude tools. One morning.',whyP:'For college students from any stream, taught in Malayalam and English.',why:'Claude.ai: Ask better questions, work with your own notes and files, and check the answers.\nClaude Code: Set up a project, plan before editing, then review and test the changes.\nClaude Ship: See how pull requests get reviewed and routine fixes get handled.',helpH:'Beyond the morning. Your next step.',helpP:'Skills and talking points you can carry into what comes next.',help:'Apply with something to show: Practise planning, reviewing and testing a change, and talk about it when you apply.\nStart building your idea: Learn to plan first, build with Claude Code, then check that it works.\nExplain how you use AI: Get ready to describe what you asked, what you got and how you verified it.'});
view('web');route();
