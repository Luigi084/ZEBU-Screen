import QtQuick 2.15

// Une chauffe ou un capteur ; appuyer sur une chauffe ouvre le pavé numérique.
Item {
    id: r
    property var h
    property bool compact: false
    signal edit()
    readonly property var reading: pr.s.temps ? pr.s.temps[h.id] : undefined
    readonly property real cur: reading && reading.t !== null && reading.t !== undefined ? reading.t : NaN
    readonly property real tgt: reading ? reading.target : 0
    // froid, en chauffe, à température, encore chaud
    readonly property color col: tgt > 0 ? (Math.abs(cur - tgt) < 3 ? app.theme.ok : app.theme.hot)
                                         : (h.heater && cur > 45 ? app.theme.hot : app.theme.text)
    implicitHeight: compact ? 52 : 66

    Ico { id: ic; name: r.h.icon; size: 26; color: r.col; width: 30; anchors.verticalCenter: parent.verticalCenter }
    Txt { anchors.left: ic.right; anchors.leftMargin: 8; anchors.right: val.left; anchors.rightMargin: 6
          anchors.verticalCenter: parent.verticalCenter; text: r.h.label; color: app.theme.muted }
    Num { id: val; anchors.right: key.left; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter
          text: isNaN(r.cur) ? "—" : Math.round(r.cur) + "°"; size: r.compact ? 32 : 38; color: r.col }
    Btn {
        id: key
        anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
        visible: r.h.heater
        width: r.h.heater ? 92 : 0; height: r.compact ? 46 : 54
        label: r.tgt > 0 ? Math.round(r.tgt) + "°" : L.tr("Set")
        size: r.tgt > 0 ? 21 : 17
        onClicked: r.edit()
    }
}
