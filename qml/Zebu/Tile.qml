import QtQuick 2.15

// Grande touche de menu : icône, titre et valeur actuelle
Item {
    id: t
    property string icon
    property string title
    property string detail
    signal clicked()
    Rectangle { anchors.fill: parent; anchors.topMargin: app.theme.relief; radius: app.theme.radius; color: app.theme.edge }
    Rectangle {
        width: parent.width; height: parent.height - app.theme.relief
        y: ma.pressed ? app.theme.relief : 0
        Behavior on y { NumberAnimation { duration: 60 } }
        radius: app.theme.radius; color: ma.pressed ? app.theme.line : app.theme.raised
        Ico { id: ic; x: 16; width: 44; height: parent.height; name: t.icon; size: 38; color: app.theme.accentInk }
        Column {
            anchors.left: ic.right; anchors.leftMargin: 16; anchors.right: go.left; anchors.rightMargin: 4
            anchors.verticalCenter: parent.verticalCenter; spacing: 2
            Txt { width: parent.width; text: t.title; bold: true; size: 20 }
            Txt { width: parent.width; visible: text !== ""; text: t.detail; size: 16; color: app.theme.muted }
        }
        Ico { id: go; anchors.right: parent.right; anchors.rightMargin: 10; height: parent.height; name: "chevron-right"; size: 26; color: app.theme.muted }
    }
    MouseArea { id: ma; anchors.fill: parent; onClicked: t.clicked() }
}
