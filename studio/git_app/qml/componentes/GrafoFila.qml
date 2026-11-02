// GrafoFila — el trozo del grafo de commits que corresponde a una fila del historial: los carriles que entran por
// arriba, el nodo del commit y los que salen por abajo (los calcula services/grafo.py). Los colores de los carriles son
// los del tema (Kirigami.Theme), por turno; ninguno propio.
import QtQuick
import org.kde.kirigami as Kirigami

Canvas {
    id: lienzo

    property var segmentos: []
    property var colores: []
    property int columna: 0
    property int carriles: 1
    property bool cabeza: false
    property bool resaltada: false            // la fila elegida: el color del resaltado se cambia por el de su texto
    property real paso: Kirigami.Units.gridUnit * 0.9
    readonly property var paleta: [Kirigami.Theme.highlightColor, Kirigami.Theme.positiveTextColor, Kirigami.Theme.neutralTextColor,
                                   Kirigami.Theme.negativeTextColor, Kirigami.Theme.linkColor, Kirigami.Theme.visitedLinkColor,
                                   Kirigami.Theme.activeTextColor]

    implicitWidth: Math.max(1, carriles) * paso + paso * 0.5
    Accessible.ignored: true

    function xDe(c) { return c * paso + paso * 0.75 }
    function colorDe(i) {
        const c = paleta[i % paleta.length]
        return resaltada && Qt.colorEqual(c, Kirigami.Theme.highlightColor) ? Kirigami.Theme.highlightedTextColor : c
    }
    onResaltadaChanged: requestPaint()

    onSegmentosChanged: requestPaint()
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()
    onPaletaChanged: requestPaint()

    onPaint: {
        const ctx = getContext("2d")
        ctx.reset()
        ctx.lineWidth = Math.max(1.5, paso / 6)
        for (let i = 0; i < segmentos.length; i++) {
            const s = segmentos[i]
            const x0 = xDe(s[0]), y0 = s[1] * height, x1 = xDe(s[2]), y1 = s[3] * height
            ctx.strokeStyle = colorDe(colores[i] !== undefined ? colores[i] : s[0])
            ctx.beginPath()
            ctx.moveTo(x0, y0)
            if (x0 === x1) ctx.lineTo(x1, y1)
            else ctx.bezierCurveTo(x0, (y0 + y1) / 2, x1, (y0 + y1) / 2, x1, y1)
            ctx.stroke()
        }
        const r = paso * (cabeza ? 0.36 : 0.28)
        ctx.beginPath()
        ctx.arc(xDe(columna), height / 2, r, 0, 2 * Math.PI)
        ctx.fillStyle = cabeza ? Kirigami.Theme.backgroundColor : colorDe(columna)
        ctx.fill()
        ctx.lineWidth = Math.max(1.5, paso / 6)
        ctx.strokeStyle = colorDe(columna)
        ctx.stroke()
    }
}
