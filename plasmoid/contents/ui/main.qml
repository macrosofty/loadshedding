/*
 * Load-Shedding Aware — Plasma 6 applet.
 *
 * A thin face over the same engine the daemon uses: it runs
 * `loadshedding status --json` on a timer and shows the next slot with a live
 * countdown. No API logic here — the CLI owns the cache and the quota, so the
 * applet polling can never outrun the throttle. The command is a fixed string
 * with no user input spliced in.
 */
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.components as PlasmaComponents
import org.kde.plasma.plasma5support as P5Support
import org.kde.kirigami as Kirigami

PlasmoidItem {
    id: root

    readonly property string cmd: "loadshedding status --json"

    property string gridState: "unknown" // on | scheduled | clear | unknown
    property string areaName: ""
    property int stage: 0
    property string startIso: ""
    property string activeUntilIso: ""
    property bool configured: true
    property string remaining: ""

    function refresh() {
        statusSource.run(root.cmd);
    }

    function fmtRemaining(ms) {
        if (ms < 0)
            ms = 0;
        var totalMin = Math.floor(ms / 60000);
        var h = Math.floor(totalMin / 60);
        var m = totalMin % 60;
        if (h > 0)
            return h + "h" + (m < 10 ? "0" + m : m) + "m";
        if (totalMin > 0)
            return totalMin + "m";
        return Math.floor(ms / 1000) + "s";
    }

    function recompute() {
        var now = new Date();
        if (root.gridState === "scheduled" && root.startIso)
            root.remaining = fmtRemaining(new Date(root.startIso) - now);
        else if (root.gridState === "on" && root.activeUntilIso)
            root.remaining = fmtRemaining(new Date(root.activeUntilIso) - now);
        else
            root.remaining = "";
    }

    function stageLabel() {
        return root.stage > 0 ? "Stage " + root.stage : "Load-shedding";
    }

    function headline() {
        if (!root.configured)
            return "Run: loadshedding setup";
        if (root.gridState === "clear")
            return "No load-shedding scheduled";
        if (root.gridState === "on")
            return stageLabel() + " on now";
        if (root.gridState === "scheduled")
            return stageLabel() + " coming up";
        return "Checking…";
    }

    function statusIcon() {
        if (!root.configured)
            return "configure";
        if (root.gridState === "on")
            return "emblem-error";
        if (root.gridState === "scheduled")
            return "emblem-warning";
        if (root.gridState === "clear")
            return "emblem-success";
        return "view-refresh";
    }

    P5Support.DataSource {
        id: statusSource
        engine: "executable"
        connectedSources: []

        onNewData: (sourceName, data) => {
            var out = (data["stdout"] || "").trim();
            statusSource.disconnectSource(sourceName);
            if (out.length === 0) {
                // status exits non-zero with no stdout when not set up.
                root.configured = false;
                root.gridState = "unknown";
                return;
            }
            try {
                var j = JSON.parse(out);
                root.configured = true;
                root.gridState = j.state || "unknown";
                root.areaName = j.area || "";
                root.stage = j.stage || 0;
                root.startIso = j.start || "";
                root.activeUntilIso = j.active_until || "";
                root.recompute();
            } catch (e) {
                root.configured = false;
            }
        }

        // Fire the (fixed) command by connecting it as a source.
        function run(command) {
            connectSource(command);
        }
    }

    // Poll the CLI for fresh data (reads cache; only hits the API past TTL).
    Timer {
        interval: 60000
        running: true
        repeat: true
        triggeredOnStart: true
        onTriggered: root.refresh()
    }

    // Tick the countdown locally so it stays live between polls.
    Timer {
        interval: 1000
        running: true
        repeat: true
        onTriggered: root.recompute()
    }

    Plasmoid.icon: root.statusIcon()
    toolTipMainText: "Load-Shedding Aware"
    toolTipSubText: root.headline() + (root.remaining ? " · " + root.remaining : "")

    compactRepresentation: MouseArea {
        onClicked: root.expanded = !root.expanded
        Kirigami.Icon {
            anchors.fill: parent
            source: root.statusIcon()
            active: parent.containsMouse
        }
    }

    fullRepresentation: ColumnLayout {
        Layout.minimumWidth: Kirigami.Units.gridUnit * 14
        Layout.minimumHeight: Kirigami.Units.gridUnit * 8
        spacing: Kirigami.Units.smallSpacing

        PlasmaComponents.Label {
            Layout.fillWidth: true
            visible: root.areaName.length > 0
            text: root.areaName
            opacity: 0.7
            elide: Text.ElideRight
        }

        Kirigami.Heading {
            Layout.fillWidth: true
            level: 3
            text: root.headline()
            wrapMode: Text.WordWrap
        }

        PlasmaComponents.Label {
            Layout.fillWidth: true
            visible: root.remaining.length > 0
            text: root.gridState === "on" ? (root.remaining + " left") : ("in " + root.remaining)
            font.pointSize: Kirigami.Theme.defaultFont.pointSize * 1.4
        }

        Item {
            Layout.fillHeight: true
        }

        PlasmaComponents.Button {
            Layout.alignment: Qt.AlignRight
            text: "Refresh"
            icon.name: "view-refresh"
            onClicked: root.refresh()
        }
    }
}
