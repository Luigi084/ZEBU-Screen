import QtQuick 2.15

// Réglage par − et + avec la valeur au centre
Item {
    id: s
    property string title
    property string value
    property bool canReset: false
    signal minus()
    signal plus()
    signal reset()
    implicitHeight: 64
    Btn { id: m; width: 66; height: 58; anchors.verticalCenter: parent.verticalCenter; label: "−"; size: 30; repeat: true; onClicked: s.minus() }
    Btn { id: p; width: 66; height: 58; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; label: "+"; size: 30; repeat: true; onClicked: s.plus() }
    Column {
        anchors.left: m.right; anchors.right: p.left; anchors.verticalCenter: parent.verticalCenter
        Txt { width: parent.width; text: s.title; size: 15; color: app.theme.muted; horizontalAlignment: Text.AlignHCenter }
        Num { width: parent.width; text: s.value; size: 28; horizontalAlignment: Text.AlignHCenter
              color: s.canReset ? app.theme.accentInk : app.theme.text }
    }
    MouseArea { anchors.left: m.right; anchors.right: p.left; height: parent.height; enabled: s.canReset; onClicked: s.reset() }
}
