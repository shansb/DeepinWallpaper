import base64
import sys
import os

# 创建一个简单的图标文件
icon_data = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">
  <rect width="64" height="64" fill="#4285f4"/>
  <circle cx="32" cy="25" r="10" fill="#ffffff"/>
  <path d="M22 45 L42 45 L32 55 Z" fill="#ffffff"/>
</svg>"""

def create_icon_file():
    try:
        # 创建图标目录
        icon_dir = os.path.join(os.path.expanduser("~"), ".wallpaper_app")
        os.makedirs(icon_dir, exist_ok=True)
        
        # 创建图标文件
        icon_path = os.path.join(icon_dir, "wallpaper_icon.svg")
        with open(icon_path, 'w') as f:
            f.write(icon_data)
        
        return icon_path
    except Exception as e:
        print(f"创建图标文件失败: {e}")
        return None

if __name__ == "__main__":
    icon_path = create_icon_file()
    if icon_path:
        print(f"图标文件已创建: {icon_path}")
    else:
        print("无法创建图标文件")