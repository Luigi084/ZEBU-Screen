import QtQuick 2.15
import Zebu 1.0

// Menu des réglages ; chaque entrée ouvre sa propre page.
Item {
    id: v
    readonly property bool p: ui.portrait
    readonly property var entries: [
        { id: "ReglageMaillage", icon: "grid", title: L.tr("Bed mesh"), detail: cal.meshSummary },
        { id: "ReglageVibrations", icon: "speedometer", title: L.tr("Input shaper"), detail: cal.shaperSummary },
        { id: "ReglageCamera", icon: "video", title: L.tr("Camera"), detail: cam.summary },
        { id: "ReglageTheme", icon: "palette-outline", title: L.tr("Theme"), detail: L.tr(app.theme.name) },
        { id: "ReglageWifi", icon: "wifi", title: L.tr("Wi-Fi"), detail: net.summary },
        { id: "ReglageEcran", icon: "brightness-6", title: L.tr("Display"), detail: L.tr("Standby, night, rotation") },
        { id: "ReglageLangue", icon: "translate", title: L.tr("Language"), detail: langName() },
        { id: "ReglageMaj", icon: "tray-arrow-down", title: L.tr("Updates"), detail: upd.text },
        { id: "ReglageSysteme", icon: "power", title: L.tr("System"), detail: L.tr("Restart, shut down") }
    ].concat(app.printers.length > 1 ? [{ id: "ReglageImprimante", icon: "printer-3d", title: L.tr("Printer"), detail: app.printers[app.current].name }] : [])
    function langName() { for (var i = 0; i < app.languages.length; i++) if (app.languages[i].id === app.language) return app.languages[i].name; return "" }
    function titleOf(id) { if (id === "ReglageCatalogue") return L.tr("More themes"); for (var i = 0; i < entries.length; i++) if (entries[i].id === id) return entries[i].title; return "" }

    Flickable {
        visible: ui.settingsPage === ""
        anchors.fill: parent; contentHeight: menu.height; clip: true; boundsBehavior: Flickable.StopAtBounds
        Grid {
            id: menu
            width: parent.width; columns: v.p ? 1 : 2; spacing: 10
            readonly property int rows_: Math.ceil(v.entries.length / columns)
            Repeater {
                model: v.entries
                Tile { width: (menu.width - 10 * (menu.columns - 1)) / menu.columns
                       height: Math.max(82, Math.min(130, (v.height - 10 * (menu.rows_ - 1)) / menu.rows_))
                       icon: modelData.icon; title: modelData.title; detail: modelData.detail
                       onClicked: ui.settingsPage = modelData.id }
            }
        }
    }
    Item {
        visible: ui.settingsPage !== ""
        anchors.fill: parent
        Btn { id: back; width: 130; height: 50; icon: "chevron-left"; label: L.tr("Back"); onClicked: ui.settingsPage = ui.settingsPage === "ReglageCatalogue" ? "ReglageTheme" : "" }
        Txt { anchors.left: back.right; anchors.leftMargin: 14; anchors.right: more.visible ? more.left : parent.right; height: 50; bold: true; size: 24; text: v.titleOf(ui.settingsPage) }
        Btn { id: more; visible: ui.settingsPage === "ReglageTheme"; anchors.right: parent.right; width: 190; height: 50; icon: "cloud-download-outline"; label: L.tr("More themes")
              onClicked: ui.settingsPage = "ReglageCatalogue" }
        Loader { y: 62; width: parent.width; height: parent.height - y
                 source: ui.settingsPage !== "" ? ui.settingsPage + ".qml" : ""
                 onStatusChanged: if (status === Loader.Error) toast.show(L.tr("Unreadable page: %1", source), "error") }
    }
}
