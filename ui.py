from pathlib import Path

from PyQt6.QtCore import QPointF, QRectF, QSize, QSortFilterProxyModel, Qt, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap, QStandardItem, QStandardItemModel
from PyQt6.QtWidgets import (
    QAbstractItemView, QButtonGroup, QComboBox, QFileDialog, QFrame, QGridLayout,
    QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMainWindow, QPushButton,
    QScrollArea, QSizePolicy, QSplitter, QStackedWidget, QTableWidget,
    QTableWidgetItem, QTreeView, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
)


def icon(shape, color="#396a97", size=20):
    pix = QPixmap(size * 2, size * 2)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(size * 2 / 24, size * 2 / 24)
    painter.setPen(QPen(QColor(color), 1.7, Qt.PenStyle.SolidLine,
                        Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))

    def line(x, y, u, v):
        painter.drawLine(QPointF(x, y), QPointF(u, v))

    def box(x, y, w, h, radius=1.5):
        painter.drawRoundedRect(QRectF(x, y, w, h), radius, radius)

    if shape == "settings":
        for y, x in [(5, 8), (12, 15), (19, 10)]:
            line(3, y, x-2, y)
            box(x-2, y-2, 4, 4)
            line(x+2, y, 21, y)
    elif shape == "wave":
        for a, b in zip([(2, 13), (6, 13), (9, 5), (14, 19), (17, 10)],
                        [(6, 13), (9, 5), (14, 19), (17, 10), (22, 10)]):
            line(*a, *b)
    elif shape == "layers":
        for y in (3, 9, 15):
            line(3, y+4, 12, y+8)
            line(12, y+8, 21, y+4)
        line(3, 7, 12, 3)
        line(12, 3, 21, 7)
    elif shape == "tree":
        box(3, 3, 5, 5)
        line(5.5, 8, 5.5, 19)
        for y in (12, 19):
            line(5.5, y, 13, y)
            box(13, y-2, 7, 4)
    elif shape == "link":
        box(3, 8, 7, 8)
        box(14, 8, 7, 8)
        line(8, 12, 16, 12)
    elif shape == "folder":
        for a, b in zip([(3, 7), (3, 5), (10, 5), (12, 8), (21, 8), (21, 19), (3, 19)],
                        [(3, 5), (10, 5), (12, 8), (21, 8), (21, 19), (3, 19), (3, 7)]):
            line(*a, *b)
    else:
        for x, y, h in [(5, 12, 6), (11, 5, 13), (17, 9, 9)]:
            box(x, y, 2, h, 1)
    painter.end()
    pix.setDevicePixelRatio(2)
    return QIcon(pix)


class FlatComboBox(QComboBox):
    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor("#486987"), 1.6, Qt.PenStyle.SolidLine,
                            Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        x, y = self.width() - 17, self.height() / 2
        painter.drawLine(QPointF(x - 4, y - 2), QPointF(x, y + 2))
        painter.drawLine(QPointF(x, y + 2), QPointF(x + 4, y - 2))


class Card(QFrame):
    def __init__(self, title, symbol):
        super().__init__()
        self.setObjectName("card")
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(20, 16, 20, 18)
        self.body.setSpacing(12)
        self.head = QHBoxLayout()
        badge = QLabel()
        badge.setObjectName("badge")
        badge.setFixedSize(30, 30)
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setPixmap(icon(symbol).pixmap(18, 18))
        self.head.addWidget(badge)
        self.head.addSpacing(2)
        label = QLabel(title)
        label.setObjectName("cardTitle")
        self.head.addWidget(label)
        self.head.addStretch()
        self.body.addLayout(self.head)


def table(headers):
    view = QTableWidget(0, len(headers))
    view.setHorizontalHeaderLabels(headers)
    view.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    view.verticalHeader().hide()
    view.verticalHeader().setDefaultSectionSize(32)
    view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    view.setShowGrid(False)
    view.setAlternatingRowColors(True)
    return view


class ConfigWindow(QMainWindow):
    connect_requested = pyqtSignal()
    import_requested = pyqtSignal(dict)
    paths_changed = pyqtSignal(str, str)
    selection_changed = pyqtSignal(str, str)
    parameters_changed = pyqtSignal()
    variables_changed = pyqtSignal(str)
    signal_added = pyqtSignal(str, int, str, list)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Automation Client")
        self.resize(1120, 730)
        self.setMinimumSize(840, 590)
        self.combos = {}
        self.paths = {}
        self.variables = {}
        root = QWidget()
        self.setCentralWidget(root)
        layout = QHBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        side = QFrame()
        side.setObjectName("side")
        side.setFixedWidth(202)
        layout.addWidget(side)
        nav = QVBoxLayout(side)
        nav.setContentsMargins(14, 25, 14, 20)
        nav.setSpacing(6)
        brand = QHBoxLayout()
        mark = QLabel()
        mark.setFixedSize(34, 34)
        mark.setObjectName("brandMark")
        mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        mark.setPixmap(icon("logo", "#ffffff").pixmap(24, 24))
        brand.addWidget(mark)
        name = QLabel("Automation Client")
        name.setObjectName("brand")
        brand.addWidget(name)
        nav.addLayout(brand)
        nav.addSpacing(36)
        self.pages = QStackedWidget()
        layout.addWidget(self.pages, 1)
        self.navigation = QButtonGroup(self)
        self.navigation.idClicked.connect(self.pages.setCurrentIndex)
        for index, (title, symbol, builder) in enumerate([
            ("General settings", "settings", self.general_page),
            ("File import", "folder", self.import_page),
            ("dSPACE testing", "layers", self.dspace_page),
            ("CAN signals", "tree", self.can_page),
            ("XCP signals", "wave", self.xcp_page),
        ]):
            button = QPushButton(title)
            button.setObjectName("nav")
            nav_icon = icon(symbol, "#546e85")
            nav_icon.addPixmap(icon(symbol, "#215e99").pixmap(19, 19), QIcon.Mode.Normal, QIcon.State.On)
            button.setIcon(nav_icon)
            button.setIconSize(QSize(19, 19))
            button.setCheckable(True)
            self.navigation.addButton(button, index)
            nav.addWidget(button)
            button.setChecked(index == 0)
            scroll = QScrollArea()
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            scroll.setWidgetResizable(True)
            page = QWidget()
            page.setObjectName("page")
            content = QVBoxLayout(page)
            content.setContentsMargins(30, 28, 30, 26)
            content.setSpacing(16)
            heading = QLabel(title)
            heading.setObjectName("heading")
            header = QHBoxLayout()
            header.addWidget(heading, 1)
            if builder == self.import_page:
                self.import_button = QPushButton("Import")
                self.import_button.setObjectName("primaryButton")
                self.import_button.clicked.connect(self.request_import)
                header.addWidget(self.import_button)
            content.addLayout(header)
            builder(content)
            scroll.setWidget(page)
            self.pages.addWidget(scroll)
        nav.addStretch()
        self.statusBar().setMinimumHeight(29)
        self.set_status("Ready")
        self.setStyleSheet(Path(__file__).with_name("style.qss").read_text(encoding="utf-8-sig"))

    def option_fields(self, card, fields):
        form = QGridLayout()
        form.setHorizontalSpacing(14)
        for column, (key, label) in enumerate(fields):
            combo = FlatComboBox()
            combo.setPlaceholderText(f"Select {label if key == 'oem' else label.lower()}")
            combo.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            combo.currentTextChanged.connect(lambda value, k=key: self.selection_changed.emit(k, value))
            self.combos[key] = combo
            caption = QLabel(label)
            caption.setBuddy(combo)
            form.addWidget(caption, 0, column)
            form.addWidget(combo, 1, column)
            form.setColumnStretch(column, 1)
        card.body.addLayout(form)

    def general_page(self, content):
        content.setContentsMargins(30, 20, 30, 12)
        content.setSpacing(10)
        card = Card("Device under test", "layers")
        self.option_fields(card, [("oem", "OEM"), ("project", "Project"), ("platform", "Platform")])
        content.addWidget(card)
        card = Card("Project directories", "folder")
        self.path_field(card, "dspace_project", "dSPACE AutomationDesk project", "directory")
        self.path_field(card, "vector_project", "Vector CANape project", "directory")
        content.addWidget(card)
        card = Card("dSPACE connection", "link")
        self.connection_lamp = QFrame()
        self.connection_lamp.setObjectName("connectionLamp")
        self.connection_lamp.setFixedSize(12, 12)
        self.connection_label = QLabel("Disconnected")
        self.connect_button = QPushButton("Connect")
        self.connect_button.setObjectName("primaryButton")
        self.connect_button.clicked.connect(self.request_connection)
        card.head.addWidget(self.connection_lamp)
        card.head.addWidget(self.connection_label)
        card.head.addSpacing(10)
        card.head.addWidget(self.connect_button)
        content.addWidget(card)
        card = Card("Test libraries", "layers")
        self.option_fields(card, [("environment_library", "Environment library"),
                                  ("project_library", "Project library")])
        content.addWidget(card)
        content.addStretch()

    @pyqtSlot()
    def request_connection(self):
        if not self.receivers(self.connect_requested):
            self.set_status("dSPACE connection handler is not configured.")
            return
        self.connect_button.setEnabled(False)
        self.connection_label.setText("Connecting…")
        self.set_status("Connecting to dSPACE AutomationDesk…")
        self.connect_requested.emit()

    @pyqtSlot(bool)
    @pyqtSlot(bool, str)
    def set_dspace_connected(self, connected, message=""):
        self.connection_lamp.setProperty("connected", connected)
        style = self.connection_lamp.style()
        style.unpolish(self.connection_lamp)
        style.polish(self.connection_lamp)
        self.connection_lamp.update()
        self.connection_label.setText("Connected" if connected else "Disconnected")
        self.connect_button.setEnabled(not connected)
        self.set_status(message or ("Connected to dSPACE AutomationDesk." if connected
                                    else "Disconnected from dSPACE AutomationDesk."))

    @pyqtSlot(str)
    def set_status(self, message):
        self.statusBar().showMessage(message)

    def path_field(self, card, key, title, filetype):
        field = QLineEdit()
        field.setPlaceholderText("Enter or browse for a project directory" if filetype == "directory" else "Enter or browse for a file")
        self.paths[key] = field
        caption = QLabel(title)
        caption.setBuddy(field)
        row = QHBoxLayout()
        if filetype == "directory":
            card.body.addWidget(caption)
        else:
            caption.setMinimumWidth(90)
            row.addWidget(caption)
        row.addWidget(field, 1)
        browse = QPushButton("Browse")
        browse.setIcon(icon("folder", size=16))
        browse.setAccessibleName("Browse for " + title)
        row.addWidget(browse)
        card.body.addLayout(row)
        field.textChanged.connect(lambda value: self.paths_changed.emit(key, value))

        def choose():
            if filetype == "directory":
                path = QFileDialog.getExistingDirectory(
                    self, title, field.text(),
                    QFileDialog.Option.ShowDirsOnly | QFileDialog.Option.DontUseNativeDialog,
                )
            else:
                path, _ = QFileDialog.getOpenFileName(
                    self, title, field.text(), filetype,
                    options=QFileDialog.Option.DontUseNativeDialog,
                )
            if path:
                field.setText(str(Path(path)))
                self.set_status(f"Selected {title}: {Path(path).name or path}")
        browse.clicked.connect(choose)

    def import_page(self, content):
        for group, prefix, ext in [("CAN databases", "DBC", "dbc"), ("XCP description files", "A2L", "a2l")]:
            card = Card(group, "folder")
            for n in (1, 2):
                self.path_field(card, ext + str(n), f"{prefix} {n}", f"{prefix} files (*.{ext});;All files (*)")
            content.addWidget(card)
        card = Card("Software fault matrices", "folder")
        for n in (1, 2):
            self.path_field(card, f"fault_matrix{n}", f"Fault matrix {n}", "All files (*)")
        content.addWidget(card)
        content.addStretch()

    @pyqtSlot()
    def request_import(self):
        keys = ("dbc1", "dbc2", "a2l1", "a2l2", "fault_matrix1", "fault_matrix2")
        paths = {key: self.paths[key].text().strip() for key in keys}
        if not any(paths.values()):
            self.set_status("Select at least one file to import.")
            return
        if not self.receivers(self.import_requested):
            self.set_status("File import handler is not configured.")
            return
        self.set_status("File import requested.")
        self.import_requested.emit(paths)

    def dspace_page(self, content):
        card = Card("Test parameters", "settings")
        self.option_fields(card, [("parameter_set", "Parameter set")])
        self.parameters = table(["Parameter", "Value"])
        self.parameters.itemChanged.connect(lambda: self.parameters_changed.emit())
        card.body.addWidget(self.parameters)
        content.addWidget(card, 1)

    def can_page(self, content):
        card = Card("Signal tree", "tree")
        self.can_tree = QTreeWidget()
        self.can_tree.setHeaderLabels(["Channel / Message / Signal", "Source"])
        self.can_tree.header().setStretchLastSection(False)
        self.can_tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.can_tree.header().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.can_tree.setUniformRowHeights(True)
        card.body.addWidget(self.can_tree)
        self.signal_layout(content, card, self.can_tree, [("message", "Message variables"), ("signal", "Signal variables")])

    def xcp_page(self, content):
        card = Card("Signal tree", "tree")
        self.xcp_search = QLineEdit()
        self.xcp_search.setAccessibleName("Search XCP signals")
        self.xcp_search.setPlaceholderText("Search signals or groups")
        self.xcp_search.setClearButtonEnabled(True)
        card.body.addWidget(self.xcp_search)
        self.xcp_tree = QTreeView()
        self.xcp_tree.setUniformRowHeights(True)
        self.xcp_tree.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.xcp_model = QStandardItemModel(self.xcp_tree)
        self.xcp_model.setHorizontalHeaderLabels(["Group / Signal"])
        self.xcp_filter = QSortFilterProxyModel(self.xcp_tree)
        self.xcp_filter.setSourceModel(self.xcp_model)
        self.xcp_filter.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.xcp_filter.setRecursiveFilteringEnabled(True)
        self.xcp_filter.setAutoAcceptChildRows(True)
        self.xcp_tree.setModel(self.xcp_filter)
        self.xcp_search.textChanged.connect(self.filter_xcp)
        card.body.addWidget(self.xcp_tree)
        self.signal_layout(content, card, self.xcp_tree, [("xcp_signal", "Signal variables")])

    def filter_xcp(self, text):
        query = text.strip()
        self.xcp_filter.setFilterFixedString(query)
        if query:
            self.xcp_tree.expandAll()
        else:
            self.xcp_tree.expandToDepth(0)

    def signal_layout(self, content, tree_card, tree, variables):
        split = QSplitter(Qt.Orientation.Horizontal)
        split.setHandleWidth(12)
        split.setChildrenCollapsible(False)
        split.addWidget(tree_card)
        lists = QWidget()
        column = QVBoxLayout(lists)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(12)
        assign = QPushButton("Add to variable")
        assign.setObjectName("primaryButton")
        assign.setToolTip("Select a signal in the tree and one named variable on the right.")
        assign.setEnabled(False)

        def selection():
            sources = tree.selectionModel().selectedRows(0)
            if len(sources) != 1 or not sources[0].data(Qt.ItemDataRole.UserRole):
                return None
            for key, _ in variables:
                view = self.variables[key]
                rows = view.selectionModel().selectedRows()
                if len(rows) == 1:
                    item = view.item(rows[0].row(), 0)
                    if item is not None and item.text().strip():
                        return key, item, sources[0]
            return None

        def refresh(*_):
            assign.setEnabled(selection() is not None)

        def target_selected(key):
            if self.variables[key].selectionModel().hasSelection():
                for other, _ in variables:
                    if other != key:
                        self.variables[other].clearSelection()
            refresh()

        def add_to_target():
            target = selection()
            if target is None:
                return
            key, item, index = target
            path = []
            while index.isValid():
                path.append(index.data())
                if tree is self.can_tree and not index.parent().isValid():
                    path.append(index.siblingAtColumn(1).data())
                index = index.parent()
            path.reverse()
            role = Qt.ItemDataRole.UserRole
            bindings = item.data(role) or []
            name, row = item.text(), item.row()
            if path in bindings:
                self.set_status(f"{path[-1]} is already assigned to {name}.")
                return
            bindings.append(path)
            view = self.variables[key]
            prior = view.blockSignals(True)
            try:
                item.setData(role, bindings)
                item.setToolTip("\n".join(" / ".join(parts) for parts in bindings))
                item.setIcon(icon("link"))
            finally:
                view.blockSignals(prior)
            self.set_status(f"Added {path[-1]} to {name}.")
            self.signal_added.emit(key, row, name, path)
            self.variables_changed.emit(key)

        assign.clicked.connect(add_to_target)
        for key, title in variables:
            card = Card(title, "layers" if key == "message" else "wave")
            view = table(["Variable name"])
            self.variables[key] = view
            add = QPushButton("Add row")
            delete = QPushButton("Remove")
            for btn in (add, delete):
                btn.setObjectName("smallButton")
                action = "Add" if btn is add else "Remove"
                btn.setAccessibleName(f"{action} {self.variable_label(key)} variable")
                card.head.addWidget(btn)
            delete.setEnabled(False)
            view.itemSelectionChanged.connect(lambda v=view, b=delete: b.setEnabled(bool(v.selectionModel().selectedRows())))
            view.itemSelectionChanged.connect(lambda k=key: target_selected(k))
            view.itemChanged.connect(refresh)
            add.clicked.connect(lambda _, k=key: self.add_variable(k))
            delete.clicked.connect(lambda _, k=key: self.delete_variables(k))
            view.itemChanged.connect(lambda _, k=key: self.variables_changed.emit(k))
            card.body.addWidget(view)
            column.addWidget(card)
        column.addWidget(assign, 0, Qt.AlignmentFlag.AlignRight)
        split.addWidget(lists)
        split.setSizes([400, 410])
        content.addWidget(split, 1)
        tree.selectionModel().selectionChanged.connect(refresh)

    @staticmethod
    def variable_label(key):
        return "XCP signal" if key == "xcp_signal" else key

    def add_variable(self, key):
        view = self.variables[key]
        row = view.rowCount()
        view.insertRow(row)
        item = QTableWidgetItem("")
        view.setItem(row, 0, item)
        view.setCurrentItem(item)
        view.editItem(item)
        self.set_status(f"Added variable row: {self.variable_label(key)}.")

    def delete_variables(self, key):
        view = self.variables[key]
        rows = sorted((idx.row() for idx in view.selectionModel().selectedRows()), reverse=True)
        for row in rows:
            view.removeRow(row)
        self.set_status(f"Removed {len(rows)} {self.variable_label(key)} variable row{'s' if len(rows) != 1 else ''}.")
        self.variables_changed.emit(key)

    @pyqtSlot(str, list)
    def set_options(self, key, options):
        combo = self.combos[key]
        old = combo.currentText()
        prior = combo.blockSignals(True)
        try:
            combo.clear()
            combo.addItems(options)
            combo.setCurrentIndex(combo.findText(old) if old else -1)
        finally:
            combo.blockSignals(prior)

    @staticmethod
    def fill_table(view, rows):
        prior = view.blockSignals(True)
        try:
            view.setRowCount(len(rows))
            for row, values in enumerate(rows):
                for column, value in enumerate(values):
                    view.setItem(row, column, QTableWidgetItem(str(value)))
        finally:
            view.blockSignals(prior)
        view.clearSelection()
        view.itemSelectionChanged.emit()

    @pyqtSlot(list)
    def set_parameters(self, pairs):
        self.fill_table(self.parameters, pairs)

    @pyqtSlot(str, list)
    def set_variables(self, key, names):
        self.fill_table(self.variables[key], [(name,) for name in names])

    @pyqtSlot(int, dict)
    def set_dbc(self, number, channels):
        """Populate DBC 1 or 2 from {channel: {message: [signal, ...]}}."""
        if number not in (1, 2):
            raise ValueError("DBC number must be 1 or 2")
        tree = self.can_tree
        source = f"DBC {number}"
        insert_at = tree.topLevelItemCount()
        for index in reversed(range(tree.topLevelItemCount())):
            item_source = tree.topLevelItem(index).text(1)
            if item_source >= source:
                insert_at = index
            if item_source == source:
                tree.takeTopLevelItem(index)
        for channel, messages in channels.items():
            parent = QTreeWidgetItem([channel, source])
            tree.insertTopLevelItem(insert_at, parent)
            insert_at += 1
            for message, signals in messages.items():
                node = QTreeWidgetItem(parent, [message])
                for signal in signals:
                    leaf = QTreeWidgetItem(node, [signal])
                    leaf.setData(0, Qt.ItemDataRole.UserRole, True)
            parent.setExpanded(True)

    @pyqtSlot(dict)
    def set_xcp_signals(self, groups):
        """Load nested group dictionaries with lists of signal names at the leaves."""
        def populate(parent, branch):
            if isinstance(branch, dict):
                for name, children in branch.items():
                    item = QStandardItem(name)
                    parent.appendRow(item)
                    populate(item, children)
            else:
                for name in branch:
                    leaf = QStandardItem(name)
                    leaf.setData(True, Qt.ItemDataRole.UserRole)
                    parent.appendRow(leaf)

        root = self.xcp_model.invisibleRootItem()
        root.removeRows(0, root.rowCount())
        populate(root, groups)
        self.filter_xcp(self.xcp_search.text())
