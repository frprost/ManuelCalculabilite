/* recherche.js — recherche dans les chapitres et les résultats (index : index-resultats.js),
   et repérage de la section courante dans le plan du chapitre */
(function () {
  'use strict';
  var MAX = 8;
  var GRECQUES = {
    'α': 'alpha', 'β': 'beta', 'γ': 'gamma', 'δ': 'delta', 'ε': 'epsilon', 'ζ': 'zeta', 'η': 'eta', 'θ': 'theta', 'ι': 'iota',
    'κ': 'kappa', 'λ': 'lambda', 'μ': 'mu', 'ν': 'nu', 'ξ': 'xi', 'π': 'pi', 'ρ': 'rho', 'σ': 'sigma', 'ς': 'sigma', 'τ': 'tau',
    'υ': 'upsilon', 'φ': 'phi', 'χ': 'chi', 'ψ': 'psi', 'ω': 'omega'
  };
  var MACROS = {
    '\\N': '\\mathbb{N}', '\\R': '\\mathbb{R}', '\\ind': '\\uparrow', '\\conv': '\\downarrow',
    '\\monus': '\\mathbin{\\dot{-}}', '\\RP': '\\mathcal{RP}', '\\PR': '\\mathcal{P}'
  };

  // minuscules, sans accents, commandes LaTeX et lettres grecques en toutes lettres
  function normaliser(s) {
    return s
      .replace(/\\(?:math(?:bb|bf|cal|it|rm|sf)|text|operatorname|overline|hat|vec)\b/g, ' ')
      .replace(/\\var(?=[a-z])/g, '\\')
      .replace(/\\([A-Za-z]+)/g, ' $1 ')
      .normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase()
      .replace(/[α-ω]/g, function (c) { return ' ' + (GRECQUES[c] || c) + ' '; })
      .replace(/œ/g, 'oe').replace(/æ/g, 'ae')
      .replace(/[^a-z0-9]+/g, ' ').trim();
  }

  function preparer(index) {
    var chapitres = {};
    index.forEach(function (e) { if (!e.a) chapitres[e.p] = e.c || e.n; });
    return index.map(function (e, i) {
      var cle = normaliser(e.n + (e.c ? ' ' + e.c : ''));
      return { e: e, cle: ' ' + cle + ' ', chapitre: chapitres[e.p] || '', rang: i };
    });
  }

  function chercher(entrees, texte) {
    var q = normaliser(texte), mots = q ? q.split(' ') : [];
    if (!mots.length) return [];
    var trouves = [];
    entrees.forEach(function (x) {
      var note = 0;
      for (var i = 0; i < mots.length; i++) {
        if (x.cle.indexOf(mots[i]) < 0) return;
        if (x.cle.indexOf(' ' + mots[i] + ' ') >= 0) note += 3;
        else if (x.cle.indexOf(' ' + mots[i]) >= 0) note += 2;
      }
      if (x.cle.indexOf(' ' + q) === 0) note += 2;
      if (!x.e.a) note += 3;                               // les chapitres d'abord
      else if (/^(théorème|définition)$/.test(x.e.t)) note += 1;
      trouves.push({ x: x, note: note });
    });
    trouves.sort(function (a, b) { return b.note - a.note || a.x.rang - b.x.rang; });
    return trouves.map(function (t) { return t.x; });
  }

  // Au niveau philosophique, certains résultats ne sont pas affichés : si la recherche en vise un,
  // la page passe au niveau technique, sans changer la préférence enregistrée.
  function montrerCible() {
    var id = decodeURIComponent(location.hash.slice(1)), cible = id && document.getElementById(id);
    if (!cible) return;
    if (!cible.getClientRects().length && document.documentElement.classList.contains('n-philo')) {
      var bouton = document.querySelector('.selecteur button[data-niveau="tech"]'), avant = null;
      try { avant = localStorage.getItem('calc-niveau'); } catch (e) { /* stockage indisponible */ }
      bouton.click();
      try { if (avant === null) localStorage.removeItem('calc-niveau'); else localStorage.setItem('calc-niveau', avant); } catch (e) { /* idem */ }
    }
    cible.scrollIntoView();
  }
  function marquer() { try { sessionStorage.setItem('calc-recherche', '1'); } catch (e) { /* stockage indisponible */ } }
  function venuDeLaRecherche() {
    try {
      var v = sessionStorage.getItem('calc-recherche');
      sessionStorage.removeItem('calc-recherche');
      return !!v;
    } catch (e) { return false; }
  }

  function installerRecherche() {
    var bloc = document.querySelector('.recherche');
    if (!bloc || !window.INDEX_RESULTATS) { if (bloc) bloc.style.display = 'none'; return; }
    var champ = bloc.querySelector('input'), panneau = bloc.querySelector('.resultats-recherche');
    var liste = bloc.querySelector('ul'), bilan = bloc.querySelector('.bilan-recherche');
    var entrees = preparer(window.INDEX_RESULTATS), actif = -1;

    function options() { return liste.children; }
    function fermer() {
      panneau.hidden = true; actif = -1;
      champ.setAttribute('aria-expanded', 'false'); champ.removeAttribute('aria-activedescendant');
    }
    function activer(i) {
      var o = options();
      if (actif >= 0 && o[actif]) o[actif].setAttribute('aria-selected', 'false');
      actif = i;
      if (i < 0) { champ.removeAttribute('aria-activedescendant'); return; }
      o[i].setAttribute('aria-selected', 'true');
      o[i].scrollIntoView({ block: 'nearest' });
      champ.setAttribute('aria-activedescendant', o[i].id);
    }
    function ouvrir(x) {
      var url = x.e.p + (x.e.a ? '#' + x.e.a : ''), ici = location.pathname.split('/').pop() || 'index.html';
      fermer(); champ.value = ''; champ.blur();
      if (ici === x.e.p) {
        if (x.e.a) { location.hash = x.e.a; montrerCible(); } else window.scrollTo(0, 0);
      } else { if (x.e.a) marquer(); location.href = url; }
    }
    function element(balise, classe, texte) {
      var e = document.createElement(balise);
      if (classe) e.className = classe;
      e.textContent = texte;
      return e;
    }
    function afficher() {
      var tous = chercher(entrees, champ.value), vus = tous.slice(0, MAX);
      liste.textContent = ''; actif = -1; champ.removeAttribute('aria-activedescendant');
      if (!normaliser(champ.value)) { fermer(); return; }
      vus.forEach(function (x, i) {
        var li = document.createElement('li');
        li.id = 'option-recherche-' + i; li.setAttribute('role', 'option'); li.setAttribute('aria-selected', 'false');
        li.appendChild(element('span', 'nom-trouve', x.e.n));
        var info = element('span', 'info-trouve', x.e.t);
        if (x.e.a) info.appendChild(element('span', 'chapitre-trouve', ' ' + x.chapitre));
        li.appendChild(info);
        li.addEventListener('mousedown', function (ev) { ev.preventDefault(); });   // garder le focus dans le champ
        li.addEventListener('click', function () { ouvrir(x); });
        li.addEventListener('mousemove', function () { if (actif !== i) activer(i); });
        li.entree = x;
        liste.appendChild(li);
      });
      if (window.renderMathInElement) {
        renderMathInElement(liste, { delimiters: [{ left: '$', right: '$', display: false }], throwOnError: false, strict: false, macros: MACROS });
      }
      bilan.textContent = !tous.length ? 'Aucun résultat.'
        : tous.length > MAX ? MAX + ' premiers résultats sur ' + tous.length + '.'
        : tous.length + (tous.length > 1 ? ' résultats.' : ' résultat.');
      panneau.hidden = false;
      champ.setAttribute('aria-expanded', vus.length ? 'true' : 'false');
    }

    champ.addEventListener('input', afficher);
    champ.addEventListener('focus', function () { if (champ.value) afficher(); });
    champ.addEventListener('blur', fermer);
    champ.addEventListener('keydown', function (ev) {
      var n = panneau.hidden ? 0 : options().length;
      if (ev.key === 'ArrowDown' || ev.key === 'ArrowUp') {
        if (!n) { if (champ.value) afficher(); n = options().length; if (!n) return; }
        ev.preventDefault();
        activer(ev.key === 'ArrowDown' ? (actif + 1) % n : (actif <= 0 ? n : actif) - 1);
      } else if (ev.key === 'Enter') {
        ev.preventDefault();
        if (n) ouvrir(options()[actif < 0 ? 0 : actif].entree);
      } else if (ev.key === 'Escape') {
        ev.preventDefault();
        if (panneau.hidden) champ.value = ''; else fermer();
      }
    });
    document.addEventListener('keydown', function (ev) {
      var t = ev.target;
      if (ev.key !== '/' || ev.ctrlKey || ev.metaKey || ev.altKey) return;
      if (/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName) || t.isContentEditable) return;
      ev.preventDefault(); champ.focus(); champ.select();
    });
    if (venuDeLaRecherche()) montrerCible();
  }

  // Dans la marge, la section en cours de lecture est signalée
  function suivrePlan() {
    var liens = document.querySelectorAll('.toc-locale a');
    if (!liens.length || !window.IntersectionObserver) return;
    var titres = Array.prototype.map.call(liens, function (a) { return document.getElementById(decodeURIComponent(a.hash.slice(1))); });
    function maj() {
      var k = -1;
      titres.forEach(function (t, i) { if (t && t.getClientRects().length && t.getBoundingClientRect().top < 160) k = i; });
      liens.forEach(function (a, i) { if (i === k) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current'); });
    }
    var obs = new IntersectionObserver(maj, { rootMargin: '-150px 0px 0px 0px', threshold: [0, 1] });
    titres.forEach(function (t) { if (t) obs.observe(t); });
  }

  function init() { installerRecherche(); suivrePlan(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
