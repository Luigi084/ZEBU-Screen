import QtQuick 2.15
import Zebu 1.0

Flickable {
    id: v
    contentHeight: col.implicitHeight; clip: true; boundsBehavior: Flickable.StopAtBounds
    readonly property bool p: ui.portrait
    Column {
        id: col
        width: v.width; spacing: 10
        Txt { text: L.tr("Theme"); bold: true; size: 19 }
        Grid {
            id: tg
            width: parent.width; columns: v.p ? 2 : 3; spacing: 10
            Repeater {
                model: app.themes
                Item {                      // échantillon dessiné avec les couleurs du thème
                    width: (tg.width - 10 * (tg.columns - 1)) / tg.columns; height: 104
                    readonly property var t: modelData
                    readonly property bool cur: app.theme.id === t.id
                    Rectangle { anchors.fill: parent; radius: t.radius; color: t.bg; border.width: cur ? 3 : 1; border.color: cur ? app.theme.accent : app.theme.line }
                    Txt { x: 12; y: 8; width: parent.width - 24; text: L.tr(t.name); color: t.text; font.family: t.font; bold: true }
                    Rectangle { x: 12; y: 46 + t.relief; width: (parent.width - 32) / 2; height: 40 - t.relief; radius: Math.min(14, t.radius); color: t.edge }
                    Rectangle { x: 12; y: 46 + (tm.pressed ? t.relief : 0); width: (parent.width - 32) / 2; height: 40 - t.relief; radius: Math.min(14, t.radius); color: t.raised }
                    Rectangle { x: parent.width / 2 + 4; y: 46 + t.relief; width: (parent.width - 32) / 2; height: 40 - t.relief; radius: Math.min(14, t.radius); color: t.accentEdge }
                    Rectangle { x: parent.width / 2 + 4; y: 46 + (tm.pressed ? t.relief : 0); width: (parent.width - 32) / 2; height: 40 - t.relief; radius: Math.min(14, t.radius); color: t.accent }
                    MouseArea { id: tm; anchors.fill: parent; onClicked: app.setTheme(t.id) }
                }
            }
        }
        Txt { text: L.tr("Language"); bold: true; size: 19 }
        Grid {
            id: lg
            width: parent.width; columns: v.p ? 3 : 6; spacing: 8
            Repeater { model: app.languages
                Btn { width: (lg.width - 8 * (lg.columns - 1)) / lg.columns; height: 50; size: 16; label: modelData.name
                      on: app.language === modelData.id; onClicked: app.setLanguage(modelData.id) } }
        }
        Txt { visible: app.printers.length > 1; text: L.tr("Printer"); bold: true; size: 19 }
        Choice { visible: app.printers.length > 1; width: parent.width
                 options: app.printers.map(function (x, i) { return { label: x.name, value: i } }); value: app.current
                 onPicked: function (x) { app.setPrinter(x) } }
        Grid {
            width: parent.width; columns: v.p ? 1 : 2; spacing: 14
            Column { width: v.p ? col.width : (col.width - 14) / 2; spacing: 8
                Txt { text: L.tr("Night mode, %1 to %2", app.nightStart, app.nightEnd); bold: true; size: 19 }
                Choice { width: parent.width; options: [{ label: L.tr("Automatic"), value: true }, { label: L.tr("Never"), value: false }]
                         value: app.nightEnabled; onPicked: function (x) { app.setNight(x) } } }
            Column { width: v.p ? col.width : (col.width - 14) / 2; spacing: 8
                Txt { text: L.tr("Screen rotation"); bold: true; size: 19 }
                Choice { width: parent.width; options: [0, 90, 180, 270].map(function (n) { return { label: n + "°", value: n } })
                         value: app.rotation; onPicked: function (x) { app.setRotation(x) } } }
        }
        Txt { text: L.tr("Updates"); bold: true; size: 19 }
        Txt { width: parent.width; text: upd.text; wrapMode: Text.Wrap; color: app.theme.muted }
        Grid {
            visible: upd.enabled
            width: parent.width; columns: v.p ? 1 : 2; spacing: 14
            Choice { width: v.p ? col.width : (col.width - 14) / 2; keyHeight: 54
                     options: [{ label: L.tr("Automatic"), value: true }, { label: L.tr("On demand"), value: false }]
                     value: upd.auto; onPicked: function (x) { upd.setAuto(x) } }
            Btn { width: v.p ? col.width : (col.width - 14) / 2; kind: upd.available ? "accent" : "normal"
                  icon: upd.available ? "tray-arrow-down" : "refresh"; label: upd.available ? L.tr("Install now") : L.tr("Check")
                  enabled: !(upd.available && pr.s.active)
                  onClicked: upd.available ? upd.install() : upd.check() }
        }
        Txt { text: L.tr("System"); bold: true; size: 19 }
        Grid {
            id: sys
            width: parent.width; columns: v.p ? 2 : 4; spacing: 8
            readonly property string warn: pr.s.active ? L.tr("The current print will be lost.") : ""
            Repeater {
                model: [[L.tr("Restart Klipper"), "restart", "restartKlipper"], ["Firmware", "restart", "restartFirmware"],
                        [L.tr("Reboot"), "refresh", "reboot"], [L.tr("Shut down"), "power", "shutdown"]]
                Btn { width: (sys.width - 8 * (sys.columns - 1)) / sys.columns; height: 58; icon: modelData[1]; label: modelData[0]; size: 15; iconSize: 20
                      onClicked: { var fn = modelData[2]; ui.confirm(modelData[0], sys.warn, modelData[0], function () { pr[fn]() }, !!pr.s.active) } }
            }
        }
        Txt { width: parent.width; text: L.tr("Settings file: %1", app.configPath); size: 14; color: app.theme.muted }
    }
}
