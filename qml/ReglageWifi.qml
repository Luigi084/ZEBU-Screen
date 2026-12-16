import QtQuick 2.15
import Zebu 1.0

Item {
    id: v
    readonly property var s: net.s
    readonly property bool ready_: s.support === "ok"
    Component.onCompleted: net.watch(true)
    Component.onDestruction: net.watch(false)

    Txt {
        visible: !v.ready_; width: parent.width; wrapMode: Text.Wrap; size: 20; color: app.theme.muted
        text: v.s.support === "missing" ? L.tr("NetworkManager is not installed: Wi-Fi cannot be set from here.")
            : v.s.support === "noadapter" ? L.tr("This machine has no Wi-Fi adapter, or NetworkManager does not manage it.") : L.tr("Searching…")
    }
    Item {
        anchors.fill: parent; visible: v.ready_
        Choice {
            id: sw
            width: ui.portrait ? parent.width : 300; keyHeight: 60; size: 19
            enabled: net.busy === "" && v.s.allowed
            options: [{ label: L.tr("On"), value: true }, { label: L.tr("Disabled"), value: false }]; value: v.s.on
            onPicked: function (x) {
                if (x === v.s.on) return
                if (x) net.setOn(true)
                else ui.confirm(L.tr("Turn Wi-Fi off?"), L.tr("Without a network cable, Fluidd and SSH will stop answering. You can turn it back on here."), L.tr("Turn off"), function () { net.setOn(false) }, true)
            }
        }
        Txt {
            anchors.left: ui.portrait ? parent.left : sw.right; anchors.leftMargin: ui.portrait ? 0 : 18; anchors.right: again.left; anchors.rightMargin: 8
            y: ui.portrait ? 66 : 0; height: 60; wrapMode: Text.Wrap; maximumLineCount: v.s.allowed ? 2 : 3; size: v.s.allowed ? 18 : 15
            color: v.s.allowed ? app.theme.text : app.theme.hot
            text: !v.s.allowed ? L.tr("Not allowed: run the install command again to enable Wi-Fi settings.")
                : net.busy === "scan" ? L.tr("Searching…") : net.busy === "radio" ? L.tr("Please wait…")
                : net.busy !== "" ? L.tr("Connecting to %1…", net.busy)
                : !v.s.on ? "" : v.s.ssid ? v.s.ssid + (v.s.ip ? "\n" + v.s.ip : "") : L.tr("Not connected")
        }
        Btn { id: again; anchors.right: parent.right; y: ui.portrait ? 66 : 0; width: 64; height: 58; icon: "refresh"; enabled: v.s.on && net.busy === ""; onClicked: net.scan() }

        ListView {
            id: list
            visible: v.s.on
            y: ui.portrait ? 136 : 72; width: parent.width; height: parent.height - y
            clip: true; spacing: 8; boundsBehavior: Flickable.StopAtBounds
            model: v.s.nets
            delegate: Item {
                width: list.width; height: 68
                readonly property var n: modelData
                Rectangle { anchors.fill: parent; anchors.topMargin: app.theme.relief; radius: app.theme.radius; color: n.current ? app.theme.accentEdge : app.theme.edge }
                Rectangle {
                    id: cap
                    readonly property color ink: n.current ? app.theme.onAccent : app.theme.text
                    width: parent.width; height: parent.height - app.theme.relief; y: ma.pressed ? app.theme.relief : 0
                    radius: app.theme.radius; color: n.current ? app.theme.accent : ma.pressed ? app.theme.line : app.theme.raised
                    opacity: net.busy === "" || net.busy === "scan" || net.busy === n.ssid ? 1 : 0.5
                    Ico { id: sig; x: 14; height: parent.height; size: 30; color: cap.ink; name: n.signal > 75 ? "wifi-strength-4" : n.signal > 50 ? "wifi-strength-3" : n.signal > 25 ? "wifi-strength-2" : "wifi-strength-1" }
                    Txt { anchors.left: sig.right; anchors.leftMargin: 14; anchors.right: st.left; anchors.rightMargin: 8; height: parent.height; text: n.ssid; size: 20; bold: n.current; color: cap.ink }
                    Txt { id: st; anchors.right: lock.left; anchors.rightMargin: 12; height: parent.height; size: 16; color: cap.ink; opacity: 0.8
                          text: n.current ? L.tr("Connected") : n.saved ? L.tr("Saved") : "" }
                    Ico { id: lock; anchors.right: parent.right; anchors.rightMargin: 14; width: 24; height: parent.height; size: 22; color: cap.ink; name: n.secure ? "lock" : "" }
                }
                MouseArea { id: ma; anchors.fill: parent; enabled: v.s.allowed && (net.busy === "" || net.busy === "scan"); onClicked: ui.wifiNet = n }
            }
        }
    }
}
