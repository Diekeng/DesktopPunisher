import os
import sys
import subprocess
import time
import ctypes
import keyboard
import json
from PyQt6.QtCore import QTimer, QObject, pyqtSignal, Qt, QThread
from PyQt6.QtWidgets import QApplication, QMessageBox
from download_model import download_from_source, is_model_ready
import threading

class SignalBridge(QObject):
    # 定义一个信号，用于跨线程通信触发惩罚
    trigger_signal = pyqtSignal()
    # 跨线程更新字幕 (内容, 是否最终结果)
    update_subtitle_signal = pyqtSignal(str, bool)
    # 下载进度信号 (百分比, 已读MB, 总MB)
    download_progress = pyqtSignal(float, float, float)
    # 下载完成信号 (是否成功, 消息)
    download_finished = pyqtSignal(bool, str)

class ModelDownloadThread(QThread):
    def __init__(self, bridge, app_path, source_key):
        super().__init__()
        self.bridge = bridge
        self.app_path = app_path
        self.source_key = source_key
        self.cancel_event = threading.Event()

    def run(self):
        def progress_cb(percent, read_sofar_mb, total_mb):
            self.bridge.download_progress.emit(percent, read_sofar_mb, total_mb)
        
        success, msg = download_from_source(
            source_key=self.source_key,
            progress_callback=progress_cb, 
            base_dir=self.app_path,
            cancel_event=self.cancel_event
        )
        self.bridge.download_finished.emit(success, msg)

    def cancel(self):
        self.cancel_event.set()

# 修正打包后无法找到同一目录下的 src 模块的问题
if getattr(sys, 'frozen', False):
    # 打包运行时的执行目录
    application_path = os.path.dirname(sys.executable)
    sys.path.insert(0, application_path)
else:
    # 源码运行时的执行目录
    application_path = os.path.dirname(os.path.abspath(__file__))

from src.listener import ProfanityListener
from src.punisher import Punisher, is_admin
from src.gui import ControlPanel, StreamToLogger
from src.subtitle import SubtitleOverlay

class ProfanityApp:
    def __init__(self):
        self.running = True
        
        # 确保基础目录存在 (针对打包后的环境)
        self.memes_dir = os.path.join(application_path, "memes")
        self.sounds_dir = os.path.join(application_path, "sounds")
        self.model_dir = os.path.join(application_path, "model")
        self.words_path = os.path.join(application_path, "words.txt")
        self.config_path = os.path.join(application_path, "config.json")
        
        self.config = {
            "volume": 50,
            "device_index": 0,
            "subtitles_enabled": False,
            "subtitle_x": -1,
            "subtitle_y": -1,
            "decoding_method": "greedy_search"
        }
        self.load_config()
        
        os.makedirs(self.memes_dir, exist_ok=True)
        os.makedirs(self.sounds_dir, exist_ok=True)
        
        if not os.path.exists(self.words_path):
            with open(self.words_path, "w", encoding="utf-8") as f:
                f.write("# 在此添加触发词，每行一个\n卧槽\nfuck\n")
        
        # 验证模型是否存在 (如果不存在，后续在 run 中触发自动下载)
        self.model_ready = is_model_ready(application_path)
        self.download_thread = None
            
        print("🔧 初始化核心组件...")
        # ==========================================
        # 1. 初始化惩罚器 (需要在 Qt 主线程中保持引用)
        # ==========================================
        self.qt_app = QApplication.instance() or QApplication(sys.argv)
        self.punisher = Punisher() 
        # 重写 Punisher 内部路径至外层
        self.punisher.memes_dir = self.memes_dir
        self.punisher.sounds_dir = self.sounds_dir
        self.punisher.set_volume(self.config["volume"])
        
        # ==========================================
        # 2. 初始化 GUI 主界面
        # ==========================================
        self.gui = ControlPanel()
        
        # 恢复 GUI 状态
        self.gui.vol_slider.setValue(self.config["volume"])
        if self.config["device_index"] < self.gui.device_combo.count():
            self.gui.device_combo.setCurrentIndex(self.config["device_index"])
            
        # 恢复解码选项 UI
        idx = self.gui.decoding_combo.findData(self.config["decoding_method"])
        if idx >= 0:
            self.gui.decoding_combo.setCurrentIndex(idx)
        
        # ==========================================
        # 3. 初始化监听器与字幕层
        # ==========================================
        self.subtitle_overlay = SubtitleOverlay()
        self.subtitle_overlay.closed_signal.connect(self.on_subtitle_closed_by_x)
        self.subtitle_overlay.moved_signal.connect(self.on_subtitle_moved)
        
        # 恢复分身坐标
        if self.config["subtitle_x"] != -1 and self.config["subtitle_y"] != -1:
            self.subtitle_overlay.move(self.config["subtitle_x"], self.config["subtitle_y"])
            self.subtitle_overlay._first_show = False # 跳过自动居中
        
        if self.model_ready:
            self.listener = ProfanityListener(
                model_path=self.model_dir, 
                words_file=self.words_path, 
                callback=self.on_profanity_detected,
                subtitle_callback=self.on_listener_text,
                decoding_method=self.config.get("decoding_method", "greedy_search")
            )
        else:
            self.listener = None
        
        # 设置安全退出快捷键：Ctrl + Shift + Q
        keyboard.add_hotkey('ctrl+shift+q', self.quit_app)
        
        # 建立跨线程信号桥接 (用于后台脏话检测 -> 主线程处理)
        self.bridge = SignalBridge()
        self.bridge.trigger_signal.connect(self.punisher.trigger, Qt.ConnectionType.QueuedConnection)
        self.bridge.update_subtitle_signal.connect(self.subtitle_overlay.set_text, Qt.ConnectionType.QueuedConnection)
        self.bridge.download_progress.connect(self.on_download_progress)
        self.bridge.download_finished.connect(self.on_download_finished)
        
        # 建立 GUI 与后台逻辑的信号桥接
        self.gui.start_engine.connect(self.start_listener)
        self.gui.stop_engine.connect(self.stop_listener)
        self.gui.volume_changed.connect(self.punisher.set_volume)
        self.gui.volume_changed.connect(self.on_volume_changed_save)
        self.gui.toggle_subtitle.connect(self.toggle_subtitle_overlay)
        self.gui.device_combo.currentIndexChanged.connect(self.on_device_changed_save)
        self.gui.decoding_changed.connect(self.on_decoding_changed_save)
        
        self.gui.download_requested.connect(self.start_download)
        self.gui.download_cancel_requested.connect(self.cancel_download)
        
        # 重定向终端输出到 GUI
        self.stdout_redirector = StreamToLogger()
        self.stdout_redirector.new_text.connect(self.gui.log_message)
        sys.stdout = self.stdout_redirector
        sys.stderr = self.stdout_redirector

    def load_config(self):
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.config.update(data)
            except Exception as e:
                print(f"读取配合文件失败: {e}")

    def save_config(self):
        try:
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(self.config, f, indent=4)
        except Exception:
            pass

    def on_volume_changed_save(self, val):
        self.config["volume"] = val
        self.save_config()
        
    def on_device_changed_save(self, idx):
        self.config["device_index"] = idx
        self.save_config()
        
    def on_decoding_changed_save(self, method):
        self.config["decoding_method"] = method
        self.save_config()
        # 如果监听器尚未启动且已就绪，可以在这里静默更新实例，或者提示用户重启监听器生效
        if self.listener and not self.gui.is_running:
            self.listener.decoding_method = method

    def on_subtitle_moved(self, x, y):
        self.config["subtitle_x"] = x
        self.config["subtitle_y"] = y
        self.save_config()

    def on_profanity_detected(self, keyword, full_text):
        """检测到藏话直接硬控，还我们一个清朗的网络环境！"""
        print(f"\n🚨 识别到关键词: '{keyword}'")
        print(f"   原文: {full_text.replace(' ', '')}")
        print("   >>> 妈妈生的！")
        
        # 安全地向主线程发射信号，以触发 GUI 更新和音效
        self.bridge.trigger_signal.emit()

    def on_listener_text(self, text, is_final):
        # 抛给字幕UI显示
        self.bridge.update_subtitle_signal.emit(text, is_final)

    def toggle_subtitle_overlay(self, show):
        self.config["subtitles_enabled"] = show
        self.save_config()
        if show:
            self.subtitle_overlay.show()
        else:
            self.subtitle_overlay.hide()
            
    def on_subtitle_closed_by_x(self):
        # 从X关闭时，同步取消主界面按钮的选中状态
        self.gui.subs_btn.setChecked(False)
        self.gui.on_toggle_subs(False)

    def start_listener(self, device_id):
        if not self.model_ready or not self.listener:
            reply = QMessageBox.question(
                self.gui, 
                "模型未就绪", 
                "语音模型未配置完整。模型解压后约需 487.6MB 空间，是否立即下载？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                self.start_download(self.gui.mirror_combo.currentData())
            return
            
        # 转换-1为None，即默认设备
        dev = None if device_id == -1 else device_id
        if self.listener.start(device_id=dev) is not False: # 假设有返回值或不会失败
            self.gui.set_engine_state(True)
        
    def stop_listener(self):
        if self.listener:
            self.listener.stop()
        self.gui.set_engine_state(False)

    def start_download(self, source_key):
        if self.download_thread and self.download_thread.isRunning():
            return
            
        if not source_key:
            source_key = self.gui.mirror_combo.currentData()
            
        self.gui.set_download_state('downloading')
        self.gui.log_message(f"准备从所选镜像源 ({source_key}) 下载模型...", "warning")
        
        self.download_thread = ModelDownloadThread(self.bridge, application_path, source_key)
        self.download_thread.start()

    def cancel_download(self):
        if self.download_thread and self.download_thread.isRunning():
            self.gui.log_message("🚫 用户请求取消下载，正在终止...", "warning")
            self.download_thread.cancel()
            self.download_thread.wait(2000) # 简单同步等待
        self.gui.set_download_state('ready')

    def on_download_progress(self, percent, read_mb, total_mb):
        self.gui.set_download_state('downloading', percent)
        if not hasattr(self, '_last_print_pct') or percent - getattr(self, '_last_print_pct', 0) >= 10:
            print(f"📥 正在下载... {percent:5.1f}% | {read_mb:.1f} MB / {total_mb:.1f} MB")
            self._last_print_pct = percent

    def on_download_finished(self, success, msg):
        self.gui.set_download_state('ready' if not success else 'finished')
        
        if success:
            print(f"✅ 模型下载成功: {msg}")
            self.model_ready = True
            
            # 重新初始化监听器
            self.listener = ProfanityListener(
                model_path=self.model_dir, 
                words_file=self.words_path, 
                callback=self.on_profanity_detected,
                subtitle_callback=self.on_listener_text,
                decoding_method=self.config.get("decoding_method", "greedy_search")
            )
            self.gui.start_btn.setEnabled(True)
            self.gui.status_label.setText("状态: 模型已就绪")
            self.gui.log_message("🚀 语音引擎初始化完成，您可以开始监听了。")
            QMessageBox.information(self.gui, "下载完成", "模型下载并解压成功！现在可以启动监听了。")
        else:
            if "取消" in msg:
                print("🚫 下载已取消。")
            else:
                print(f"❌ 模型下载失败: {msg}")
                QMessageBox.critical(self.gui, "下载失败", f"模型下载失败:\n{msg}\n\n您可以尝试切换其他镜像源。")

    def print_banner(self):
        print("==================================================")
        print("说鸡不说吧，文明你我他！藏话达咩🙅‍♀️ ")
        print("状态: ✅ 麦克风监听")
        
        if is_admin():
            print("权限: ✅ 管理员权限已获取 )")
        else:
            print("权限: ❌ 未获取管理员权限 (关闭，右键软件->以管理员身份运行)")
            
        if self.listener:
            print(f"配置文件: 已挂载 {len(self.listener.profanity_words)} 个触发词")
        else:
            print("配置文件: 等待模型下载完毕...")
        print("\n[使用注意]")
        print(" - 惩罚生效期间，键盘和鼠标将失效。")
        print("\n[安全退出]")
        print(" -> 按下快捷键:  Ctrl + Shift + Q 立即关闭程序。")
        print("==================================================")
        print("\n等待启动监听...")

    def run(self):
        try:
            self.gui.show()
            
            if not self.model_ready:
                self.gui.set_download_state('ready')
                reply = QMessageBox.question(
                    self.gui, 
                    "模型未就绪", 
                    "未检测到语音模型。模型解压后约需 487.6MB 空间，是否立即通过网络下载？\n如果已有模型文件，请手动解压至 model 文件夹。",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                )
                if reply == QMessageBox.StandardButton.Yes:
                    self.start_download(self.gui.mirror_combo.currentData())
            else:
                self.gui.set_download_state('finished')
            
            self.print_banner()
            
            # 使用 PyQt 的主循环接管应用生命周期
            self.qt_app.exec()
            
        except Exception as e:
            print(f"运行时发生错误: {e}")
        finally:
            self.cleanup()

    def quit_app(self):
        print("\n🛑 接收到退出指令，正在安全关闭")
        self.running = False
        self.cleanup()
        # 由于我们不在主线程中调用退出，安全起见使用 QTimer 回调
        QTimer.singleShot(0, self.qt_app.quit)
        
    def cleanup(self):
        # 确保安全恢复输入，防止程序崩溃导致用户永远被锁死
        self.punisher.block_input(False)
        if self.listener:
            self.listener.stop()
        if self.subtitle_overlay:
            self.subtitle_overlay.close()
        
        # 恢复 stdout 防止退出时崩溃
        sys.stdout = sys.__stdout__
        sys.stderr = sys.__stderr__
        print("✅ 资源已完全释放。程序退出。")

# 用于单例检测的 Windows API 长量
ERROR_ALREADY_EXISTS = 183
mutex_name = "Local\\DesktopPunisher_SingleInstanceMutex"

def check_single_instance():
    """使用互斥量检测程序是否已经在运行"""
    mutex = ctypes.windll.kernel32.CreateMutexW(None, False, mutex_name)
    last_error = ctypes.windll.kernel32.GetLastError()
    
    if last_error == ERROR_ALREADY_EXISTS:
        return False, mutex
    return True, mutex

def main():
    # 强制单开检测
    is_first_instance, mutex = check_single_instance()
    
    # 必须先创建 QApplication 才能使用 QMessageBox
    # 注意，我们需要捕获这个单例并在 main 后一直持有以保持它生命周期
    dummy_app = QApplication.instance() or QApplication(sys.argv)
    
    if not is_first_instance:
        QMessageBox.warning(
            None, 
            "禁止双开", 
            "工具已经在后台运行中！\n请不要重复打开程序。\n(如果找不到原窗口，请去任务管理器中关闭它)",
            QMessageBox.StandardButton.Ok
        )
        sys.exit(0)
        
    app = ProfanityApp()
    app.run()
    
    # 防止 Python 垃圾回收销毁 mutex
    del mutex

if __name__ == "__main__":
    main()
