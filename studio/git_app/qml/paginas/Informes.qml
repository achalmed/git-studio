// Informes — la vista alternativa del centro («Informe de sincronización…», «Estadísticas de actividad»): generar
// un informe de estado (Markdown o CSV) con la actividad reciente, la lista de los anteriores (abrir, borrar) y los
// commits por repositorio en N días. Esc vuelve.
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import GuiComun
import org.kde.kirigami as Kirigami
import org.kde.kirigamiaddons.formcard as FormCard

QQC2.ScrollView {
    id: pagina
    readonly property var inf: studio.informes
    signal volver()
    function consultarActividad() { inf.consultarActividad(dias.value) }
    contentWidth: availableWidth
    Kirigami.Theme.colorSet: Kirigami.Theme.View
    Kirigami.Theme.inherit: false

    GuardarComo {
        id: selector
        titulo: "Guardar el informe"
        filtros: formato.currentText === "csv" ? ["CSV (*.csv)", "Markdown (*.md)"] : ["Markdown (*.md)", "CSV (*.csv)"]
        sufijo: formato.currentText === "csv" ? "csv" : "md"
        onElegido: r => ruta.text = r
    }

    ColumnLayout {
        width: pagina.availableWidth - Kirigami.Units.largeSpacing * 2
        x: Kirigami.Units.largeSpacing
        y: Kirigami.Units.largeSpacing
        spacing: Kirigami.Units.largeSpacing

        RowLayout {
            Layout.fillWidth: true
            Kirigami.Heading { level: 2; text: "Informes"; Layout.fillWidth: true }
            QQC2.Button { text: "Volver"; icon.name: "go-previous"; onClicked: pagina.volver(); QQC2.ToolTip.text: "Esc"; QQC2.ToolTip.visible: hovered }
        }

        FormCard.FormHeader { title: "Generar un informe de estado" }
        FormCard.FormCard {
            Layout.fillWidth: true
            FormCard.FormComboBoxDelegate { id: formato; text: "Formato"; model: ["md", "csv"]; currentIndex: pagina.inf.formato === "csv" ? 1 : 0 }
            FormCard.FormSpinBoxDelegate { id: dias; label: "Días de actividad reciente"; from: 1; to: 365; value: pagina.inf.dias }
            FormCard.FormCheckDelegate { id: fetch; text: "Traer antes de analizar (git fetch)"; checked: pagina.inf.fetch }
            FormCard.AbstractFormDelegate {
                background: null
                contentItem: RowLayout {
                    QQC2.Label { text: "Archivo:" }
                    QQC2.TextField { id: ruta; Layout.fillWidth: true; text: pagina.inf.rutaSugerida(formato.currentText) }
                    QQC2.Button { icon.name: "document-save-as"; text: "Elegir…"; onClicked: { const i = ruta.text.lastIndexOf("/"); selector.abrir(i > 0 ? ruta.text.slice(0, i) : "", i >= 0 ? ruta.text.slice(i + 1) : ruta.text) } }
                }
            }
            FormCard.FormButtonDelegate {
                text: "Generar informe"
                description: "Analiza todos los repositorios y escribe el informe con la actividad reciente"
                icon.name: "document-new"
                onClicked: pagina.inf.generar(ruta.text, formato.currentText, dias.value, fetch.checked)
            }
        }

        FormCard.FormHeader { title: "Informes anteriores (" + pagina.inf.lista.filas + ")" }
        FormCard.FormCard {
            Layout.fillWidth: true
            Repeater {
                model: pagina.inf.lista
                delegate: FormCard.AbstractFormDelegate {
                    required property string cuando
                    required property string ruta
                    required property string nombre
                    required property bool existe
                    onClicked: pagina.inf.abrir(ruta)
                    contentItem: RowLayout {
                        Kirigami.Icon { source: existe ? "text-markdown" : "dialog-error"; implicitWidth: Kirigami.Units.iconSizes.small; implicitHeight: implicitWidth }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 0
                            QQC2.Label { text: nombre; elide: Text.ElideMiddle; Layout.fillWidth: true; color: existe ? Kirigami.Theme.textColor : Kirigami.Theme.disabledTextColor }
                            QQC2.Label { text: cuando + " · " + ruta; font: Kirigami.Theme.smallFont; color: Kirigami.Theme.disabledTextColor; elide: Text.ElideMiddle; Layout.fillWidth: true }
                        }
                        QQC2.ToolButton { icon.name: "document-open"; text: "Abrir"; display: QQC2.AbstractButton.IconOnly; enabled: existe; onClicked: pagina.inf.abrir(ruta); QQC2.ToolTip.text: text; QQC2.ToolTip.visible: hovered }
                        // 2026-11-18: el aviso de «informe guardado» va a las notificaciones de KDE, sin botones: aquí se muestra en Dolphin
                        QQC2.ToolButton { icon.name: "system-file-manager"; text: "Mostrar en Dolphin"; display: QQC2.AbstractButton.IconOnly; enabled: existe; onClicked: ventana.escritorio.mostrarEnDolphin(ruta); QQC2.ToolTip.text: text; QQC2.ToolTip.visible: hovered }
                        QQC2.ToolButton { icon.name: "edit-delete"; text: "Eliminar"; display: QQC2.AbstractButton.IconOnly; QQC2.ToolTip.text: "Eliminar el archivo y quitarlo del historial"; QQC2.ToolTip.visible: hovered
                                          onClicked: { const e = pagina.inf.borrar(ruta, cuando); if (e) ventana.mensajes.mostrar(e, "error") } }
                    }
                }
            }
            FormCard.FormTextDelegate { visible: pagina.inf.lista.filas === 0; text: "Todavía no hay informes." }
        }

        FormCard.FormHeader { title: "Actividad reciente" + (pagina.inf.diasActividad ? " (" + pagina.inf.diasActividad + " días)" : "") }
        FormCard.FormCard {
            Layout.fillWidth: true
            FormCard.FormButtonDelegate { text: "Consultar commits por repositorio"; description: "Los últimos " + dias.value + " días, solo repositorios habilitados"; icon.name: "office-chart-line"; onClicked: pagina.consultarActividad() }
            Repeater {
                model: pagina.inf.actividad
                delegate: FormCard.FormTextDelegate {
                    required property string repo
                    required property int commits
                    text: repo
                    description: commits + " commits"
                }
            }
        }
        Item { Layout.preferredHeight: Kirigami.Units.largeSpacing }
    }
}
