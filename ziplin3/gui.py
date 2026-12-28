#!/usr/bin/env python3

from pathlib import Path
from client import Client
from PySide6.QtWidgets import QApplication
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEngineProfile, QWebEngineSettings
from PySide6.QtCore import QUrl, Qt, QPoint, QEvent, QObject

class _DragBridge(QObject):

    def __init__(self, owner, view: QWebEngineView) -> None:
        super().__init__(view)
        self.owner = owner
        self.view = view
        self.view.installEventFilter(self)

    def eventFilter(self, obj, event) -> bool:
        if obj is self.view and event.type() == QEvent.Type.ChildAdded:
            event.child().installEventFilter(self)
        elif event.type() == QEvent.Type.MouseButtonPress:
            self.owner.custom_mouse_press(event)
        elif event.type() == QEvent.Type.MouseMove:
            self.owner.custom_mouse_move(event)
        elif event.type() == QEvent.Type.MouseButtonRelease:
            self.owner.custom_mouse_release(event)
        return False



class GUI:

    '''
    Native graphical user interface for ziplin3.
    '''

    static_path = Path(__file__).parent.joinpath('static')
    index_path = static_path.joinpath('index.html')

    def __init__(self, width: int=1024, height: int=768) -> None:

        self.width = width
        self.height = height

        # ---- Load the backend ----
        self.client = Client()

        # ---- Load the interface ----
        self.app = QApplication([])
        self.view = QWebEngineView()

        # Window dragging logic.
        # Keep track of dragging state and clicked position.
        # self.view.
        self.view._is_dragging = False
        self.view._drag_pos = QPoint()

        self.view.installEventFilter(self.app)

        # Bind the custom dragging logic to the view instances dynamically
        self.view.mousePressEvent = self.custom_mouse_press
        self.view.mouseMoveEvent = self.custom_mouse_move
        self.view.mouseReleaseEvent = self.custom_mouse_release

        # Ensure the top-level window closes when JS calls window.close()
        self.view.page().windowCloseRequested.connect(self.view.close)

        # Tiny bridge to forward Chromium child clicks to your existing methods
        self._drag_bridge = _DragBridge(self, self.view)
        self.view.installEventFilter(self._drag_bridge)

    def custom_mouse_press(self, event) -> None:
        # Check if left mouse button is pressed inside the top 50px
        if event.button() == Qt.MouseButton.LeftButton and event.position().y() <= 50:
            self.view._is_dragging = True
            # Calculate offset from the top-left corner of the window
            self.view._drag_pos = event.globalPosition().toPoint() - self.view.frameGeometry().topLeft()
            event.accept()
        else:
            # Pass event down to the underlying QWebEngineView (text selection, clicks, etc.)
            QWebEngineView.mousePressEvent(self.view, event)

    def custom_mouse_move(self, event) -> None:
        if self.view._is_dragging and event.buttons() == Qt.MouseButton.LeftButton:
            # Move the entire window based on mouse position and original click offset
            self.view.move(event.globalPosition().toPoint() - self.view._drag_pos)
            event.accept()
        else:
            QWebEngineView.mouseMoveEvent(self.view, event)

    def custom_mouse_release(self, event) -> None:

        self.view._is_dragging = False
        QWebEngineView.mouseReleaseEvent(self.view, event)

    def start (self) -> None:

        '''
        Initializes the app with all configurations.
        '''

        # Set window dimensions
        self.view.resize(1024, 768) 

        # Remove title bar and borders
        self.view.setWindowFlags(Qt.WindowType.FramelessWindowHint)

        # Enable local file access to other local files
        profile = QWebEngineProfile.defaultProfile()
        profile.settings().setAttribute(
            QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True
        )
        profile.settings().setAttribute(
            QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True
        )

        # Load the view from static folder
        self.view.load(QUrl.fromLocalFile(self.index_path))
        self.view.show()

        self.app.exec()

if __name__ == '__main__':
    GUI().start()