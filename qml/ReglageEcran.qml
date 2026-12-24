import QtQuick 2.15
import Zebu 1.0

Flickable {
    id: f
    contentHeight: g.height; clip: true; boundsBehavior: Flickable.StopAtBounds
    readonly property real half: ui.portrait ? width : (width - 16) / 2
    Flow {
        id: g
        width: f.width; spacing: 16
        Column {
            width: g.width; spacing: 6
            Txt { text: L.tr("Standby screen after"); size: 18 }
            Choice {
                width: parent.width; keyHeight: 60; size: 17
                readonly property var times: [0, 1, 5, 10, 30, 60]
                options: (times.indexOf(app.standbyMin) < 0 ? times.concat([app.standbyMin]) : times)
                    .map(function (n) { return { label: n === 0 ? L.tr("Never") : n === 60 ? "1 h" : n + " min", value: n } })
                value: app.standbyMin; onPicked: function (x) { app.setStandby(x) }
            }
        }
        Column {
            width: f.half; spacing: 6; opacity: app.standbyMin > 0 ? 1 : 0.4
            Txt { text: L.tr("During a print"); size: 18 }
            Choice { width: parent.width; keyHeight: 60; size: 17; enabled: app.standbyMin > 0
                     options: [{ label: L.tr("Standby too"), value: true }, { label: L.tr("Stay on"), value: false }]
                     value: app.standbyPrinting; onPicked: function (x) { app.setStandbyPrinting(x) } }
        }
        Column {
            width: f.half; spacing: 6; opacity: app.standbyMin > 0 ? 1 : 0.4
            Txt { text: L.tr("On standby"); size: 18 }
            Choice { width: parent.width; keyHeight: 60; size: 17; enabled: app.standbyMin > 0
                     options: [{ label: L.tr("Starry sky"), value: true }, { label: L.tr("Clock only"), value: false }]
                     value: app.standbyStars; onPicked: function (x) { app.setStandbyStars(x) } }
        }
        Column {
            width: f.half; spacing: 6
            Txt { text: L.tr("Print level shown by"); size: 18 }
            Choice { width: parent.width; keyHeight: 60; size: 17; options: [{ label: L.tr("Height"), value: "height" }, { label: L.tr("Percentage"), value: "progress" }]
                     value: app.waveLevel; onPicked: function (x) { app.setWaveLevel(x) } }
        }
        Column {
            width: f.half; spacing: 6
            Txt { text: L.tr("Height in the layer label"); size: 18 }
            Choice { width: parent.width; keyHeight: 60; size: 17; options: [{ label: L.tr("Shown"), value: true }, { label: L.tr("Hidden"), value: false }]
                     value: app.waveZ; onPicked: function (x) { app.setWaveZ(x) } }
        }
        Column {
            width: f.half; spacing: 6
            Txt { text: L.tr("Night mode, %1 to %2", app.nightStart, app.nightEnd); size: 18 }
            Choice { width: parent.width; keyHeight: 60; size: 17; options: [{ label: L.tr("Automatic"), value: true }, { label: L.tr("Never"), value: false }]
                     value: app.nightEnabled; onPicked: function (x) { app.setNight(x) } }
        }
        Column {
            width: f.half; spacing: 6
            Txt { text: L.tr("Screen rotation"); size: 18 }
            Choice { width: parent.width; keyHeight: 60; size: 17; options: [0, 90, 180, 270].map(function (n) { return { label: n + "°", value: n } })
                     value: app.rotation; onPicked: function (x) { app.setRotation(x) } }
        }
    }
}
