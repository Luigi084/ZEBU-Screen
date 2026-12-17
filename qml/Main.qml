import QtQuick 2.15
import ZebuScenery 1.0
import Zebu 1.0
import "Patterns.js" as Patterns

Rectangle {
    id: win
    readonly property bool turned: app.rotation % 180 !== 0
    readonly property real vw: turned ? height : width
    readonly property real vh: turned ? width : height
    color: app.theme.bg

    Item {
        id: ui
        readonly property bool portrait: win.vh > win.vw
        // l'interface est dessinée pour au moins 780x480 (ou 480x780), puis mise à l'échelle de l'écran
        readonly property real u: Math.max(0.3, Math.min(win.vw / (portrait ? 480 : 780), win.vh / (portrait ? 780 : 480)))
        readonly property var s: pr.s
        readonly property bool usable: s.state !== undefined && ["offline", "error", "starting"].indexOf(s.state) < 0
        readonly property string pageId: app.pages[page].id
        property int page: 0
        property var keypadFor: null
        property var ask: null
        property bool asleep: false
        property string settingsPage: ""    // sous-page ouverte dans Réglages
        property var wifiNet: null          // réseau choisi dans la page Wi-Fi
        property bool camera: false         // caméra en grand, par-dessus la page
        property bool filament: false       // page Filament ouverte depuis l'accueil
        width: win.vw / u
        height: win.vh / u
        anchors.centerIn: parent
        scale: u
        rotation: app.rotation

        function go(id) { for (var i = 0; i < app.pages.length; i++) if (app.pages[i].id === id) page = i }
        function confirm(title, text, yes, action, danger) { ask = { title: title, text: text, yes: yes, action: action, danger: !!danger } }
        function saveConfig() { confirm(L.tr("Save?"), L.tr("Klipper writes the new values to its configuration, then restarts. Do not cut the power before the message “Saved”."), L.tr("Save"), function () { cal.save() }) }
        function forgetWifi(s) { confirm(L.tr("Forget %1?", s), L.tr("Its password will be erased from this machine."), L.tr("Forget"), function () { net.forget(s) }, true) }
        function setTemp(h) { keypadFor = h }
        function dirty() { if (idle.wanted) idle.restart(); upd.touched() }

        // ---------------------------------------------------------------- fond
        Rectangle { anchors.fill: parent; color: app.theme.bg }
        Canvas {
            id: weave
            anchors.fill: parent
            visible: app.theme.background === "carbon" && app.theme.background_image === "" && app.theme.pattern === ""
            onVisibleChanged: requestPaint()
            Connections { target: app; function onThemeChanged() { weave.requestPaint() } }
            onPaint: {
                var c = getContext("2d"), n = 6, dark = app.theme.dark
                c.reset()
                for (var y = 0; y < height / n; y++)
                    for (var x = 0; x < width / n; x++) {
                        c.fillStyle = ((x + y) % 4 < 2) ? (dark ? "rgba(255,255,255,0.035)" : "rgba(255,255,255,0.55)")
                                                        : (dark ? "rgba(0,0,0,0.28)" : "rgba(0,0,0,0.035)")
                        c.fillRect(x * n, y * n, n - 1, n - 0.5)
                    }
            }
        }
        // motif dessiné par l'écran ; il prend la place de l'image, qui ne sert alors qu'aux versions plus anciennes
        Canvas {
            id: motif
            anchors.fill: parent
            visible: app.theme.pattern !== ""
            onVisibleChanged: requestPaint()
            onWidthChanged: requestPaint()
            onHeightChanged: requestPaint()
            Connections { target: app; function onThemeChanged() { if (motif.visible) motif.requestPaint() } }
            onPaint: Patterns.paint(getContext("2d"), width, height, app.theme)
        }
        Image { anchors.fill: parent; visible: source != "" && app.theme.pattern === ""; fillMode: Image.PreserveAspectCrop
                source: app.theme.pattern === "" ? app.theme.background_url : "" }

        // ---------------------------------------------------------------- bandeau
        Item {
            id: bar
            x: ui.portrait ? 0 : rail.width
            width: ui.width - x; height: 58
            Column {
                anchors.left: parent.left; anchors.leftMargin: 14; anchors.right: bulb.visible ? bulb.left : eye.visible ? eye.left : clock.left; anchors.rightMargin: ui.portrait ? 2 : 8
                anchors.verticalCenter: parent.verticalCenter
                Txt { width: parent.width; text: app.printers[app.current].name; bold: true; size: 20 }
                Row {
                    id: where
                    width: parent.width; spacing: 7
                    Rectangle { width: 10; height: 10; radius: 5; anchors.verticalCenter: parent.verticalCenter; color: ui.stateColor }
                    Txt { width: Math.min(implicitWidth, where.width - 17); text: ui.stateLabel; size: ui.portrait ? 14 : 15; color: app.theme.muted }
                }
            }
            Num { id: clock; anchors.right: estop.left; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter
                  text: app.clock; size: 28 }
            Btn { id: eye; visible: cam.available; anchors.right: clock.left; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter
                  width: 56; height: 46; icon: "video"; iconSize: 26; onClicked: ui.camera = true }
            LightKey { id: bulb; visible: pr.light && ui.usable; anchors.right: eye.visible ? eye.left : clock.left; anchors.rightMargin: eye.visible ? 8 : 14
                       anchors.verticalCenter: parent.verticalCenter }
            Btn {
                id: estop
                anchors.right: parent.right; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter
                width: 108; height: 46; kind: "danger"; label: L.tr("Stop"); icon: "alert-octagon"; size: 16; iconSize: 20
                enabled: ui.usable
                onClicked: pr.emergencyStop()
            }
        }
        readonly property string stateLabel: ({ offline: L.tr("Offline"), starting: L.tr("Klipper is starting"), error: L.tr("Klipper stopped"),
            standby: s.busy ? L.tr("Busy") : L.tr("Ready"), printing: L.tr("Printing"), paused: L.tr("Paused"), complete: L.tr("Print finished"),
            cancelled: L.tr("Print cancelled"), failed: L.tr("Print failed") })[s.state] || ""
        readonly property color stateColor: ({ offline: app.theme.muted, starting: app.theme.warn, error: app.theme.err,
            printing: app.theme.accent, paused: app.theme.warn, failed: app.theme.err })[s.state] || app.theme.ok

        // ---------------------------------------------------------------- navigation
        Rectangle {
            id: rail
            color: app.theme.surface
            width: ui.portrait ? ui.width : 92
            height: ui.portrait ? 74 : ui.height
            y: ui.portrait ? ui.height - height : 0
            Grid {
                id: navGrid
                anchors.fill: parent; anchors.margins: 6
                columns: ui.portrait ? app.pages.length : 1
                spacing: 5
                Repeater {
                    model: app.pages
                    Btn {
                        width: ui.portrait ? (navGrid.width - 5 * (app.pages.length - 1)) / app.pages.length : navGrid.width
                        height: ui.portrait ? navGrid.height : (navGrid.height - 5 * (app.pages.length - 1)) / app.pages.length
                        vertical: true; icon: modelData.icon; label: L.tr(modelData.label)
                        size: 13; iconSize: 25
                        on: ui.page === index
                        onClicked: { if (pr.filament.stage !== "move") { pr.cancelFilament(); ui.filament = false } ui.settingsPage = ""; ui.page = index }
                    }
                }
            }
        }

        // ---------------------------------------------------------------- page
        Item {
            id: body
            x: bar.x + 12; y: bar.height + 2
            width: ui.width - x - 12
            height: ui.height - y - (ui.portrait ? rail.height + 8 : 10)
            Loader {
                id: loader
                anchors.fill: parent
                // sans Klipper, seuls les réglages restent accessibles
                source: ui.usable || ui.pageId === "settings" ? app.pages[ui.page].src : "PageHorsLigne.qml"
                onStatusChanged: if (status === Loader.Error) toast.show(L.tr("Unreadable page: %1", source), "error")
            }
        }

        Loader { anchors.fill: parent; active: ui.camera; source: "VueCamera.qml" }
        Connections { target: cam; function onChanged() { if (!cam.available) ui.camera = false } }

        // ---------------------------------------------------------------- fenêtres
        Rectangle {
            id: veil
            anchors.fill: parent
            color: Qt.rgba(0, 0, 0, 0.66)
            visible: app.askLanguage || ui.wifiNet !== null || ui.keypadFor !== null || ui.ask !== null || pr.prompt.title !== undefined
            MouseArea { anchors.fill: parent }
            Btn {                           // l'arrêt d'urgence reste accessible sous une fenêtre ouverte
                x: ui.width - width - 10; y: (bar.height - height) / 2
                width: estop.width; height: estop.height; kind: "danger"; label: L.tr("Stop"); icon: "alert-octagon"; size: 16; iconSize: 20
                visible: ui.usable
                onClicked: pr.emergencyStop()
            }
            Loader { anchors.verticalCenter: parent.verticalCenter
                     x: ui.portrait ? (parent.width - width) / 2 : Math.min((parent.width - width) / 2, parent.width - estop.width - width - 20)
                     active: ui.keypadFor !== null
                     sourceComponent: Component { Keypad { h: ui.keypadFor; portrait: ui.portrait; onClose: ui.keypadFor = null } } }
            Loader { x: (parent.width - width) / 2; y: ui.portrait ? (parent.height - height) / 2 : parent.height - height - 4
                     active: ui.wifiNet !== null
                     sourceComponent: Component { WifiFenetre { n: ui.wifiNet; onClose: ui.wifiNet = null } } }
            Panel {                         // premier lancement : choix de la langue
                visible: app.askLanguage
                anchors.centerIn: parent
                width: Math.min(ui.width - 32, 520); height: lc.height + 40
                Column {
                    id: lc
                    x: 20; y: 20; width: parent.width - 40; spacing: 16
                    Ico { width: parent.width; name: "translate"; size: 46; color: app.theme.accentInk }
                    Grid {
                        id: lg
                        width: parent.width; columns: 2; spacing: 10
                        Repeater { model: app.languages
                            Btn { width: (lg.width - 10) / 2; height: 62; size: 20; label: modelData.name; onClicked: app.setLanguage(modelData.id) } }
                    }
                }
            }
            Dialog {
                anchors.centerIn: parent
                visible: !app.askLanguage && ui.ask === null && ui.keypadFor === null && pr.prompt.title !== undefined
                title: pr.prompt.title || ""; text: pr.prompt.text || ""
                buttons: pr.prompt.buttons || []; footer: pr.prompt.footer || []
                onPicked: function (b) { pr.gcode(b.gcode) }
                onClose: pr.dismissPrompt()
            }
            Dialog {
                anchors.centerIn: parent
                visible: ui.ask !== null
                title: ui.ask ? ui.ask.title : ""; text: ui.ask ? ui.ask.text : ""
                closable: false
                footer: ui.ask ? [{ label: L.tr("Back"), style: "" }, { label: ui.ask.yes, style: ui.ask.danger ? "error" : "primary", yes: true }] : []
                onPicked: function (b) { var a = ui.ask.action; ui.ask = null; if (b.yes) a() }
            }
        }

        // ---------------------------------------------------------------- messages
        Rectangle {
            id: toast
            property string kind
            function show(t, k) { msg.text = t; kind = k; opacity = 1; hide.restart() }
            // dans le bandeau : ne couvre ni les touches de la page, ni l'arrêt d'urgence
            x: body.x; y: 5
            width: ui.width - estop.width - 20 - x; height: Math.max(50, msg.implicitHeight + 10)
            radius: app.theme.radius
            color: kind === "error" ? app.theme.danger : app.theme.raised
            opacity: 0; visible: opacity > 0
            Behavior on opacity { NumberAnimation { duration: 180 } }
            Ico { id: ti; x: 14; anchors.verticalCenter: parent.verticalCenter; name: toast.kind === "error" ? "alert" : "check"; color: msg.color }
            Txt { id: msg; anchors.left: ti.right; anchors.leftMargin: 10; anchors.right: parent.right; anchors.rightMargin: 14
                  anchors.verticalCenter: parent.verticalCenter; wrapMode: Text.Wrap; maximumLineCount: 3; size: 16
                  color: toast.kind === "error" ? app.theme.onErr : app.theme.text }
            Timer { id: hide; interval: 7000; onTriggered: toast.opacity = 0 }
            MouseArea { anchors.fill: parent; onClicked: toast.opacity = 0 }
        }
        Connections { target: pr; function onToast(t, k) { toast.show(t, k) } }
        Connections { target: net; function onToast(t, k) { toast.show(t, k) } }

        // ---------------------------------------------------------------- nuit et veille
        Rectangle { anchors.fill: parent; color: "black"; visible: app.night; opacity: 1 - app.nightLevel }
        Timer {
            id: idle
            readonly property bool wanted: app.standbyMin > 0 && (app.standbyPrinting || !ui.s.active)
            interval: Math.max(0.01, app.standbyMin) * 60000
            onWantedChanged: if (wanted) restart(); else { stop(); ui.asleep = false }
            onIntervalChanged: if (wanted) restart()
            Component.onCompleted: if (wanted) restart()
            onTriggered: ui.asleep = true
        }
        MouseArea {                         // observe chaque appui sans le prendre
            anchors.fill: parent
            propagateComposedEvents: true
            onPressed: function (mouse) { mouse.accepted = false; ui.dirty() }
        }
        Rectangle {
            anchors.fill: parent; color: "black"; visible: ui.asleep
            property int age: 0             // l'heure dérive de quelques pixels : rien ne reste imprimé sur la dalle
            Timer { interval: 2000; repeat: true; running: ui.asleep; onTriggered: parent.age += 2 }
            Sky { width: Math.round(parent.width * ui.u); height: Math.round(parent.height * ui.u); scale: 1 / ui.u; transformOrigin: Item.TopLeft; zoom: ui.u
                  visible: app.standbyStars; running: ui.asleep && app.standbyStars; level: app.night ? 0.55 : 1 }
            Num { id: big; anchors.centerIn: parent; anchors.horizontalCenterOffset: Math.round(16 * Math.sin(parent.age / 110)); anchors.verticalCenterOffset: Math.round(-14 + 12 * Math.sin(parent.age / 70))
                  text: app.clock; size: 120; color: "#8a8f92" }
            Txt { anchors.top: big.bottom; anchors.horizontalCenter: big.horizontalCenter; size: 22; color: "#6d7376"
                  text: ui.s.active ? L.tr("%1 %, done around %2", Math.floor(ui.s.progress * 100), ui.s.eta) : ui.stateLabel }
            MouseArea { anchors.fill: parent; onClicked: { ui.asleep = false; ui.dirty() } }
        }
        // réveil dès que l'état change (fin d'impression, pause, erreur, question d'une macro)
        onStateLabelChanged: { asleep = false; dirty(); if (s.state === "printing") filament = false; if (!usable) { keypadFor = null; ask = null } }
        Connections { target: pr; function onPromptChanged() { ui.asleep = false; ui.dirty() } }
    }
}
