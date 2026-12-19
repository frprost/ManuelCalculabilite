#!/usr/bin/env python3
"""Assemble le manuel : python3 _sources/build.py  (depuis le dossier du site).

Chaque page source (_sources/pages/*.html) commence par un en-tête :
    <!--
    titre: ...
    court: ...        (libellé du sommaire)
    chapo: ...        (facultatif)
    prerequis: a.html|Libellé ; b.html|Libellé   (facultatif)
    -->
Balises de commodité reconnues dans le corps (version 2 : aussi <clair>, <atelier titre="...">, <inclure fichier="..."/> et l’en-tête chapo_clair, philo_tout) :
    <res type="Théorème" nom="..." id="..."> <enonce>..</enonce>
         <philo>..</philo> <tech>..</tech> <techno>..</techno> </res>
    <err>..</err>  (correction de l'ébauche)    <preuve>..</preuve>
"""
import html
import os
import re
import unicodedata

import sys
ICI = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(ICI)
# Par défaut : version propre, sans encadrés de correction ni page des corrections.
# Version annotée (encadrés et page errata) : python3 build.py --annote DOSSIER
# (les assets doivent être copiés à part dans DOSSIER)
DIFFUSION = "--annote" not in sys.argv
if "--annote" in sys.argv:
    SITE = os.path.abspath(sys.argv[sys.argv.index("--annote") + 1])
elif "--diffusion" in sys.argv:
    SITE = os.path.abspath(sys.argv[sys.argv.index("--diffusion") + 1])

# (fichier, groupe) dans l'ordre de lecture
PAGES = [
    ("index.html", None),
    ("motivations.html", "Entrer dans le sujet"),
    ("trois-approches.html", "Entrer dans le sujet"),
    ("machines-turing.html", "Modèles de calcul"),
    ("fonctions-recursives.html", "Modèles de calcul"),
    ("lambda-calcul.html", "Modèles de calcul"),
    ("equivalence.html", "Modèles de calcul"),
    ("these-church.html", "Modèles de calcul"),
    ("universalite.html", "Théorèmes fondamentaux"),
    ("smn-recursion.html", "Théorèmes fondamentaux"),
    ("indecidabilite.html", "Limites du calcul"),
    ("semi-decidabilite.html", "Limites du calcul"),
    ("hierarchie-arithmetique.html", "Limites du calcul"),
    ("incompletude.html", "Limites du calcul"),
    ("equations-diophantiennes.html", "Limites du calcul"),
    ("logique-types.html", "Limites du calcul"),
    ("theories-decidables.html", "Limites du calcul"),
    ("mathematiques-indecidables.html", "Limites du calcul"),
    ("kolmogorov-omega.html", "Limites du calcul"),
    ("langages.html", "Limites du calcul"),
    ("complexite.html", "Complexité"),
    ("hasard-quantique.html", "Complexité"),
    ("ackermann.html", "Études de cas"),
    ("castors-affaires.html", "Études de cas"),
    ("calculabilite-ia.html", "Études de cas"),
    ("autres-modeles.html", "Études de cas"),
    ("parcours.html", "Annexes"),
    ("cantor.html", "Annexes"),
    ("notations.html", "Annexes"),
    ("bases.html", "Annexes"),
    ("leibniz.html", "Annexes"),
    ("programmes.html", "Annexes"),
    ("errata.html", "Annexes"),
    ("bibliographie.html", "Annexes"),
]

# La page des corrections n'existe que dans la version annotée, et seulement si sa source est présente.
ERRATA = not DIFFUSION and os.path.exists(os.path.join(ICI, "pages", "errata.html"))
if not ERRATA:
    PAGES = [p for p in PAGES if p[0] != "errata.html"]
    if not DIFFUSION:
        print("errata.html absent de _sources/pages : version annotée produite sans page des corrections.")

TYPES_DEF = {"Définition", "Notation", "Convention", "Exemple"}
# énoncés composés en italique, selon l'usage
TYPES_ITALIQUE = {"Théorème", "Proposition", "Lemme", "Corollaire"}


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = re.sub(r"<[^>]+>", "", s)
    s = re.sub(r"\$[^$]*\$", "", s)
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()
    return s or "section"


def lire_page(nom):
    with open(os.path.join(ICI, "pages", nom), encoding="utf-8") as f:
        src = f.read()
    m = re.match(r"\s*<!--(.*?)-->", src, re.S)
    meta = {}
    if m:
        for ligne in m.group(1).strip().splitlines():
            if ":" in ligne:
                k, v = ligne.split(":", 1)
                meta[k.strip()] = v.strip()
        src = src[m.end():]
    return meta, src


def attr(s, nom):
    m = re.search(nom + r'="([^"]*)"', s)
    return m.group(1) if m else ""


def echapper_maths(corps):
    """Dans les formules $...$ et $$...$$, « <A » serait lu comme une balise HTML : on écrit &lt;."""
    return re.sub(r"\$\$.*?\$\$|\$[^$\n]+?\$",
                  lambda m: re.sub(r"<(?=[A-Za-z/!])", "&lt;", m.group(0)), corps, flags=re.S)


def inclure(m):
    """<inclure fichier="assets/programmes/x.py" de="..." a="..." titre="..."/> : code source recopié tel quel."""
    a = m.group(1)
    chemin = attr(a, "fichier")
    with open(os.path.join(os.path.dirname(ICI), chemin), encoding="utf-8") as f:
        lignes = f.read().split("\n")
    de, jusqu = attr(a, "de"), attr(a, "a")
    if de:
        i = next(k for k, l in enumerate(lignes) if de in l)
        j = next((k for k in range(i + 1, len(lignes)) if jusqu and jusqu in lignes[k]), len(lignes))
        lignes = lignes[i:j]
    while lignes and not lignes[-1].strip():
        lignes.pop()
    import textwrap
    texte = html.escape(textwrap.dedent("\n".join(lignes)), quote=False)
    nom = os.path.basename(chemin)
    titre = attr(a, "titre") or ("Code complet de <code>%s</code>" % nom if not de else "Extrait de <code>%s</code>" % nom)
    ouvert = " open" if attr(a, "ouvert") else ""
    return ('<details class="source"%s><summary>%s (%d lignes) · <a href="%s" download>télécharger le fichier</a></summary>'
            '<pre><code>%s</code></pre></details>' % (ouvert, titre, len(lignes), chemin, texte))


def transformer(corps, page, index_res):
    if DIFFUSION:
        corps = re.sub(r"<err(?:\s[^>]*)?>.*?</err>\s*", "", corps, flags=re.S)
        corps = re.sub(r"<brouillon>.*?</brouillon>", "", corps, flags=re.S)
        corps = corps.replace("<diffusion>", "").replace("</diffusion>", "")
    else:
        corps = re.sub(r"<diffusion>.*?</diffusion>", "", corps, flags=re.S)
        corps = corps.replace("<brouillon>", "").replace("</brouillon>", "")
    corps = echapper_maths(corps)
    corps = re.sub(r"<inclure\b([^>]*)/>", inclure, corps)
    def res(m):
        a = m.group(1)
        typ, nom, ident = attr(a, "type") or "Théorème", attr(a, "nom"), attr(a, "id")
        if not ident:
            ident = slug(nom)
        index_res.append((nom, typ, page, ident))
        cls = "definition" if typ in TYPES_DEF else "theoreme"
        if attr(a, "sansphilo"):
            cls += " sans-philo"
        if typ in TYPES_ITALIQUE:
            cls += " italique"
        # une attribution datée en fin de nom, « (Turing, 1936) », passe sur la ligne du type
        attribution = ""
        m2 = re.match(r"(.+?)\s*\(([^()]{0,70}\b\d{4}\b[^()]{0,40})\)$", nom)
        if m2:
            nom = m2.group(1)
            attribution = ' <span class="attribution">— %s</span>' % m2.group(2)
        return ('<div class="resultat %s" id="%s"><div class="entete-res"><div class="type">%s%s</div>'
                '<div class="nom">%s</div></div>' % (cls, ident, typ, attribution, nom))
    corps = re.sub(r"<res\b([^>]*)>(.*?)</res>",
                   lambda m: "<res%s>%s</res>" % (m.group(1) if "<philo>" in m.group(2) else m.group(1) + ' sansphilo="1"', m.group(2)),
                   corps, flags=re.S)
    corps = re.sub(r"<res\b([^>]*)>", res, corps)
    corps = corps.replace("</res>", "</div>")
    corps = re.sub(r"<enonce>", '<div class="enonce">', corps)
    for n in ("philo", "tech", "techno"):
        corps = re.sub(r"<%s>" % n, '<div class="niveau" data-niveau="%s">' % n, corps)
    corps = re.sub(r"</(enonce|philo|tech|techno)>", "</div>", corps)
    corps = re.sub(r"<err((?:\s[^>]*)?)>", lambda m: '<div class="erreur-ebauche" data-src="%s">' % (attr(m.group(1) or "", "src") or "ebauche"), corps).replace("</err>", "</div>")
    corps = re.sub(r"<preuve>", '<div class="preuve">', corps).replace("</preuve>", "</div>")
    # récits propres à un niveau : <clair> (philosophique seul), <atelier titre="..."> (technologique seul)
    corps = corps.replace("<clair>", '<div class="seulement philo clair">').replace("</clair>", "</div>")
    corps = re.sub(r'<atelier(?:\s+titre="([^"]*)")?>',
                   lambda m: '<div class="seulement techno atelier">' + (
                       '<div class="atelier-titre">Atelier technologique — %s</div>' % m.group(1) if m.group(1) else ""),
                   corps).replace("</atelier>", "</div>")
    # exercices : <exo niveau="1|2|3" titre="..." id="..."> énoncé <corrige>...</corrige> </exo>
    compteur = [0]
    def exo(m):
        a = m.group(1)
        compteur[0] += 1
        niv = int(attr(a, "niveau") or "1")
        ident = attr(a, "id") or "exercice-%d" % compteur[0]
        t = attr(a, "titre")
        legende = ""
        if compteur[0] == 1:
            legende = ('<p class="legende-exo">Niveaux : ★ application directe du cours, ★★ exercice standard, '
                       '★★★ approfondissement. Les corrections sont masquées : cliquer sur « Correction » pour les afficher.</p>')
        return ('%s<div class="exercice" id="%s"><div class="entete-exo"><span class="etoiles" title="niveau %d">%s</span>'
                '<span class="nom-exo">Exercice %d%s</span></div><div class="corps-exo">'
                % (legende, ident, niv, "★" * niv, compteur[0], (" — " + t) if t else ""))
    corps = re.sub(r"<exo\b([^>]*)>", exo, corps)
    corps = corps.replace("</exo>", "</div></div>")
    corps = corps.replace("<corrige>", '<details class="corrige"><summary>Correction</summary><div class="texte-corrige">')
    corps = corps.replace("</corrige>", "</div></details>")
    # identifiants des sections h2/h3
    toc = []
    vus = set()

    def titre(m):
        niv, attrs, txt = m.group(1), m.group(2), m.group(3)
        ident = attr(attrs, "id") or slug(txt)
        base, k = ident, 2
        while ident in vus:
            ident = "%s-%d" % (base, k)
            k += 1
        vus.add(ident)
        if niv == "2":
            toc.append((ident, re.sub(r"<[^>]+>", "", txt)))
        return '<h%s id="%s">%s</h%s>' % (niv, ident, txt, niv)
    corps = re.sub(r"<h([23])((?:\s[^>]*)?)>(.*?)</h\1>", titre, corps, flags=re.S)
    return corps, toc


ICONE_LUNE = ('<svg class="ic-lune" aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
              'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>')
ICONE_SOLEIL = ('<svg class="ic-soleil" aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
                'stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="4.2"/><path d="M12 2.5v2.4M12 19.1v2.4M2.5 12h2.4M19.1 12h2.4'
                'M5.3 5.3L7 7M17 17l1.7 1.7M5.3 18.7L7 17M17 7l1.7-1.7"/></svg>')


def espaces_insecables(h):
    """Espaces insécables devant : ; ? ! » et après «, hors balises, formules et code (typographie française)."""
    morceaux = re.split(r"(<(pre|code|script|style|textarea|svg)\b.*?</\2>|<[^>]*>|\$\$.*?\$\$|\$[^$\n]+?\$)", h, flags=re.S)
    sortie = []
    for i in range(0, len(morceaux), 3):
        sortie.append(re.sub(r"« ", "«\u00a0", re.sub(r" (?=[:;?!»](?:[\s)»,.]|$))", "\u00a0", morceaux[i])))
        if i + 1 < len(morceaux):
            sortie.append(morceaux[i + 1])
    return "".join(sortie)


def gabarit(meta, corps, toc, nom, precedent, suivant, sommaire, groupe=None, num=None, total=0):
    """precedent et suivant : (page, titre, numéro de chapitre ou None) ; num : numéro du chapitre, None hors chapitres."""
    titre = meta.get("titre", "")
    tete_titre = "Calculabilité" if nom == "index.html" else titre + " · Calculabilité"
    prereq = ""
    if meta.get("prerequis"):
        liens = []
        for item in meta["prerequis"].split(";"):
            if "|" in item:
                f, l = item.split("|", 1)
                liens.append('<a href="%s">%s</a>' % (f.strip(), l.strip()))
            else:
                liens.append(item.strip())
        prereq = '<div class="prerequis"><strong>Pré-requis</strong>%s</div>' % " · ".join(liens)
    toc_html = ""
    if len(toc) >= 3 and nom != "index.html":
        toc_html = '<nav class="toc-locale" aria-label="Dans ce chapitre"><strong>Dans ce chapitre</strong><ol>%s</ol></nav>' % "".join(
            '<li><a href="#%s">%s</a></li>' % (i, t) for i, t in toc)
    def voisin(v, classe, modele):
        if not v:
            return "<span></span>"
        page, titre_v, n = v
        return '<a class="%s" href="%s"><small>%s</small>%s</a>' % (classe, page, modele % (" · chap. %d" % n if n else ""), titre_v)
    nav = '<nav class="nav-chap" aria-label="Chapitres voisins">%s%s</nav>' % (
        voisin(precedent, "precedent", "← précédent%s"), voisin(suivant, "suivant", "suivant%s →"))
    philo_tout = bool(meta.get("philo_tout"))
    surtitre = progression = position = ""
    if num:
        surtitre = '<p class="surtitre">%s · chapitre %d</p>' % (groupe, num)
        position = '<p class="position">chapitre %d sur %d</p>' % (num, total)
        progression = '<div class="progression" aria-hidden="true"><div style="width:%.4g%%"></div></div>' % (100 * num / total)
    elif groupe == "Annexes":
        surtitre = '<p class="surtitre">Annexe</p>'
    marge = ""
    if prereq or toc_html or position:
        marge = '<aside class="marge%s" aria-label="Repères du chapitre">%s%s%s</aside>' % (
            " philo-tout" if philo_tout else "", prereq, toc_html, position)
    classe_main = (" philo-tout" if philo_tout else "") + (" numerote" if num else "")
    chapo = '<p class="chapo%s">%s</p>' % (" pas-philo" if meta.get("chapo_clair") else "", meta["chapo"]) if meta.get("chapo") else ""
    if meta.get("chapo_clair"):
        chapo += '<p class="chapo seulement philo">%s</p>' % meta["chapo_clair"]
    return """<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="author" content="Frédéric Prost et Claude">
<title>{tete_titre}</title>
<link rel="stylesheet" href="assets/katex/katex.min.css">
<link rel="stylesheet" href="assets/style.css">
<script>try{{var t=localStorage.getItem('calc-theme');if(t)document.documentElement.setAttribute('data-theme',t);}}catch(e){{}}document.documentElement.classList.add('js');</script>
</head>
<body>
<header class="entete"><div class="entete-int">
  <button type="button" class="btn-menu">sommaire</button>
  <a class="titre-site" href="index.html">calculabilité <span class="version">v2</span></a>
  <div class="recherche" role="search">
    <label for="champ-recherche">Chercher un résultat ou un chapitre</label>
    <svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>
    <input type="search" id="champ-recherche" placeholder="Chercher un théorème, une définition…" autocomplete="off" autocapitalize="off" spellcheck="false" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="liste-recherche">
    <div class="resultats-recherche" hidden><ul id="liste-recherche" role="listbox" aria-label="Résultats de la recherche"></ul><p class="bilan-recherche" role="status"></p></div>
  </div>
  <div class="selecteur" role="group" aria-label="Niveau de lecture">
    <button type="button" data-niveau="philo" title="Sens et implications"><span class="pastille philo" aria-hidden="true"></span>philosophique</button>
    <button type="button" data-niveau="tech" title="Preuves mathématiques"><span class="pastille tech" aria-hidden="true"></span>technique</button>
    <button type="button" data-niveau="techno" title="Constructions complètes, machines de Turing"><span class="pastille techno" aria-hidden="true"></span>technologique</button>
    <button type="button" data-niveau="tout" title="Afficher les trois niveaux">tout</button>
  </div>
  <button type="button" class="btn-theme" aria-label="Changer de thème" title="Clair / sombre">{icones}</button>
</div>{progression}</header>
<div class="page">
<nav class="sommaire" aria-label="Sommaire">{sommaire}</nav>
{marge}
<main class="contenu{classe_main}">
{surtitre}
<h1>{titre}</h1>
{chapo}
{corps}
{nav}
<footer class="pied">Calculabilité — manuel à trois niveaux de lecture. {credit} Texte sous licence <a href="https://creativecommons.org/licenses/by-sa/4.0/deed.fr" rel="license">CC BY-SA 4.0</a>, code sous licence MIT. Les mathématiques sont rendues par KaTeX (licence MIT), embarqué localement : le site se lit sans connexion.</footer>
</main>
</div>
<script src="assets/katex/katex.min.js"></script>
<script src="assets/katex/contrib/auto-render.min.js"></script>
<script src="assets/turing.js"></script>
<script src="assets/lambda.js"></script>
<script src="assets/pcp.js"></script>
<script src="assets/automates.js"></script>
<script src="assets/niveaux.js"></script>
<script src="assets/widgets.js"></script>
<script src="assets/index-resultats.js"></script>
<script src="assets/recherche.js"></script>
</body>
</html>
""".format(tete_titre=html.escape(tete_titre), titre=titre, chapo=chapo, marge=marge, surtitre=surtitre, progression=progression, icones=ICONE_LUNE + ICONE_SOLEIL,
           corps=corps, nav=nav, sommaire=sommaire, classe_main=classe_main,
           credit="Auteurs : Frédéric Prost et Claude." if DIFFUSION else "Auteurs : Frédéric Prost et Claude. Première version HTML d’après l’ébauche de Frédéric Prost (2020), les notes de cours (2021) et le polycopié de Ch. Boitet, complétée et vérifiée.")


SOURCES_ERR = [
    ("ebauche", "Ébauche du manuel (PDF)", "dans l’ébauche"),
    ("notes", "Notes de cours « Modèles de calcul » (F. Prost, 2021)", "dans les notes de cours"),
    ("boitet", "Polycopié « Récursivité, calculabilité » (Ch. Boitet, 1983-1987)", "dans le polycopié de Ch. Boitet"),
]


def collecter_errata(sources, metas):
    """Rassemble toutes les corrections <err> des pages, par document source, avec un lien vers leur contexte."""
    par_source = {k: [] for k, _, _ in SOURCES_ERR}
    for nom, _ in PAGES:
        if nom == "errata.html":
            continue
        ctx_id, ctx_nom = "", metas[nom]["titre"]
        for m in re.finditer(r"<res\b([^>]*)>|<h2([^>]*)>(.*?)</h2>|<err((?:\s[^>]*)?)>(.*?)</err>", sources[nom], flags=re.S):
            if m.group(1) is not None:
                ctx_id = attr(m.group(1), "id") or slug(attr(m.group(1), "nom"))
                ctx_nom = attr(m.group(1), "nom")
            elif m.group(3) is not None:
                ctx_id = attr(m.group(2) or "", "id") or slug(m.group(3))
                ctx_nom = re.sub(r"<[^>]+>", "", m.group(3))
            else:
                src = attr(m.group(4) or "", "src") or "ebauche"
                par_source[src].append((nom, '<li><p class="contexte"><a href="%s#%s">%s</a></p>%s</li>' % (nom, ctx_id, ctx_nom, m.group(5).strip())))
    h, resume = "", []
    for k, titre, court in SOURCES_ERR:
        items = par_source[k]
        if not items:
            continue
        resume.append("%d %s" % (len(items), court))
        h += '<h2 id="src-%s">%s</h2>' % (k, titre)
        page = None
        for nom, li in items:
            if nom != page:
                if page is not None:
                    h += "</ol>"
                h += '<h3>%s</h3><ol class="errata">' % metas[nom]["titre"]
                page = nom
            h += li
        h += "</ol>"
    total = sum(len(v) for v in par_source.values())
    return '<p><strong>%d corrections</strong> : %s.</p>' % (total, ", ".join(resume)) + h


def archiver_programmes():
    """assets/programmes.zip : le dossier des programmes Python, prêt à télécharger."""
    import zipfile
    src = os.path.join(os.path.dirname(ICI), "assets", "programmes")
    if not os.path.isdir(src):
        return
    dest = os.path.join(SITE, "assets", "programmes.zip")
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for racine, dossiers, fichiers in os.walk(src):
            dossiers[:] = sorted(d for d in dossiers if d != "__pycache__")
            for f in sorted(fichiers):
                if f.endswith((".py", ".tm", ".md")):
                    chemin = os.path.join(racine, f)
                    z.write(chemin, os.path.join("programmes", os.path.relpath(chemin, src)))
        z.write(os.path.join(os.path.dirname(ICI), "LICENSE-CODE"), "programmes/LICENSE-CODE")


def ecrire_index_recherche(index_res, metas):
    """assets/index-resultats.js : les chapitres, les annexes et tous les résultats, pour assets/recherche.js.
    C'est un script et non un JSON chargé à la demande, pour que la recherche marche aussi en file://."""
    import json
    # n : nom, t : type, p : page, a : ancre, c : libellé du chapitre (pour les pages)
    entrees = [{"n": metas[nom]["titre"], "t": "annexe" if g == "Annexes" else "chapitre", "p": nom, "a": "",
                "c": metas[nom].get("court") or metas[nom]["titre"]} for nom, g in PAGES if g]
    entrees += [{"n": re.sub(r"<[^>]+>", "", n), "t": t.lower(), "p": p, "a": i} for n, t, p, i in index_res]
    with open(os.path.join(SITE, "assets", "index-resultats.js"), "w", encoding="utf-8") as f:
        f.write("/* Produit par _sources/build.py : ne pas modifier à la main. */\nwindow.INDEX_RESULTATS = [\n"
                + ",\n".join(json.dumps(e, ensure_ascii=False) for e in entrees) + "\n];\n")


def construire():
    archiver_programmes()
    metas = {}
    sources = {}
    for nom, _ in PAGES:
        metas[nom], sources[nom] = lire_page(nom)
    # sommaire
    def sommaire(actif):
        h, groupe, num = "", None, 0
        h += '<ul><li><a href="index.html"%s>Accueil et mode d’emploi</a></li></ul>' % (
            ' aria-current="page"' if actif == "index.html" else "")
        for nom, g in PAGES[1:]:
            if g != groupe:
                if groupe is not None:
                    h += "</ol>"
                h += "<h2>%s</h2><ol>" % g
                groupe = g
            court = metas[nom].get("court") or metas[nom].get("titre")
            pref = ""
            if g != "Annexes":
                num += 1
                pref = '<span class="num">%d</span>' % num
            h += '<li><a href="%s"%s>%s%s</a></li>' % (nom, ' aria-current="page"' if nom == actif else "", pref, court)
        return h + "</ol>"
    index_res = []
    rendus = {}
    if ERRATA:
      sources["errata.html"] = sources["errata.html"].replace("<!--ERRATA-->", collecter_errata(sources, metas))
    for nom, _ in PAGES:
        corps, toc = transformer(sources[nom], nom, index_res)
        rendus[nom] = (corps, toc)
    ecrire_index_recherche(index_res, metas)
    # index alphabétique des résultats, injecté dans l'accueil
    def cle(t):
        return unicodedata.normalize("NFKD", re.sub(r"<[^>]+>|\$", "", t[0])).encode("ascii", "ignore").decode().lower()
    alpha = "".join('<li><a href="%s#%s">%s</a> <small>(%s)</small></li>' % (p, i, n, t.lower())
                    for n, t, p, i in sorted(index_res, key=cle))
    corps, toc = rendus["index.html"]
    corps = corps.replace("<!--INDEX-ALPHA-->", '<ul class="alpha">%s</ul>' % alpha)
    themes = ""
    groupe = None
    for nom, g in PAGES[1:]:
        if g != groupe:
            if groupe is not None:
                themes += "</ul></div>"
            themes += '<div class="carte"><h4>%s</h4><ul>' % g
            groupe = g
        themes += '<li><a href="%s">%s</a></li>' % (nom, metas[nom].get("court") or metas[nom]["titre"])
    themes += "</ul></div>"
    corps = corps.replace("<!--THEMES-->", '<div class="cartes">%s</div>' % themes)
    rendus["index.html"] = (corps, toc)
    chapitres = [nom for nom, g in PAGES if g not in (None, "Annexes")]
    numero = {nom: i for i, nom in enumerate(chapitres, 1)}
    def voisin(k):
        if not 0 <= k < len(PAGES):
            return None
        nom = PAGES[k][0]
        return nom, metas[nom]["titre"], numero.get(nom)
    for k, (nom, g) in enumerate(PAGES):
        corps, toc = rendus[nom]
        sortie = gabarit(metas[nom], espaces_insecables(corps), toc, nom, voisin(k - 1), voisin(k + 1), sommaire(nom), g, numero.get(nom), len(chapitres))
        with open(os.path.join(SITE, nom), "w", encoding="utf-8") as f:
            f.write(sortie)
    print("%d pages, %d résultats indexés" % (len(PAGES), len(index_res)))


if __name__ == "__main__":
    construire()
