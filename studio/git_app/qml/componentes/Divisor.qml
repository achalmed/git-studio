// Divisor — la manija de un SplitView que se ve (2026-11-10): con el estilo del sistema la división entre el historial
// y el commit, o entre los archivos y la diferencia, no se distinguía. Una línea del tema (Kirigami.Separator) y, al
// pasar o arrastrar, el color de resaltado. Uso: `handle: Divisor { vertical: true }` en un SplitView vertical (
// los paneles van uno sobre otro y la línea es horizontal).
import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Item {
    id: divisor
    property bool vertical: false
    readonly property bool activo: QQC2.SplitHandle.hovered || QQC2.SplitHandle.pressed
    implicitWidth: vertical ? 0 : Kirigami.Units.smallSpacing + 1
    implicitHeight: vertical ? Kirigami.Units.smallSpacing + 1 : 0

    Kirigami.Separator {
        anchors.centerIn: parent
        width: divisor.vertical ? parent.width : (divisor.activo ? 3 : 1)
        height: divisor.vertical ? (divisor.activo ? 3 : 1) : parent.height
        color: divisor.activo ? Kirigami.Theme.highlightColor : Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, Kirigami.Theme.frameContrast)
    }
}
