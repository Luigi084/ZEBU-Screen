import QtQuick 2.15

// Clavier à l'écran : lettres selon la langue, puis tous les signes du clavier (mots de passe Wi-Fi).
Column {
    id: k
    property string text
    property int maxLength: 64
    property bool shift: false
    property int page: 0                    // 0 lettres, 1 chiffres et signes, 2 autres signes
    property real keyHeight: 54
    signal accepted()
    spacing: 6
    readonly property var letters: app.language === "fr" ? ["azertyuiop", "qsdfghjklm", "wxcvbn"]
        : app.language === "de" ? ["qwertzuiop", "asdfghjkl", "yxcvbnm"] : ["qwertyuiop", "asdfghjkl", "zxcvbnm"]
    readonly property var rows_: page === 0 ? letters : page === 1 ? ["1234567890", "@#&*-_+=()", "!?.,:;'\""] : ["[]{}<>\\|/~", "$%^`", ""]
    function put(c) { if (text.length < maxLength) text += c; shift = false }

    Repeater {
        model: 3
        Row {
            id: line
            readonly property int no: index
            readonly property var keys: k.rows_[index].split("")
            readonly property real unit: (k.width - 9 * 6) / 10
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 6
            Btn { visible: line.no === 2; width: line.unit * 1.5; height: k.keyHeight; icon: k.page === 0 ? "arrow-up-bold" : ""; label: k.page === 0 ? "" : k.page === 1 ? "{ } \\" : "1 2 3"
                  size: 18; on: k.page === 0 && k.shift; onClicked: k.page === 0 ? k.shift = !k.shift : k.page = 3 - k.page }
            Repeater {
                model: line.keys
                Btn { width: line.unit; height: k.keyHeight; size: 23; label: k.shift ? modelData.toUpperCase() : modelData; onClicked: k.put(label) }
            }
            Btn { visible: line.no === 2; width: line.unit * 1.5; height: k.keyHeight; icon: "backspace-outline"; repeat: true; onClicked: k.text = k.text.slice(0, -1) }
        }
    }
    Row {
        width: parent.width; spacing: 6
        Btn { width: k.width * 0.2; height: k.keyHeight; size: 19; label: k.page === 0 ? "1 2 3 @" : "a b c"; onClicked: { k.page = k.page === 0 ? 1 : 0; k.shift = false } }
        Btn { width: k.width * 0.8 - 6; height: k.keyHeight; size: 17; label: L.tr("Space"); onClicked: k.put(" ") }
    }
}
