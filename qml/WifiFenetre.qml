import QtQuick 2.15
import Zebu 1.0

// Réseau choisi : mot de passe, connexion, oubli
Panel {
    id: w
    property var n
    property bool typing: !n.saved && n.secure && !n.enterprise
    property bool clear_: false
    signal close()
    readonly property bool ok: !typing || net.validPassword(kb.text)
    function join() { if (!ok) return; net.connectTo(n.ssid, typing ? kb.text : ""); close() }
    width: ui.portrait ? ui.width - 20 : 660
    height: col.height + 28
    Column {
        id: col
        x: 14; y: 12; width: parent.width - 28; spacing: 8
        Txt { width: parent.width; text: w.n.ssid; bold: true; size: 22 }
        Txt { visible: w.n.enterprise && !w.n.saved; width: parent.width; wrapMode: Text.Wrap; size: 18; color: app.theme.muted
              text: L.tr("This company network needs a user name: set it up over SSH.") }
        Item {
            visible: w.typing; width: parent.width; height: 54
            Rectangle { anchors.fill: parent; anchors.rightMargin: 66; radius: app.theme.radius; color: app.theme.bg; border.width: 2; border.color: w.ok ? app.theme.accentInk : app.theme.line
                Txt { anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 14; size: 22; elide: Text.ElideLeft
                      color: kb.text === "" ? app.theme.muted : app.theme.text
                      text: kb.text === "" ? L.tr("Password, at least 8 characters") : w.clear_ ? kb.text : new Array(kb.text.length + 1).join("•") } }
            Btn { anchors.right: parent.right; width: 58; height: 54; icon: w.clear_ ? "eye-off" : "eye"; onClicked: w.clear_ = !w.clear_ }
        }
        Keyboard { id: kb; visible: w.typing; width: parent.width; keyHeight: 52 }
        Row {
            id: foot
            readonly property bool more: w.n.saved
            readonly property bool can: !w.n.current && (w.n.saved || !w.n.enterprise) || w.typing
            readonly property int nb: 1 + (more ? 1 : 0) + (more && !w.typing && w.n.secure && !w.n.enterprise ? 1 : 0) + (can ? 1 : 0)
            readonly property real kw: (width - 8 * (nb - 1)) / nb
            width: parent.width; spacing: 8
            Btn { width: foot.kw; height: 58; label: L.tr("Back"); onClicked: w.close() }
            Btn { visible: foot.more; width: foot.kw; height: 58; label: L.tr("Forget"); onClicked: { var s = w.n.ssid; w.close(); ui.forgetWifi(s) } }
            Btn { visible: foot.more && !w.typing && w.n.secure && !w.n.enterprise; width: foot.kw; height: 58; label: L.tr("Password"); onClicked: w.typing = true }
            Btn { visible: foot.can; width: foot.kw; height: 58; kind: "accent"; label: L.tr("Connect"); enabled: w.ok; onClicked: w.join() }
        }
    }
}
