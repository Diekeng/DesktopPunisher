import os
import urllib.request
import sys
import shutil
import time
import threading

# ==========================
# 可用下载镜像源列表
# ==========================
MIRROR_SOURCES = [
    {
        "key": "modelscope",
        "name": "ModelScope 直连 (首选)",
        "type": "url",
        "url": "https://www.modelscope.cn/models/xiangpisiji/sherpa-onnx-streaming-zipformer-bilingual-zh-en-2023-02-20/resolve/master/sherpa-onnx-streaming-zipformer-bilingual-zh-en-2023-02-20.tar.bz2"
    },
    {
        "key": "huggingface",
        "name": "Hugging Face 镜像直连",
        "type": "url",
        "url": "https://hf-mirror.com/Throstle/sherpa-onnx-streaming-zipformer-bilingual-zh-en-2023-02-20/resolve/main/sherpa-onnx-streaming-zipformer-bilingual-zh-en-2023-02-20.tar.bz2?download=true"
    },
    {
        "key": "ghfast",
        "name": "GitHub 镜像加速 1 (ghfast.top)",
        "type": "url",
        "url": "https://ghfast.top/https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-streaming-zipformer-bilingual-zh-en-2023-02-20.tar.bz2"
    },
    {
        "key": "ghproxy",
        "name": "GitHub 镜像加速 2 (ghproxy.com)",
        "type": "url",
        "url": "https://mirror.ghproxy.com/https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-streaming-zipformer-bilingual-zh-en-2023-02-20.tar.bz2"
    },
    {
        "key": "github",
        "name": "GitHub 官方直连 (较慢)",
        "type": "url",
        "url": "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-streaming-zipformer-bilingual-zh-en-2023-02-20.tar.bz2"
    },
]

class DownloadCancelledError(Exception):
    """用户主动取消下载时抛出"""
    pass

def _get_base_dir():
    """获取程序运行的基础目录"""
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.getcwd()

def is_model_ready(base_dir=None):
    """检查模型是否已经存在且完整"""
    if base_dir is None:
        base_dir = _get_base_dir()
    extract_dir = os.path.join(base_dir, "model")
    return os.path.exists(extract_dir) and os.path.exists(os.path.join(extract_dir, "tokens.txt"))

def _download_url_source(url, source_name, base_dir, progress_callback=None, cancel_event=None):
    """
    从指定 URL 下载 tar.bz2 模型并解压到 base_dir/model
    支持通过 cancel_event 随时取消
    """
    tar_path = os.path.join(base_dir, "sherpa-onnx-model.tar.bz2")
    extract_dir = os.path.join(base_dir, "model")
    temp_extract_dir = os.path.join(base_dir, "model_temp_ext")

    try:
        # 在下载前检查磁盘空间 (要求至少 600MB)
        total, used, free = shutil.disk_usage(base_dir)
        if free < 600 * 1024 * 1024:
            raise Exception(f"磁盘空间不足！您所在的磁盘仅剩 {free/(1024*1024):.1f}MB，但模型下载和解压至少需要 600MB 的可用空间。")

        print(f"\n🚀 正在从 {source_name} 下载模型...")
        start_time = time.time()
        
        # 使用流式下载方式替代 urlretrieve，防止某些情况下的缓存耗尽
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        
        with urllib.request.urlopen(req, timeout=15) as response, open(tar_path, 'wb') as out_file:
            totalsize = int(response.info().get("Content-Length", 0))
            readsofar = 0
            blocksize = 8192
            
            while True:
                if cancel_event and cancel_event.is_set():
                    raise DownloadCancelledError("用户取消了下载")
                    
                buffer = response.read(blocksize)
                if not buffer:
                    break
                out_file.write(buffer)
                readsofar += len(buffer)
                
                if totalsize > 0 and progress_callback:
                    percent = readsofar * 100 / totalsize
                    # 降低回调频率避免卡顿
                    progress_callback(percent, read_sofar_mb=readsofar / (1024*1024), total_mb=totalsize / (1024*1024))

        if cancel_event and cancel_event.is_set():
            raise DownloadCancelledError("用户取消了下载")

        if progress_callback:
            progress_callback(100, 0, 0)

        # 解压
        print("\n📦 下载完成！正在解压并整理模型文件，请稍候...")
        if os.path.exists(temp_extract_dir):
            shutil.rmtree(temp_extract_dir)

        os.makedirs(temp_extract_dir, exist_ok=True)
        import tarfile
        with tarfile.open(tar_path, 'r:bz2') as tar_ref:
            # 安全校验
            for member in tar_ref.getmembers():
                member_path = os.path.join(temp_extract_dir, member.name)
                abs_dir = os.path.abspath(temp_extract_dir)
                abs_target = os.path.abspath(member_path)
                if not abs_target.startswith(abs_dir):
                    raise Exception("Attempted Path Traversal in Tar File")
            tar_ref.extractall(temp_extract_dir)

        if cancel_event and cancel_event.is_set():
            raise DownloadCancelledError("用户取消了下载")

        # 寻找真正的模型文件夹
        actual_model_path = None
        for root, dirs, files in os.walk(temp_extract_dir):
            if "tokens.txt" in files:
                actual_model_path = root
                break

        if actual_model_path:
            if os.path.exists(extract_dir):
                shutil.rmtree(extract_dir)
            shutil.move(actual_model_path, extract_dir)

            # 清理
            if os.path.exists(temp_extract_dir):
                shutil.rmtree(temp_extract_dir)
            if os.path.exists(tar_path):
                os.remove(tar_path)

            return True, f"模型通过 {source_name} 下载并解压成功"
        else:
            raise Exception("无法在解压文件中找到有效的模型结构")

    except DownloadCancelledError:
        _cleanup_temp(tar_path, temp_extract_dir)
        raise
    except Exception as e:
        _cleanup_temp(tar_path, temp_extract_dir)
        raise

    # modelscope SDK function removed

    # HF hub code removed

def _cleanup_temp(tar_path, temp_dir):
    """清理临时文件"""
    if tar_path and os.path.exists(tar_path):
        try: os.remove(tar_path)
        except: pass
    if temp_dir and os.path.exists(temp_dir):
        try: shutil.rmtree(temp_dir)
        except: pass

def download_from_source(source_key, progress_callback=None, base_dir=None, cancel_event=None):
    """
    从指定的源下载模型。
    
    Args:
        source_key: 镜像源的 key (如 "ghfast", "modelscope", "github")
        progress_callback: 进度回调 (percent, read_mb, total_mb)
        base_dir: 模型存放的基础目录
        cancel_event: threading.Event，设置后取消下载
    
    Returns:
        (success: bool, message: str)
    """
    if base_dir is None:
        base_dir = _get_base_dir()

    # 如果模型已存在
    if is_model_ready(base_dir):
        return True, "模型已存在"

    # 查找对应的源
    source = None
    for s in MIRROR_SOURCES:
        if s["key"] == source_key:
            source = s
            break

    if not source:
        return False, f"未知的下载源: {source_key}"

    try:
        if source["type"] == "url":
            return _download_url_source(
                url=source["url"],
                source_name=source["name"],
                base_dir=base_dir,
                progress_callback=progress_callback,
                cancel_event=cancel_event
            )
        else:
            return False, f"不支持的源类型: {source['type']}"
    except DownloadCancelledError:
        return False, "下载已被用户取消"
    except Exception as e:
        return False, f"{source['name']} 下载失败: {e}"

# 保留原有的自动容灾下载函数
def download_and_extract_model(progress_callback=None, base_dir=None, cancel_event=None):
    """
    自动按优先级尝试所有源下载模型（容灾模式）
    """
    if base_dir is None:
        base_dir = _get_base_dir()

    if is_model_ready(base_dir):
        return True, "模型已存在"

    for source in MIRROR_SOURCES:
        if cancel_event and cancel_event.is_set():
            return False, "下载已被用户取消"
        
        success, msg = download_from_source(
            source["key"], progress_callback, base_dir, cancel_event
        )
        if success:
            return True, msg
        else:
            print(f"⚠️ {msg}")
            continue

    return False, "尝试了所有途径均无法下载模型，请检查互联网连通性。"


if __name__ == "__main__":
    def simple_cb(p, read_sofar_mb, total_mb):
        print(f"\r进度: {p:.1f}% ({read_sofar_mb:.1f}MB / {total_mb:.1f}MB)", end="")

    success, msg = download_and_extract_model(simple_cb)
    print(f"\n结果: {msg}")
