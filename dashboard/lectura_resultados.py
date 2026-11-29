"""Lectura guiada y exploración histórica: solo datos propios, sin reestimar el modelo."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def hallazgos_oficiales(t2, t3, t14):
    """Resultados de las tablas oficiales; sin depender de los filtros de pantalla."""
    mejores = []
    if t2 is not None and not t2.empty:
        for moneda, d in t2.groupby('moneda', sort=True):
            d = d.dropna(subset=['sharpe_mediana'])
            if not d.empty:
                r = d.loc[d.sharpe_mediana.idxmax()]
                mejores.append((moneda, r.tipo, float(r.sharpe_mediana), int(r.unidades)))
    tc = None
    if t3 is not None and not t3.empty:
        d = t3.loc[t3.variable.eq('var_tc')]
        if not d.empty:
            r = d.iloc[0]
            tc = {k: float(r[k]) for k in ['coeficiente', 'p_valor', 'ic95_inf', 'ic95_sup', 'r2']}
    contrastes = None if t14 is None else t14.loc[t14.p_holm.lt(.05)].copy()
    return mejores, tc, contrastes


def frecuencia_historica(df, retorno, umbral_pp):
    """Proporción empírica de filas fondo-serie/mes estrictamente bajo el umbral."""
    col = {'tratada': 'rent_mes', 'original': 'rent_original'}[retorno]
    d = df[['moneda', 'tipo', col]].copy()
    d = d.loc[np.isfinite(d[col])].assign(retorno_pct=lambda x: 100 * x[col])
    d['bajo'] = d.retorno_pct.lt(umbral_pp)
    return (d.groupby(['moneda', 'tipo'], sort=True)
            .agg(n=('bajo', 'size'), bajo=('bajo', 'sum'), mediana=('retorno_pct', 'median'))
            .reset_index().assign(frecuencia=lambda x: 100 * x.bajo / x.n))


def figura_frecuencia(tab, umbral_pp, p):
    monedas = sorted(tab.moneda.unique())
    if not monedas:
        return go.Figure()
    fig = make_subplots(rows=len(monedas), cols=1, subplot_titles=[f'Moneda: {m}' for m in monedas], vertical_spacing=.17)
    for i, moneda in enumerate(monedas, 1):
        d = tab.loc[tab.moneda.eq(moneda)].sort_values('frecuencia')
        fig.add_trace(go.Bar(x=d.frecuencia, y=d.tipo, orientation='h', marker_color='#783B50',
                             customdata=d[['bajo', 'n', 'mediana']].to_numpy(),
                             text=[f'{v:.1f} %' for v in d.frecuencia], textposition='auto',
                             hovertemplate='%{y}<br>Frecuencia: %{x:.2f} %<br>Filas bajo umbral: %{customdata[0]:.0f} de %{customdata[1]:.0f}<br>Mediana mensual: %{customdata[2]:.2f} %<extra></extra>'), row=i, col=1)
        fig.update_xaxes(range=[0, 100], ticksuffix=' %', gridcolor=p['rejilla'], row=i, col=1)
    fig.update_layout(title=f'Retornos mensuales inferiores a {umbral_pp:+.1f} %', showlegend=False,
                      height=250*len(monedas)+95, paper_bgcolor=p['superficie'], plot_bgcolor=p['superficie'],
                      font=dict(color=p['texto']), margin=dict(l=20,r=20,t=75,b=35))
    fig.update_yaxes(automargin=True)
    return fig



def figura_mapa_mensual(cat, p):
    """Retorno mensual medio por categoría, con una escala simétrica y huecos sin imputar."""
    monedas = sorted(cat.moneda.unique())
    if not monedas:
        return go.Figure()
    meses = sorted(cat.mes.unique())
    magnitudes = np.abs(cat.rent.to_numpy(float)*100)
    limite = max(float(np.nanmax(magnitudes)) if np.isfinite(magnitudes).any() else 0, .01)
    fig = make_subplots(rows=len(monedas), cols=1, subplot_titles=[f'Moneda: {m}' for m in monedas], vertical_spacing=.17)
    for i, moneda in enumerate(monedas, 1):
        d = cat.loc[cat.moneda.eq(moneda)]
        z = d.pivot(index='tipo', columns='mes', values='rent').reindex(columns=meses)*100
        n = d.pivot(index='tipo', columns='mes', values='series').reindex(index=z.index, columns=meses)
        fig.add_trace(go.Heatmap(x=meses, y=z.index.tolist(), z=z.to_numpy(), customdata=n.to_numpy(),
                                coloraxis='coloraxis', hoverongaps=False,
                                hovertemplate='%{y}<br>%{x}<br>Retorno medio: %{z:.2f} %<br>Fondos-series: %{customdata:.0f}<extra></extra>'), row=i, col=1)
        fig.update_xaxes(type='category', tickangle=-45, nticks=12, row=i,col=1)
    fig.update_layout(title='Mapa mensual de rentabilidades por tipo de fondo', height=250*len(monedas)+105,
                      coloraxis=dict(cmin=-limite,cmax=limite,cmid=0,colorscale=[[0,'#783B50'],[.5,'#F4EFE7'],[1,'#167D78']],
                                     colorbar=dict(title='Retorno %')),
                      paper_bgcolor=p['superficie'],plot_bgcolor=p['superficie'],font=dict(color=p['texto']),margin=dict(l=20,r=25,t=75,b=55))
    fig.update_yaxes(automargin=True)
    return fig


def mostrar_hallazgos(t2, t3, t14):
    import streamlit as st
    mejores, tc, contrastes = hallazgos_oficiales(t2,t3,t14)
    st.markdown('### ¿Qué nos dice la investigación?')
    st.caption('Lectura del panel completo · resultados oficiales de las tablas 2, 3 y 14. No cambian con los filtros.')
    a, b, c = st.columns(3)
    with a:
        with st.container(border=True):
            st.markdown('**¿Qué tipo destaca por Sharpe?**')
            if mejores:
                for moneda, tipo, sharpe, n in mejores:
                    st.markdown(f'**{moneda}: {tipo} · {sharpe:.3f}**')
                    st.caption(f'Mediana entre {n} fondos-series.')
                st.caption('Comparación descriptiva por moneda, no recomendación de inversión.')
            else:
                st.caption('Tabla 2 no disponible.')
    with b:
        with st.container(border=True):
            st.markdown('**¿Cómo se asocia el tipo de cambio con el retorno?**')
            if tc is not None:
                st.markdown(f"**β = {tc['coeficiente']:.3f}** · p = {tc['p_valor']:.4f}")
                st.caption(f"IC 95 %: [{tc['ic95_inf']:.3f}; {tc['ic95_sup']:.3f}]. Asociación condicional, no causal.")
                st.caption(f"R² del modelo: {tc['r2']:.3f}.")
            else:
                st.caption('Tabla 3 no disponible.')
    with c:
        with st.container(border=True):
            st.markdown('**¿Qué diferencias frente a Deuda son significativas?**')
            if contrastes is not None:
                st.markdown(f'**{len(contrastes)} contrastes** con p ajustado de Holm < 0,05.')
                for r in contrastes.itertuples():
                    st.caption(f'{r.moneda} · {r.tipo}: {r.diferencia_media_pp:+.3f} pp; p ajustado = {r.p_holm:.4f}.')
            else:
                st.caption('Tabla 14 no disponible.')
    st.caption('Los contrastes se refieren al exceso mensual frente a Deuda, no a una prueba global de superioridad de un tipo de fondo.')


def mostrar_galeria(raiz):
    import streamlit as st
    from catalogo_figuras import FIGURAS, resolver
    with st.expander('Figuras oficiales del journal · lectura guiada'):
        disponibles = [(f, *resolver(raiz, f)) for f in FIGURAS]
        disponibles = [x for x in disponibles if x[1] is not None and x[3]]
        if not disponibles:
            st.info('Las figuras oficiales de la versión actualizada no están disponibles.')
            return
        elegido = st.selectbox('Figura', range(len(disponibles)), format_func=lambda i: disponibles[i][2], key='lectura_figura')
        f, ruta, titulo, _ = disponibles[elegido]
        img, nota = st.columns([3,1])
        with img:
            st.image(str(ruta), caption=titulo, width='stretch')
        with nota:
            st.markdown('**Cómo leerla**')
            st.write(f.descripcion)
            st.caption('Fuente: figura oficial de salidas/; panel completo, sin filtros.')
            st.download_button('Descargar figura PNG', data=ruta.read_bytes(), file_name=ruta.name, mime='image/png', key='lectura_png')
