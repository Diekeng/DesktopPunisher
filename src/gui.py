import sys
import os
import sounddevice as sd
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QComboBox, QPushButton, QTextEdit, QFrame, QSlider, QProgressBar
)
from PyQt6.QtCore import Qt, pyqtSignal, QObject
from PyQt6.QtGui import QFont, QTextCursor, QColor, QIcon, QPixmap

class StreamToLogger(QObject):
    """用于重定向 sys.stdout 和 sys.stderr 到 GUI TextEdit"""
    new_text = pyqtSignal(str)
    
    def write(self, text):
        if text.strip():
            self.new_text.emit(text)
            
    def flush(self):
        pass

class ControlPanel(QWidget):
    # 发送启动/停止信号给主逻辑
    start_engine = pyqtSignal(int) # int: device_id
    stop_engine = pyqtSignal()
    volume_changed = pyqtSignal(int) # 0-100
    toggle_subtitle = pyqtSignal(bool) # 是否显示字幕
    decoding_changed = pyqtSignal(str) # 算法选项切换
    
    download_requested = pyqtSignal(str) # mirror key
    download_cancel_requested = pyqtSignal()
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("脏话达咩🙅‍♀️ - 控制面板")
        self.resize(900, 520)
        # 设置主窗口背景色
        self.setStyleSheet("background-color: #f0f2f5; font-family: 'Microsoft YaHei';")
        
        # 获取基础路径 (兼容源码和打包环境)
        if getattr(sys, 'frozen', False):
            base_path = os.path.dirname(sys.executable)
        else:
            base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            
        icon_path = os.path.join(base_path, "icon.png")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))
            
        self.init_ui()
        self.is_running = False

    def init_ui(self):
        # 根布局
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)
        
        # ====================
        # 左侧：控制面板区 (卡片样式)
        # ====================
        left_card = QFrame()
        left_card.setStyleSheet("""
            QFrame {
                background-color: #ffffff;
                border-radius: 12px;
            }
        """)
        left_layout = QVBoxLayout(left_card)
        left_layout.setContentsMargins(25, 25, 25, 25)
        left_layout.setSpacing(18)
        
        # 1. 标题和状态
        header_layout = QHBoxLayout()
        
        self.logo_label = QLabel()
        # 缩小Logo尺寸以适应左右布局
        self.logo_label.setFixedSize(160, 160) 
        self.logo_label.setStyleSheet("background-color: transparent;")
        
        if getattr(sys, 'frozen', False):
            base_path = os.path.dirname(sys.executable)
        else:
            base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            
        logo_path = os.path.join(base_path, "icon.png")
        if os.path.exists(logo_path):
            pixmap = QPixmap(logo_path).scaled(160, 160, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            self.logo_label.setPixmap(pixmap)
            
        title_status_layout = QVBoxLayout()
        title = QLabel("不许说脏话 🙅‍♀️")
        title.setFont(QFont("Microsoft YaHei", 18, QFont.Weight.Bold))
        title.setStyleSheet("color: #333333; background-color: transparent;")
        
        self.status_label = QLabel("● 状态: 等待启动")
        self.status_label.setFont(QFont("Microsoft YaHei", 11))
        self.status_label.setStyleSheet("color: #888888; background-color: transparent;")
        
        title_status_layout.addWidget(title)
        title_status_layout.addWidget(self.status_label)
        title_status_layout.addStretch()
        
        header_layout.addWidget(self.logo_label)
        header_layout.addSpacing(10)
        header_layout.addLayout(title_status_layout)
        header_layout.addStretch()
        left_layout.addLayout(header_layout)
        
        # 分隔线
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("background-color: #e0e0e0; max-height: 1px; border: none;")
        left_layout.addWidget(line)
        
        # 2. 设备选择区
        device_label = QLabel("🎙️ 输入设备")
        device_label.setFont(QFont("Microsoft YaHei", 10, QFont.Weight.Bold))
        device_label.setStyleSheet("color: #555555; background-color: transparent;")
        left_layout.addWidget(device_label)
        
        device_control_layout = QHBoxLayout()
        self.device_combo = QComboBox()
        self.device_combo.setFont(QFont("Microsoft YaHei", 10))
        self.device_combo.setMinimumHeight(36)
        self.device_combo.setStyleSheet("""
            QComboBox {
                border: 1px solid #dcdfe6;
                border-radius: 6px;
                padding: 5px 10px;
                background-color: #f8f9fa;
                color: #333333;
            }
            QComboBox:hover { border: 1px solid #4CAF50; }
            QComboBox::drop-down { border: none; }
        """)
        self.populate_devices()
        
        self.refresh_btn = QPushButton("刷新")
        self.refresh_btn.setFixedSize(60, 36)
        self.refresh_btn.setStyleSheet("""
            QPushButton {
                background-color: #f0f2f5;
                color: #555;
                border: 1px solid #dcdfe6;
                border-radius: 6px;
            }
            QPushButton:hover { background-color: #e4e6e9; color: #333; }
        """)
        self.refresh_btn.clicked.connect(self.populate_devices)
        
        device_control_layout.addWidget(self.device_combo, 1)
        device_control_layout.addWidget(self.refresh_btn)
        left_layout.addLayout(device_control_layout)
        
        # --- 算法选项区 ---
        algo_label = QLabel("🧠 解码选项")
        algo_label.setFont(QFont("Microsoft YaHei", 10, QFont.Weight.Bold))
        algo_label.setStyleSheet("color: #555555; background-color: transparent;")
        algo_label.setToolTip("贪婪算法响应快防复读；BeamSearch容易叠字，但能开启Hotwords把触发词强行拉高权重防同音字误判！")
        left_layout.addWidget(algo_label)
        
        self.decoding_combo = QComboBox()
        self.decoding_combo.setFont(QFont("Microsoft YaHei", 10))
        self.decoding_combo.setMinimumHeight(36)
        self.decoding_combo.setStyleSheet("""
            QComboBox {
                border: 1px solid #dcdfe6;
                border-radius: 6px;
                padding: 5px 10px;
                background-color: #f8f9fa;
                color: #333333;
            }
            QComboBox:hover { border: 1px solid #4CAF50; }
            QComboBox::drop-down { border: none; }
        """)
        self.decoding_combo.addItem("贪婪算法 (较快)", "greedy_search")
        self.decoding_combo.addItem("定向束搜索 (增加藏话权重，速度中等)", "modified_beam_search")
        self.decoding_combo.currentIndexChanged.connect(
            lambda: self.decoding_changed.emit(self.decoding_combo.currentData())
        )
        self.decoding_combo.setToolTip("💡 贪婪算法能极大遏制复读机故障。\n"
                                     "💡 如果你发现某些特定的脏话经常因为同音字被识别错（比如把“傻”识别成“啥”），\n"
                                     "导致无法触发惩罚，那你可以切换为 modified_beam_search，并利用\n"
                                     "它的 Hotwords 功能，把那些脏话强制拉高权重。")
        left_layout.addWidget(self.decoding_combo)
        
        # 3. 模型下载区
        model_label = QLabel("📥 模型管理")
        model_label.setFont(QFont("Microsoft YaHei", 10, QFont.Weight.Bold))
        model_label.setStyleSheet("color: #555555; background-color: transparent;")
        left_layout.addWidget(model_label)
        
        model_control_layout = QHBoxLayout()
        self.mirror_combo = QComboBox()
        self.mirror_combo.setFont(QFont("Microsoft YaHei", 10))
        self.mirror_combo.setMinimumHeight(36)
        self.mirror_combo.setStyleSheet("""
            QComboBox {
                border: 1px solid #dcdfe6;
                border-radius: 6px;
                padding: 5px 10px;
                background-color: #f8f9fa;
                color: #333333;
            }
            QComboBox:hover { border: 1px solid #4CAF50; }
            QComboBox::drop-down { border: none; }
        """)
        
        try:
            from download_model import MIRROR_SOURCES
            for source in MIRROR_SOURCES:
                self.mirror_combo.addItem(source["name"], source["key"])
        except ImportError:
            pass
            
        self.download_btn = QPushButton("下载模型")
        self.download_btn.setFixedSize(100, 36)
        self.download_btn.setFont(QFont("Microsoft YaHei", 10, QFont.Weight.Bold))
        self.update_button_style(self.download_btn, "#FF9800", "#F57C00")
        self.download_btn.clicked.connect(self.on_download_btn_clicked)
        
        model_control_layout.addWidget(self.mirror_combo, 1)
        model_control_layout.addWidget(self.download_btn)
        left_layout.addLayout(model_control_layout)
        
        self.download_progress = QProgressBar()
        self.download_progress.setTextVisible(True)
        self.download_progress.setRange(0, 100)
        self.download_progress.setValue(0)
        self.download_progress.setFixedHeight(12)
        self.download_progress.hide() # 默认隐藏
        self.download_progress.setStyleSheet("""
            QProgressBar {
                border: 1px solid #e0e0e0;
                border-radius: 6px;
                background-color: #f5f5f5;
                text-align: center;
                color: transparent;
            }
            QProgressBar::chunk {
                background-color: #4CAF50;
                border-radius: 5px;
            }
        """)
        left_layout.addWidget(self.download_progress)
        
        # 4. 音量调节区
        vol_label = QLabel("🔊 惩罚音量")
        vol_label.setFont(QFont("Microsoft YaHei", 10, QFont.Weight.Bold))
        vol_label.setStyleSheet("color: #555555; background-color: transparent;")
        left_layout.addWidget(vol_label)
        
        volume_slider_layout = QHBoxLayout()
        self.vol_slider = QSlider(Qt.Orientation.Horizontal)
        self.vol_slider.setRange(0, 100)
        self.vol_slider.setValue(50) 
        self.vol_slider.setStyleSheet("""
            QSlider::groove:horizontal {
                border-radius: 4px;
                height: 8px;
                background: #e0e0e0;
            }
            QSlider::handle:horizontal {
                background: #4CAF50;
                width: 16px;
                height: 16px;
                margin: -4px 0;
                border-radius: 8px;
            }
            QSlider::sub-page:horizontal {
                background: #4CAF50;
                border-radius: 4px;
            }
        """)
        self.vol_slider.valueChanged.connect(self.on_volume_change)
        
        self.vol_value_label = QLabel("50%")
        self.vol_value_label.setFont(QFont("Microsoft YaHei", 10, QFont.Weight.Bold))
        self.vol_value_label.setStyleSheet("color: #4CAF50; background-color: transparent;")
        self.vol_value_label.setFixedWidth(45)
        self.vol_value_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        
        volume_slider_layout.addWidget(self.vol_slider, 1)
        volume_slider_layout.addWidget(self.vol_value_label)
        left_layout.addLayout(volume_slider_layout)
        
        left_layout.addStretch()
        
        # 5. 控制按钮
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(15)
        
        self.subs_btn = QPushButton("💬 开启字幕")
        self.subs_btn.setMinimumHeight(45)
        self.subs_btn.setFont(QFont("Microsoft YaHei", 11, QFont.Weight.Bold))
        self.subs_btn.setCheckable(True)
        self.update_button_style(self.subs_btn, "#2196F3", "#1976D2")
        self.subs_btn.clicked.connect(self.on_toggle_subs)
        
        self.start_btn = QPushButton("▶ 启动监听")
        self.start_btn.setMinimumHeight(45)
        self.start_btn.setFont(QFont("Microsoft YaHei", 11, QFont.Weight.Bold))
        self.update_button_style(self.start_btn, "#4CAF50", "#388E3C")
        self.start_btn.clicked.connect(self.request_toggle_engine)
        
        btn_layout.addWidget(self.subs_btn, 1)
        btn_layout.addWidget(self.start_btn, 2)
        left_layout.addLayout(btn_layout)

        # ====================
        # 右侧：日志控制台
        # ====================
        right_layout = QVBoxLayout()
        right_layout.setSpacing(10)
        
        log_title = QLabel("📝 运行日志")
        log_title.setFont(QFont("Microsoft YaHei", 10, QFont.Weight.Bold))
        log_title.setStyleSheet("color: #666666;")
        right_layout.addWidget(log_title)
        
        self.log_console = QTextEdit()
        self.log_console.setReadOnly(True)
        self.log_console.setFont(QFont("Consolas", 10))
        self.log_console.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e2e;
                color: #cdd6f4;
                border-radius: 12px;
                padding: 12px;
                border: 1px solid #dcdfe6;
                selection-background-color: #585b70;
            }
            QScrollBar:vertical {
                border: none;
                background: #1e1e2e;
                width: 10px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical {
                background: #45475a;
                min-height: 20px;
                border-radius: 5px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                border: none;
                background: none;
            }
        """)
        right_layout.addWidget(self.log_console, 1)
        
        # 将左右部分组合到主布局，比例大概是 5:4
        main_layout.addWidget(left_card, 5)
        main_layout.addLayout(right_layout, 4)

    def update_button_style(self, btn, bg_color, hover_color):
        """统一配置按钮的现代样式"""
        btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {bg_color}; 
                color: white;
                border-radius: 8px;
                border: none;
            }}
            QPushButton:hover {{
                background-color: {hover_color};
            }}
            QPushButton:pressed {{
                background-color: {bg_color};
                padding-top: 2px;
                padding-left: 2px;
            }}
            QPushButton:disabled {{
                background-color: #cccccc;
                color: #888888;
            }}
        """)

    def on_download_btn_clicked(self):
        if self.download_btn.text() == "下载模型":
            mirror_key = self.mirror_combo.currentData()
            self.download_requested.emit(mirror_key)
        elif self.download_btn.text() == "❌ 取消下载":
            self.download_cancel_requested.emit()
            
    def set_download_state(self, state, percent=0):
        if state == 'ready':
            self.download_btn.setText("下载模型")
            self.download_btn.setEnabled(True)
            self.update_button_style(self.download_btn, "#FF9800", "#F57C00")
            self.download_progress.hide()
            self.mirror_combo.setEnabled(True)
        elif state == 'downloading':
            self.download_btn.setText("❌ 取消下载")
            self.download_btn.setEnabled(True)
            self.update_button_style(self.download_btn, "#F44336", "#D32F2F")
            self.download_progress.show()
            self.download_progress.setValue(int(percent))
            self.mirror_combo.setEnabled(False)
        elif state == 'finished':
            self.download_btn.setText("✅ 已就绪")
            self.download_btn.setEnabled(False)
            self.update_button_style(self.download_btn, "#4CAF50", "#388E3C")
            self.download_progress.hide()
            self.mirror_combo.setEnabled(True)

    def populate_devices(self):
        """填充麦克风设备列表"""
        self.device_combo.clear()
        self.device_combo.addItem("系统默认麦克风 (Default)", None)
        try:
            # 强制刷新底层 PortAudio 的设备缓存
            import sounddevice as sd
            sd._terminate()
            sd._initialize()
            devices = sd.query_devices()
            for i, dev in enumerate(devices):
                # 仅筛选输入设备(麦克风)
                if dev.get('max_input_channels', 0) > 0:
                    hostapi = sd.query_hostapis(dev['hostapi'])['name']
                    name = f"[{hostapi}] {dev['name']}"
                    self.device_combo.addItem(name, i)
        except Exception as e:
            self.log_message(f"获取设备失败: {e}", "error")

    def request_toggle_engine(self):
        if not self.is_running:
            device_id = self.device_combo.currentData()
            self.start_engine.emit(device_id if device_id is not None else -1)
        else:
            self.stop_engine.emit()
            
    def set_engine_state(self, is_running):
        if is_running:
            self.start_btn.setText("■ 停止监听")
            self.update_button_style(self.start_btn, "#F44336", "#D32F2F")
            
            self.status_label.setText("● 状态: 正在监听")
            self.status_label.setStyleSheet("color: #4CAF50; background-color: transparent; font-weight: bold;")
            
            self.device_combo.setEnabled(False)
            self.decoding_combo.setEnabled(False)
            self.refresh_btn.setEnabled(False)
            self.is_running = True
        else:
            self.start_btn.setText("▶ 启动监听")
            self.update_button_style(self.start_btn, "#4CAF50", "#388E3C")
            
            self.status_label.setText("● 状态: 已停止")
            self.status_label.setStyleSheet("color: #F44336; background-color: transparent;")
            
            self.device_combo.setEnabled(True)
            self.decoding_combo.setEnabled(True)
            self.refresh_btn.setEnabled(True)
            self.is_running = False

    def reset_btn_state(self):
        self.start_btn.setText("▶ 启动监听")
        self.update_button_style(self.start_btn, "#4CAF50", "#388E3C")
        
        self.status_label.setText("● 状态: 已停止")
        self.status_label.setStyleSheet("color: #F44336; background-color: transparent;")
        
        self.device_combo.setEnabled(True)
        self.refresh_btn.setEnabled(True)
        self.is_running = False

    def on_volume_change(self, val):
        self.vol_value_label.setText(f"{val}%")
        self.volume_changed.emit(val)

    def on_toggle_subs(self, checked):
        if checked:
            self.subs_btn.setText("💬 关闭字幕")
            self.update_button_style(self.subs_btn, "#607D8B", "#455A64")
        else:
            self.subs_btn.setText("💬 开启字幕")
            self.update_button_style(self.subs_btn, "#2196F3", "#1976D2")
        self.toggle_subtitle.emit(checked)

    def log_message(self, text, level="info"):
        """向内部控制台输出日志"""
        if level == "error":
            html = f'<span style="color: #f38ba8;">{text}</span>'
        elif level == "warning" or "!!!" in text or "🚨" in text or "💥" in text:
            html = f'<span style="color: #f9e2af; font-weight: bold;">{text}</span>'
        else:
            # 常规日志赋予柔和的颜色
            html = f'<span style="color: #a6adc8;">{text}</span>'
            
        self.log_console.append(html)
        # 滚动到底部
        scrollbar = self.log_console.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())