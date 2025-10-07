import sys
import os
import time
import threading
import subprocess
import requests
from datetime import datetime
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QLabel, QSpinBox, QGroupBox, 
                             QSystemTrayIcon, QMenu, QAction, QMessageBox)
from PyQt5.QtGui import QIcon
from PyQt5.QtCore import QTimer, Qt

# ==============================
# 配置参数
# ==============================
API_URL = "https://api.mmp.cc/api/pcwallpaper?type=jpg"
IMAGE_DIR = os.path.join(os.path.expanduser("~"), "Pictures", "Wallpaper")
LOG_FILE = os.path.join(os.path.expanduser("~"), "WallpaperUpdate.log")
CONFIG_FILE = os.path.join(os.path.expanduser("~"), "WallpaperConfig.txt")
os.makedirs(IMAGE_DIR, exist_ok=True)

UPDATE_INTERVAL = 4 * 3600  # 默认 4 小时

# ==============================
# 主程序类
# ==============================
class WallpaperChanger(QWidget):
    def __init__(self):
        super().__init__()
        self.load_config()
        self.init_ui()
        self.create_tray_icon()
        self.setup_auto_update()
        self.update_last_update_label()

    # ---------------------------
    # UI 初始化
    # ---------------------------
    def init_ui(self):
        self.setWindowTitle('Deepin 壁纸自动更新工具')
        self.setGeometry(300, 300, 400, 250)
        layout = QVBoxLayout()

        info_group = QGroupBox("信息")
        info_layout = QVBoxLayout()
        self.last_update_label = QLabel("上次更新: 从未")
        info_layout.addWidget(self.last_update_label)
        info_group.setLayout(info_layout)
        layout.addWidget(info_group)

        control_group = QGroupBox("控制")
        control_layout = QVBoxLayout()
        self.update_button = QPushButton("立即更新壁纸")
        self.update_button.clicked.connect(self.manual_update)
        control_layout.addWidget(self.update_button)
        control_group.setLayout(control_layout)
        layout.addWidget(control_group)

        settings_group = QGroupBox("自动更新设置")
        settings_layout = QVBoxLayout()
        time_layout = QHBoxLayout()
        time_layout.addWidget(QLabel("间隔:"))
        self.hours_spinbox = QSpinBox()
        self.hours_spinbox.setRange(0, 24)
        self.hours_spinbox.setValue(UPDATE_INTERVAL // 3600)
        time_layout.addWidget(self.hours_spinbox)
        time_layout.addWidget(QLabel("小时"))
        self.minutes_spinbox = QSpinBox()
        self.minutes_spinbox.setRange(0, 59)
        self.minutes_spinbox.setValue((UPDATE_INTERVAL % 3600) // 60)
        time_layout.addWidget(self.minutes_spinbox)
        time_layout.addWidget(QLabel("分钟"))
        settings_layout.addLayout(time_layout)
        save_button = QPushButton("保存设置")
        save_button.clicked.connect(self.save_settings)
        settings_layout.addWidget(save_button)
        settings_group.setLayout(settings_layout)
        layout.addWidget(settings_group)
        self.setLayout(layout)

    # ---------------------------
    # 配置管理
    # ---------------------------
    def load_config(self):
        global UPDATE_INTERVAL
        try:
            if os.path.exists(CONFIG_FILE):
                with open(CONFIG_FILE, 'r') as f:
                    UPDATE_INTERVAL = int(f.read().strip())
        except:
            pass

    def save_config(self):
        try:
            with open(CONFIG_FILE, 'w') as f:
                f.write(str(UPDATE_INTERVAL))
        except Exception as e:
            print(f"保存配置出错: {e}")

    def save_settings(self):
        global UPDATE_INTERVAL
        hours = self.hours_spinbox.value()
        minutes = self.minutes_spinbox.value()
        UPDATE_INTERVAL = hours * 3600 + minutes * 60
        self.save_config()
        self.setup_auto_update()
        QMessageBox.information(self, "设置", f"更新间隔已设置为 {hours} 小时 {minutes} 分钟")

    # ---------------------------
    # 壁纸更新逻辑
    # ---------------------------
    def download_wallpaper(self):
        """下载壁纸，使用时间戳文件名防缓存"""
        try:
            timestamp = int(time.time())
            image_path = os.path.join(IMAGE_DIR, f"deepin_bg_{timestamp}.jpg")
            r = requests.get(API_URL, timeout=15)
            r.raise_for_status()
            with open(image_path, "wb") as f:
                f.write(r.content)
            return image_path
        except Exception as e:
            with open(LOG_FILE, 'a') as log_f:
                log_f.write(f"[{time.ctime()}] 下载失败: {e}\n")
            return None

    def set_wallpaper(self, image_path):
        """通过 gdbus 设置 Deepin 桌面壁纸"""
        try:
            cmd = [
                "gdbus", "call", "--session",
                "--dest", "org.deepin.dde.Appearance1",
                "--object-path", "/org/deepin/dde/Appearance1",
                "--method", "org.deepin.dde.Appearance1.SetCurrentWorkspaceBackground",
                f"file://{image_path}"
            ]
            subprocess.run(cmd, check=True, capture_output=True)
            return True
        except subprocess.CalledProcessError as e:
            with open(LOG_FILE, 'a') as log_f:
                log_f.write(f"[{time.ctime()}] 设置壁纸失败: {e}\n")
            return False

    def set_lockscreen(self, image_path):
        """设置锁屏壁纸"""
        try:
            cmd = [
                "gdbus", "call", "--session",
                "--dest", "org.deepin.dde.Appearance1",
                "--object-path", "/org/deepin/dde/Appearance1",
                "--method", "org.deepin.dde.Appearance1.SetActiveColors",
                f"file://{image_path}"
            ]
            subprocess.run(cmd, check=True, capture_output=True)
            return True
        except subprocess.CalledProcessError as e:
            with open(LOG_FILE, 'a') as log_f:
                log_f.write(f"[{time.ctime()}] 锁屏更新失败: {e}\n")
            return False

    def update_wallpaper(self):
        """主更新流程"""
        self.update_button.setText("正在更新...")
        self.update_button.setEnabled(False)
        image_path = self.download_wallpaper()
        if image_path:
            success1 = self.set_wallpaper(image_path)
            success2 = self.set_lockscreen(image_path)
            msg = "壁纸更新成功" if success1 else "壁纸更新失败"
            if not success2:
                msg += "（锁屏未更新）"
            self.tray_icon.showMessage("壁纸更新", msg, QSystemTrayIcon.Information)
            with open(LOG_FILE, 'a') as f:
                f.write(f"[{time.ctime()}] {msg}\n")
        else:
            self.tray_icon.showMessage("壁纸更新", "下载失败", QSystemTrayIcon.Critical)
        self.update_button.setText("立即更新壁纸")
        self.update_button.setEnabled(True)
        self.update_last_update_label()

    def manual_update(self):
        threading.Thread(target=self.update_wallpaper, daemon=True).start()

    # ---------------------------
    # 自动更新定时器
    # ---------------------------
    def setup_auto_update(self):
        if hasattr(self, 'timer'):
            self.timer.stop()
        self.timer = QTimer()
        self.timer.timeout.connect(self.manual_update)
        self.timer.start(UPDATE_INTERVAL * 1000)

    def update_last_update_label(self):
        if os.path.exists(LOG_FILE):
            with open(LOG_FILE, 'r') as f:
                lines = f.readlines()
            if lines:
                last = lines[-1].split(']')[0].replace('[', '')
                self.last_update_label.setText(f"上次更新: {last}")

    # ---------------------------
    # 托盘图标
    # ---------------------------
    def create_tray_icon(self):
        self.tray_icon = QSystemTrayIcon(QIcon.fromTheme("preferences-desktop-wallpaper"))
        if self.tray_icon.icon().isNull():
            # 备用图标
            self.tray_icon.setIcon(QIcon.fromTheme("image-x-generic"))
            if self.tray_icon.icon().isNull():
                self.tray_icon.setIcon(QIcon("/usr/share/icons/hicolor/48x48/apps/deepin.png"))
        tray_menu = QMenu()
        tray_menu.addAction("显示", self.show)
        tray_menu.addAction("立即更新", self.manual_update)
        tray_menu.addSeparator()
        tray_menu.addAction("退出", QApplication.quit)
        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.show()

# -------------------------------
# 启动主程序
# -------------------------------
def main():
    os.environ['QT_QPA_PLATFORM'] = 'xcb'
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    window = WallpaperChanger()
    QTimer.singleShot(1000, window.manual_update)
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()
