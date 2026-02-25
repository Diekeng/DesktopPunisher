import os
import sys
import random
import ctypes
import math
import wave
import struct
from PyQt6.QtWidgets import QApplication, QWidget, QLabel
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QPixmap, QPainter, QColor, QImage
import pygame

def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

class PunishmentWindow(QWidget):
    def __init__(self, meme_path):
        super().__init__()
        # 基础窗口属性：无边框、置顶、不在任务栏显示、穿透鼠标（如果有的话）
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint | 
            Qt.WindowType.WindowStaysOnTopHint | 
            Qt.WindowType.Tool |
            Qt.WindowType.WindowTransparentForInput
        )
        
        # 核心修改：捕获全屏幕截图并转换为黑白灰度图作为静止背景
        screen = QApplication.primaryScreen()
        screen_pixmap = screen.grabWindow(0)
        image = screen_pixmap.toImage()
        gray_image = image.convertToFormat(QImage.Format.Format_Grayscale8)
        self.bg_pixmap = QPixmap.fromImage(gray_image)
        
        self.meme_label = QLabel(self)
        if meme_path and os.path.exists(meme_path):
            pixmap = QPixmap(meme_path)
            # 缩放过大的图片
            screen = QApplication.primaryScreen().geometry()
            max_w, max_h = screen.width() // 2, screen.height() // 2
            if pixmap.width() > max_w or pixmap.height() > max_h:
                pixmap = pixmap.scaled(max_w, max_h, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            self.meme_label.setPixmap(pixmap)
            self.meme_label.adjustSize()
        else:
            self.meme_label.setText("⚠ 未找到素材\n请在 memes 和 sounds 文件夹中放入文件")
            self.meme_label.setStyleSheet("color: white; font-size: 36px; font-weight: bold; background-color: transparent;")
            self.meme_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.meme_label.adjustSize()
            
    def showEvent(self, event):
        super().showEvent(event)
        # 图片横向居中屏幕，纵向位于屏幕 1/3 靠下的位置
        screen_rect = self.screen().geometry()
        x = (screen_rect.width() - self.meme_label.width()) // 2
        y = int(screen_rect.height() * (2/3)) - (self.meme_label.height() // 2)
        self.meme_label.move(x, y)

    def paintEvent(self, event):
        # 绘制真正的黑白全屏截图背景（定格动画效果）
        painter = QPainter(self)
        painter.drawPixmap(0, 0, self.bg_pixmap)
        
        # 叠加一层极淡的黑色半透明遮罩，让视线焦点集中在中间彩色的梗图上
        painter.fillRect(self.rect(), QColor(0, 0, 0, 80))

class Punisher:
    def __init__(self):
        self.base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.memes_dir = os.path.join(self.base_dir, "memes")
        self.sounds_dir = os.path.join(self.base_dir, "sounds")
        
        os.makedirs(self.memes_dir, exist_ok=True)
        os.makedirs(self.sounds_dir, exist_ok=True)
        
        # 初始化 pygame 音频模块
        pygame.mixer.init()
        
        # 确保 QApplication 单例存在 (PyQt6界面必需)
        self.app = QApplication.instance()
        if not self.app:
            self.app = QApplication(sys.argv)
            
        self.window = None
        self._admin_warned = False
        self.testing_mode = False
        self.volume = 0.5  # 默认 50% 音量

    def block_input(self, block):
        """调用 Windows 原生 API 禁用或恢复物理键鼠"""
        if not is_admin():
            if block and not self._admin_warned:
                print("⚠ [警告] 程序当前未以【管理员身份】运行！")
                print("   BlockInput() 无法生效，测试时键鼠不会被锁定。")
                print("   正式使用时请右键->以管理员身份运行。")
                self._admin_warned = True
            return

        try:
            # BlockInput: True = 禁用, False = 恢复
            ctypes.windll.user32.BlockInput(block)
            if block:
                print("🔒 键鼠控制已【硬件级禁用】。")
            else:
                print("🔓 键鼠控制已【恢复】。")
        except Exception as e:
            print(f"键鼠控制操作失败: {e}")

    def set_volume(self, val):
        """设置音量 (0-100)"""
        self.volume = max(0.0, min(1.0, val / 100.0))

    def trigger(self):
        """触发单次惩罚"""
        # 1. 抽取素材
        memes = [f for f in os.listdir(self.memes_dir) if f.lower().endswith(('.png', '.jpg', '.jpeg', '.gif'))]
        sounds = [f for f in os.listdir(self.sounds_dir) if f.lower().endswith(('.mp3', '.wav', '.ogg'))]
        
        meme_path = os.path.join(self.memes_dir, random.choice(memes)) if memes else None
        sound_path = os.path.join(self.sounds_dir, random.choice(sounds)) if sounds else None

        # 默认惩罚时间 3 秒
        duration_ms = 3000
        sound_obj = None
        
        if sound_path:
            try:
                sound_obj = pygame.mixer.Sound(sound_path)
                # 获取准确的音频时长 (浮点数转毫秒)
                duration_ms = int(sound_obj.get_length() * 1000)
            except Exception as e:
                print(f"音频加载失败: {e}，将使用默认 3 秒时间")

        print(f"🔥 触发惩罚动作！预计持续时间: {duration_ms} 毫秒")

        # 2. 播放音效
        if sound_obj:
            sound_obj.set_volume(self.volume)
            sound_obj.play()

        # 3. 拦截输入
        self.block_input(True)

        # 4. 显示UI滤镜由于需要覆盖全屏，必须保持置顶
        if self.window is not None:
            self.window.close()
        self.window = PunishmentWindow(meme_path)
        self.window.showFullScreen()

        # 5. 设定定时器解除惩罚（与音频时长完全同步）
        QTimer.singleShot(duration_ms, self.end_punishment)

    def end_punishment(self):
        """结束惩罚，恢复一切"""
        # 恢复输入
        self.block_input(False)
        
        # 关闭滤镜和图片窗口
        if self.window:
            self.window.close()
            self.window = None
            
        print("✅ 惩罚结束，一切恢复正常。")
        
        # 如果是单独代码测试模式，结束整个应用退出维持进程
        if getattr(self, "testing_mode", False):
            print("测试模式执行完毕，正常退出程序...")
            self.app.quit()

# 仅供测试时自动生成蜂鸣音
def setup_test_environment():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sounds_dir = os.path.join(base_dir, "sounds")
    test_wav = os.path.join(sounds_dir, "test_beep.wav")
    
    # 为了直观测试体验，如果里面没声音文件，我们生成一个简单的
    if not os.path.exists(test_wav) and not any(f.endswith('.wav') or f.endswith('.mp3') for f in os.listdir(sounds_dir)):
        try:
            with wave.open(test_wav, "w") as f:
                f.setnchannels(1)
                f.setsampwidth(2)
                f.setframerate(44100)
                # 生成 2 秒的刺耳警告音
                duration = 2
                for i in range(44100 * duration):
                    value = 15000 if math.sin(2.0 * math.pi * 800 * (i / 44100.0)) > 0 else -15000
                    data = struct.pack('<h', int(value))
                    f.writeframesraw(data)
            print(f"已在 sounds 目录下生成测试音效: {test_wav}")
        except Exception as e:
            print(f"生成测试音效失败: {e}")

if __name__ == "__main__":
    setup_test_environment()
    
    punisher = Punisher()
    punisher.testing_mode = True
    
    print("--------------------------------------------------")
    print("【惩罚机制独立测试】")
    print("程序将在 2 秒后触发惩罚效果...")
    print("--------------------------------------------------")
    
    # 延迟触发
    QTimer.singleShot(2000, punisher.trigger)
    
    # 启动 Qt 事件循环，维持 UI
    sys.exit(punisher.app.exec())
