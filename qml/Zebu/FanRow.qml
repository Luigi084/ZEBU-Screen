import QtQuick 2.15

// Un ventilateur : réglable, ou mené par Klipper et seulement affiché.
Panel {
    id: r
    property var f
    readonly property var now: (pr.s.fans || {})[f.id] || ({ v: 0, rpm: 0 })
    height: f.auto ? 56 : 118
    Ico { id: ic; x: 12; y: 13; width: 30; size: 28; name: "fan"; color: r.now.v > 0 ? app.theme.accentInk : app.theme.muted }
    Txt { anchors.left: ic.right; anchors.leftMargin: 8; anchors.right: side.left; anchors.rightMargin: 8; y: 14; text: r.f.label }
    Txt { id: side; anchors.right: val.left; anchors.rightMargin: 12; y: 16; size: 15; color: app.theme.muted
          text: r.now.rpm > 0 ? L.tr("%1 rpm", r.now.rpm) : r.f.auto ? L.tr("Automatic") : "" }
    Num { id: val; anchors.right: parent.right; anchors.rightMargin: 14; y: 8; size: 32; text: r.now.v + " %"; color: r.now.v > 0 ? app.theme.accentInk : app.theme.text }
    Row {
        id: keys
        visible: !r.f.auto
        x: 10; y: 54; width: parent.width - 20; spacing: 6
        readonly property int n: r.f.steps ? 5 : 2
        readonly property real kw: (width - spacing * (n - 1)) / n
        Btn { visible: r.f.steps; width: keys.kw; height: 54; label: "\u2212"; size: 28; repeat: true; enabled: r.now.v > 0; onClicked: pr.setFanSpeed(r.f.id, Math.ceil(r.now.v / 10) * 10 - 10) }
        Btn { width: keys.kw; height: 54; size: 16; label: L.tr("Stop fan"); on: r.now.v === 0; onClicked: pr.setFanSpeed(r.f.id, 0) }
        Btn { visible: r.f.steps; width: keys.kw; height: 54; size: 17; label: "50 %"; on: r.now.v === 50; onClicked: pr.setFanSpeed(r.f.id, 50) }
        Btn { width: keys.kw; height: 54; size: 17; label: "100 %"; on: r.now.v === 100; onClicked: pr.setFanSpeed(r.f.id, 100) }
        Btn { visible: r.f.steps; width: keys.kw; height: 54; label: "+"; size: 28; repeat: true; enabled: r.now.v < 100; onClicked: pr.setFanSpeed(r.f.id, Math.floor(r.now.v / 10) * 10 + 10) }
    }
}
