# Desktop Punisher (脏话达咩🙅‍♀️)

[![Python](https://img.shields.io/badge/Python-3.14+-blue.svg)](https://www.python.org/)
[![PyQt6](https://img.shields.io/badge/UI-PyQt6-orange.svg)](https://www.riverbankcomputing.com/software/pyqt/)
[![Sherpa-Onnx](https://img.shields.io/badge/Speech-Sherpa_Onnx-green.svg)](https://k2-fsa.github.io/sherpa/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

<p align="center">
  <img src="icon.png" width="160" height="160" alt="Logo">
</p>

**Desktop Punisher** 是一款基于 AI 语音识别的“硬核”文明用语监督工具。它会实时监听您的麦克风，一旦捕捉到预设的违禁词（脏话、口癖等），便会立即启动“整蛊模式”：**全屏 grayscale 锁定**、**强行展示鬼畜表情包**、**播放震撼音效**，并**短时间内锁死键盘鼠标**。

> [!IMPORTANT]
> 本工具的输入锁定功能需要 **管理员权限** 运行才能在所有窗口（包含全屏游戏）中生效。

---

## 📺 视频教程与下载地址

- **使用教程 / 下载地址**: [Bilibili 视频链接](https://www.bilibili.com/video/BV19CfbBQEzs/)

### 📦 软件下载 (包含/不包含模型版本)

- **百度网盘 (含模型)**: [点击跳转](https://pan.baidu.com/s/11R9NFNGokN3M6qIXg34jTw?pwd=2dv4) (提取码: `2dv4`)
- **夸克网盘 (含模型)**: [点击跳转](https://pan.quark.cn/s/17c9c3389eb8)
- **蓝奏云 (无模型)**: [点击跳转](https://wwaol.lanzouw.com/b0j1a2cmh) (密码: `2bah`)
- **123网盘 (无模型)**: [点击跳转](https://www.123865.com/s/vVY5jv-gYjm3?pwd=C9Gn#) (提取码: `C9Gn`)

> [!WARNING]
> **路径避坑提示**: 如果下载解压后的软件路径中包含 **中文文件夹**，可能会导致模型加载失败或崩溃。**强烈建议将文件夹重命名为纯英文/数字路径**（例如：`D:\Tools\DesktopPunisher`）。


---

## ✨ 核心特性

- 🎤 **离线高效双语识别**：采用 [Sherpa-Onnx](https://k2-fsa.github.io/sherpa/) 流式语音引擎。支持中英双语混合识别，极速响应，保护隐私，免去配置 API Key 的烦恼。
- 📺 **实时字幕悬浮窗**：内置透明可拖拽的字幕条，实时反馈识别内容，绿色代表确认，灰色下划线代表正在拼凑。
- ⚡ **硬核惩罚机制**：
  - 屏幕瞬间变灰（Grayscale），视觉冲击力强。
  - 随机弹出 `memes` 目录下的表情包。
  - 自动播放 `sounds` 目录下的音效。
  - **BlockInput**：短时间内禁用鼠标键盘，防止您继续“输出”。
- 🎛️ **现代感 Pro UI**：
  - **双面板设计**：左侧为控制卡片，右侧为深色模式日志台。
  - **卡片式布局**：基于现代 UI 审美优化的圆角卡片，交互更丝滑。
  - **个性化 Logo**：主界面展示大尺寸品牌标识。
- 💾 **自动持久化**：音量、麦克风设备选择、字幕位置等设置均会自动保存。
- 🛡️ **安全后门**：按下 `Ctrl + Shift + Q` 即可紧急退出程序，防止意外锁死。

---

## 📂 语音模型说明 (Sherpa-Onnx Model)

本软件支持**多源自动下载**。启动时会自动检测模型，如果缺失，将依次尝试官方源及国内镜像源（HuggingFace 镜像）下载约 14MB 的轻量级中英双语流式模型 (`sherpa-onnx-streaming-zipformer-bilingual-zh-en-2023-02-20`)。

### 🆘 如果自动下载失败（由于网络原因卡住或报错）

本程序配置了多个国内加速源，但如果您依然遇到总是卡在 100% 或下载报错的问题，您可以尝试**手动安装**模型。

#### 方法一：使用镜像直连下载（最推荐，速度快）
点击以下任意一个镜像源直接下载模型压缩包：
- [ModelScope 直连 (首选)](https://www.modelscope.cn/models/xiangpisiji/sherpa-onnx-streaming-zipformer-bilingual-zh-en-2023-02-20/resolve/master/sherpa-onnx-streaming-zipformer-bilingual-zh-en-2023-02-20.tar.bz2)
- [Hugging Face 镜像直连](https://hf-mirror.com/Throstle/sherpa-onnx-streaming-zipformer-bilingual-zh-en-2023-02-20/resolve/main/sherpa-onnx-streaming-zipformer-bilingual-zh-en-2023-02-20.tar.bz2?download=true)
- [GitHub 镜像加速 1 (ghfast.top)](https://ghfast.top/https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-streaming-zipformer-bilingual-zh-en-2023-02-20.tar.bz2)
- [GitHub 镜像加速 2 (ghproxy.com)](https://mirror.ghproxy.com/https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-streaming-zipformer-bilingual-zh-en-2023-02-20.tar.bz2)
- [GitHub 官方直连 (极慢)](https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-streaming-zipformer-bilingual-zh-en-2023-02-20.tar.bz2)

#### 📦 完成目录配置：

1. 解压你下载得到的 `.tar.bz2` 文件（或者如果是魔搭拉取的文件夹）。
2. 将核心的文件夹重命名为 `model`。
3. 将整个 `model` 文件夹移动到本项目的根目录（即与 `main.py` 或 `DesktopPunisher.exe` 同一级）。
4. **验证路径**：最终目录应类似于 `./model/tokens.txt` 和 `./model/encoder-epoch-99-avg-1.onnx`。

---

## 🚀 快速开始

### 1. 准备环境
确保您的系统已安装 Python 3.10+。

```bash
pip install -r requirements.txt
```

### 2. 运行程序
由于涉及全局输入控制，推荐使用管理员身份运行：

```bash
python main.py
```

### 3. 构建发布 (Windows)
我们提供了一键打包脚本 `build.bat`，它会自动处理资源拷贝、图标转换及打包逻辑。

```bash
.\build.bat
```
执行后，产物位于 `dist\DesktopPunisher` 文件夹中。

---

## 目录结构说明

```text
.
├── src/
│   ├── listener.py   # 语音监听与 Sherpa-Onnx 热词匹配逻辑
│   ├── punisher.py   # 惩罚效果（灰阶、弹图、禁输、音效）实现
│   ├── gui.py        # 现代感卡片式交互主界面
│   └── subtitle.py   # 可拖拽的透明字幕组件
├── model/            # Sherpa-Onnx 语音识别模型目录
├── memes/            # 存放惩罚时随机展示的图片 (.jpg, .png, .gif)
├── sounds/           # 存放惩罚时随机播放的音效 (.mp3, .wav)
├── words.txt         # 触发词库，每行一个词
├── icon.png          # 应用 Logo
├── config.json       # 自动生成的配置保存文件
└── main.py           # 程序入口点
```

---

## 🛠️ 自定义配置

1. **添加触发词**：编辑 `words.txt`，添加您想禁止的词汇，保存后重启软件或重新启动监听即可。
2. **更换表情包**：直接将图片拷贝进 `memes` 文件夹。
3. **更换音效**：将音频文件拷贝进 `sounds` 文件夹。
4. **调整灵敏度**：本工具默认采用较积极的匹配策略，确保“宁错杀不放过”。

---

---

## 🎨 素材来源

- **Phonk 音乐素材**: [EkicalPog/so-tuff](https://github.com/EkicalPog/so-tuff)
- **猫 Meme 素材来源**: [更适合中国宝宝体质的 phonk 模组出现了！ (Bilibili)](https://www.bilibili.com/video/BV1k9sSzoELo/)

---

## ⚠️ 免责声明

本工具仅供娱乐和自我管理使用。请勿在处理重要文档、进行关键比赛或任何需要持续输入的环境中未经测试直接使用。因使用本工具导致的输入丢失或系统假死，开发者概不负责。

---

<p align="right">Made with ❤️ for a better Web Environment</p>
