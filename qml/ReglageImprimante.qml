import QtQuick 2.15
import Zebu 1.0

Flickable {
    id: f
    contentHeight: c.height; clip: true; boundsBehavior: Flickable.StopAtBounds
    Column {
        id: c
        width: f.width; spacing: 10
        Repeater { model: app.printers
            Btn { width: c.width; height: 72; size: 21; label: modelData.name; on: app.current === index; onClicked: app.setPrinter(index) } }
    }
}
