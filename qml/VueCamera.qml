import QtQuick 2.15
import Zebu 1.0

// Caméra en grand, ouverte depuis le bandeau ou en touchant l'image.
Rectangle {
    id: v
    readonly property var s: pr.s
    property bool bare: false               // image seule : un appui masque ou ramène l'avancement
    color: "#000000"
    MouseArea { anchors.fill: parent; onClicked: v.bare = !v.bare }
    Btn { id: back; x: 10; y: 6; width: ui.portrait ? 110 : 130; height: 46; icon: "chevron-left"; label: L.tr("Back"); onClicked: ui.camera = false }
    Btn { id: stop; anchors.right: parent.right; anchors.rightMargin: 10; y: 6; width: 108; height: 46; kind: "danger"; visible: ui.usable
          label: L.tr("Stop"); icon: "alert-octagon"; size: 16; iconSize: 20; onClicked: pr.emergencyStop() }
    LightKey { id: bulb; visible: pr.light && ui.usable; anchors.right: stop.left; anchors.rightMargin: 10; y: 6 }
    Choice {
        readonly property bool below: ui.portrait
        visible: cam.names.length > 1
        x: below ? 10 : back.x + back.width + 14; y: below ? 64 : 6
        width: below ? parent.width - 20 : (bulb.visible ? bulb.x : stop.x) - x - 14; keyHeight: 46; size: 16
        options: cam.names.slice(0, 4).map(function (n, i) { return { label: n, value: i } })
        value: cam.current; onPicked: function (i) { cam.select(i) }
    }
    CameraView {
        id: view
        y: ui.portrait && cam.names.length > 1 ? 122 : 60; width: parent.width; height: parent.height - y - (bottom.visible ? 80 : 0)
        radius: 0; back: v.color; zoom: ui.u; active: !ui.asleep
    }
    Rectangle {                             // où en est l'impression
        id: bottom
        visible: !!v.s.active && !v.bare
        anchors.bottom: parent.bottom; anchors.bottomMargin: 10; x: 10
        width: parent.width - 20; height: 64; radius: app.theme.radius
        color: "#15181a"
        Num { id: pc; x: 16; anchors.verticalCenter: parent.verticalCenter; text: Math.floor((v.s.progress || 0) * 100) + " %"; size: 36; color: "#ffffff" }
        Column {
            anchors.left: pc.right; anchors.leftMargin: 18; anchors.right: hold.left; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter; spacing: 5
            Txt { width: parent.width; size: 17; color: "#d5d9db"; text: v.s.state === "paused" ? ui.stateLabel : L.tr("done around %1", v.s.eta || "") }
            Rectangle { width: parent.width; height: 8; radius: 4; color: "#33383b"
                Rectangle { height: 8; radius: 4; color: ui.stateColor; width: Math.max(8, parent.width * (v.s.progress || 0)) } }
        }
        Btn { id: hold; anchors.right: parent.right; anchors.rightMargin: 8; anchors.verticalCenter: parent.verticalCenter; width: 150; height: 50; kind: "accent"
              icon: v.s.state === "paused" ? "play" : "pause"; label: v.s.state === "paused" ? L.tr("Resume") : L.tr("Pause")
              onClicked: v.s.state === "paused" ? pr.resume() : pr.pause() }
    }
}
