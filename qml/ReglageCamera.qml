import QtQuick 2.15
import Zebu 1.0

Item {
    id: f
    readonly property bool p: ui.portrait
    CameraView {
        id: view
        x: f.p ? 0 : f.width - width
        width: f.p ? f.width : f.width * 0.46
        height: Math.min(f.p ? f.height * 0.42 : f.height, width * 0.75)
        cover: true; zoom: ui.u; active: !ui.asleep && !ui.camera
        MouseArea { anchors.fill: parent; enabled: cam.available; onClicked: ui.camera = true }
    }
    Column {
        y: f.p ? view.height + 16 : 0
        width: f.p ? f.width : view.x - 18; spacing: 14
        Column {
            visible: !cam.available
            width: parent.width; spacing: 14
            Txt { width: parent.width; wrapMode: Text.Wrap; size: 19; text: L.tr("Add your camera in Fluidd or Mainsail: it appears here by itself.") }
            Btn { width: parent.width; height: 64; icon: "refresh"; label: L.tr("Search again"); onClicked: cam.search() }
        }
        Column {
            visible: cam.names.length > 1
            width: parent.width; spacing: 6
            Txt { text: L.tr("Camera shown"); size: 18 }
            Choice { width: parent.width; keyHeight: 60; options: cam.names.slice(0, 4).map(function (n, i) { return { label: n, value: i } })
                     value: cam.current; onPicked: function (i) { cam.select(i) } }
        }
        Column {
            visible: cam.available
            width: parent.width; spacing: 6
            Txt { text: L.tr("During a print"); size: 18 }
            Choice { width: parent.width; keyHeight: 60; options: [{ label: L.tr("Camera"), value: true }, { label: L.tr("3D part"), value: false }]
                     value: cam.inPrint; onPicked: function (x) { cam.setPrint(x) } }
        }
        Column {
            visible: cam.available
            width: parent.width; spacing: 6
            Txt { text: L.tr("Images per second"); size: 18 }
            Choice { width: parent.width; keyHeight: 60; options: [2, 5, 10, 15].map(function (n) { return { label: "" + n, value: n } })
                     value: cam.rate; onPicked: function (x) { cam.setFps(x) } }
        }
    }
}
