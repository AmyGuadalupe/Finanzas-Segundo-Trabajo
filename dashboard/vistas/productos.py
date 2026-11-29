"""Productos académicos principales: journal, póster principal, presentación y paquete general."""
from __future__ import annotations

import html

import streamlit as st

import portal_config as pc
from vistas import comunes as cm


def _miniatura(d: dict, etiqueta: str, ancha: bool = False) -> None:
    url, local = d.get("miniatura", ""), pc.ruta_asset(d.get("miniatura", ""))
    if local:
        st.image(str(local), width="stretch")  # el icono de pantalla completa de st.image amplía la imagen
    elif pc.es_url(url):
        st.image(url, width="stretch")
    else:
        st.markdown(f"<div class='fm-miniatura {'ancha' if ancha else ''}'><b>{html.escape(etiqueta[:1])}</b>Vista previa pendiente</div>", unsafe_allow_html=True)


def _tarjeta(clave: str, d: dict, icono: str, ancha: bool = False) -> None:
    st.markdown(f"<div class='fm-prod'><h4 style='margin:0 0 4px;font-family:var(--serif)'>{html.escape(d['titulo'])}</h4>"
                f"{cm.chip_estado(d.get('estado', 'pendiente'))}</div>", unsafe_allow_html=True)
    _miniatura(d, d["titulo"], ancha)
    st.caption(d["descripcion"])
    vis = d.get("visualizacion_url", "")
    if pc.es_url(vis):
        cm.enlace_texto("Abrir PDF", pc.url_visor(vis))
    cm.descarga_repositorio("Descargar PDF", d.get("descarga_pdf_url", ""), d.get("ruta_pdf", ""), f"pdf_{clave}", d.get("nombre_descarga_pdf", ""))
    cm.descarga_repositorio("Proyecto fuente editable (ZIP)", d.get("proyecto_zip_url", ""), d.get("ruta_zip", ""), f"zip_{clave}", d.get("nombre_descarga_zip", ""))


def render() -> None:
    pr = pc.documentos()["productos"]
    st.markdown("<h2 style='margin-top:2rem'>Productos académicos principales</h2>", unsafe_allow_html=True)
    st.caption("Documentos publicados en GitHub; enlaces fijados a la versión comprobada del repositorio.")
    st.caption("La biblioteca de antecedentes está en el menú circular, en Antecedentes.")
    c = st.columns(2, gap="medium")
    with c[0]:
        _tarjeta("journal", pr["journal"], "article")
    with c[1]:
        _tarjeta("poster", pr["poster_principal"], "image")
    with c[0]:
        _tarjeta("presentacion", pr["presentacion"], "slideshow", ancha=True)
    with c[1]:
        _tarjeta("matriz", pr["matriz"], "article")
    g = pr["paquete_general"]
    st.markdown("<div class='fm-bloque' style='margin-top:14px'><h4>Colección de 34 proyectos editables "
                f"{cm.chip_estado(g.get('estado', 'pendiente'))}</h4><p class='vacio'>{html.escape(g['descripcion'])} "
                "Los proyectos se desarrollan en Typst, sin perjuicio de los requisitos de LaTeX de la consigna docente.</p></div>", unsafe_allow_html=True)
    if pc.es_url(g.get("carpeta_url")):
        cm.enlace_texto("Abrir los proyectos editables en GitHub", g["carpeta_url"])
    st.markdown("### Carpetas de entrega")
    for carpeta in pc.documentos()["carpetas"]:
        cm.enlace_texto(carpeta["titulo"], carpeta["url"])
        st.caption(carpeta["descripcion"])
