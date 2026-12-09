// Il sito che respira: logo che si disegna come un filo, testi che si posano entrando, showreel con suono.
(function () {
  var d = document, root = d.documentElement;
  d.querySelectorAll('.brand svg path, .sr-angolo path').forEach(function (p) { p.setAttribute('pathLength', '1'); });
  root.classList.add('vivo');
  if (root.dataset.luce) {
    var st=d.createElement('div'); st.className='L-stanza'; d.body.prepend(st);
    var ns='http://www.w3.org/2000/svg', sv=d.createElementNS(ns,'svg'); sv.setAttribute('class','L-binari'); sv.setAttribute('viewBox','0 0 1000 1000'); sv.setAttribute('preserveAspectRatio','none'); sv.setAttribute('aria-hidden','true');
    [[150,440],[380,480],[620,520],[850,560]].forEach(function(x){var l=d.createElementNS(ns,'line');l.setAttribute('x1',x[0]);l.setAttribute('y1',0);l.setAttribute('x2',x[1]);l.setAttribute('y2',520);sv.appendChild(l);});
    d.body.prepend(sv);
    if (matchMedia('(pointer:fine)').matches) { var lp=d.createElement('div'); lp.className='L-lampada'; d.body.appendChild(lp);
      addEventListener('pointermove',function(e){lp.style.left=e.clientX+'px';lp.style.top=e.clientY+'px';},{passive:true}); }
  }

  function spezza(el){
    var i=0;
    (function walk(node){
      [].slice.call(node.childNodes).forEach(function(ch){
        if(ch.nodeType===3){
          var f=d.createDocumentFragment();
          ch.textContent.split(/(\s+)/).forEach(function(t){
            if(!t) return;
            if(/^\s+$/.test(t)){f.appendChild(d.createTextNode(t));return;}
            var w=d.createElement('span');w.className='w';
            t.split('').forEach(function(l){var c=d.createElement('span');c.className='c';var n=i++;c.style.setProperty('--i',n);c.style.setProperty('--d',((n*0.035)+((n*37)%11)*0.05).toFixed(2)+'s');c.style.setProperty('--x',(n*0.11).toFixed(2)+'s');c.textContent=l;w.appendChild(c);});
            f.appendChild(w);
          });
          node.replaceChild(f,ch);
        } else if(ch.nodeType===1 && ch.tagName!=='BR') walk(ch);
      });
    })(el);
    el.setAttribute('aria-label', el.textContent); el.classList.add('sp');
  }

  // telefono: menu a tendina (pagine interne: nav > ul; home: #mnav)
  (function(){
    var it=(root.lang||'').indexOf('it')===0, nav=d.querySelector('body>nav:not(.doors)'), ul=nav&&nav.querySelector('ul'), home=d.getElementById('mnav');
    var box=home||nav; if(!box||(!ul&&!home)) return;
    var b=d.createElement('button'); b.type='button'; b.className='m-btn'; b.setAttribute('aria-expanded','false');
    function scrivi(o){b.innerHTML=(o?(it?'chiudi':'close'):'menu')+'<i></i>';b.setAttribute('aria-expanded',o?'true':'false');}
    scrivi(false);
    if(home){
      var v=d.createElement('div'); v.className='m-voci';
      [].slice.call(home.querySelectorAll(':scope>a')).forEach(function(a){v.appendChild(a.cloneNode(true));});
      var m=d.createElement('a'); m.className='m-brand'; m.href='#'; m.textContent='alexdallolio';
      m.addEventListener('click',function(e){e.preventDefault();scrollTo({top:0,behavior:'smooth'});});
      home.prepend(m); home.appendChild(v); home.appendChild(b); ul=v;
    } else { var ls=nav.querySelector('.lang-switcher'); nav.insertBefore(b, ls?ls.nextSibling:null); }
    function chiudi(){root.classList.remove('m-aperto');scrivi(false);}
    b.addEventListener('click',function(){var o=!root.classList.contains('m-aperto');root.classList.toggle('m-aperto',o);scrivi(o);});
    ul.addEventListener('click',function(e){if(e.target.closest('a'))chiudi();});
    d.addEventListener('keydown',function(e){if(e.key==='Escape')chiudi();});
    addEventListener('resize',function(){if(innerWidth>768)chiudi();});
  })();
  var titoli = d.querySelectorAll('.open .h1, main section h2, section.cta2 h2, .who h2, .ig-head h2, .page-hero h1');
  // telefono: il titolo di apertura resta intero, si legge subito
  var stretto = matchMedia('(max-width:768px)').matches;
  titoli.forEach(function(el){ if(!(stretto && el.matches('.open .h1'))) spezza(el); });


  // il corridoio: su telefono le stanze si accendono una alla volta mentre scorri
  if (!matchMedia('(hover:hover)').matches && 'IntersectionObserver' in window) {
    var ioS=new IntersectionObserver(function(v){v.forEach(function(e){e.target.classList.toggle('acceso',e.isIntersecting);});},{rootMargin:'-40% 0px -40% 0px'});
    d.querySelectorAll('.st').forEach(function(e){ioS.observe(e);});
    var ioC=new IntersectionObserver(function(v){v.forEach(function(e){e.target.classList.toggle('acceso',e.isIntersecting);});},{rootMargin:'-30% 0px -30% 0px'});
    var colora=function(){d.querySelectorAll('.film,.ig-item,.sr-box,.video-card,.reel li').forEach(function(e){if(!e.dataset.oc){e.dataset.oc=1;ioC.observe(e);}});};
    colora(); setTimeout(colora,2500);
  }
  // la stanza COMMERCIAL: nella pagina dei film mostra solo gli spot
  if (location.hash==='#commercial' && d.querySelector('.video-card')) {
    var SPOT=['Chopard','Best in Parking','Molto Bello','John Richmond','Luisa Spagnoli','Cromia','Dimensione Danza','Canali Mood'];
    d.querySelectorAll('.filter-btn').forEach(function(b){b.classList.remove('active');});
    // dentro Commercial non ci sono documentari né AI: i due bottoni darebbero pagina vuota
    d.querySelectorAll('.filter-btn[data-filter="documentary"],.filter-btn[data-filter="ai"]').forEach(function(b){b.style.display='none';});
    d.querySelectorAll('.video-card').forEach(function(c){var t=c.textContent;c.style.display=SPOT.some(function(x){return t.indexOf(x)>-1;})?'':'none';});
  }

  // reel della summa: partono in vista, click = grande con audio
  (function(){var R=d.querySelectorAll('.rl');if(!R.length)return;
    if('IntersectionObserver' in window){var io=new IntersectionObserver(function(x){x.forEach(function(e){var m=e.target.querySelector('video');if(e.isIntersecting){if(!m.src)m.src=e.target.dataset.src;m.play().catch(function(){});}else if(!e.target.classList.contains('on')){m.pause();}});},{threshold:.3});R.forEach(function(r){io.observe(r);});}
    R.forEach(function(r){r.addEventListener('click',function(){var m=r.querySelector('video'),on=r.classList.contains('on');
      R.forEach(function(o){o.classList.remove('on');var q=o.querySelector('video');q.muted=true;q.loop=true;});
      if(!on){r.classList.add('on');m.muted=false;m.loop=false;m.currentTime=0;m.play().catch(function(){});r.scrollIntoView({block:'center',behavior:'smooth'});}});});})();
  var cose = d.querySelectorAll('.sp, .prose p, .sr');
  if (!('IntersectionObserver' in window)) { cose.forEach(function (e) { e.classList.add('qui'); }); return; }
  var io = new IntersectionObserver(function (voci) {
    voci.forEach(function (v) { if (v.isIntersecting) { v.target.classList.add('qui'); io.unobserve(v.target); } });
  }, { threshold: 0.18 });
  cose.forEach(function (e) { if (!e.classList.contains('sr') && !e.classList.contains('sp')) e.classList.add('appare'); io.observe(e); });

  d.querySelectorAll('.sr-box').forEach(function (box) {
    var v = box.querySelector('video');
    box.addEventListener('click', function () {
      if (box.classList.contains('va')) return;
      box.classList.add('va'); v.muted = false; v.controls = true; v.play();
    });
    v.addEventListener('ended', function () { box.classList.remove('va'); v.controls = false; v.load(); });
  });
})();
