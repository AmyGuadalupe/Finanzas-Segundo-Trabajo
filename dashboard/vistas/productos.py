"""Productos académicos principales: journal, póster principal, presentación y paquete general."""
from __future__ import annotations

import html

import streamlit as st

import portal_config as pc
import nav
from vistas import comunes as cm


def _miniatura(d: dict, etiqueta: str, ancha: bool = False) -> None:
    url, local = d.get("miniatura", ""), pc.ruta_asset(d.get("miniatura", ""))
    if local:
        st.image(str(local), width="stretch")  # el icono de pantalla completa de st.image amplía la imagen
    elif pc.es_url(url):
        st.image(url, width="stretch")
    else:
        st.markdown(f"<div class='fm-miniatura {'ancha' if ancha else ''}'><b>{html.escape(etiqueta[:1])}</b>Vista previa pendiente</div>", unsafe_allow_html=True)


def _boton(etiqueta: str, url: str, icono: str, clave: str, estado: str) -> None:
    if pc.es_url(url):
        st.link_button(etiqueta, url, icon=icono, width="stretch")
    else:
        st.button(etiqueta, icon=icono, disabled=True, width="stretch", key=clave, help=f"No disponible: {pc.estado_visible(estado)[0].lower()}")


def _visor(url: str, titulo: str, clave: str, alto: int = 620) -> None:
    if pc.es_url(url):
        # GitHub impide la incrustación de páginas blob mediante iframe.
        st.link_button(f"Visualizar · {titulo}", pc.url_visor(url), icon=":material/visibility:", width="stretch")
    else:
        st.button(f"Visualizar · {titulo}", icon=":material/visibility_off:", disabled=True, width="stretch", key=f"vis_{clave}")


def _tarjeta(clave: str, d: dict, icono: str, ancha: bool = False, extra_repo: str | None = None) -> None:
    st.markdown(f"<div class='fm-prod'><h4 style='margin:0 0 4px;font-family:var(--serif)'>{html.escape(d['titulo'])}</h4>"
                f"{cm.chip_estado(d.get('estado', 'pendiente'))}</div>", unsafe_allow_html=True)
    _miniatura(d, d["titulo"], ancha)
    st.caption(d["descripcion"])
    vis = d.get("visualizacion_url", "")
    _visor(vis, d["titulo"], clave)
    cm.descarga_repositorio("Descargar PDF", d.get("descarga_pdf_url", ""), d.get("ruta_pdf", ""), f"pdf_{clave}", d.get("nombre_descarga_pdf", ""))
    cm.descarga_repositorio("Proyecto fuente editable (ZIP)", d.get("proyecto_zip_url", ""), d.get("ruta_zip", ""), f"zip_{clave}", d.get("nombre_descarga_zip", ""))
    if extra_repo:
        st.link_button("Repositorio GitHub", extra_repo, icon=":material/code:", width="stretch")


def render() -> None:
    p = pc.portal()
    pr = pc.documentos()["productos"]
    st.markdown("<h2 style='margin-top:2rem'>Productos académicos principales</h2>", unsafe_allow_html=True)
    st.caption("Documentos publicados en GitHub; enlaces fijados a la versión comprobada del repositorio.")
    st.button("Consultar las cinco líneas temáticas y los 30 antecedentes", key="productos_antecedentes", on_click=nav.ir, args=("s1", "antecedentes"), width="stretch")
    c = st.columns(2, gap="medium")
    with c[0]:
        _tarjeta("journal", pr["journal"], "article", extra_repo=p["repositorio_url"])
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
        st.link_button("Abrir los proyectos editables en GitHub", g["carpeta_url"], width="stretch")
    st.markdown("### Carpetas de entrega")
    for carpeta in pc.documentos()["carpetas"]:
        st.caption(carpeta["descripcion"])
        st.link_button(carpeta["titulo"], carpeta["url"], width="stretch")
