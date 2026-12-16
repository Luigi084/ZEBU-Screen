import QtQuick 2.15
import Zebu 1.0

Column {
    id: c
    spacing: 14
    readonly property string warn: pr.s.active ? L.tr("The current print will be lost.") : ""
    Grid {
        id: g
        width: c.width; columns: 2; spacing: 10
        Repeater {
            model: [[L.tr("Restart Klipper"), "restart", "restartKlipper"], [L.tr("Restart firmware"), "restart", "restartFirmware"],
                    [L.tr("Reboot"), "refresh", "reboot"], [L.tr("Shut down"), "power", "shutdown"]]
            Btn { width: (g.width - 10) / 2; height: 110; vertical: true; icon: modelData[1]; label: modelData[0]; size: 19; iconSize: 36
                  onClicked: { var fn = modelData[2]; ui.confirm(modelData[0], c.warn, modelData[0], function () { pr[fn]() }, !!pr.s.active) } }
        }
    }
    Txt { width: c.width; text: L.tr("Settings file: %1", app.configPath); size: 15; color: app.theme.muted; wrapMode: Text.Wrap }
}
