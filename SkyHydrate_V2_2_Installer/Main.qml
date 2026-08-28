import QtQuick
import QtQuick.Window
import QtQuick3D
import QtQuick3D.AssetUtils

Window {
    id: root
    width: Screen.width
    height: Screen.height
    x: 0
    y: 0
    visible: false
    color: "transparent"

    flags: Qt.FramelessWindowHint
         | Qt.WindowStaysOnTopHint
         | Qt.Tool
         | Qt.WindowDoesNotAcceptFocus
         | Qt.WindowTransparentForInput

    // Visual window is input-transparent; only the small banner window accepts clicks.
    property real sceneScale: Math.min(1.0, width / 1050)
    property real bannerX: root.direction > 0 ? flightLayer.tailX - 80 - 440 : flightLayer.tailX + 80
    property real bannerY: flightLayer.tailY - 64 + flightLayer.bannerFollowY
    property real pauseCenter: (flightLayer.margin + flightLayer.width / 2 + 15) / flightLayer.travel
    property real pauseSpread: Math.max(0, flightLayer.width - 1000) * 0.14 / flightLayer.travel
    readonly property bool modelLoaded: planeAsset.status === RuntimeLoader.Success
    readonly property string modelLoadError: planeAsset.errorString
    property url activePlaneModel: "assets/skyhydrate_plane_v13.glb"
    readonly property color bannerBodyColor: "#fbf8ee"
    readonly property color bannerBodyTextColor: "#203044"
    property color activeBannerAccentColor: "#2b7cc5"
    property color activeBannerAccentTextColor: "#ffffff"
    property color bannerDetailColor: Qt.rgba(bannerBodyTextColor.r,
        bannerBodyTextColor.g, bannerBodyTextColor.b, 0.22)
    property real passProgress: 0.0
    property int direction: 1
    property int pattern: 0
    property int passCount: 0
    property bool exiting: false
    // Audio phases only; movement timings and control behaviour are unchanged.
    property int soundPhase: 0 // 0 quiet, 1 entrance, 2 departure
    function smoothStep(value) {
        const t = Math.max(0, Math.min(1, value))
        return t * t * (3 - 2 * t)
    }
    function updateFlightSound() {
        if (!controller.animationEnabled || soundPhase === 0) {
            controller.setPlaneSoundLevel(0)
            return
        }
        // Approximate the visible aircraft inside its transparent View3D margins.
        const left = flightLayer.aircraftX + 60
        const span = 270
        const visibleFraction = Math.max(0, Math.min(1,
            (left + span) / span, (flightLayer.width - left) / span))
        let level = smoothStep(visibleFraction)
        if (soundPhase === 1) {
            const stop = pauseCenter - pauseSpread
            // Ease to silence as the entrance finishes, retaining quiet pauses.
            level *= 1 - smoothStep((passProgress / stop - 0.78) / 0.22)
        }
        controller.setPlaneSoundLevel(level)
    }
    Timer {
        interval: 30
        repeat: true
        running: root.visible && controller.animationEnabled
        onTriggered: root.updateFlightSound()
    }

    function baseY() {
        if (controller.reminderPosition === "middle")
            return height / sceneScale * 0.36
        if (controller.reminderPosition === "bottom")
            return height / sceneScale * 0.67
        return height / sceneScale * 0.11
    }

    function prepareNextPass() {
        pattern = passCount % 3
        direction = (passCount % 2 === 0) ? 1 : -1
        passCount += 1
        passProgress = 0.0
        controller.setFlightPattern(pattern)
    }

    function showReminder() {
        // Snapshot paint once per reminder so saving settings cannot reload mid-flight.
        activePlaneModel = controller.planeModelSource
        activeBannerAccentColor = controller.bannerAccentColor
        activeBannerAccentTextColor = controller.bannerAccentTextColor
        flight.stop()
        exitAnimation.stop()
        exiting = false
        soundPhase = 0

        if (!controller.animationEnabled) {
            pattern = passCount % 3
            direction = 1
            passProgress = pauseCenter
            controller.setFlightPattern(pattern)
            root.show()
            controller.playPlaneSound()
            return
        }

        prepareNextPass()
        root.show()
        flight.restart()
    }

    function hideReminder() {
        if (!root.visible || root.exiting)
            return

        flight.stop()

        if (!controller.animationEnabled) {
            root.hide()
            controller.flightFinished()
            return
        }

        exiting = true
        soundPhase = 2
        updateFlightSound()
        exitAnimation.restart()
    }

    // One full pass starts and ends far outside the screen.
    // Direction only changes while everything is already invisible,
    // so there is no visible reverse-turn at either edge.
    SequentialAnimation {
        id: flight
        loops: Animation.Infinite

        paused: bannerHover.hovered && !root.exiting
        ScriptAction { script: root.soundPhase = 1 }
        NumberAnimation {
            target: root; property: "passProgress"
            from: 0; to: root.pauseCenter - root.pauseSpread
            duration: 8500; easing.type: Easing.InOutSine
        }
        ScriptAction { script: root.soundPhase = 0 }
        PauseAnimation { duration: 5500 }
        NumberAnimation {
            target: root; property: "passProgress"
            to: root.pauseCenter + root.pauseSpread
            duration: 4500; easing.type: Easing.InOutSine
        }
        PauseAnimation { duration: 7500 }
        ScriptAction { script: root.soundPhase = 2 }
        NumberAnimation {
            target: root; property: "passProgress"
            to: 1; duration: 8500; easing.type: Easing.InOutSine
        }
        ScriptAction { script: { root.soundPhase = 0; controller.stopPlaneSound() } }
        PauseAnimation { duration: 1000 }
        ScriptAction { script: root.prepareNextPass() }
    }

    NumberAnimation {
        id: exitAnimation
        target: root
        property: "passProgress"
        to: 1.0
        duration: Math.max(1800, (1.0 - root.passProgress) * 6500)
        easing.type: Easing.InCubic

        onFinished: {
            root.exiting = false
            root.soundPhase = 0
            root.hide()
            controller.flightFinished()
        }
    }

    Item {
        id: flightLayer
        width: root.width / root.sceneScale
        height: root.height / root.sceneScale
        scale: root.sceneScale
        transformOrigin: Item.TopLeft

        property real margin: 820
        property real travel: width + margin * 2

        property real logicalX: -margin + root.passProgress * travel
        property real aircraftX: root.direction > 0
                               ? logicalX
                               : width - logicalX - 390

        // Three deliberately mild paths.
        property real edgeArc: Math.sin(root.passProgress * Math.PI) * 22
        property real smallWave: Math.sin(root.passProgress * Math.PI * 2) * 7

        property real patternOffset:
            root.pattern === 0 ? (-edgeArc + smallWave) :
            root.pattern === 1 ? (Math.sin(root.passProgress * Math.PI * 2) * 18) :
                                 (-Math.sin(root.passProgress * Math.PI) * 12
                                  + Math.sin(root.passProgress * Math.PI * 3) * 7)

        property real aircraftY: root.baseY() + patternOffset
        // Project the actual tail attachment through the same 3D camera as the aircraft.
        property vector3d tailPoint: planeView.projectionReady && planeView.camera !== null
                                    && planeView.width > 0 && planeView.height > 0
                                    ? planeView.mapFrom3DScene(tailAnchor.scenePosition)
                                    : Qt.vector3d(195, 122.5, 0)
        property real tailX: planeView.x + tailPoint.x
        property real tailY: planeView.y + tailPoint.y

        // Direction changes are NOT eased. This is intentional: a 180-degree
        // direction flip must happen while off-screen, not animate as a reversal.
        property real bank: Math.sin((root.passProgress + 0.10) * Math.PI * 2)
                            * 6.5 * root.direction
        property real pitch: Math.sin(root.passProgress * Math.PI * 2) * 1.8
        property real yawTurn: Math.sin((root.passProgress + 0.08) * Math.PI * 2)
                               * 1.2 * root.direction

        // Straight banner: only 1–2 px of towing follow motion.
        property real bannerFollowY: Math.sin(root.passProgress * 10) * 1.4
        property real bannerFollowX: Math.sin(root.passProgress * 7) * 1.8

        Rectangle {
            x: flightLayer.aircraftX + 55
            y: flightLayer.aircraftY + 152
            width: 225
            height: 22
            radius: 11
            color: "#000000"
            opacity: 0.08
        }

        View3D {
            id: planeView
            camera: flightCamera
            // Bindings can evaluate before the camera child finishes construction.
            property bool projectionReady: false
            Component.onCompleted: projectionReady = true
            x: flightLayer.aircraftX
            y: flightLayer.aircraftY
            width: 390
            height: 245
            visible: controller.animationEnabled || root.visible

            environment: SceneEnvironment {
                backgroundMode: SceneEnvironment.Transparent
                antialiasingMode: SceneEnvironment.MSAA
                antialiasingQuality: SceneEnvironment.VeryHigh
                temporalAAEnabled: true
            }

            PerspectiveCamera {
                id: flightCamera
                position: Qt.vector3d(0, 120, 430)
                eulerRotation.x: -8
                clipFar: 2200
            }

            DirectionalLight {
                eulerRotation.x: -32
                eulerRotation.y: -38
                brightness: 1.35
                castsShadow: true
                shadowFactor: 75
                shadowMapQuality: Light.ShadowMapQualityHigh
            }

            PointLight {
                position: Qt.vector3d(130, 130, 250)
                brightness: 22
            }

            Node {
                id: airplane
                scale: Qt.vector3d(47, 47, 47)
                eulerRotation.x: -7 + flightLayer.pitch
                eulerRotation.y: (root.direction > 0 ? -8 : 172) + flightLayer.yawTurn
                eulerRotation.z: flightLayer.bank

                Behavior on eulerRotation.x {
                    NumberAnimation { duration: 320; easing.type: Easing.InOutSine }
                }
                Behavior on eulerRotation.z {
                    NumberAnimation { duration: 350; easing.type: Easing.InOutSine }
                }

                Node { id: tailAnchor; position: Qt.vector3d(-2.17, 0, 0) }

                RuntimeLoader {
                    id: planeAsset
                    source: root.activePlaneModel
                }

                Node {
                    id: propeller
                    position: Qt.vector3d(3.03, 0, 0)

                    NumberAnimation on eulerRotation.x {
                        from: 0
                        to: 360
                        duration: 120
                        loops: Animation.Infinite
                        running: root.visible && controller.animationEnabled
                    }

                    Model {
                        source: "#Cube"
                        scale: Qt.vector3d(0.001, 0.018, 0.0015)
                        materials: PrincipledMaterial {
                            baseColor: "#222428"
                            roughness: 0.34
                            metalness: 0.15
                        }
                    }

                    Model {
                        source: "#Cube"
                        eulerRotation.x: 90
                        scale: Qt.vector3d(0.001, 0.018, 0.0015)
                        materials: PrincipledMaterial {
                            baseColor: "#222428"
                            roughness: 0.34
                            metalness: 0.15
                        }
                    }

                    Model {
                        source: "#Sphere"
                        scale: Qt.vector3d(0.003, 0.003, 0.003)
                        materials: PrincipledMaterial {
                            baseColor: "#C5CAD0"
                            roughness: 0.2
                            metalness: 0.68
                        }
                    }
                }
            }
        }

        // One continuous rope and two bridle lines terminate at the banner eyelets.
        Canvas {
            id: rope
            property real attachX: root.direction > 0 ? root.bannerX + 428.5 : root.bannerX + 11.5
            property real topY: root.bannerY + 21.5
            property real bottomY: root.bannerY + 106.5
            x: Math.min(flightLayer.tailX, attachX) - 4
            y: Math.min(flightLayer.tailY, topY) - 4
            width: Math.abs(flightLayer.tailX - attachX) + 8
            height: Math.max(flightLayer.tailY, bottomY) - y + 4
            onXChanged: requestPaint()
            onYChanged: requestPaint()
            onWidthChanged: requestPaint()
            onHeightChanged: requestPaint()
            onAttachXChanged: requestPaint()
            onTopYChanged: requestPaint()
            onBottomYChanged: requestPaint()
            Connections {
                target: flightLayer
                function onTailXChanged() { rope.requestPaint() }
                function onTailYChanged() { rope.requestPaint() }
            }
            onPaint: {
                const ctx = getContext("2d")
                ctx.clearRect(0, 0, width, height)
                ctx.strokeStyle = "#62676E"
                ctx.lineWidth = 2
                const tx = flightLayer.tailX - x, ty = flightLayer.tailY - y
                const ex = attachX - x
                const jx = ex + root.direction * 27
                const jy = (topY + bottomY) / 2 - y
                ctx.beginPath()
                ctx.moveTo(tx, ty)
                ctx.quadraticCurveTo((tx + jx) / 2, (ty + jy) / 2 + 3, jx, jy)
                ctx.lineTo(ex, topY - y)
                ctx.moveTo(jx, jy)
                ctx.lineTo(ex, bottomY - y)
                ctx.stroke()
            }
        }
    }

    Window {
        id: bannerWindow
        transientParent: root
        visible: root.visible
        x: root.x + Math.round(root.bannerX * root.sceneScale)
        y: root.y + Math.round(root.bannerY * root.sceneScale)
        width: Math.ceil(440 * root.sceneScale)
        height: Math.ceil(128 * root.sceneScale)
        color: "transparent"
        flags: Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus

        // Stable rectangular tow banner.
        Rectangle {
            id: banner
            x: 0
            y: 0
            scale: root.sceneScale
            transformOrigin: Item.TopLeft
            enabled: !root.exiting
            HoverHandler { id: bannerHover }
            width: 440
            height: 128
            radius: 7
            color: root.bannerBodyColor
            border.width: 2
            border.color: root.bannerDetailColor

            layer.enabled: true

            // subtle board/banner depth
            Rectangle {
                anchors.fill: parent
                anchors.margins: 6
                radius: 4
                color: "transparent"
                border.width: 1
                border.color: root.bannerDetailColor
            }

            Rectangle {
                anchors.left: parent.left
                anchors.top: parent.top
                anchors.bottom: parent.bottom
                width: 10
                radius: 5
                color: root.activeBannerAccentColor
            }

            // seam lines create fabric/board detail without waving the text.
            Rectangle {
                x: 18
                y: 8
                width: parent.width - 30
                height: 1
                color: root.bannerDetailColor
            }
            Rectangle {
                x: 18
                y: parent.height - 9
                width: parent.width - 30
                height: 1
                color: root.bannerDetailColor
            }

            // Tow eyelets
            Repeater {
                model: 2
                Rectangle {
                    width: 7
                    height: 7
                    radius: 4
                    x: root.direction > 0 ? banner.width - 15 : 8
                    y: index === 0 ? 18 : banner.height - 25
                    color: "#9AA2AA"
                    border.width: 1
                    border.color: "#6C747C"
                }
            }

            Column {
                anchors.left: parent.left
                anchors.leftMargin: 30
                anchors.right: parent.right
                anchors.rightMargin: 18
                anchors.verticalCenter: parent.verticalCenter
                spacing: 7

                Text {
                    text: "TIME TO DRINK WATER"
                    font.pixelSize: 22
                    font.bold: true
                    color: root.bannerBodyTextColor
                }

                Text {
                    text: "Drink now, or snooze for 5 / 10 / 15 minutes."
                    font.pixelSize: 13
                    color: root.bannerBodyTextColor
                }

                Row {
                    spacing: 8

                    Rectangle {
                        width: 116
                        height: 34
                        radius: 7
                        color: root.activeBannerAccentColor
                        border.width: drankMouse.pressed ? 2 : 0
                        border.color: root.activeBannerAccentTextColor

                        Text {
                            anchors.centerIn: parent
                            text: "DRANK IT"
                            font.pixelSize: 13
                            font.bold: true
                            color: root.activeBannerAccentTextColor
                        }

                        MouseArea {
                            id: drankMouse
                            anchors.fill: parent
                            cursorShape: Qt.PointingHandCursor
                            onClicked: controller.drankIt()
                        }
                    }

                    Repeater {
                        model: [5, 10, 15]
                        Rectangle {
                            required property int modelData
                            width: 76
                            height: 34
                            radius: 7
                            color: snoozeMouse.pressed ? "#D5DCE4" : "#E8EDF3"
                            border.color: "#CBD4DD"
                            Text {
                                anchors.centerIn: parent
                                text: parent.modelData + " min"
                                font.pixelSize: 13
                                font.bold: true
                                color: "#203044"
                            }
                            MouseArea {
                                id: snoozeMouse
                                anchors.fill: parent
                                cursorShape: Qt.PointingHandCursor
                                onClicked: controller.snoozeFor(parent.modelData)
                            }
                        }
                    }
                }
            }
        }
    }
}
