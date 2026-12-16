import QtQuick 2.15
import Zebu 1.0

Column {
    id: c
    spacing: 14
    Txt { width: c.width; text: upd.text; wrapMode: Text.Wrap; size: 20 }
    Btn { visible: upd.enabled; width: c.width; height: 76; size: 21; kind: upd.available ? "accent" : "normal"
          icon: upd.available ? "tray-arrow-down" : "refresh"; label: upd.available ? L.tr("Install now") : L.tr("Check")
          enabled: !(upd.available && pr.s.active)
          onClicked: upd.available ? upd.install() : upd.check() }
    Choice { visible: upd.enabled; width: c.width; keyHeight: 64; size: 19
             options: [{ label: L.tr("Automatic"), value: true }, { label: L.tr("On demand"), value: false }]
             value: upd.auto; onPicked: function (x) { upd.setAuto(x) } }
}
