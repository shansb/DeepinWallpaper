import subprocess
import sys
import os

def install_pyinstaller():
    """安装 PyInstaller"""
    try:
        import PyInstaller
    except ImportError:
        print("正在安装 PyInstaller...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "PyInstaller"])

def build_app():
    """打包应用程序"""
    install_pyinstaller()
    
    # PyInstaller 打包命令
    cmd = [
        "pyinstaller",
        "--name", "DeepinWallpaper",
        "--onefile",
        "--windowed",
        "--hidden-import", "PyQt5.sip",
        "wallpaper.py"
    ]
    
    print("正在打包应用程序...")
    try:
        subprocess.check_call(cmd)
        print("打包完成！可执行文件位于 dist/DeepinWallpaper")
    except subprocess.CalledProcessError as e:
        print(f"打包失败: {e}")

if __name__ == "__main__":
    build_app()