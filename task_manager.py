import sqlite3
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QTreeWidget, QTreeWidgetItem, QLineEdit, QPushButton,
                             QComboBox, QDateEdit, QHeaderView, QMessageBox)
from PyQt6.QtCore import Qt, QDate
from PyQt6.QtGui import QColor, QFont


class TaskManagerWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_app = parent
        self.init_db_extensions()

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(12)

        filter_layout = QHBoxLayout()

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 Швидкий пошук за ключовими словами...")
        self.search_input.textChanged.connect(self.load_tasks)

        self.filter_priority = QComboBox()
        self.filter_priority.addItems(["Усі пріоритети", "🔴 Терміново", "🟡 Важливо", "⚪ Рутина"])
        self.filter_priority.currentIndexChanged.connect(self.load_tasks)

        self.filter_status = QComboBox()
        self.filter_status.addItems(["Усі статуси", "В процесі", "Завершені"])
        self.filter_status.currentIndexChanged.connect(self.load_tasks)

        filter_layout.addWidget(self.search_input, 3)
        filter_layout.addWidget(self.filter_priority, 1)
        filter_layout.addWidget(self.filter_status, 1)
        main_layout.addLayout(filter_layout)

        self.tree = QTreeWidget()
        self.tree.setColumnCount(4)
        self.tree.setHeaderLabels(["Назва завдання", "Пріоритет", "Термін", "Статус"])

        header = self.tree.header()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)

        self.tree.setDragEnabled(True)
        self.tree.setAcceptDrops(True)
        self.tree.setDragDropMode(QTreeWidget.DragDropMode.InternalMove)
        self.tree.itemChanged.connect(self.on_item_changed)

        main_layout.addWidget(self.tree)

        add_layout = QHBoxLayout()

        self.task_input = QLineEdit()
        self.task_input.setPlaceholderText("Введіть назву нового завдання...")
        self.task_input.returnPressed.connect(self.add_new_task)

        self.priority_input = QComboBox()
        self.priority_input.addItems(["⚪ Рутина", "🟡 Важливо", "🔴 Терміново"])

        self.date_input = QDateEdit()
        self.date_input.setCalendarPopup(True)
        self.date_input.setDate(QDate.currentDate())

        btn_add = QPushButton("➕ Додати")
        btn_add.clicked.connect(self.add_new_task)

        add_layout.addWidget(self.task_input, 3)
        add_layout.addWidget(self.priority_input, 1)
        add_layout.addWidget(self.date_input, 1)
        add_layout.addWidget(btn_add, 1)
        main_layout.addLayout(add_layout)

        action_layout = QHBoxLayout()

        btn_sort_date = QPushButton("📅 Сортувати за терміном")
        btn_sort_date.clicked.connect(self.sort_by_deadline)

        btn_delete = QPushButton("🗑️ Видалити обране")
        btn_delete.clicked.connect(self.delete_selected)

        btn_delete_completed = QPushButton("🧹 Видалити завершені")
        btn_delete_completed.clicked.connect(self.delete_completed)

        action_layout.addWidget(btn_sort_date)
        action_layout.addWidget(btn_delete)
        action_layout.addWidget(btn_delete_completed)
        main_layout.addLayout(action_layout)

        self.load_tasks()

    def init_db_extensions(self):
        conn = sqlite3.connect('tracker.db')
        cursor = conn.cursor()
        try:
            cursor.execute("ALTER TABLE tasks ADD COLUMN parent_id INTEGER DEFAULT 0")
        except:
            pass
        try:
            cursor.execute("ALTER TABLE tasks ADD COLUMN priority TEXT DEFAULT '⚪ Рутина'")
        except:
            pass
        conn.commit()
        conn.close()

    def load_tasks(self):
        self.tree.blockSignals(True)
        self.tree.clear()
        conn = sqlite3.connect('tracker.db')
        cursor = conn.cursor()

        search_text = self.search_input.text().strip().lower()
        selected_prio = self.filter_priority.currentText()
        selected_status = self.filter_status.currentText()

        query = "SELECT id, title, is_completed, task_date, priority FROM tasks WHERE (parent_id = 0 OR parent_id IS NULL)"
        params = []
        if search_text: query += " AND LOWER(title) LIKE ?"; params.append(f"%{search_text}%")
        if selected_prio != "Усі пріоритети": query += " AND priority = ?"; params.append(selected_prio)
        if selected_status == "В процесі":
            query += " AND is_completed = 0"
        elif selected_status == "Завершені":
            query += " AND is_completed = 1"
        query += " ORDER BY id DESC"

        root_tasks = cursor.execute(query, params).fetchall()
        for task in root_tasks: self.create_tree_item(task, self.tree, cursor)
        conn.close()
        self.tree.blockSignals(False)

    def create_tree_item(self, task_data, parent_object, cursor):
        t_id, title, is_completed, task_date, priority = task_data
        item = QTreeWidgetItem(parent_object)
        item.setData(0, Qt.ItemDataRole.UserRole, t_id)
        item.setText(0, title)
        item.setText(1, priority)
        try:
            item.setText(2, QDate.fromString(task_date, Qt.DateFormat.ISODate).toString("dd.MM.yyyy"))
        except:
            item.setText(2, task_date)
        item.setText(3, "✅ Завершено" if is_completed else "⏳ В процесі")
        item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEditable)
        item.setCheckState(0, Qt.CheckState.Checked if is_completed else Qt.CheckState.Unchecked)
        self.apply_item_style(item, is_completed, priority)
        sub_tasks = cursor.execute(
            "SELECT id, title, is_completed, task_date, priority FROM tasks WHERE parent_id = ? ORDER BY id ASC",
            (t_id,)).fetchall()
        for sub in sub_tasks: self.create_tree_item(sub, item, cursor)

    def apply_item_style(self, item, is_completed, priority):
        font = item.font(0)
        if is_completed:
            font.setStrikeOut(True)
            item.setFont(0, font)
            for col in range(4): item.setForeground(col, QColor("#666666"))
        else:
            font.setStrikeOut(False)
            item.setFont(0, font)
            if "🔴" in priority:
                item.setForeground(0, QColor("#ff4d4d"))
            elif "🟡" in priority:
                item.setForeground(0, QColor("#ffb347"))
            else:
                item.setForeground(0, QColor("#ffffff"))

    def add_new_task(self):
        title = self.task_input.text().strip()
        if not title: return
        conn = sqlite3.connect('tracker.db')
        conn.execute("INSERT INTO tasks (title, is_completed, task_date, priority, parent_id) VALUES (?, 0, ?, ?, 0)",
                     (title, self.date_input.date().toString(Qt.DateFormat.ISODate), self.priority_input.currentText()))
        conn.commit()
        conn.close()
        self.task_input.clear()
        self.load_tasks()

    def on_item_changed(self, item, column):
        t_id = item.data(0, Qt.ItemDataRole.UserRole)
        if t_id is None: return
        conn = sqlite3.connect('tracker.db')
        if column == 0:
            conn.execute("UPDATE tasks SET title = ?, is_completed = ? WHERE id = ?",
                         (item.text(0).strip(), 1 if item.checkState(0) == Qt.CheckState.Checked else 0, t_id))
        conn.commit()
        conn.close()
        self.apply_item_style(item, item.checkState(0) == Qt.CheckState.Checked, item.text(1))

    def delete_selected(self):
        selected = self.tree.selectedItems()
        if not selected: return
        t_id = selected[0].data(0, Qt.ItemDataRole.UserRole)
        if QMessageBox.question(self, "Видалення", "Видалити обране завдання?") == QMessageBox.StandardButton.Yes:
            conn = sqlite3.connect('tracker.db')
            conn.execute("DELETE FROM tasks WHERE id = ?", (t_id,))
            conn.execute("DELETE FROM tasks WHERE parent_id = ?", (t_id,))
            conn.commit()
            conn.close()
            self.load_tasks()

    def delete_completed(self):
        if QMessageBox.question(self, "Очищення", "Видалити всі завершені завдання?") == QMessageBox.StandardButton.Yes:
            conn = sqlite3.connect('tracker.db')
            conn.execute("DELETE FROM tasks WHERE is_completed = 1")
            conn.execute("DELETE FROM tasks WHERE parent_id NOT IN (SELECT id FROM tasks) AND parent_id != 0")
            conn.commit()
            conn.close()
            self.load_tasks()

    def sort_by_deadline(self):
        self.tree.sortItems(2, Qt.SortOrder.AscendingOrder)