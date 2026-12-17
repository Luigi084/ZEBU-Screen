import QtQuick 2.15
import ZebuScenery 1.0
import Zebu 1.0

// Choisir la matière, puis charger ou décharger. La buse chauffe d'abord toute seule.
Item {
    id: v
    readonly property bool p: ui.portrait
    readonly property var f: pr.filament
    readonly property var nozzle: (pr.s.temps || {})["extruder"] || ({ t: 0, target: 0 })
    readonly property bool working: f.stage === "heat" || f.stage === "move"
    readonly property bool low: !!pr.s.pos && (pr.s.homed || "").indexOf("z") >= 0 && pr.s.pos[2] < 10
    readonly property var mats: {
        var out = [], now = Math.round(start)
        if (now >= pr.minExtrude) out.push({ label: L.tr("Current") + " " + now + "°", value: now })
        pr.materials.forEach(function (x) { if (x.temp !== now) out.push({ label: x.name + " " + x.temp + "°", value: x.temp }) })
        return out.slice(0, 4)
    }
    property real start: 0                  // consigne à l'ouverture : celle du print en pause
    property real temp: 0
    Component.onCompleted: { start = nozzle.target; temp = mats.length ? mats[0].value : 200 }
    Component.onDestruction: pr.filamentSeen()

    Item {
        id: head
        width: parent.width; height: 52
        Btn { id: back; width: 130; height: 50; icon: "chevron-left"; label: L.tr("Back"); enabled: v.f.stage !== "move"
              onClicked: { pr.cancelFilament(); ui.filament = false } }
        Txt { anchors.left: back.right; anchors.leftMargin: 14; anchors.right: deg.left; height: 50; text: L.tr("Filament"); bold: true; size: 24 }
        Num { id: deg; anchors.right: parent.right; height: 50; size: 38
              text: Math.round(v.nozzle.t || 0) + "°"; color: v.nozzle.target > 0 ? app.theme.hot : app.theme.text }
    }

    // ---- choix
    Column {
        id: pick
        visible: !v.working
        y: head.height + 12; width: parent.width; spacing: 12
        Txt { visible: pr.macrosHeat; width: parent.width; height: 62; size: 18; color: app.theme.muted; wrapMode: Text.Wrap; maximumLineCount: 2
              text: L.tr("Your Klipper macros set the temperature themselves.") }
        Choice { visible: !pr.macrosHeat; width: parent.width; keyHeight: 62; size: v.p && v.mats.length > 3 ? 15 : 18
                 options: v.mats; value: v.temp; onPicked: function (x) { v.temp = x } }
        Grid {
            id: g
            width: parent.width; columns: v.p ? 1 : 2; spacing: 12
            readonly property real kh: v.p ? 130 : Math.max(110, v.height - head.height - 62 - 36 - foot.height - 12)
            Btn { width: v.p ? g.width : (g.width - 12) / 2; height: g.kh; kind: "accent"; vertical: !v.p; icon: "tray-arrow-down"; iconSize: 56; size: 26
                  label: L.tr("Load"); onClicked: pr.startFilament("load", v.temp) }
            Btn { width: v.p ? g.width : (g.width - 12) / 2; height: g.kh; vertical: !v.p; icon: "tray-arrow-up"; iconSize: 56; size: 26
                  label: L.tr("Unload"); onClicked: pr.startFilament("unload", v.temp) }
        }
        Item {
            id: foot
            width: parent.width; height: 58
            readonly property bool loaded: v.f.stage === "done" && v.f.action === "load"
            Txt {
                anchors.left: parent.left; anchors.right: more.visible ? more.left : parent.right; anchors.rightMargin: 12
                height: parent.height; wrapMode: Text.Wrap; maximumLineCount: 2; size: 18
                color: v.f.stage === "done" ? app.theme.ok : v.low ? app.theme.hot : app.theme.muted
                text: foot.loaded ? L.tr("Filament loaded.") : v.f.stage === "done" ? L.tr("Filament released: pull it out.")
                    : v.low ? L.tr("The nozzle is close to the bed: raise it first.")
                    : L.tr("To load, push the filament into the extruder first.")
            }
            Btn { id: more; visible: foot.loaded; anchors.right: parent.right; width: 190; height: 56; icon: "water-percent"; label: L.tr("Purge more")
                  enabled: !!pr.s.canExtrude; onClicked: pr.extrude(20) }
        }
    }

    // ---- en cours : l'extrudeur à gauche (en haut en portrait), l'étape à côté
    Item {
        id: run
        visible: v.working
        y: head.height + 12; width: parent.width; height: parent.height - y
        readonly property bool heating: v.f.stage === "heat" || (v.f.stage === "move" && !v.f.hot)
        readonly property bool settling: v.f.stage === "move" && !v.f.hot && goal > 0 && (v.nozzle.t || 0) >= goal - 2
        readonly property real goal: v.f.target > 0 ? v.f.target : v.nozzle.target || 0
        Feed {
            id: feed
            readonly property real w: v.p ? run.width : run.width * 0.45
            readonly property real h: v.p ? run.height * 0.62 : run.height
            width: Math.round(w * ui.u); height: Math.round(h * ui.u); scale: 1 / ui.u; transformOrigin: Item.TopLeft
            action: v.f.action || "load"
            active: v.working; speed: pr.feed; running: pr.feed !== 0 && !ui.asleep     // suit l'extrudeur, pas la consigne
            heat: run.heating ? Math.min(1, Math.max(0, ((v.nozzle.t || 0) - 30) / Math.max(1, (run.goal || 200) - 30))) : 1
            filament: app.theme.accent; hot: app.theme.hot; metal: app.theme.line; plate: app.theme.raised; inner: app.theme.bg; ink: app.theme.muted
        }
        Column {
            x: v.p ? 0 : feed.w + 18; width: parent.width - x; spacing: 16
            y: v.p ? feed.h + 14 : Math.max(0, (parent.height - height) / 2)
            Txt { width: parent.width; horizontalAlignment: v.p ? Text.AlignHCenter : Text.AlignLeft; wrapMode: Text.Wrap; maximumLineCount: 2; bold: true; size: 26
                  text: run.settling ? L.tr("Temperature settling") : !run.heating ? (v.f.action === "load" ? L.tr("Loading filament") : L.tr("Unloading filament"))
                      : run.goal > 0 ? L.tr("Nozzle heating to %1°", Math.round(run.goal)) : L.tr("Nozzle heating") }
            Rectangle {
                width: parent.width; height: 14; radius: 7; color: app.theme.raised
                visible: run.heating && run.goal > 0
                Rectangle { height: 14; radius: 7; color: app.theme.hot
                            width: Math.max(14, parent.width * Math.min(1, (v.nozzle.t || 0) / Math.max(1, run.goal)))
                            Behavior on width { NumberAnimation { duration: 400 } } }
            }
            Btn { width: Math.min(parent.width, 220); height: 60; anchors.horizontalCenter: v.p ? parent.horizontalCenter : undefined
                  visible: v.f.stage === "heat"; icon: "close"; label: L.tr("Cancel"); onClicked: pr.cancelFilament() }
        }
    }
}
