import QtQuick 2.15
import ZebuCamera 1.0

// Image de la caméra choisie ; le flux n'est ouvert que si elle est vraiment à l'écran.
Item {
    id: c
    property bool cover: false              // remplit le cadre, quitte à couper les bords
    property bool active: true
    property color back: "#0c0d0f"
    property real radius: app.theme.radius
    property real zoom: 1                   // échelle de l'interface, pour une image nette
    readonly property bool live: visible && active && cam.available && width > 0 && height > 0
    property bool counted: false
    function sync() { if (live !== counted) { counted = live; cam.watch(live) } }
    function size() { if (live) cam.fit(width * zoom, height * zoom, cover) }
    onLiveChanged: { size(); Qt.callLater(sync) }   // hors du calcul de « live », que watch() fait réévaluer
    onWidthChanged: size()
    onHeightChanged: size()
    onZoomChanged: size()
    onCoverChanged: size()
    Component.onCompleted: { size(); sync() }
    Component.onDestruction: if (counted) cam.watch(false)

    Rectangle { anchors.fill: parent; radius: c.radius; color: c.back }
    // dessinée en pixels réels puis ramenée à l'échelle : « contentsScale » est faux en rendu logiciel
    CameraFrame { width: Math.round(c.width * c.zoom); height: Math.round(c.height * c.zoom); scale: 1 / c.zoom; transformOrigin: Item.TopLeft
                  source: cam; cover: c.cover; radius: c.radius * c.zoom }
    Column {
        visible: !cam.live
        anchors.centerIn: parent; width: parent.width - 24; spacing: 8
        Ico { width: parent.width; name: "video"; size: 40; color: "#7d8488" }
        Txt { width: parent.width; text: cam.available ? cam.message : L.tr("No camera found"); wrapMode: Text.Wrap; horizontalAlignment: Text.AlignHCenter; size: 16; color: "#c3c8cb" }
    }
}
