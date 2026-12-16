pragma Singleton
import QtQuick 2.15

// L.tr('Text %1', valeur) : la liaison se recalcule quand la langue change (elle lit app.words)
QtObject {
    function tr(s) {
        var r = app.words[s] || s
        for (var i = 1; i < arguments.length; i++) r = r.split("%" + i).join(String(arguments[i]))
        return r
    }
}
