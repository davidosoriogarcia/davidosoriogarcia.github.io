#!/usr/bin/env python3
"""Pasa los textos aprobados de 00_Docencia/04_Pagina/ a las páginas del sitio.

Uso, desde cualquier carpeta:
  python3 herramientas/pasar_paginas.py            todas las páginas
  python3 herramientas/pasar_paginas.py Portada    solo las que se nombran, por su archivo sin .md

Lee cada .md con "publicar: sí" y escribe <ruta>/index.qmd con la disposición de su tipo. Los .qmd que escribe no se
editan a mano: el texto se cambia en 04_Pagina/ y el script se corre de nuevo, seguido de "quarto render".
Con cualquier cosa que no reconozca se detiene y no escribe ninguna página.

obras.tsv da, para cada obra de "Publicaciones y ponencias", su año, el título (que es el enlace), la revista o el libro que va
en cursiva y el PDF alojado en documentos/; una obra nueva necesita su fila.
"""
import csv
import glob
import html
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
SITIO = os.path.dirname(AQUI)
URL = r"https?://[^\s<>\"]+[^\s<>\".,;)]"
CORREO = r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"

# Secciones de un texto que todavía no se publican, con la razón. Tampoco quedan ocultas en el repositorio.
SIN_PUBLICAR = {"Software_ATLAS_ti": {"Instalación": "espera el PDF del instructivo (C-docencia-04, actividad 3)"}}


def alto(mensaje):
    sys.exit("No se escribió nada: " + mensaje)


def carpeta_textos():
    for c in glob.glob(os.path.expanduser("~/Library/CloudStorage/GoogleDrive-*/Mi unidad/00_Claude/00_Docencia/04_Pagina")):
        return c
    alto("no encuentro 00_Claude/00_Docencia/04_Pagina.")


def leer(ruta):
    """Devuelve el encabezado como diccionario y el cuerpo como texto."""
    t = open(ruta, encoding="utf-8").read()
    m = re.match(r"---\n(.*?)\n---\n(.*)", t, re.S)
    if not m:
        return None, t
    datos = {}
    for linea in m.group(1).splitlines():
        k, _, v = linea.partition(":")
        datos[k.strip()] = v.strip().strip('"')
    return datos, m.group(2).strip() + "\n"


def linea(t):
    """Markdown de una línea a HTML: enlaces, correos, negrita y cursiva."""
    guardado = []

    def guardar(h):
        guardado.append(h)
        return "\x00%d\x00" % (len(guardado) - 1)

    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: guardar('<a href="%s">%s</a>' % (html.escape(m.group(2)), html.escape(m.group(1), False))), t)
    t = re.sub(r"<?(%s)>?" % CORREO, lambda m: guardar('<a href="mailto:%s">%s</a>' % (m.group(1), m.group(1))), t)
    t = html.escape(t, False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"\*(.+?)\*", r"<em>\1</em>", t)
    return re.sub("\x00(\\d+)\x00", lambda m: guardado[int(m.group(1))], t)


def secciones(cuerpo, nivel=2):
    """Parte el cuerpo en (título, texto) por los encabezados del nivel; lo anterior al primero va con título vacío."""
    partes = re.split(r"(?m)^%s (.+)$" % ("#" * nivel), cuerpo)
    return [("", partes[0].strip())] + [(partes[i].strip(), partes[i + 1].strip()) for i in range(1, len(partes), 2)]


def elementos(texto):
    """Lista de Markdown con líneas de continuación: cada elemento es la lista de sus líneas."""
    salida = []
    for l in texto.splitlines():
        if not l.strip():
            continue
        if l.startswith("- "):
            salida.append([l[2:].strip()])
        elif l.startswith("  ") and salida:
            salida[-1].append(l.strip())
        else:
            alto("línea fuera de una lista: " + l[:80])
    return salida


def tabla(texto):
    filas = [[c.strip() for c in l.strip().strip("|").split("|")] for l in texto.splitlines() if l.strip().startswith("|")]
    return [f for f in filas if not all(re.fullmatch(r":?-+:?", c) for c in f)]


def parrafos(texto):
    return "\n".join("<p>%s</p>" % linea(" ".join(p.split())) for p in re.split(r"\n\s*\n", texto) if p.strip())


def pagina(titulo, clase, cuerpo, miga="", extra="", inicio=False):
    """Un .qmd con su HTML. El h1 lleva la clase title, de donde el buscador toma el título."""
    cab = "" if inicio else '<header id="title-block-header" class="quarto-title-block default">\n%s<h1 class="title">%s</h1>\n</header>\n' % (
        '<p class="miga">%s</p>\n' % miga if miga else "", html.escape(titulo, False))
    return ('---\n# Lo escribe herramientas/pasar_paginas.py desde 00_Docencia/04_Pagina/. No se edita a mano.\n'
            'pagetitle: "%s"\nbody-classes: %s\n---\n\n```{=html}\n%s%s\n%s```\n' % (
                titulo, clase, cab, cuerpo, extra))


def h2(t):
    return "<h2>%s</h2>" % html.escape(t, False)


# ---------------------------------------------------------------- un armador por tipo de página

def portada(d, cuerpo):
    s = secciones(cuerpo)
    bloques = [b for b in re.split(r"\n\s*\n", s[0][1]) if b.strip()]
    if len(bloques) != 2 or not bloques[1].startswith("**"):
        alto("la portada no trae las líneas del cargo y la presentación en negrita.")
    cargo = "<br>\n".join(linea(l.strip()) for l in bloques[0].splitlines())
    puertas = "\n".join('<div class="puerta">\n%s\n<ul>\n%s\n</ul>\n</div>' % (
        h2(t), "\n".join("<li>%s</li>" % linea(e[0]) for e in elementos(x))) for t, x in s[1:])
    return pagina(d["titulo"], "tipo-portada", (
        '<h1 class="title con-red"><img class="principal" src="/marca/Logotipo_principal.svg" alt="" width="340" height="100">'
        '<img class="red" src="/marca/Red_corta_blanco.svg" alt="" width="130" height="101">'
        '<span class="visually-hidden">%s</span></h1>\n'
        '<p class="cargo">%s</p>\n<div class="arena">\n%s\n</div>\n<div class="puertas">\n%s\n</div>\n') % (html.escape(d["titulo"], False), cargo, parrafos(bloques[1]), puertas), inicio=True)


def lista(d, cuerpo):
    filas = []
    for e in elementos(cuerpo):
        filas.append("<li>\n<h2>%s</h2>\n%s\n</li>" % (linea(e[0]), "\n".join(
            '<p%s>%s</p>' % (' class="sec"' if l.startswith("Edición más reciente:") else "", linea(l)) for l in e[1:])))
    return pagina(d["titulo"], "tipo-lista", '<ul class="elementos">\n%s\n</ul>\n' % "\n".join(filas))


def grupo(titulo, texto, abierto, nivel):
    m = re.match(r"(\d+) (proyectos?|trabajos?)\n+", texto)
    if not m:
        alto("el grupo “%s” no trae su conteo." % titulo)
    es = elementos(texto[m.end():])
    if len(es) != int(m.group(1)):
        alto("“%s” anuncia %s y lista %d." % (titulo, m.group(1), len(es)))
    if any(len(e) != 2 for e in es):
        alto("un elemento de “%s” no trae título y línea." % titulo)
    # Los títulos no pasan de tres niveles (manual, §5): bajo un grupo de nivel 3, el nombre va en un párrafo.
    etq = ("h3", "h3") if nivel == 2 else ('p class="nombre"', "p")
    filas = "\n".join('<li>\n<%s>%s</%s>\n<p class="sec">%s</p>\n</li>' % (etq[0], linea(e[0]), etq[1], linea(e[1])) for e in es)
    return '<details class="grupo"%s>\n<summary><h%d>%s</h%d> <span class="n">%s %s</span></summary>\n<ul class="proy">\n%s\n</ul>\n</details>' % (
        " open" if abierto else "", nivel, html.escape(titulo, False), nivel, m.group(1), m.group(2), filas)


def areas(d, cuerpo):
    s = secciones(cuerpo)
    if s[0][1]:
        alto("“Áreas y proyectos” trae texto antes del primer grupo.")
    return pagina(d["titulo"], "tipo-lista", "\n".join(grupo(t, x, i == 0, 2) for i, (t, x) in enumerate(s[1:])) + "\n")


def tesis(d, cuerpo):
    partes = [parrafos(secciones(cuerpo)[0][1])]
    for t, x in secciones(cuerpo)[1:]:
        s = secciones(x, 3)
        partes.append(h2(t) + ("\n" + parrafos(s[0][1]) if s[0][1] else ""))
        partes += [grupo(g, y, i == 0, 3) for i, (g, y) in enumerate(s[1:])]
    return pagina(d["titulo"], "tipo-prosa", "\n".join(partes) + "\n")


def perfil(d, cuerpo):
    partes = []
    for t, x in secciones(cuerpo):
        if t:
            partes.append(h2(t))
        for b in re.split(r"\n\s*\n", x):
            if b.startswith("- "):
                partes.append('<ul class="enlaces">\n%s\n</ul>' % "\n".join("<li>%s</li>" % linea(e[0]) for e in elementos(b)))
            elif b.strip():
                partes.append(parrafos(b))
    return pagina(d["titulo"], "tipo-prosa", "\n".join(partes) + "\n")


def datos_caja(pares):
    return '<div class="caja">\n<dl class="datos">\n%s\n</dl>\n</div>' % "\n".join(
        "<dt>%s</dt>\n<dd>%s</dd>" % (linea(a), linea(b)) for a, b in pares)


def ficha_datos(d, cuerpo):
    partes = []
    for t, x in secciones(cuerpo):
        if t:
            partes.append(h2(t))
        for b in re.split(r"\n\s*\n", x):
            boton = re.fullmatch(r"\*\*(.+?)\.?\*\* \[Botón: (.+?) → `(.+?)`\]", b.strip())
            if boton:
                partes.append('<div class="acceso">\n<h3>%s</h3>\n<p class="con-boton"><a class="boton" href="%s">%s</a></p>\n</div>' % (
                    boton.group(1), boton.group(3), boton.group(2)))
            elif "[Botón" in b:
                alto("botón con una forma que no reconozco: " + b[:80])
            elif b.startswith("|"):
                f = tabla(b)
                if not any(f[0]):
                    partes.append(datos_caja(f[1:]))
                else:
                    partes.append("<table>\n<thead>\n<tr>%s</tr>\n</thead>\n<tbody>\n%s\n</tbody>\n</table>" % (
                        "".join('<th scope="col">%s</th>' % linea(c) for c in f[0]),
                        "\n".join("<tr>%s</tr>" % "".join("<td>%s</td>" % linea(c) for c in r) for r in f[1:])))
            elif b.strip():
                partes.append(parrafos(b))
    return pagina(d["titulo"], "tipo-ficha", "\n".join(partes) + "\n", miga='<a href="/datos/">Datos y encuestas</a>')


def ficha_software(d, cuerpo):
    cuerpo = re.sub(r"\A# .+\n+", "", cuerpo)  # el título ya va en el encabezado
    fuera = SIN_PUBLICAR["Software_ATLAS_ti"]
    partes = []
    for t, x in secciones(cuerpo):
        if t in fuera:
            print("  sin publicar, sección “%s”: %s" % (t, fuera[t]))
            continue
        if t:
            partes.append(h2(t))
        for b in re.split(r"\n\s*\n", x):
            if b.startswith("- "):
                es = elementos(b)
                if all(len(e) == 2 for e in es):
                    partes.append(datos_caja(es))
                elif all(len(e) == 1 for e in es):
                    partes.append('<ul class="enlaces">\n%s\n</ul>' % "\n".join("<li>%s</li>" % linea(e[0]) for e in es))
                else:
                    alto("lista con una forma que no reconozco en la ficha de software.")
            elif b.strip():
                partes.append(parrafos(b))
    if "](#)" in cuerpo and 'href="#"' in "".join(partes):
        alto("la ficha de software conserva un enlace vacío.")
    return pagina(d["titulo"], "tipo-ficha", "\n".join(partes) + "\n", miga='<a href="/software/">Software</a>')


TIPOS = {"Artículo": "Artículos", "Libro": "Libros y capítulos", "Capítulo": "Libros y capítulos", "Ponencia": "Ponencias"}


def publicaciones(d, cuerpo):
    filas = list(csv.DictReader(open(os.path.join(AQUI, "obras.tsv"), encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE))
    s = secciones(cuerpo)
    f = dict(re.findall(r"Filtros por (tipo|área): (.+?)\.(?:\n|\Z)", s[0][1]))
    resto = re.sub(r"Filtros por (tipo|área): .+?\.(\n|\Z)", "", s[0][1]).strip()
    if set(f) != {"tipo", "área"} or resto:
        alto("“Publicaciones y ponencias” no abre solo con sus dos líneas de filtros.")
    tipos = [x.strip() for x in f["tipo"].split(" · ")]
    areas_ = ["Todas"] + [x.strip() for x in f["área"].split(" · ")]
    usadas, anios, n = set(), [], 0
    for anio, x in s[1:]:
        lis = []
        for e in elementos(x):
            if len(e) != 2:
                alto("una obra de %s no trae referencia y línea de tipo." % anio)
            ref, (tipo, _, area) = e[0], e[1].partition(" · ")
            if TIPOS.get(tipo) not in tipos or area not in areas_:
                alto("tipo o área sin filtro: " + e[1])
            m = re.search(r"\s(%s)$" % URL, ref)
            url = m.group(1) if m else ""
            if m:
                ref = ref[:m.start()]
            tras = re.search(r"\(\d{4}\)\. ", ref)
            cand = [r for r in filas if tras and r["anio"] == anio and ref[tras.end():].startswith(r["titulo"])]
            if not cand:
                alto("obra sin fila en obras.tsv: " + ref[:110])
            r = max(cand, key=lambda c: len(c["titulo"]))
            usadas.add((anio, r["titulo"]))
            antes, despues = ref[:tras.end()], ref[tras.end() + len(r["titulo"]):]
            if r["pdf"]:
                if url or not os.path.exists(os.path.join(SITIO, "documentos", r["pdf"])):
                    alto("revise el PDF de: " + r["titulo"])
                url = "/documentos/" + r["pdf"]
            t = html.escape(r["titulo"], False)
            t = '<a href="%s">%s</a>%s' % (html.escape(url), t, " (PDF)" if r["pdf"] else "") if url else t
            despues = html.escape(despues, False)
            if r["cursiva"]:
                c = html.escape(r["cursiva"], False)
                # La última aparición entera: en las ponencias, el nombre de la publicación va después del evento.
                i = despues.rfind(c)
                if i < 0:
                    alto("la cursiva “%s” no está en su obra." % r["cursiva"])
                if tipo != "Ponencia":
                    i = despues.find(c)
                despues = despues[:i] + "<em>" + c + "</em>" + despues[i + len(c):]
            lis.append('<li data-tipo="%s" data-area="%s">\n<span class="tipo">%s</span>\n%s%s%s\n</li>' % (
                TIPOS[tipo], html.escape(area), html.escape(e[1], False), html.escape(antes, False), t, despues))
            n += 1
        anios.append('<div class="anio">\n%s\n<ul class="refs">\n%s\n</ul>\n</div>' % (h2(anio), "\n".join(lis)))
    sobran = {(r["anio"], r["titulo"]) for r in filas} - usadas
    if sobran:
        alto("obras.tsv tiene títulos que no están en el texto: " + "; ".join(" ".join(x) for x in sorted(sobran)))

    print("  %d obras" % n)
    return pagina(d["titulo"], "tipo-referencias", '<div class="filtrar" data-tipos="%s" data-areas="%s" hidden></div>\n%s\n' % (
        html.escape("|".join(tipos)), html.escape("|".join(areas_)), "\n".join(anios)),
        extra=open(os.path.join(AQUI, "filtros_obras.html"), encoding="utf-8").read())


ARMADORES = {
    "Portada": portada, "Areas_y_proyectos": areas, "Publicaciones_y_ponencias": publicaciones,
    "Cursos_y_talleres": lista, "Direccion_de_tesis": tesis, "Software": lista, "Software_ATLAS_ti": ficha_software,
    "Datos_y_encuestas": lista, "Datos_IMIAS": ficha_datos, "Perfil_y_contacto": perfil,
}


def main():
    origen, pedidas, listas = carpeta_textos(), sys.argv[1:], []
    for ruta in sorted(glob.glob(os.path.join(origen, "*.md"))):
        nombre = os.path.basename(ruta)[:-3]
        if nombre == "CLAUDE" or (pedidas and nombre not in pedidas):
            continue
        d, cuerpo = leer(ruta)
        if not d or d.get("publicar") != "sí":
            print("No se publica: " + nombre)
            continue
        if nombre not in ARMADORES:
            alto("“%s” dice publicar: sí y no tiene tipo de página en este script." % nombre)
        if not re.fullmatch(r"/([a-z0-9-]+/)*", d.get("ruta", "")):
            alto("“%s” trae una ruta que no reconozco." % nombre)
        print(nombre + " → " + d["ruta"])
        listas.append((os.path.join(SITIO, d["ruta"].strip("/"), "index.qmd"), ARMADORES[nombre](d, cuerpo)))
    if pedidas and len(listas) != len(pedidas):
        alto("alguna de las páginas pedidas no existe o no se publica.")
    for ruta, texto in listas:
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        with open(ruta, "w", encoding="utf-8") as f:
            f.write(texto)


if __name__ == "__main__":
    main()
