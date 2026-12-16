import QtQuick 2.15
import Zebu 1.0

Loader {
    readonly property string st: pr.s.state
    source: ui.filament && st !== "printing" ? "VueFilament.qml" : ["printing", "paused", "complete", "cancelled", "failed"].indexOf(st) >= 0 && pr.s.file !== "" ? "VueImpression.qml" : "VuePrete.qml"
}
