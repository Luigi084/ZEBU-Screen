import QtQuick 2.15
import Zebu 1.0

// Thèmes présents sur la machine, en liste comme les fichiers.
Item {
    id: v
    GridView {
        id: grid
        width: v.width + 10; height: v.height
        clip: true; boundsBehavior: Flickable.StopAtBounds
        readonly property int cols: ui.portrait ? 1 : Math.max(2, Math.floor(width / 420))
        cellWidth: width / cols; cellHeight: height / Math.max(1, Math.round(height / 170))
        model: app.themes
        Component.onCompleted: { for (var i = 0; i < app.themes.length; i++) if (app.themes[i].id === app.theme.id) positionViewAtIndex(i, GridView.Contain) }
        delegate: ThemeCard { width: grid.cellWidth - 10; height: grid.cellHeight - 10; t: modelData; current: app.theme.id === t.id; mark: current ? "check" : ""
                              onClicked: app.setTheme(t.id) }
    }
    Rectangle {
        visible: grid.contentHeight > grid.height + 2
        x: v.width + 3; width: 5; radius: 2.5; color: app.theme.accent
        y: grid.height * grid.visibleArea.yPosition; height: grid.height * grid.visibleArea.heightRatio
    }
}
