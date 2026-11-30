"""Presentación visual de resultados existentes. No estima ni modifica los datos fuente."""
from __future__ import annotations

import html
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import graficos as gr
from lectura_resultados import hallazgos_oficiales


def _accent(p):
    return '#A9506C' if p.get('modo') == 'dark' else '#783B50'


def _numero(x, dec=3):
    return f'{x:.{dec}f}'.replace('.', ',').replace('-', '−')


def mostrar_protagonistas(t2, t3, t14, p):
    import streamlit as st
    mejores, tc, contrastes = hallazgos_oficiales(t2, t3, t14)
    st.markdown('### ¿Qué nos dice la investigación?')
    st.caption('Panel completo · resultados oficiales de las tablas 2, 3 y 14. No cambian con los filtros.')
    bloques = []
    for moneda, tipo, sharpe, n in mejores:
        bloques.append((f'Mayor Sharpe mediano · {moneda}', _numero(sharpe), f'{tipo} · {n} fondos-series', 'Comparación descriptiva, no recomendación.'))
    if tc is not None:
        bloques.append(('Tipo de cambio · coeficiente', _numero(tc['coeficiente']), f"p = {_numero(tc['p_valor'], 4)} · R² = {_numero(tc['r2'])}", f"IC 95 %: [{_numero(tc['ic95_inf'])}; {_numero(tc['ic95_sup'])}]. Asociación, no causalidad."))
    if contrastes is not None:
        detalle = ' · '.join(f'{r.moneda}: {r.tipo} ({_numero(r.diferencia_media_pp)} pp)' for r in contrastes.itertuples())
        bloques.append(('Contrastes frente a Deuda', f'{len(contrastes)}/{len(t14)}', 'p ajustado de Holm < 0,05', detalle or 'Ningún contraste significativo al 5 %.'))
    if not bloques:
        st.info('Tablas oficiales no disponibles.')
        return
    # Estilos limitados a este componente. Sin cambios en CSS global.
    tarjetas = []
    for titulo, valor, linea, nota in bloques:
        a,b,c,d = map(html.escape, (titulo, valor, linea, nota))
        tarjetas.append(f'<div style="min-width:0;padding:18px 16px;border:1px solid {p["eje"]};border-top:4px solid {_accent(p)};border-radius:12px;background:{p["superficie"]};display:flex;flex-direction:column;gap:8px"><div style="font-size:.8rem;font-weight:650;color:{p["texto2"]}">{a}</div><div style="font-size:2.15rem;line-height:1.15;letter-spacing:-.04em;font-weight:750;color:{p["texto"]}">{b}</div><div style="font-size:.85rem;font-weight:600;color:{p["texto"]}">{c}</div><div style="font-size:.76rem;line-height:1.5;color:{p["texto2"]}">{d}</div></div>')
    st.markdown('<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,200px),1fr));gap:12px;margin:8px 0 16px">'+''.join(tarjetas)+'</div>',unsafe_allow_html=True)
    st.caption('Los contrastes se refieren al exceso mensual frente a Deuda, no a una prueba global de superioridad de un tipo de fondo.')


def figura_comparacion_oficial(t2, p):
    """Medianas entre series de la tabla 2; nunca agrega PEN con USD."""
    if t2 is None or t2.empty:
        return gr._vacio(p, 'Comparación de categorías', 'Tabla 2 no disponible')
    monedas = gr._monedas(t2)
    if not monedas:
        return gr._vacio(p, 'Comparación de categorías', 'Sin monedas disponibles')
    medidas = [('rent_mediana', 'Rentabilidad anualizada', 100, ' %'), ('vol_mediana', 'Volatilidad anualizada', 100, ' %'), ('sharpe_mediana', 'Sharpe', 1, '')]
    fig = make_subplots(rows=len(monedas),cols=3,shared_yaxes='rows',horizontal_spacing=.075,vertical_spacing=.20 if len(monedas)>1 else .1,
                        subplot_titles=[f'{mon} · {titulo}' for mon in monedas for _,titulo,_,_ in medidas])
    for i, mon in enumerate(monedas,1):
        d=t2[t2.moneda.eq(mon)].set_index('tipo').reindex([t for t in gr.ORDEN_TIPOS if t in set(t2.loc[t2.moneda.eq(mon),'tipo'])]).reset_index()
        for j,(col,titulo,escala,sufijo) in enumerate(medidas,1):
            q=d.dropna(subset=[col]); v=q[col]*escala
            fig.add_trace(go.Bar(x=v.to_numpy(),y=q.tipo.tolist(),orientation='h',marker_color=[gr.color_tipo(t,p) for t in q.tipo],
                customdata=q[['unidades']].to_numpy(), text=[_numero(a,2)+sufijo for a in v],textposition='auto',
                hovertemplate=f'%{{y}} · {mon}<br>{titulo}: %{{x:.3f}}{sufijo}<br>Fondos-series: %{{customdata[0]}}<extra></extra>'),row=i,col=j)
            fig.update_xaxes(ticksuffix=sufijo,showgrid=True,gridcolor=p['rejilla'],zeroline=True,zerolinecolor=p['eje'],row=i,col=j)
            fig.update_yaxes(autorange='reversed',showgrid=False,row=i,col=j)
    gr.estilo(fig,p,'Rentabilidad, riesgo y recompensa por tipo de fondo','Tabla 2 oficial · medianas entre fondos-series · monedas separadas',alto=250*len(monedas)+90,leyenda=False,paneles=True)
    fig.update_xaxes(showgrid=True,gridcolor=p['rejilla'],zeroline=True,zerolinecolor=p['eje'])
    fig.update_yaxes(showgrid=False)
    fig.update_layout(bargap=.25,margin=dict(l=10,r=24,t=100,b=26))
    return fig


def animar_series(fig, p, reducir=False, referencia=None):
    """Reproducción mensual de series temporales, con extremo móvil y control de fecha.

    Las fechas y valores de cada cuadro son prefijos de las observaciones reales;
    se conservan también las marcas de calidad y el hover. No se imputan datos.
    El estado inicial es completo y el último cuadro reproduce el original.
    """
    if reducir or not fig.data:
        return fig
    trazas=[]
    for i,t in enumerate(fig.data):
        if t.type != 'scatter' or t.x is None or not len(t.x):
            continue
        fechas_t=pd.to_datetime(list(t.x), errors='coerce')
        if fechas_t.isna().any():
            continue
        trazas.append((i,t,fechas_t))
    if not trazas:
        return fig
    fechas=sorted({f for _,_,ft in trazas for f in ft})
    if len(fechas)<2:
        return fig
    cuadros=[]
    indices=[i for i,_,_ in trazas]
    for fecha in fechas:
        datos=[]
        for _,t,ft in trazas:
            ix=np.flatnonzero(ft<=fecha)
            kw=dict(x=[t.x[k] for k in ix],y=[t.y[k] for k in ix])
            if t.customdata is not None:
                kw['customdata']=[t.customdata[k] for k in ix]
            if 'lines' in (t.mode or ''):
                # Un símbolo viaja con la última observación de cada serie.
                # Los tamaños se restauran al final; las marcas de calidad
                # independientes nunca se sustituyen.
                original=t.marker.size
                if isinstance(original,(list,tuple,np.ndarray)):
                    tamanos=[original[k] for k in ix]
                else:
                    tamanos=[0]*len(ix)
                validos=[j for j,k in enumerate(ix) if pd.notna(t.y[k]) and np.isfinite(float(t.y[k]))]
                if validos and fecha != fechas[-1]:
                    tamanos[validos[-1]]=11
                kw['mode']='lines+markers'
                kw['marker']=dict(size=tamanos, color=t.line.color, symbol=t.marker.symbol or 'circle',
                                  line=dict(color=p['superficie'],width=1))
            datos.append(go.Scatter(**kw))
        cuadros.append(go.Frame(name=fecha.strftime('%Y-%m-%d'),data=datos,traces=indices))
    fig.frames=cuadros
    fig.update_xaxes(range=[fechas[0].isoformat(),fechas[-1].isoformat()],autorange=False)
    for eje in {t.yaxis or 'y' for _,t,_ in trazas}:
        vals=[float(v) for _,t,_ in trazas if (t.yaxis or 'y')==eje for v in t.y if pd.notna(v) and np.isfinite(float(v))]
        if vals:
            if referencia is not None: vals.append(referencia)
            lo,hi=min(vals),max(vals); margen=max((hi-lo)*.07,.02 if referencia!=100 else 1)
            fig.layout['yaxis'+eje[1:]].update(range=[lo-margen,hi+margen],autorange=False)
    nombres=[q.name for q in cuadros]
    # Cadencia ajustada a la longitud del intervalo; unos 6–9 s en el panel completo.
    duracion=max(95,min(300,8000//len(cuadros)))
    pasos=[dict(method='animate',label=f'{gr.MESES_ES[f.month-1]} {f.year}',
                args=[[nombres[i]],dict(mode='immediate',frame=dict(duration=0,redraw=False),transition=dict(duration=0))])
           for i,f in enumerate(fechas)]
    alto_original=fig.layout.height or 420
    alto_trazado=max(180,alto_original-(fig.layout.margin.t or 0)-(fig.layout.margin.b or 0))
    fig.update_layout(updatemenus=[dict(type='buttons',direction='right',showactive=False,x=0,xanchor='left',y=-104/alto_trazado,yanchor='top',
        bgcolor=p['superficie'],bordercolor=p['eje'],font=dict(color=p['texto'],size=12),buttons=[
            dict(label='▶ Reproducir',method='animate',args=[nombres,dict(mode='immediate',fromcurrent=False,frame=dict(duration=duracion,redraw=False),transition=dict(duration=min(75,duracion-20),easing='linear'))]),
            dict(label='Ⅱ Pausar',method='animate',args=[[None],dict(mode='immediate',frame=dict(duration=0,redraw=False),transition=dict(duration=0))])])],
        sliders=[dict(active=len(fechas)-1,x=0,len=1,y=-34/alto_trazado,yanchor='top',pad=dict(t=0,b=8),
                      currentvalue=dict(prefix='Mes: ',font=dict(color=p['texto'],size=13)),
                      bgcolor=p['rejilla'],activebgcolor=_accent(p),bordercolor=p['eje'],font=dict(color=p['texto2'],size=10),steps=pasos)],
        margin=dict(b=(fig.layout.margin.b or 10)+150),height=alto_original+150)
    return fig


def animar_acumulada(fig,p,reducir=False):
    """Compatibilidad con la mejora anterior y su contrato de pruebas."""
    return animar_series(fig,p,reducir,referencia=100)


def figura_contrastes(t14, p):
    """Intervalos HAC 95 % sin ajuste simultáneo; decisión según p de Holm."""
    if t14 is None or t14.empty:
        return gr._vacio(p,'Contrastes frente a Deuda','Sin contrastes disponibles')
    d=t14.dropna(subset=['diferencia_media_pp','ic95_inf_pp','ic95_sup_pp','p_holm']).copy()
    if d.empty:
        return gr._vacio(p,'Contrastes frente a Deuda','Sin intervalos disponibles')
    d['etiqueta']=d.moneda+' · '+d.tipo
    fig=go.Figure()
    for significativo, nombre, color, simbolo in [(True,'p Holm < 0,05',_accent(p),'diamond'),(False,'p Holm ≥ 0,05',p['texto2'],'circle-open')]:
        q=d[d.p_holm.lt(.05).eq(significativo)]
        if q.empty: continue
        fig.add_trace(go.Scatter(x=q.diferencia_media_pp,y=q.etiqueta,mode='markers',name=nombre,
            marker=dict(size=13,color=color,symbol=simbolo,line=dict(width=2,color=color)),
            error_x=dict(type='data',symmetric=False,array=q.ic95_sup_pp-q.diferencia_media_pp,arrayminus=q.diferencia_media_pp-q.ic95_inf_pp,color=color,thickness=2,width=5),
            customdata=q[['p_holm','ic95_inf_pp','ic95_sup_pp','n_meses']].to_numpy(),
            hovertemplate='%{y}<br>Diferencia: %{x:+.3f} pp<br>IC 95 %: [%{customdata[1]:.3f}; %{customdata[2]:.3f}]<br>p Holm: %{customdata[0]:.4f}<br>Meses: %{customdata[3]}<extra></extra>'))
    fig.add_vline(x=0,line=dict(color=p['texto2'],dash='dot',width=1.5))
    gr.estilo(fig,p,'¿Qué categorías difieren de Deuda?','Tabla 14 oficial · HAC(3) · decisión con ajuste de Holm',alto=max(330,45*len(d)+145))
    fig.update_yaxes(categoryorder='array',categoryarray=d.etiqueta.tolist()[::-1],showgrid=False)
    fig.update_xaxes(title='Diferencia media mensual del exceso (puntos porcentuales)',showgrid=True,gridcolor=p['rejilla'])
    return fig


def mostrar_hipotesis(t3,p):
    """Lectura de H0: beta=0 de los tres factores principales, no causal."""
    import streamlit as st
    import econometria as eco
    if t3 is None or t3.empty:
        return
    st.markdown('##### Evidencia estadística de los tres factores')
    st.caption('H₀: coeficiente igual a cero · prueba bilateral al 5 % · tabla 3 oficial.')
    columnas=st.columns(3)
    for col, variable in zip(columnas,eco.FACTORES):
        d=t3[t3.variable.eq(variable)]
        if d.empty: continue
        r=d.iloc[0]
        valido=bool(r.get('inferencia_valida',True)) and np.isfinite(r.p_valor)
        decision=('Se rechaza H₀' if r.p_valor<.05 else 'No se rechaza H₀') if valido else 'Inferencia no disponible'
        with col:
            st.metric(eco.NOMBRES[variable].split(' (')[0],_numero(r.coeficiente),border=True,help='Coeficiente del panel completo; no implica causalidad.')
            st.markdown(f'**{decision}**')
            if valido: st.caption(f'p = {_numero(r.p_valor,4)}')
    st.caption('No rechazar H₀ no demuestra ausencia de asociación. Los contrastes de tipos de fondo se presentan por separado.')
