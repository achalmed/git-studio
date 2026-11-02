// Resaltado — KSyntaxHighlighting para un TextArea (diferencias, salida de git); en archivo aparte para que, si el
// módulo no está, el texto se vea plano (lo carga un Loader).
import QtQuick
import org.kde.syntaxhighlighting

SyntaxHighlighter {
    property string nombreDefinicion: "Diff"
    definition: Repository.definitionForName(nombreDefinicion)
}
