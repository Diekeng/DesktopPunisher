import os
import threading
import queue
import sys
import sounddevice as sd
import numpy as np
import sherpa_onnx
import glob
import re
import shutil

try:
    # 尝试从上级目录或当前执行目录导入下载模块
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if base_dir not in sys.path:
        sys.path.append(base_dir)
    from download_model import download_and_extract_model
except ImportError:
    download_and_extract_model = None

class ProfanityListener:
    def __init__(self, model_path="model", words_file="words.txt", 
                 callback=None, subtitle_callback=None, log_callback=None,
                 decoding_method="greedy_search"):
        self.model_path = model_path
        self.words_file = words_file
        self.callback = callback
        self.subtitle_callback = subtitle_callback
        self.log_callback = log_callback
        self.decoding_method = decoding_method
        
        self.is_listening = False
        self.thread = None
        
        self.profanity_words = self._load_words()
        self.model_loaded = False
        self.recognizer = None

    def _log(self, msg, level="info"):
        if self.log_callback:
            self.log_callback(msg, level)
        else:
            prefix = "⚠️ " if level == "warning" else "❌ " if level == "error" else ""
            print(f"{prefix}{msg}")

    def _load_words(self):
        words = []
        try:
            with open(self.words_file, 'r', encoding='utf-8') as f:
                for line in f:
                    word = line.strip()
                    if word and not word.startswith("#"):
                        words.append(word.lower())
            self._log(f"已加载 {len(words)} 个触发词。")
        except FileNotFoundError:
            self._log(f"[警告] 未找到识别词库 {self.words_file}。", "warning")
        return words

    def _get_actual_path(self, path):
        if getattr(sys, 'frozen', False):
            base_dir = sys._MEIPASS
        else:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            
        if not os.path.isabs(path):
            return os.path.join(base_dir, path)
        return path

    def _load_model(self):
        if self.model_loaded:
            return
            
        actual_model_path = self._get_actual_path(self.model_path)
        
        # Windows 中文路径临时缓存机制 (彻底规避 ONNX Runtime C++ 层面的路径崩溃)
        has_non_ascii = any(ord(c) >= 128 for c in actual_model_path)
        if sys.platform == 'win32' and has_non_ascii:
            import tempfile
            temp_cache_dir = os.path.join(tempfile.gettempdir(), "punisher_asr_cache")
            self._log(f"检测到中文/非 ASCII 运行路径，正在启用临时缓存加载机制...", "warning")
            
            # 使用同步机制将选定的模型文件拷贝到系统全英文 Temp 目录下
            try:
                os.makedirs(temp_cache_dir, exist_ok=True)
                os.makedirs(os.path.join(temp_cache_dir, "model"), exist_ok=True)
                safe_model_path = os.path.join(temp_cache_dir, "model")
                
                # 如果源模型处于就绪状态，复制文件到缓存目录中（覆盖式更新）
                if os.path.exists(actual_model_path) and os.path.exists(os.path.join(actual_model_path, "tokens.txt")):
                    for ext in ["*.onnx", "tokens.txt"]:
                        for f_path in glob.glob(os.path.join(actual_model_path, ext)):
                            shutil.copy2(f_path, safe_model_path)
                            
                # 狸猫换太子：将需要读取的路径无感切换为空白英文路径
                actual_model_path = safe_model_path
            except Exception as e:
                self._log(f"转移缓存失败: {e}，将尝试以原始路径硬启动。", "warning")
        
        # 检查是否需要下载
        if not os.path.exists(actual_model_path) or not os.path.exists(os.path.join(actual_model_path, "tokens.txt")):
            self._log("未检测到完整的本地 ASR 模型，准备自动下载...", "warning")
            if download_and_extract_model:
                def progress_cb(pct, read_mb, tot_mb):
                    if int(pct) % 10 == 0:
                        self._log(f"⬇️ 下载进度: {pct:.0f}% ({read_mb:.1f}MB / {tot_mb:.1f}MB)")
                success, msg = download_and_extract_model(progress_callback=progress_cb)
                if not success:
                    raise Exception(f"ASR 模型下载失败：{msg}")
                self._log("✅ ASR 模型下载解压完成！")
            else:
                raise Exception("缺失 ASR 模型且无法使用自动下载器，请手动下载放置。")
                
        encoder_files = glob.glob(os.path.join(actual_model_path, "encoder-*.onnx"))
        decoder_files = glob.glob(os.path.join(actual_model_path, "decoder-*.onnx"))
        joiner_files = glob.glob(os.path.join(actual_model_path, "joiner-*.onnx"))
        tokens_file = os.path.join(actual_model_path, "tokens.txt")
        
        if not (encoder_files and decoder_files and joiner_files and os.path.exists(tokens_file)):
            raise Exception("ASR 模型文件不完整（缺少 encoder, decoder, joiner 或 tokens.txt）。")

        self._log("正在加载 ASR 模型到内存...")
        kwargs = {
            "tokens": tokens_file,
            "encoder": encoder_files[0],
            "decoder": decoder_files[0],
            "joiner": joiner_files[0],
            "num_threads": 2,
            "sample_rate": 16000,
            "feature_dim": 80,
            "enable_endpoint_detection": True,
            "rule1_min_trailing_silence": 2.4,
            "rule2_min_trailing_silence": 1.0,
            "rule3_min_utterance_length": 20.0,
            "decoding_method": self.decoding_method,
            "max_active_paths": 4
        }
        
        if self.decoding_method == "modified_beam_search":
            kwargs["hotwords_file"] = self.words_file
            kwargs["hotwords_score"] = 2.5
            
        self.recognizer = sherpa_onnx.OnlineRecognizer.from_transducer(**kwargs)
        self.model_loaded = True
        self._log("ASR 模型加载成功。")

    def start(self, device_id=None):
        if self.is_listening:
            return
            
        try:
            self._load_model()
        except Exception as e:
            self._log(f"加载模型失败: {e}", "error")
            return
            
        self.is_listening = True
        self.thread = threading.Thread(target=self._listen_loop, args=(device_id,), daemon=True)
        self.thread.start()

    def stop(self):
        self.is_listening = False
        if self.thread:
            self.thread.join(timeout=2)

    def _listen_loop(self, device_id):
        q = queue.Queue(maxsize=100)
        
        def safe_callback(indata, frames, time, status):
            if not q.full():
                q.put(indata.copy())
                
        try:
            dev_str = f"ID: {device_id}" if device_id is not None else "默认"
            self._log(f"🎤 连接音频输入 ({dev_str}) ...")
            
            with sd.InputStream(samplerate=16000, blocksize=4000, device=device_id, dtype='float32',
                                   channels=1, callback=safe_callback):
                self._log("✅ 监听引擎已锁定并运行。")
                
                stream = self.recognizer.create_stream()
                text_history_buffer = ""
                last_text = ""
                
                while self.is_listening:
                    try:
                        data = q.get(timeout=0.1)
                        samples = data.flatten()
                        stream.accept_waveform(16000, samples)
                        
                        while self.recognizer.is_ready(stream):
                            self.recognizer.decode_stream(stream)
                            
                        # ---- ASR 模式逻辑 ----
                        current_text = self.recognizer.get_result(stream).strip().replace(" ", "")
                        
                        # 方案3：正则后处理去重 (将连续重复的1到3个字符/词语压缩成单个)
                        if current_text:
                            current_text = re.sub(r'(.{1,3})\1+', r'\1', current_text)

                        if current_text:
                            if current_text != last_text:
                                if self.subtitle_callback:
                                    self.subtitle_callback(current_text, False)
                                if self._check_profanity(current_text):
                                    self.recognizer.reset(stream)
                                    q.queue.clear()
                                    last_text, text_history_buffer = "", ""
                                    continue
                                last_text = current_text
                                
                        if self.recognizer.is_endpoint(stream) or len(current_text) >= 20:
                            if current_text:
                                if self.subtitle_callback:
                                    self.subtitle_callback(current_text, True)
                                text_history_buffer += current_text
                                if self._check_profanity(text_history_buffer):
                                    self.recognizer.reset(stream)
                                    q.queue.clear()
                                    last_text, text_history_buffer = "", ""
                                    continue
                                    
                                if len(text_history_buffer) > 30:
                                    text_history_buffer = text_history_buffer[-15:]
                                else:
                                    text_history_buffer = ""
                            self.recognizer.reset(stream)
                            last_text = ""

                    except queue.Empty:
                        continue
                        
        except Exception as e:
            self._log(f"监听器异常: {e}", "error")
        finally:
            self._log("🛑 麦克风已释放。")

    def _check_profanity(self, text):
        if not text:
            return False
        clean_text = text.lower()
        for word in self.profanity_words:
            if word in clean_text:
                self._log(f"💥 [ASR 触发] 脏话: '{word}' (原文: {clean_text})", "warning")
                if self.callback:
                    self.callback(word, text)
                return True
        return False

# 测试代码
if __name__ == "__main__":
    def my_callback(kw, txt): print(f"-> CALLBACK: {kw}")
    listener = ProfanityListener(callback=my_callback)
    try:
        listener.start()
        input("Enter 退出...\n")
    finally:
        listener.stop()
