import QtQuick 2.15
import Zebu 1.0

Item {
    id: v
    readonly property bool p: ui.portrait
    readonly property var s: pr.s
    readonly property var temps: pr.heaters.slice(0, 3)
    property bool tuning: false
    onSChanged: if (s.state !== "printing") tuning = false

    readonly property bool filmed: cam.available && cam.inPrint
    readonly property real side: p ? width : width * 0.42
    readonly property bool wide: !p && side > height * 1.4      // écran très large : caméra et pièce côte à côte
    CameraView {                            // en paysage la pièce reste visible dessous ; en portrait elle laisse la place
        id: film
        visible: v.filmed
        width: v.wide ? v.side * 0.6 : v.side
        height: v.wide ? v.height : Math.min(v.p ? stage.height : v.height * 0.5, width * 0.75)
        cover: true; zoom: ui.u; active: !ui.asleep && !ui.camera
        MouseArea { anchors.fill: parent; onClicked: ui.camera = true }
    }
    Btn { z: 1; visible: cam.available; x: 8; y: 8; width: 52; height: 44; iconSize: 24; icon: v.filmed ? "printer-3d-nozzle" : "video"
          onClicked: cam.setPrint(!cam.inPrint) }
    Stage {
        id: stage
        visible: !(v.p && v.filmed)
        x: v.wide && v.filmed ? film.width + 12 : 0
        width: v.side - x
        y: !v.p && !v.wide && v.filmed ? film.height + 12 : 0
        height: v.p ? Math.min(v.height - info.height - 12, v.width * 1.15) : v.height - y
        source: pr.thumb; progress: v.s.progress || 0; layerNo: v.s.layer || 0; layers: v.s.layers || 0; zNow: v.s.active && app.waveZ ? v.s.z || 0 : 0
        // hauteur : Z réel pendant l'impression (en pause la buse peut être relevée : on garde les couches)
        fill: app.waveLevel === "progress" ? v.s.progress || 0 : v.s.state === "printing" && v.s.zmax > 0 ? (v.s.z || 0) / v.s.zmax : -1
        live: v.s.state !== "complete"
        flowing: v.s.state === "printing" && !ui.asleep && !ui.camera; zoom: ui.u
    }
    Graph {                                 // écrans très hauts : la place libre montre les températures
        visible: v.p && v.height - info.y - info.height > 240
        y: info.y + info.height + 24; width: v.width; height: Math.min(420, v.height - y)
        ids: v.temps.map(function (h) { return h.id }); colors: app.theme.series
    }
    Item {
        id: info
        x: v.p ? 0 : v.side + 18
        y: v.p ? stage.height + 12 : 0
        width: v.width - x
        height: v.p ? (v.tuning ? 410 : 330) : v.height

        Column {
            id: txt
            width: parent.width; spacing: v.p ? 4 : Math.max(4, Math.min(14, (v.height - 330) / 6))
            visible: !v.tuning
            Txt { width: parent.width; text: v.s.file; bold: true; size: 20; elide: Text.ElideMiddle }
            Item {
                width: parent.width; height: 92
                Num { id: pct; text: Math.floor((v.s.progress || 0) * 100); size: 104; height: 92 }
                Num { anchors.left: pct.right; anchors.leftMargin: 4; anchors.baseline: pct.baseline; text: "%"; size: 44; color: app.theme.muted }
                Column {
                    anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                    visible: !!v.s.active
                    Num { anchors.right: parent.right; text: v.s.remaining || ""; size: 34 }
                    Txt { anchors.right: parent.right; text: L.tr("done around %1", v.s.eta); color: app.theme.muted; size: 18 }
                }
                Txt { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; visible: !v.s.active
                      text: L.tr("took %1", v.s.elapsed || ""); size: 22; color: app.theme.muted }
            }
            Rectangle {
                width: parent.width; height: 12; radius: 6; color: app.theme.raised
                Rectangle { height: 12; radius: 6; color: ui.stateColor; width: Math.max(12, parent.width * (v.s.progress || 0)) }
            }
            Txt { width: parent.width; visible: v.s.state === "failed"; text: v.s.msg || ""; color: app.theme.err; wrapMode: Text.Wrap; maximumLineCount: 2; size: 16 }
            Item { width: 1; height: 4 }
            Row {
                width: parent.width
                Repeater {
                    model: v.temps
                    Item {
                        width: txt.width / v.temps.length; height: 66
                        readonly property var t: v.s.temps[modelData.id] || ({})
                        Txt { text: modelData.label; size: 16; color: app.theme.muted }
                        Row {
                            y: 22; spacing: 5
                            Num { id: tn; text: t.t !== undefined && t.t !== null ? Math.round(t.t) + "°" : "—"; size: 34 }
                            Num { visible: t.target > 0 && v.temps.length < 4; anchors.baseline: tn.baseline; text: "/ " + Math.round(t.target || 0); size: 20; color: app.theme.muted }
                        }
                        MouseArea { anchors.fill: parent; enabled: modelData.heater; onClicked: ui.setTemp(modelData) }
                    }
                }
            }
            Flow {                          // ce qui ne tient pas sur la ligne passe dessous, masqué : couches et Z d'abord
                id: facts
                width: parent.width; height: 24; clip: true; spacing: v.p ? 14 : 16
                visible: v.p || v.height > 330
                function mm(x) { return x >= 100 ? x.toFixed(1) : x.toFixed(2) }
                // hauteur de la buse, et hauteur finale de l'objet quand le fichier la donne
                readonly property string zText: "Z " + mm(v.s.z || 0) + (v.s.zmax > 0 ? " / " + mm(v.s.zmax) : "") + " mm"
                Repeater {
                    model: [["layers-outline", v.s.layers > 0 ? v.s.layer + " / " + v.s.layers : "—"], ["arrow-expand-vertical", facts.zText],
                            ["speedometer", v.s.speed + " %"], ["fan", v.s.fan + " %"]]
                    Row { spacing: 5
                        Ico { name: modelData[0]; size: 20; color: app.theme.muted }
                        Txt { text: modelData[1]; size: 18 } }
                }
            }
        }

        Column {                            // réglages pendant l'impression
            id: tune
            visible: v.tuning
            width: parent.width; spacing: 6
            Stepper { width: parent.width; title: L.tr("Z height"); value: (v.s.zoff > 0 ? "+" : "") + (v.s.zoff || 0).toFixed(3) + " mm"
                      canReset: false; onMinus: pr.babystep(-0.01); onPlus: pr.babystep(0.01) }
            Stepper { width: parent.width; title: L.tr("Speed"); value: v.s.speed + " %"; canReset: v.s.speed !== 100
                      onMinus: pr.setSpeed(v.s.speed - 5); onPlus: pr.setSpeed(v.s.speed + 5); onReset: pr.setSpeed(100) }
            Stepper { width: parent.width; title: L.tr("Flow"); value: v.s.flow + " %"; canReset: v.s.flow !== 100
                      onMinus: pr.setFlow(v.s.flow - 1); onPlus: pr.setFlow(v.s.flow + 1); onReset: pr.setFlow(100) }
            Stepper { width: parent.width; title: L.tr("Fan"); value: v.s.fan + " %"; visible: !!v.s.hasFan
                      onMinus: pr.setFan(v.s.fan - 10); onPlus: pr.setFan(v.s.fan + 10) }
        }

        Row {
            id: keys
            anchors.bottom: parent.bottom
            width: parent.width; spacing: 10; height: 64
            readonly property real kw: (width - 20) / 3
            readonly property int fs: kw < 135 ? 16 : 18
            Btn { visible: !!v.s.active; width: keys.kw; height: 64; size: keys.fs; iconSize: 22; kind: "accent"
                  icon: v.s.state === "paused" ? "play" : "pause"; label: v.s.state === "paused" ? L.tr("Resume") : L.tr("Pause")
                  onClicked: v.s.state === "paused" ? pr.resume() : pr.pause() }
            Btn { visible: !!v.s.active; width: keys.kw; height: 64; size: keys.fs; iconSize: 22; icon: v.s.state === "paused" ? "swap-horizontal" : "tune-variant"
                  label: v.s.state === "paused" ? L.tr("Filament") : L.tr("Adjust"); on: v.tuning && v.s.state !== "paused"
                  onClicked: v.s.state === "paused" ? ui.filament = true : v.tuning = !v.tuning }
            Btn { visible: !!v.s.active; width: keys.kw; height: 64; size: keys.fs; iconSize: 22; icon: "stop"; label: L.tr("Cancel")
                  onClicked: ui.confirm(L.tr("Cancel the print?"), L.tr("%1 will stop at %2 %. It cannot be resumed.", v.s.file, Math.floor(v.s.progress * 100)), L.tr("Cancel the print"), function () { pr.cancel() }, true) }
            Btn { visible: !v.s.active; width: (keys.width - 10) / 2; height: 64; icon: "check"; label: L.tr("Done"); kind: "accent"; onClicked: pr.clearJob() }
            Btn { visible: !v.s.active; width: (keys.width - 10) / 2; height: 64; icon: "restart"; label: L.tr("Print again")
                  onClicked: { var f = v.s.path; ui.confirm(L.tr("Print again?"), v.s.file + "\n" + L.tr("Make sure the bed is clear."), L.tr("Print"), function () { pr.start(f) }) } }
        }
    }
}
