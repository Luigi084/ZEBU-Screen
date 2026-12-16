import QtQuick 2.15
import Zebu 1.0

Grid {
    id: g
    columns: ui.portrait ? 1 : 2; spacing: 10
    Repeater { model: app.languages
        Btn { width: (g.width - 10 * (g.columns - 1)) / g.columns; height: 76; size: 21; label: modelData.name
              on: app.language === modelData.id; onClicked: app.setLanguage(modelData.id) } }
}
