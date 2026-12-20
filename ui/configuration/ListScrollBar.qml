import QtQuick 2.15

Item {
	id: bar
	required property Flickable view
	readonly property real scrollRange: Math.max(0, view.contentHeight - view.height)
	readonly property real travel: height - thumb.height

	anchors.top: view.top
	anchors.bottom: view.bottom
	anchors.left: view.right
	anchors.leftMargin: 3
	width: 18
	visible: scrollRange > 0 && height > 0

	function scrollTo(offset) {
		view.contentY = view.originY + Math.max(0, Math.min(scrollRange, offset))
	}

	Rectangle {
		anchors.horizontalCenter: parent.horizontalCenter
		height: parent.height
		width: 4
		radius: 2
		color: "#2A2A2A"
	}

	Rectangle {
		id: thumb
		anchors.horizontalCenter: parent.horizontalCenter
		width: pointer.containsMouse || pointer.pressed ? 8 : 6
		height: Math.min(bar.height, Math.max(32, Math.round(bar.height * bar.view.visibleArea.heightRatio)))
		y: Math.round(bar.travel * Math.max(0, Math.min(1, (bar.view.contentY - bar.view.originY) / Math.max(1, bar.scrollRange))))
		radius: 2
		color: pointer.pressed ? "#FFFFFF" : pointer.containsMouse ? "#D0D0D0" : "#909090"
		Behavior on color { ColorAnimation { duration: 100 } }
	}

	MouseArea {
		id: pointer
		anchors.fill: parent
		hoverEnabled: true
		cursorShape: Qt.PointingHandCursor
		property real grabOffset: 0

		function moveThumb(y) {
			if (bar.travel > 0)
				bar.scrollTo((y - grabOffset) * bar.scrollRange / bar.travel)
		}

		onPressed: function(mouse) {
			bar.view.cancelFlick()
			if (mouse.y >= thumb.y && mouse.y < thumb.y + thumb.height) {
				grabOffset = mouse.y - thumb.y
			} else {
				grabOffset = thumb.height / 2
				moveThumb(mouse.y)
			}
		}
		onPositionChanged: function(mouse) {
			if (pressed)
				moveThumb(mouse.y)
		}
		onWheel: function(wheel) {
			bar.view.cancelFlick()
			var delta = wheel.pixelDelta.y || wheel.angleDelta.y
			bar.scrollTo(bar.view.contentY - bar.view.originY - delta)
		}
	}
}
