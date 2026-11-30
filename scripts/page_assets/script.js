
(function(){
  // example company names: press (or hover with a mouse) to see what the company is
  var tip=document.getElementById('co-tip'), CO={}, open=null;
  try{ CO=JSON.parse(document.getElementById('co-data').textContent); }catch(e){}
  if(tip){
    var place=function(el){ var r=el.getBoundingClientRect(), t=tip.getBoundingClientRect(), m=10;
      var x=Math.min(Math.max(m, r.left + r.width/2 - t.width/2), innerWidth - t.width - m);
      var y=r.bottom + 10; if(y + t.height > innerHeight - m) y=Math.max(m, r.top - t.height - 10);
      tip.style.left=x+'px'; tip.style.top=y+'px'; };
    var show=function(el){ var n=el.dataset.co, c=CO[n]||{};
      tip.innerHTML='<span class="k">Example Company</span><b class="n"></b><span class="a"></span>'
        +(c.url?'<a target="_blank" rel="noopener"></a>':'')+'<span class="f">A real brand. The logs, tests and numbers on this page are made up.</span>';
      tip.querySelector('.n').textContent=n; tip.querySelector('.a').textContent=c.about?(c.about.charAt(0).toUpperCase()+c.about.slice(1)+'.'):'';
      if(c.url){ var a=tip.querySelector('a'); a.href=c.url; a.textContent=c.site+' ↗'; }
      if(open && open!==el) open.setAttribute('aria-expanded','false');
      open=el; el.setAttribute('aria-expanded','true'); tip.hidden=false; place(el); requestAnimationFrame(function(){ tip.classList.add('on'); }); };
    var hide=function(){ if(!open) return; open.setAttribute('aria-expanded','false'); open=null; tip.classList.remove('on'); tip.hidden=true; };
    document.addEventListener('click',function(e){ var el=e.target.closest('.co');
      if(el){ e.preventDefault(); e.stopPropagation(); if(open===el && hov!==el) hide(); else { hov=null; show(el); } return; }
      if(!e.target.closest('.co-tip')) hide(); });
    document.addEventListener('keydown',function(e){ var el=e.target.closest&&e.target.closest('.co');
      if(el && (e.key==='Enter'||e.key===' ')){ e.preventDefault(); (open===el)?hide():show(el); }
      if(e.key==='Escape') hide(); });
    var hov=null;
    if(matchMedia('(hover: hover)').matches){
      document.addEventListener('mouseover',function(e){ var el=e.target.closest('.co'); if(el && el!==open){ hov=el; show(el); } });
      document.addEventListener('mouseout',function(e){ var el=e.target.closest('.co'), to=e.relatedTarget;
        if(el && el===hov && !(to && (to.closest('.co-tip')||to===el))){ hov=null; hide(); } });
      tip.addEventListener('mouseleave',function(e){ if(hov && !(e.relatedTarget && e.relatedTarget.closest('.co'))){ hov=null; hide(); } });
    }
    addEventListener('scroll',function(){ if(open) place(open); },{passive:true}); addEventListener('resize',function(){ if(open) place(open); });
  }
  document.querySelectorAll('.yr').forEach(function(y){ y.textContent=new Date().getFullYear(); });
  function setMode(mode){ document.documentElement.dataset.theme=mode;
    document.querySelectorAll('[data-mode]').forEach(function(b){ b.setAttribute('aria-pressed', String(b.dataset.mode===mode)); });
    try{localStorage.setItem('magister-mode',mode);}catch(e){} }
  document.addEventListener('click',function(e){ var b=e.target.closest('[data-mode]'); if(b) setMode(b.dataset.mode); });
  var saved=null; try{saved=localStorage.getItem('magister-mode');}catch(e){}
  var q=new URLSearchParams(location.search).get('theme');
  setMode(q || saved || (matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'));
  document.querySelectorAll('a.logo').forEach(function(a){ a.addEventListener('click',function(e){ e.preventDefault(); window.scrollTo({top:0,behavior:'smooth'}); }); });
  if('IntersectionObserver' in window){
    var io=new IntersectionObserver(function(es){ es.forEach(function(e){ if(e.isIntersecting){ e.target.classList.add('in'); io.unobserve(e.target);} }); },{threshold:.3});
    document.querySelectorAll('.sweep').forEach(function(el){ io.observe(el); });
  }
  document.querySelectorAll('.tg').forEach(function(b){
    var fold=document.getElementById(b.getAttribute('aria-controls')); if(!fold) return;
    function set(open){ fold.classList.toggle('open',open); fold.inert=!open; b.setAttribute('aria-expanded',String(open)); }
    b.addEventListener('click',function(){ set(b.getAttribute('aria-expanded')!=='true'); }); set(false);
  });
  document.querySelectorAll('.row-open').forEach(function(b){
    var fold=document.getElementById(b.getAttribute('aria-controls')); if(!fold) return;
    function set(open){ fold.classList.toggle('open',open); fold.inert=!open; b.setAttribute('aria-expanded',String(open)); }
    b.addEventListener('click',function(){ set(b.getAttribute('aria-expanded')!=='true'); }); set(false);
  });
  document.querySelectorAll('.cp').forEach(function(b){
    b.addEventListener('click',function(){ var t=b.dataset.copy, s=b.querySelector('span');
      function done(){ s.textContent='Copied: paste it into Claude'; setTimeout(function(){ s.textContent='Copy'; },1800); }
      function fb(){ try{ var ta=document.createElement('textarea'); ta.value=t; document.body.appendChild(ta); ta.select(); document.execCommand('copy'); ta.parentNode.removeChild(ta); done(); }catch(e){} }
      try{ navigator.clipboard.writeText(t).then(done,fb); }catch(e){ fb(); } });
  });
})();
(function(){
  var U=[].slice.call(document.querySelectorAll('.unfold')); if(!U.length) return;
  var qs=new URLSearchParams(location.search), at=qs.get('unfold'), reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
  var set=function(el,p){ var w=el.getBoundingClientRect().width, rw=parseFloat(getComputedStyle(el).getPropertyValue('--rw'))||24;
    el.style.setProperty('--cut',(50*(1-p))+'%'); el.style.setProperty('--rx',(Math.max(0,w/2-rw)*(1-p))+'px'); el._p=p; };
  var ease=function(t){ return 1-Math.pow(1-t,3); };
  var finish=function(el){ el.classList.remove('opening'); el.classList.add('done'); document.dispatchEvent(new Event('magister:shown')); };
  var play=function(el){ el.classList.add('opening'); var t0=performance.now(), D=1400;
    (function tick(now){ var t=Math.min(1,(now-t0)/D); set(el,ease(t)); if(t<1) requestAnimationFrame(tick); else finish(el); })(t0); };
  if(at!==null){ U.forEach(function(el){ var p=Math.max(0,Math.min(1,parseFloat(at)||0)); set(el,p); el.classList.add('ready'); if(p>=1) finish(el); }); return; }
  if(reduce || !('IntersectionObserver' in window)){
    U.forEach(function(el){ set(el,1); el.classList.add('ready','done'); if(reduce) el.classList.add('fade'); });
    if(reduce && 'IntersectionObserver' in window){
      var fo=new IntersectionObserver(function(es){ es.forEach(function(e){ if(e.isIntersecting){ e.target.classList.add('in'); fo.unobserve(e.target);} }); },{threshold:.2});
      U.forEach(function(el){ fo.observe(el); });
    } else U.forEach(function(el){ el.classList.add('in'); });
    return;
  }
  U.forEach(function(el){ set(el,0); el.classList.add('ready'); });
  var uo=new IntersectionObserver(function(es){ es.forEach(function(e){ if(e.isIntersecting){ play(e.target); uo.unobserve(e.target);} }); },{threshold:.2});
  U.forEach(function(el){ uo.observe(el); });
  addEventListener('resize',function(){ U.forEach(function(el){ if(el._p!==undefined && !el.classList.contains('done')) set(el,el._p); }); });
})();
