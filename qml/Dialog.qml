import QtQuick 2.15
import Zebu 1.0

Panel {
    id: d
    property string title
    property string text
    property var buttons: []
    property var footer: []
    property bool closable: true
    signal picked(var b)
    signal close()
    function kindOf(s) { return s === "error" ? "danger" : s === "primary" || s === "info" ? "accent" : "normal" }
    width: Math.min(ui.width - 32, 520)
    height: Math.min(col.implicitHeight + 36, ui.height - 24)

    Flickable {
        anchors.fill: parent; anchors.margins: 18
        contentHeight: col.implicitHeight; clip: true
        boundsBehavior: Flickable.StopAtBounds
        Column {
            id: col
            width: parent.width; spacing: 12
            Item {
                width: parent.width; height: Math.max(t.implicitHeight, d.closable ? 46 : 0)
                Txt { id: t; anchors.left: parent.left; anchors.right: x.left; anchors.rightMargin: 8; anchors.verticalCenter: parent.verticalCenter
                      text: d.title; bold: true; size: 22; wrapMode: Text.Wrap }
                Btn { id: x; visible: d.closable; width: d.closable ? 50 : 0; height: 46; anchors.right: parent.right; icon: "close"; onClicked: d.close() }
            }
            Txt { width: parent.width; visible: text !== ""; text: d.text; wrapMode: Text.Wrap; size: 18; color: app.theme.muted }
            Repeater {
                model: d.buttons
                Btn { width: col.width; height: 56; label: modelData.label; kind: d.kindOf(modelData.style); onClicked: d.picked(modelData) }
            }
            Row {
                id: foot
                width: parent.width; spacing: 10; visible: d.footer.length > 0
                Repeater {
                    model: d.footer
                    Btn { width: (foot.width - 10 * (d.footer.length - 1)) / d.footer.length; height: 58
                          label: modelData.label; kind: d.kindOf(modelData.style); onClicked: d.picked(modelData) }
                }
            }
        }
    }
}
