# Copyright: Anki Software, LLC and contributors
# License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
"""In-process PyQt6 / aqt.qt compatibility facade.

Allows legacy Python add-ons to construct QMenu/QAction/QDialog/QWidget trees,
connect signals with qconnect(), and emit events without requiring PyQt6/Qt.
Every menu, action, and dialog has a stable ID and serializes to JSON so the
Rust/Svelte desktop shell can render it and round-trip user interactions.
"""

from __future__ import annotations

import itertools
from collections.abc import Callable
from typing import Any

qtmajor = 6
qtminor = 11
SIP_VERSION_STR = "6.11.0"

_id_counter = itertools.count(1)
_event_sink: Callable[[str, dict[str, Any]], None] | None = None
_registry: dict[str, QObject] = {}


def set_event_sink(sink: Callable[[str, dict[str, Any]], None] | None) -> None:
    global _event_sink
    _event_sink = sink


def _emit_host(event: str, params: dict[str, Any]) -> None:
    if _event_sink is not None:
        _event_sink(event, params)


def _next_id(prefix: str) -> str:
    return f"{prefix}_{next(_id_counter)}"


def get_object_by_id(obj_id: str) -> QObject | None:
    return _registry.get(obj_id)


def reset_registry() -> None:
    _registry.clear()


class QtSignal:
    """Minimal Qt signal implementation supporting connect/disconnect/emit."""

    def __init__(self, name: str = "signal") -> None:
        self.name = name
        self._slots: list[Callable[..., Any]] = []

    def connect(self, slot: Callable[..., Any]) -> None:
        if slot not in self._slots:
            self._slots.append(slot)

    def disconnect(self, slot: Callable[..., Any] | None = None) -> None:
        if slot is None:
            self._slots.clear()
        elif slot in self._slots:
            self._slots.remove(slot)

    def emit(self, *args: Any, **kwargs: Any) -> None:
        import inspect

        for slot in list(self._slots):
            try:
                sig = inspect.signature(slot)
                params = list(sig.parameters.values())
                has_varargs = any(p.kind == inspect.Parameter.VAR_POSITIONAL for p in params)
                if not has_varargs:
                    positional = [
                        p
                        for p in params
                        if p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
                    ]
                    call_args = args[: len(positional)]
                else:
                    call_args = args
            except (TypeError, ValueError):
                call_args = args
            slot(*call_args, **kwargs)


def qconnect(signal: QtSignal, func: Callable[..., Any]) -> None:
    """Matches aqt.qt.qconnect(signal, func)."""
    signal.connect(func)


class Qt:
    class AlignmentFlag:
        AlignLeft = 0x0001
        AlignRight = 0x0002
        AlignHCenter = 0x0004
        AlignTop = 0x0020
        AlignBottom = 0x0040
        AlignVCenter = 0x0080
        AlignCenter = AlignHCenter | AlignVCenter

    class WindowType:
        Widget = 0x0
        Window = 0x1
        Dialog = 0x3
        Tool = 0xB

    class WindowModality:
        NonModal = 0
        WindowModal = 1
        ApplicationModal = 2

    class Orientation:
        Horizontal = 1
        Vertical = 2

    class Key:
        Key_Return = 0x01000004
        Key_Enter = 0x01000005
        Key_Escape = 0x01000000
        Key_Tab = 0x01000001

    class CheckState:
        Unchecked = 0
        PartiallyChecked = 1
        Checked = 2

    class ContextMenuPolicy:
        DefaultContextMenu = 1
        CustomContextMenu = 3

    class CursorShape:
        ArrowCursor = 0
        PointingHandCursor = 13


class QSize:
    def __init__(self, width: int = 0, height: int = 0) -> None:
        self._w = width
        self._h = height

    def width(self) -> int:
        return self._w

    def height(self) -> int:
        return self._h


class QPoint:
    def __init__(self, x: int = 0, y: int = 0) -> None:
        self._x = x
        self._y = y

    def x(self) -> int:
        return self._x

    def y(self) -> int:
        return self._y


class QRect:
    def __init__(self, x: int = 0, y: int = 0, w: int = 0, h: int = 0) -> None:
        self._x, self._y, self._w, self._h = x, y, w, h


class QColor:
    def __init__(self, value: str | int = "#000000") -> None:
        self._value = str(value)

    def name(self) -> str:
        return self._value


class QFont:
    def __init__(self, family: str = "", point_size: int = -1) -> None:
        self._family = family
        self._size = point_size

    def family(self) -> str:
        return self._family

    def pointSize(self) -> int:
        return self._size


class QIcon:
    def __init__(self, path: str = "") -> None:
        self._path = path


class QPixmap:
    def __init__(self, path: str = "") -> None:
        self._path = path


class QKeySequence:
    def __init__(self, key: str = "") -> None:
        self._key = str(key)

    def toString(self) -> str:
        return self._key


class QEvent:
    def __init__(self, event_type: int = 0) -> None:
        self._type = event_type
        self._accepted = True

    def accept(self) -> None:
        self._accepted = True

    def ignore(self) -> None:
        self._accepted = False


class QObject:
    def __init__(self, parent: QObject | None = None) -> None:
        self.id = _next_id(self.__class__.__name__)
        _registry[self.id] = self
        self._parent = parent
        self._children: list[QObject] = []
        self._object_name = ""
        self._props: dict[str, Any] = {}
        self.destroyed = QtSignal("destroyed")
        if parent is not None:
            parent._children.append(self)

    def parent(self) -> QObject | None:
        return self._parent

    def setParent(self, parent: QObject | None) -> None:
        if self._parent is not None and self in self._parent._children:
            self._parent._children.remove(self)
        self._parent = parent
        if parent is not None:
            parent._children.append(self)

    def children(self) -> list[QObject]:
        return list(self._children)

    def objectName(self) -> str:
        return self._object_name

    def setObjectName(self, name: str) -> None:
        self._object_name = name

    def setProperty(self, name: str, value: Any) -> None:
        self._props[name] = value

    def property(self, name: str) -> Any:
        return self._props.get(name)

    def findChild(self, cls: type, name: str = "") -> Any:
        for child in self._children:
            if isinstance(child, cls) and (not name or child._object_name == name):
                return child
            found = child.findChild(cls, name)
            if found is not None:
                return found
        return None

    def findChildren(self, cls: type, name: str = "") -> list[Any]:
        out: list[Any] = []
        for child in self._children:
            if isinstance(child, cls) and (not name or child._object_name == name):
                out.append(child)
            out.extend(child.findChildren(cls, name))
        return out

    def deleteLater(self) -> None:
        self.destroyed.emit()
        _registry.pop(self.id, None)


class QTimer(QObject):
    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.timeout = QtSignal("timeout")
        self._interval = 0
        self._active = False

    def setInterval(self, ms: int) -> None:
        self._interval = ms

    def start(self, ms: int | None = None) -> None:
        if ms is not None:
            self._interval = ms
        self._active = True

    def stop(self) -> None:
        self._active = False

    def isActive(self) -> bool:
        return self._active

    @staticmethod
    def singleShot(ms: int, callback: Callable[[], Any]) -> None:
        callback()


class QAction(QObject):
    def __init__(self, *args: Any) -> None:
        # Qt overloads: (parent), (text, parent), (icon, text, parent)
        text = ""
        parent: QObject | None = None
        if len(args) == 1:
            if isinstance(args[0], QObject):
                parent = args[0]
            else:
                text = str(args[0])
        elif len(args) == 2:
            if isinstance(args[0], QIcon):
                text = str(args[1])
            else:
                text = str(args[0])
                parent = args[1] if isinstance(args[1], QObject) else None
        elif len(args) >= 3:
            text = str(args[1])
            parent = args[2] if isinstance(args[2], QObject) else None

        super().__init__(parent)
        self._text = text
        self._enabled = True
        self._checkable = False
        self._checked = False
        self._shortcut = ""
        self._data: Any = None
        self._is_separator = False
        self._submenu: QMenu | None = None
        self.triggered = QtSignal("triggered")
        self.toggled = QtSignal("toggled")

    def text(self) -> str:
        return self._text

    def setText(self, text: str) -> None:
        self._text = text

    def isEnabled(self) -> bool:
        return self._enabled

    def setEnabled(self, enabled: bool) -> None:
        self._enabled = bool(enabled)

    def isCheckable(self) -> bool:
        return self._checkable

    def setCheckable(self, checkable: bool) -> None:
        self._checkable = bool(checkable)

    def isChecked(self) -> bool:
        return self._checked

    def setChecked(self, checked: bool) -> None:
        self._checked = bool(checked)
        self.toggled.emit(self._checked)

    def setShortcut(self, shortcut: str | QKeySequence) -> None:
        self._shortcut = shortcut.toString() if isinstance(shortcut, QKeySequence) else str(shortcut)

    def shortcut(self) -> QKeySequence:
        return QKeySequence(self._shortcut)

    def setData(self, data: Any) -> None:
        self._data = data

    def data(self) -> Any:
        return self._data

    def menu(self) -> QMenu | None:
        return self._submenu

    def trigger(self) -> None:
        if self._checkable:
            self._checked = not self._checked
            self.toggled.emit(self._checked)
        self.triggered.emit(self._checked)

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "id": self.id,
            "text": self._text,
            "enabled": self._enabled,
            "checkable": self._checkable,
            "checked": self._checked,
            "shortcut": self._shortcut,
            "separator": self._is_separator,
        }
        if self._submenu is not None:
            payload["submenu"] = self._submenu.to_dict()
        return payload


class QMenu(QObject):
    def __init__(self, title: str = "", parent: QObject | None = None) -> None:
        if isinstance(title, QObject):
            parent = title
            title = ""
        super().__init__(parent)
        self._title = str(title)
        self._actions: list[QAction] = []
        self._menu_action = QAction(self._title, self)
        self._menu_action._submenu = self
        self.aboutToShow = QtSignal("aboutToShow")
        self.aboutToHide = QtSignal("aboutToHide")

    def title(self) -> str:
        return self._title

    def setTitle(self, title: str) -> None:
        self._title = str(title)
        self._menu_action.setText(self._title)

    def menuAction(self) -> QAction:
        return self._menu_action

    def addAction(self, *args: Any) -> QAction:
        if len(args) == 1 and isinstance(args[0], QAction):
            action = args[0]
        elif len(args) == 2 and callable(args[1]):
            action = QAction(str(args[0]), self)
            qconnect(action.triggered, args[1])
        else:
            action = QAction(*args)
        self._actions.append(action)
        _emit_host("menus_changed", {"menu": self.to_dict()})
        return action

    def addMenu(self, menu_or_title: QMenu | str) -> QMenu:
        menu = menu_or_title if isinstance(menu_or_title, QMenu) else QMenu(menu_or_title, self)
        self._actions.append(menu.menuAction())
        _emit_host("menus_changed", {"menu": self.to_dict()})
        return menu

    def addSeparator(self) -> QAction:
        sep = QAction("", self)
        sep._is_separator = True
        self._actions.append(sep)
        return sep

    def actions(self) -> list[QAction]:
        return list(self._actions)

    def clear(self) -> None:
        self._actions.clear()
        _emit_host("menus_changed", {"menu": self.to_dict()})

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self._title,
            "actions": [a.to_dict() for a in self._actions],
        }


class QMenuBar(QObject):
    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._menus: list[QMenu] = []

    def addMenu(self, menu_or_title: QMenu | str) -> QMenu:
        menu = menu_or_title if isinstance(menu_or_title, QMenu) else QMenu(menu_or_title, self)
        self._menus.append(menu)
        return menu

    def menus(self) -> list[QMenu]:
        return list(self._menus)


class QLayout(QObject):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._items: list[QWidget | QLayout] = []
        self._spacing = 0
        self._margins = (0, 0, 0, 0)
        if isinstance(parent, QWidget):
            parent.setLayout(self)

    def addWidget(self, widget: QWidget, *args: Any, **kwargs: Any) -> None:
        self._items.append(widget)

    def addLayout(self, layout: QLayout, *args: Any, **kwargs: Any) -> None:
        self._items.append(layout)

    def addStretch(self, stretch: int = 0) -> None:
        pass

    def addSpacing(self, size: int) -> None:
        pass

    def setSpacing(self, spacing: int) -> None:
        self._spacing = spacing

    def setContentsMargins(self, left: int, top: int, right: int, bottom: int) -> None:
        self._margins = (left, top, right, bottom)

    def count(self) -> int:
        return len(self._items)

    def to_list(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for item in self._items:
            if isinstance(item, QWidget):
                out.append(item.to_tree())
            elif isinstance(item, QLayout):
                out.append({"id": item.id, "kind": item.__class__.__name__, "children": item.to_list()})
        return out


class QVBoxLayout(QLayout):
    pass


class QHBoxLayout(QLayout):
    pass


class QGridLayout(QLayout):
    pass


class QFormLayout(QLayout):
    def addRow(self, label: Any, field: Any = None) -> None:
        if isinstance(label, QWidget):
            self.addWidget(label)
        elif isinstance(label, str):
            self.addWidget(QLabel(label))
        if isinstance(field, QWidget):
            self.addWidget(field)
        elif isinstance(field, QLayout):
            self.addLayout(field)


class QWidget(QObject):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._title = ""
        self._visible = False
        self._enabled = True
        self._size = QSize(640, 480)
        self._layout: QLayout | None = None
        self._actions: list[QAction] = []
        self._stylesheet = ""
        self._tooltip = ""

    def windowTitle(self) -> str:
        return self._title

    def setWindowTitle(self, title: str) -> None:
        self._title = str(title)

    def setVisible(self, visible: bool) -> None:
        self._visible = bool(visible)

    def isVisible(self) -> bool:
        return self._visible

    def show(self) -> None:
        self._visible = True

    def hide(self) -> None:
        self._visible = False

    def close(self) -> bool:
        self._visible = False
        return True

    def setEnabled(self, enabled: bool) -> None:
        self._enabled = bool(enabled)

    def isEnabled(self) -> bool:
        return self._enabled

    def resize(self, width: int, height: int) -> None:
        self._size = QSize(width, height)

    def size(self) -> QSize:
        return self._size

    def setMinimumSize(self, width: int, height: int) -> None:
        self._size = QSize(max(self._size.width(), width), max(self._size.height(), height))

    def setLayout(self, layout: QLayout) -> None:
        self._layout = layout

    def layout(self) -> QLayout | None:
        return self._layout

    def addAction(self, action: QAction) -> None:
        self._actions.append(action)

    def setStyleSheet(self, css: str) -> None:
        self._stylesheet = str(css)

    def setToolTip(self, tip: str) -> None:
        self._tooltip = str(tip)

    def handle_event(self, event: str, value: Any = None) -> dict[str, Any]:
        return {"ok": True, "widget_id": self.id, "event": event}

    def _serialize_props(self) -> dict[str, Any]:
        return {}

    def to_tree(self) -> dict[str, Any]:
        node: dict[str, Any] = {
            "id": self.id,
            "kind": self.__class__.__name__,
            "title": self._title,
            "visible": self._visible,
            "enabled": self._enabled,
            "width": self._size.width(),
            "height": self._size.height(),
            "props": self._serialize_props(),
        }
        if self._layout is not None:
            node["layout"] = self._layout.__class__.__name__
            node["children"] = self._layout.to_list()
        return node


class QDialog(QWidget):
    Rejected = 0
    Accepted = 1

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.accepted = QtSignal("accepted")
        self.rejected = QtSignal("rejected")
        self.finished = QtSignal("finished")
        self._result = self.Rejected

    def show(self) -> None:
        super().show()
        _emit_host("dialog_opened", self.to_tree())

    def exec(self) -> int:
        self.show()
        return self._result

    def accept(self) -> None:
        self._result = self.Accepted
        self._visible = False
        self.accepted.emit()
        self.finished.emit(self.Accepted)
        _emit_host("dialog_closed", {"dialog_id": self.id, "result": self.Accepted})

    def reject(self) -> None:
        self._result = self.Rejected
        self._visible = False
        self.rejected.emit()
        self.finished.emit(self.Rejected)
        _emit_host("dialog_closed", {"dialog_id": self.id, "result": self.Rejected})

    def close(self) -> bool:
        self._visible = False
        _emit_host("dialog_closed", {"dialog_id": self.id, "result": self._result})
        return True


class QLabel(QWidget):
    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        if isinstance(text, QWidget):
            parent = text
            text = ""
        super().__init__(parent)
        self._text = str(text)

    def text(self) -> str:
        return self._text

    def setText(self, text: str) -> None:
        self._text = str(text)

    def setWordWrap(self, wrap: bool) -> None:
        self.setProperty("wordWrap", bool(wrap))

    def _serialize_props(self) -> dict[str, Any]:
        return {"text": self._text}


class QPushButton(QWidget):
    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        if isinstance(text, QWidget):
            parent = text
            text = ""
        super().__init__(parent)
        self._text = str(text)
        self.clicked = QtSignal("clicked")

    def text(self) -> str:
        return self._text

    def setText(self, text: str) -> None:
        self._text = str(text)

    def click(self) -> None:
        self.clicked.emit(False)

    def handle_event(self, event: str, value: Any = None) -> dict[str, Any]:
        if event == "click":
            self.click()
            return {"ok": True, "triggered": True}
        return super().handle_event(event, value)

    def _serialize_props(self) -> dict[str, Any]:
        return {"text": self._text}


class QLineEdit(QWidget):
    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        if isinstance(text, QWidget):
            parent = text
            text = ""
        super().__init__(parent)
        self._text = str(text)
        self._placeholder = ""
        self.textChanged = QtSignal("textChanged")
        self.returnPressed = QtSignal("returnPressed")

    def text(self) -> str:
        return self._text

    def setText(self, text: str) -> None:
        self._text = str(text)
        self.textChanged.emit(self._text)

    def setPlaceholderText(self, text: str) -> None:
        self._placeholder = str(text)

    def handle_event(self, event: str, value: Any = None) -> dict[str, Any]:
        if event == "change":
            self.setText("" if value is None else str(value))
            return {"ok": True, "text": self._text}
        if event == "submit":
            self.returnPressed.emit()
            return {"ok": True}
        return super().handle_event(event, value)

    def _serialize_props(self) -> dict[str, Any]:
        return {"text": self._text, "placeholder": self._placeholder}


class QTextEdit(QWidget):
    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        if isinstance(text, QWidget):
            parent = text
            text = ""
        super().__init__(parent)
        self._text = str(text)
        self.textChanged = QtSignal("textChanged")

    def toPlainText(self) -> str:
        return self._text

    def setPlainText(self, text: str) -> None:
        self._text = str(text)
        self.textChanged.emit()

    def _serialize_props(self) -> dict[str, Any]:
        return {"text": self._text}


class QCheckBox(QWidget):
    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        if isinstance(text, QWidget):
            parent = text
            text = ""
        super().__init__(parent)
        self._text = str(text)
        self._checked = False
        self.stateChanged = QtSignal("stateChanged")
        self.toggled = QtSignal("toggled")

    def isChecked(self) -> bool:
        return self._checked

    def setChecked(self, checked: bool) -> None:
        self._checked = bool(checked)
        self.toggled.emit(self._checked)
        self.stateChanged.emit(2 if self._checked else 0)

    def handle_event(self, event: str, value: Any = None) -> dict[str, Any]:
        if event == "change":
            self.setChecked(bool(value))
            return {"ok": True, "checked": self._checked}
        return super().handle_event(event, value)

    def _serialize_props(self) -> dict[str, Any]:
        return {"text": self._text, "checked": self._checked}


class QComboBox(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._items: list[str] = []
        self._index = -1
        self.currentIndexChanged = QtSignal("currentIndexChanged")
        self.currentTextChanged = QtSignal("currentTextChanged")

    def addItem(self, text: str) -> None:
        self._items.append(str(text))
        if self._index == -1:
            self._index = 0

    def addItems(self, items: list[str]) -> None:
        for item in items:
            self.addItem(item)

    def currentIndex(self) -> int:
        return self._index

    def setCurrentIndex(self, index: int) -> None:
        self._index = index
        self.currentIndexChanged.emit(index)
        self.currentTextChanged.emit(self.currentText())

    def currentText(self) -> str:
        if 0 <= self._index < len(self._items):
            return self._items[self._index]
        return ""

    def _serialize_props(self) -> dict[str, Any]:
        return {"items": self._items, "currentIndex": self._index}


class QSpinBox(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._value = 0
        self.valueChanged = QtSignal("valueChanged")

    def value(self) -> int:
        return self._value

    def setValue(self, val: int) -> None:
        self._value = int(val)
        self.valueChanged.emit(self._value)

    def _serialize_props(self) -> dict[str, Any]:
        return {"value": self._value}


class QListWidget(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._items: list[str] = []

    def addItem(self, item: str) -> None:
        self._items.append(str(item))

    def count(self) -> int:
        return len(self._items)

    def clear(self) -> None:
        self._items.clear()


class QTabWidget(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._tabs: list[tuple[str, QWidget]] = []

    def addTab(self, widget: QWidget, label: str) -> int:
        self._tabs.append((str(label), widget))
        return len(self._tabs) - 1


class QGroupBox(QWidget):
    def __init__(self, title: str = "", parent: QWidget | None = None) -> None:
        if isinstance(title, QWidget):
            parent = title
            title = ""
        super().__init__(parent)
        self._title = str(title)


class QFrame(QWidget):
    pass


class QSplitter(QWidget):
    def __init__(self, orientation: int = Qt.Orientation.Horizontal, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._orientation = orientation
        self._widgets: list[QWidget] = []

    def addWidget(self, widget: QWidget) -> None:
        self._widgets.append(widget)


class QScrollArea(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._widget: QWidget | None = None

    def setWidget(self, widget: QWidget) -> None:
        self._widget = widget


class QProgressBar(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._value = 0

    def setValue(self, value: int) -> None:
        self._value = int(value)


class QShortcut(QObject):
    def __init__(self, key: str | QKeySequence, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._key = key.toString() if isinstance(key, QKeySequence) else str(key)
        self.activated = QtSignal("activated")


class QDialogButtonBox(QWidget):
    class StandardButton:
        Ok = 0x00000400
        Cancel = 0x00400000
        Close = 0x00200000
        Save = 0x00000800

    def __init__(self, buttons: int = 0, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.accepted = QtSignal("accepted")
        self.rejected = QtSignal("rejected")


class QMessageBox(QDialog):
    Ok = 0x00000400
    Cancel = 0x00400000
    Yes = 0x00004000
    No = 0x00010000

    @staticmethod
    def information(parent: Any, title: str, text: str) -> int:
        _emit_host("show_info", {"title": title, "text": text})
        return QMessageBox.Ok

    @staticmethod
    def warning(parent: Any, title: str, text: str) -> int:
        _emit_host("show_warning", {"title": title, "text": text})
        return QMessageBox.Ok
