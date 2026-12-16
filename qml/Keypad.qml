import QtQuick 2.15
import Zebu 1.0

Panel {
    id: k
    property var h
    property bool portrait
    property string typed
    signal close()
    readonly property int v: typed === "" ? -1 : parseInt(typed)
    readonly property bool tooHot: h && h.max > 0 && v > h.max
    width: portrait ? 400 : 620; height: portrait ? 590 : 412
    function apply(t) { pr.setTemp(h.short, t); close() }

    Column {
        id: side
        x: 18; y: 16; spacing: 8
        width: k.portrait ? parent.width - 36 : 236
        Txt { text: k.h.label; bold: true; size: 22 }
        Num { text: k.typed === "" ? "—" : k.typed + "°"; size: 60; color: k.tooHot ? app.theme.err : app.theme.accentInk }
        Txt { width: parent.width; size: 15; color: k.tooHot ? app.theme.err : app.theme.muted
              text: k.h.max > 0 ? L.tr("Maximum %1°", k.h.max) : "" }
        Grid {
            width: parent.width; columns: k.portrait ? 3 : 1; spacing: 8
            Repeater {
                model: pr.presets.filter(function (p) { return p[k.h.short] !== undefined }).slice(0, 3)
                Btn { width: k.portrait ? (side.width - 16) / 3 : side.width; height: 50
                      label: modelData.name + "  " + modelData[k.h.short] + "°"; size: k.portrait ? 16 : 18
                      onClicked: k.apply(modelData[k.h.short]) }
            }
        }
    }
    Grid {
        id: pad
        anchors.right: parent.right; anchors.rightMargin: 18
        anchors.bottom: parent.bottom; anchors.bottomMargin: 16
        columns: 3; spacing: 8
        readonly property real kw: ((k.portrait ? k.width - 36 : 340) - 16) / 3
        Repeater {
            model: ["1", "2", "3", "4", "5", "6", "7", "8", "9", "<", "0", "0x"]
            Btn {
                width: pad.kw; height: k.portrait ? 60 : 66; size: 26
                label: modelData === "<" ? "" : modelData === "0x" ? L.tr("Off") : modelData
                Component.onCompleted: if (modelData === "0x") size = 17
                icon: modelData === "<" ? "backspace-outline" : ""
                onClicked: modelData === "<" ? k.typed = k.typed.slice(0, -1)
                         : modelData === "0x" ? k.apply(0)
                         : k.typed.length < 3 ? k.typed = (k.typed === "0" ? "" : k.typed) + modelData : 0
            }
        }
        Btn { width: pad.kw; height: 60; label: L.tr("Back"); onClicked: k.close() }
        Item { width: pad.kw; height: 60
            Btn { width: pad.kw * 2 + 8; height: 60; kind: "accent"; label: L.tr("Heat up"); icon: "fire"
                  enabled: k.v > 0 && !k.tooHot; onClicked: k.apply(k.v) } }
    }
}
