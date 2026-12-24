import QtQuick 2.15
import ZebuScenery 1.0

// La pièce se remplit couche par couche : estompée au-dessus du trait, pleine en dessous.
Item {
    id: st
    property real progress: 0
    property int layerNo: 0
    property int layers: 0
    property real fill: -1                  // niveau imposé de 0 à 1 ; -1 : selon les couches
    property real zNow: 0                   // hauteur de la buse, sous le numéro de couche (0 : rien)
    property string source
    property bool live: true
    property bool flowing: false            // la surface ondule (impression en cours, écran allumé)
    property real zoom: 1                   // échelle de l'interface, pour un tracé net
    readonly property real swell: 4         // hauteur des vagues
    readonly property real f: fill >= 0 ? Math.min(1, fill) : layers > 0 ? Math.min(1, layerNo / layers) : progress

    Item {
        id: part
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.horizontalCenterOffset: st.live ? -24 : 0
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 10
        readonly property real ratio: ghost.implicitHeight > 0 ? ghost.implicitWidth / ghost.implicitHeight : 1
        height: Math.min(st.height - 26, (st.width - (st.live ? 70 : 20)) / ratio)
        width: height * ratio
        visible: ghost.status === Image.Ready

        Image {
            id: ghost
            anchors.fill: parent
            source: st.source
            opacity: st.live ? 0.2 : 1
            smooth: true; mipmap: true
        }
        Item {
            visible: st.live
            anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom
            height: Math.max(0, parent.height * st.f - st.swell - 2)   // le reste est dessiné par la vague
            clip: true
            Behavior on height { NumberAnimation { duration: 600; easing.type: Easing.OutCubic } }
            Image {
                anchors.bottom: parent.bottom
                width: part.width; height: part.height
                source: st.source
                smooth: true; mipmap: true
            }
        }
    }
    Ico {
        visible: !part.visible
        anchors.centerIn: parent
        name: "printer-3d-nozzle"; size: 90; color: app.theme.line
    }
    Rectangle {                             // plateau
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 4
        width: parent.width; height: 5; radius: 2
        color: app.theme.line
    }
    Item {                                  // couche en cours
        visible: st.live && part.visible
        width: parent.width
        y: part.y + part.height * (1 - st.f)
        Behavior on y { NumberAnimation { duration: 600; easing.type: Easing.OutCubic } }
        Wave {
            readonly property real high: 2 * (st.swell + 2)
            y: -high / 2; width: Math.round((parent.width - tag.width) * st.zoom); height: Math.round(high * st.zoom)
            scale: 1 / st.zoom; transformOrigin: Item.TopLeft; zoom: st.zoom
            running: st.flowing && st.visible; amplitude: st.flowing ? st.swell : 0   // en pause, l'eau se calme
            Behavior on amplitude { NumberAnimation { duration: 900 } }
            color: app.theme.accentInk; source: st.source
            partX: part.x; partWidth: part.width; partHeight: part.height; line: parent.y - part.y
        }
        Rectangle {
            id: tag
            anchors.right: parent.right
            y: Math.max(-height / 2, -parent.y)
            width: Math.max(lay.implicitWidth, zz.visible ? zz.implicitWidth : 0) + 16; height: zz.visible ? 46 : 28
            radius: Math.min(app.theme.radius, 8)
            color: app.theme.accent
            Column {
                anchors.centerIn: parent; spacing: -2
                Num { id: lay; anchors.horizontalCenter: parent.horizontalCenter; size: 20; color: app.theme.onAccent
                      text: st.layers > 0 ? st.layerNo : Math.round(st.progress * 100) + " %" }
                Num { id: zz; visible: st.zNow > 0; anchors.horizontalCenter: parent.horizontalCenter; size: 15; color: app.theme.onAccent
                      text: st.zNow.toFixed(2) + " mm" }
            }
        }
    }
}
