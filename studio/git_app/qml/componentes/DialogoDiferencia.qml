// DialogoDiferencia — la diferencia de un archivo con cambios (doble clic en «Cambios»), con resaltado Diff.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Kirigami.Dialog {
    id: dialogo
    title: "Diferencia"
    standardButtons: Kirigami.Dialog.Close
    padding: 0
    preferredWidth: Kirigami.Units.gridUnit * 50
    preferredHeight: Kirigami.Units.gridUnit * 30

    function abrir(ruta) {
        title = ruta
        texto.text = studio.repositorios.diferencia(ruta) || "(sin diferencias que mostrar)"
        open()
    }

    QQC2.ScrollView {
        QQC2.TextArea {
            id: texto
            readOnly: true
            font: Kirigami.Theme.fixedWidthFont
            wrapMode: TextEdit.NoWrap
            selectByMouse: true
            Loader { source: "Resaltado.qml"; onLoaded: item.textEdit = texto }
        }
    }
}
