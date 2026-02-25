from PyQt6.QtWidgets import QWidget, QHBoxLayout, QLabel, QPushButton
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QColor

class SubtitleOverlay(QWidget):
    # 发送关闭信号给主控制器
    closed_signal = pyqtSignal()
    # 拖拽结束时回传新坐标保存
    moved_signal = pyqtSignal(int, int)

    def __init__(self):
        super().__init__()
        # 无边框、始终置顶、不在任务栏显示
        # 注意：为了能点击 X 按钮，去掉了 WindowTransparentForInput，字幕条本身会遮挡底下的一点点点击
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # 主布局
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 5, 10, 5)
        
        # 拖拽相关状态变量
        self.drag_position = None
        
        # 背景容器
        self.bg_widget = QWidget()
        self.bg_widget.setStyleSheet(
            "background-color: rgba(0, 0, 0, 180);"
            "border-radius: 8px;"
        )
        bg_layout = QHBoxLayout(self.bg_widget)
        bg_layout.setContentsMargins(15, 8, 10, 8)
        
        self.label = QLabel("🎤 实时识别字幕已开启...")
        self.label.setFont(QFont("Microsoft YaHei", 14, QFont.Weight.Bold))
        self.label.setStyleSheet("color: #00FF00; background-color: transparent;")
        self.label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        
        self.close_btn = QPushButton("✖")
        self.close_btn.setFixedSize(24, 24)
        self.close_btn.setFont(QFont("Microsoft YaHei", 10, QFont.Weight.Bold))
        self.close_btn.setStyleSheet(
            "QPushButton { color: #aaaaaa; background-color: transparent; border: none; font-weight: bold;}"
            "QPushButton:hover { color: #ff4444; }"
        )
        self.close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.close_btn.clicked.connect(self.close_overlay)
        
        bg_layout.addWidget(self.label, 1)
        bg_layout.addWidget(self.close_btn, 0)
        
        layout.addWidget(self.bg_widget)

    def showEvent(self, event):
        super().showEvent(event)
        # 只在第一次显示时居中，不再强制每次 reposition 覆盖用户的拖拽位置
        if getattr(self, "_first_show", True):
            self.reposition()
            self._first_show = False

    def reposition(self):
        screen_rect = self.screen().geometry()
        x = (screen_rect.width() - self.width()) // 2
        y = int(screen_rect.height() * 0.85)
        self.move(x, y)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton and self.drag_position is not None:
            self.move(event.globalPosition().toPoint() - self.drag_position)
            event.accept()
            
    def mouseReleaseEvent(self, event):
        self.drag_position = None
        self.moved_signal.emit(self.x(), self.y())
        event.accept()

    def set_text(self, text, is_final=False):
        if not text:
            self.label.setText("")
            self.adjustSize()
            return
        
        # 区分颜色：最终确认的句子用带有绿色对号的白色，还在拼凑的部分用灰色带下划线
        if is_final:
            self.label.setStyleSheet("background-color: transparent;")
            self.label.setText(f"<span style='color: #00FF00;'>✅</span> <span style='color: #FFFFFF;'>{text}</span>")
            
            if not hasattr(self, "clear_timer"):
                from PyQt6.QtCore import QTimer
                self.clear_timer = QTimer(self)
                self.clear_timer.setSingleShot(True)
                self.clear_timer.timeout.connect(lambda: self.set_text(""))
            self.clear_timer.start(2000)
        else:
            self.label.setStyleSheet("background-color: transparent;")
            self.label.setText(f"<span style='color: #AAAAAA;'>_{text}_</span>")
            if hasattr(self, "clear_timer"):
                self.clear_timer.stop()
            
        self.adjustSize()

    def close_overlay(self):
        self.closed_signal.emit()
        self.hide()
