// VistaGuardados — los cambios guardados del repositorio (git stash, como en Fork o Sublime Merge): a la izquierda la
// lista (mensaje, rama en que se guardaron, cuándo) con Guardar los cambios arriba; abajo, los archivos del elegido; a
// la derecha su diferencia lado a lado (la VistaComparacion de gui-comun). Aplicar deja el guardado en la lista;
// «Aplicar y quitar» lo borra si se aplicó sin conflicto; Borrar es una eliminación y siempre se confirma.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import GuiComun

QQC2.SplitView {
    handle: Divisor {}
    id: raiz

    property var espacio
    property var ventana
    signal guardar()
    orientation: Qt.Horizontal

    function pedirAplicar(ref, quitar) {
        ventana.confirmar({ titulo: (quitar ? "Aplicar y quitar " : "Aplicar ") + ref, operacion: "escritura", operacionTexto: "Escritura",
                            consecuencias: "Los cambios de " + ref + " se aplican al árbol de trabajo de «" + raiz.espacio.nombre + "»"
                                           + (quitar ? " y, si entran sin conflicto, el guardado se borra de la lista." : "; el guardado sigue en la lista.")
                                           + " Si chocan con lo que hay ahora, git no toca nada y lo dice.",
                            textoAceptar: quitar ? "Aplicar y quitar" : "Aplicar", icono: "edit-paste" },
                          () => raiz.espacio.aplicarGuardado(ref, quitar))
    }
    function pedirBorrar(ref, mensaje) {
        ventana.confirmar({ titulo: "Borrar " + ref, operacion: "eliminacion", operacionTexto: "Eliminación",
                            consecuencias: "El guardado «" + mensaje + "» (" + ref + ") se borra de la lista y sus cambios se pierden; desde la ventana no se puede deshacer.",
                            textoAceptar: "Borrar el guardado", icono: "edit-delete", destructiva: true },
                          () => raiz.espacio.borrarGuardado(ref))
    }

    ColumnLayout {
        QQC2.SplitView.preferredWidth: Kirigami.Units.gridUnit * 22
        QQC2.SplitView.minimumWidth: Kirigami.Units.gridUnit * 14
        spacing: 0
        QQC2.ToolBar {
            Layout.fillWidth: true
            RowLayout {
                anchors.fill: parent
                QQC2.ToolButton {
                    text: "Guardar los cambios…"; icon.name: "document-save"; display: QQC2.AbstractButton.TextBesideIcon
                    enabled: raiz.espacio.cuantosCambios > 0 && raiz.espacio.conflictos.filas === 0
                    onClicked: raiz.guardar()
                }
                Item { Layout.fillWidth: true }
            }
        }
        ListView {
            id: lista
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.preferredHeight: 2
            clip: true
            model: raiz.espacio.guardados
            keyNavigationEnabled: true
            QQC2.ScrollBar.vertical: QQC2.ScrollBar { id: barra1 }
            // 2026-11-10: las filas dejan libre el ancho de la barra (antes la barra tapaba la última columna)
            readonly property real anchoFila: width - (barra1.visible && barra1.size < 1 ? barra1.width : 0)
            Accessible.name: "Cambios guardados"
            delegate: QQC2.ItemDelegate {
                id: fila
            hoverEnabled: true
            background: FondoSeleccion { elegida: fila.highlighted; sobre: fila.hovered; pulsada: fila.pressed; foco: fila.visualFocus }
                required property string ref
                required property string mensaje
                required property string rama
                required property string hace
                width: ListView.view.anchoFila
                highlighted: ref === raiz.espacio.guardado
                onClicked: raiz.espacio.elegirGuardado(ref)
                Accessible.name: mensaje + ", " + ref + (rama ? ", en " + rama : "") + ", " + hace
                contentItem: RowLayout {
                    spacing: Kirigami.Units.smallSpacing
                    Kirigami.Icon { source: "document-save"; implicitWidth: Kirigami.Units.iconSizes.small; implicitHeight: implicitWidth }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 0
                        QQC2.Label { text: fila.mensaje; elide: Text.ElideRight; Layout.fillWidth: true }
                        QQC2.Label { text: fila.ref + (fila.rama ? " · " + fila.rama : "") + " · " + fila.hace; color: Kirigami.Theme.disabledTextColor; font: Kirigami.Theme.smallFont; elide: Text.ElideRight; Layout.fillWidth: true }
                    }
                    QQC2.ToolButton { icon.name: "edit-paste"; display: QQC2.AbstractButton.IconOnly; text: "Aplicar"; Accessible.name: "Aplicar " + fila.ref; QQC2.ToolTip.text: text; QQC2.ToolTip.visible: hovered; onClicked: raiz.pedirAplicar(fila.ref, false) }
                    QQC2.ToolButton { icon.name: "go-up"; display: QQC2.AbstractButton.IconOnly; text: "Aplicar y quitar de la lista"; Accessible.name: "Aplicar y quitar " + fila.ref; QQC2.ToolTip.text: text; QQC2.ToolTip.visible: hovered; onClicked: raiz.pedirAplicar(fila.ref, true) }
                    QQC2.ToolButton { icon.name: "edit-delete"; display: QQC2.AbstractButton.IconOnly; text: "Borrar…"; Accessible.name: "Borrar " + fila.ref; QQC2.ToolTip.text: text; QQC2.ToolTip.visible: hovered; onClicked: raiz.pedirBorrar(fila.ref, fila.mensaje) }
                }
            }
            Kirigami.PlaceholderMessage {
                anchors.centerIn: parent
                width: parent.width - Kirigami.Units.gridUnit * 2
                visible: lista.count === 0
                text: "Sin cambios guardados"
                explanation: "«Guardar los cambios» aparta lo no confirmado (git stash) y deja el árbol limpio para cambiar de rama o traer; después se aplica aquí."
                icon.name: "document-save"
            }
        }
        Kirigami.ListSectionHeader { Layout.fillWidth: true; visible: raiz.espacio.guardado !== ""; text: "Archivos (" + raiz.espacio.archivosGuardado.filas + ")" }
        ListView {
            id: archivos
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.preferredHeight: 1
            visible: raiz.espacio.guardado !== ""
            clip: true
            // 2026-11-10: las filas dejan libre el ancho de la barra (antes la barra tapaba la última columna)
            readonly property real anchoFila: width - (barra2.visible && barra2.size < 1 ? barra2.width : 0)
            model: raiz.espacio.archivosGuardado
            QQC2.ScrollBar.vertical: QQC2.ScrollBar { id: barra2 }
            Accessible.name: "Archivos del guardado"
            delegate: QQC2.ItemDelegate {
                id: archivoGuardado
                required property string tipo
                required property string ruta
                width: ListView.view.anchoFila
                highlighted: ruta === raiz.espacio.diferenciaGuardado.ruta
                hoverEnabled: true
                leftInset: Kirigami.Units.smallSpacing / 2
                rightInset: Kirigami.Units.smallSpacing / 2
                background: FondoSeleccion { elegida: archivoGuardado.highlighted; sobre: archivoGuardado.hovered; pulsada: archivoGuardado.pressed; foco: archivoGuardado.visualFocus }
                text: tipo + "  " + ruta
                contentItem: QQC2.Label { text: archivoGuardado.text; font.family: Kirigami.Theme.fixedWidthFont.family; elide: Text.ElideMiddle }
                onClicked: raiz.espacio.verArchivoGuardado(ruta)
            }
        }
    }
    VistaComparacion {
        QQC2.SplitView.fillWidth: true
        diferencia: raiz.espacio.diferenciaGuardado
        nombreAccesible: "Diferencia del guardado"
        mensajeVacio: raiz.espacio.guardado ? "Elija un archivo del guardado" : "Elija un guardado"
    }
}
