import QtQuick 2.15
import Zebu 1.0

Item {
    readonly property string st: pr.s.state || "offline"
    Column {
        anchors.centerIn: parent
        width: Math.min(parent.width, 560); spacing: 14
        Ico { width: parent.width; name: st === "error" ? "alert-octagon" : "printer-3d-off"; size: 84
              color: st === "error" ? app.theme.err : app.theme.muted }
        Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; bold: true; size: 28
              text: st === "offline" ? L.tr("Printer is off") : st === "starting" ? L.tr("Klipper is starting") : L.tr("Klipper has stopped") }
        Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; maximumLineCount: 6; size: 17; color: app.theme.muted
              text: st === "offline" ? L.tr("No answer from Moonraker at %1. Retrying every 2 seconds.", app.printers[app.current].host)
                                     : (pr.s.msg || "") }
        Row {
            visible: st === "error"
            anchors.horizontalCenter: parent.horizontalCenter; spacing: 10
            Btn { width: 250; label: L.tr("Restart firmware"); icon: "restart"; kind: "accent"; onClicked: pr.restartFirmware() }
            Btn { width: 200; label: L.tr("Restart Klipper"); onClicked: pr.restartKlipper() }
        }
    }
}
