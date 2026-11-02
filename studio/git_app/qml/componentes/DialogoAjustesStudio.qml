// DialogoAjustesStudio — «Configurar Git Studio…» (Ctrl+Mayús+,): GitHub y clonado, estado, informes. Las mismas
// claves de QSettings que 1.x; el tema y el tamaño de iconos ya no se configuran aquí (son los del escritorio).
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import org.kde.kirigamiaddons.formcard as FormCard
import GuiComun

DialogoAjustes {
    id: dialogo
    title: "Configurar Git Studio"
    readonly property var a: studio.ajustes
    modulos: [
        { titulo: "GitHub y clonado", icono: "download", pagina: paginaGitHub },
        { titulo: "Estado", icono: "view-refresh", pagina: paginaEstado },
        { titulo: "Informes", icono: "view-list-details", pagina: paginaInformes }
    ]
    onGuardado: { dialogo.a.guardar(); ventana.mensajes.mostrar("Preferencias guardadas.", "positivo") }

    Component {
        id: paginaGitHub
        ColumnLayout {
            function guardar() { dialogo.a.usuarioGitHub = usuario.text; dialogo.a.protocolo = protocolo.currentText; dialogo.a.profundidad = profundidad.editText; dialogo.a.destinoClonado = destino.text }
            FormCard.FormHeader { title: "GitHub" }
            FormCard.FormCard {
                FormCard.FormTextFieldDelegate { id: usuario; label: "Usuario u organización"; text: dialogo.a.usuarioGitHub }
                FormCard.FormTextDelegate { text: "Token"; description: "Se lee de GITHUB_TOKEN o se escribe por sesión en el diálogo de clonado; nunca se guarda en disco." }
            }
            FormCard.FormHeader { title: "Clonado" }
            FormCard.FormCard {
                FormCard.FormComboBoxDelegate { id: protocolo; text: "Protocolo"; model: ["ssh", "https"]; currentIndex: dialogo.a.protocolo === "https" ? 1 : 0 }
                FormCard.FormComboBoxDelegate { id: profundidad; text: "Profundidad"; editable: true; model: ["1", "10", "full"]; editText: dialogo.a.profundidad; Component.onCompleted: editText = dialogo.a.profundidad }
                FormCard.FormTextFieldDelegate { id: destino; label: "Carpeta destino"; text: dialogo.a.destinoClonado }
            }
        }
    }
    Component {
        id: paginaEstado
        ColumnLayout {
            function guardar() { dialogo.a.fetchAlAnalizar = fetch.checked; dialogo.a.diasActividad = dias.value }
            FormCard.FormHeader { title: "Análisis de estado" }
            FormCard.FormCard {
                FormCard.FormCheckDelegate { id: fetch; text: "Traer antes de analizar (git fetch)"; description: "Sin él, los contadores ↑ ↓ pueden quedar desactualizados; con él, cada análisis toca la red."; checked: dialogo.a.fetchAlAnalizar }
                FormCard.FormSpinBoxDelegate { id: dias; label: "Días de actividad reciente"; from: 1; to: 365; value: dialogo.a.diasActividad }
            }
        }
    }
    Component {
        id: paginaInformes
        ColumnLayout {
            function guardar() { dialogo.a.formato = formato.currentText; dialogo.a.carpetaInformes = carpeta.text }
            FormCard.FormHeader { title: "Informes" }
            FormCard.FormCard {
                FormCard.FormComboBoxDelegate { id: formato; text: "Formato por omisión"; model: ["md", "csv"]; currentIndex: dialogo.a.formato === "csv" ? 1 : 0 }
                FormCard.FormTextFieldDelegate { id: carpeta; label: "Carpeta de informes"; text: dialogo.a.carpetaInformes }
            }
        }
    }
}
