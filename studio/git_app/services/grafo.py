"""services/grafo.py — los carriles del grafo de commits (puro: sin git ni Qt).

Recibe los commits en orden topológico (`git_service.graph_log`: hash, padres…) y añade a cada uno lo que la vista
necesita para dibujar su fila sin mirar las demás:
- `columna`: el carril del nodo;
- `segmentos`: trazos [x0, y0, x1, y1] en coordenadas de carril (x = carril, y ∈ {0, 0.5, 1}: arriba, el nodo, abajo).
  La mitad de arriba lleva los carriles que entran en la fila (los que esperaban este commit van al nodo; los demás
  pasan de largo); la de abajo, los que salen (del nodo a sus padres, y los que pasan);
- `carriles`: cuántos carriles hay que dibujar en la fila (el ancho del grafo);
- `colores`: el índice de color de cada segmento (el carril donde nace), que la vista toma de la paleta del tema.

Es el algoritmo habitual de los clientes de Git (gitk, Fork, Sublime Merge): una lista de «carriles activos», cada uno
esperando a un commit; al llegar ese commit, su carril pasa a esperar al primer padre y los demás padres abren o
reutilizan carriles.
"""

from __future__ import annotations


def carriles(commits: list[dict]) -> list[dict]:
    activos: list[str | None] = []
    salida: list[dict] = []
    for c in commits:
        h = c["hash"]
        if h in activos:
            col = activos.index(h)
            nuevo = False
        else:
            col = activos.index(None) if None in activos else len(activos)
            if col == len(activos):
                activos.append(None)
            nuevo = True
        antes = list(activos)
        segmentos: list[list[float]] = []
        colores: list[int] = []
        # mitad superior
        for j, esperado in enumerate(antes):
            if esperado is None:
                continue
            if esperado == h:
                segmentos.append([j, 0, col, 0.5])
                colores.append(j)
            else:
                segmentos.append([j, 0, j, 0.5])
                colores.append(j)
        # el carril del nodo y los que esperaban este mismo commit (ramas que se juntan aquí) quedan libres
        despues = [None if e == h else e for e in antes]
        padres = c.get("padres", [])
        destinos: list[int] = []
        for k, p in enumerate(padres):
            if p in despues:
                destinos.append(despues.index(p))
                continue
            if k == 0 and despues[col] is None:
                despues[col] = p
                destinos.append(col)
                continue
            libre = next((j for j in range(col + 1, len(despues)) if despues[j] is None), None)
            if libre is None:
                libre = next((j for j in range(len(despues)) if despues[j] is None), None)
            if libre is None:
                despues.append(p)
                libre = len(despues) - 1
            else:
                despues[libre] = p
            destinos.append(libre)
        # mitad inferior
        for j, esperado in enumerate(despues):
            if esperado is None:
                continue
            if j in destinos:
                segmentos.append([col, 0.5, j, 1])
                colores.append(j)
                # el carril ya venía de arriba esperando a ese padre: además sigue de largo
                if j != col and j < len(antes) and antes[j] == esperado and antes[j] != h:
                    segmentos.append([j, 0.5, j, 1])
                    colores.append(j)
            else:
                segmentos.append([j, 0.5, j, 1])
                colores.append(j)
        while despues and despues[-1] is None:
            despues.pop()
        activos = despues
        ancho = max([col + 1] + [int(max(s[0], s[2])) + 1 for s in segmentos])
        salida.append(dict(c, columna=col, segmentos=segmentos, colores=colores, carriles=ancho, inicio=nuevo))
    return salida
