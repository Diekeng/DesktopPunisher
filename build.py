import os
import subprocess

def build():
    print("开始准备打包环境...")
    
    # 确保依赖已安装
    os.system("pip install pyinstaller")
    
    # 使用 pyinstaller 打包 main.py
    # --noconfirm: 在覆盖先前构建时不需要确认
    # --onefile: 理论上最好打成单文件，考虑到模型和素材我们需要外部加载，我们打出一个文件夹比较好
    # --noconsole: 因为我们需要命令行输出 banner 和接受手动退出指令，暂且保留控制台 (或者提供 --windowed 并在以后加入系统托盘退出)
    #               在此由于要求有“单控制台界面”，我们保持控制台开启
    
    # 这里我们采用“单文件夹”模式(--onedir)，这是对于包含大量外部模型/音频/图片的程序最稳妥的打包方式
    
    pyinstaller_cmd = [
        "pyinstaller",
        "--name", "DesktopPunisher", # 生成的 exe 名字
        "--noconfirm",               # 覆盖前不提示
        "--clean",                   # 清理缓存
        "--collect-all", "vosk",
        "main.py"
    ]
    
    print("\n执行打包命令: ", " ".join(pyinstaller_cmd))
    
    try:
        subprocess.run(pyinstaller_cmd, check=True)
        print("\n\n=========================================")
        print("✅ 打包编译成功！")
        print("最终分发说明：")
        print("1. 生成的可执行文件位于: dist/DesktopPunisher/DesktopPunisher.exe")
        print("2. [重要] 您必须手动将外层的 `model` 文件夹、`memes` 文件夹、`sounds` 文件夹以及 `words.txt` 复制到 `dist/DesktopPunisher/` 目录下！")
        print("3. 把整个 `DesktopPunisher` 文件夹压缩发给朋友即可，无需 Python 环境。")
        print("=========================================")
    except subprocess.CalledProcessError:
        print("❌ 打包过程出现错误！请检查依赖是否全部安装。")

if __name__ == "__main__":
    build()
