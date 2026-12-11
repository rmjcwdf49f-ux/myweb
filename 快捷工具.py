# -*- coding: utf-8 -*-
"""
系统小工具 v2.2
- 调整：将“官网”从菜单栏移至“实用工具”分组中，并重命名为“更多工具（官网）”
"""

import platform
import subprocess
import sys
import urllib.request
import threading
import tkinter as tk
from tkinter import messagebox

# ---------- 可选依赖 ----------
try:
    import winaccent
    _HAS_WINACCENT = True
except ImportError:
    _HAS_WINACCENT = False

try:
    from tkwry import WebView
    _HAS_TKWRY = True
except ImportError:
    _HAS_TKWRY = False

try:
    import psutil
    _HAS_PSUTIL = True
except ImportError:
    _HAS_PSUTIL = False

try:
    import pynvml
    _HAS_PYNVML = True
except ImportError:
    _HAS_PYNVML = False

CREATE_NO_WINDOW = 0x08000000

# ============================================================
# 主题管理
# ============================================================
class ThemeManager:
    PALETTES = {
        "light": {
            "bg": "#f2f5f9", "card": "#ffffff", "border": "#e1e8f0",
            "text": "#1e293b", "subtle": "#64748b", "btn_bg": "#f8fafc",
            "btn_hover": "#e2e8f0", "green": "#15803d", "danger_bg": "#fef2f2",
            "danger_fg": "#dc2626", "danger_hover": "#fee2e2",
            "progress_bg": "#e2e8f0", "progress_fill": "#3b82f6"
        },
        "dark": {
            "bg": "#121212", "card": "#1e1e1e", "border": "#333333",
            "text": "#e2e8f0", "subtle": "#94a3b8", "btn_bg": "#2a2a2a",
            "btn_hover": "#3a3a3a", "green": "#4ade80", "danger_bg": "#2a1414",
            "danger_fg": "#f87171", "danger_hover": "#3a1c1c",
            "progress_bg": "#333333", "progress_fill": "#3b82f6"
        },
    }

    def __init__(self):
        self.mode = "system"
        self._colors = self.PALETTES["light"].copy()
        self.refresh()

    def _resolve_light(self):
        if self.mode == "light": return True
        if self.mode == "dark": return False
        if _HAS_WINACCENT:
            try: return winaccent.apps_use_light_theme
            except Exception: pass
        return True

    def refresh(self):
        light = self._resolve_light()
        self._colors = self.PALETTES["light" if light else "dark"].copy()

    def get(self, key):
        return self._colors.get(key, "#000000")

THEME = ThemeManager()

# ============================================================
# 工具函数
# ============================================================
def run_cmd(cmd, capture=False):
    if capture:
        return subprocess.run(cmd, shell=True, capture_output=True, text=True, errors="ignore", creationflags=CREATE_NO_WINDOW)
    return subprocess.Popen(cmd, shell=True, creationflags=CREATE_NO_WINDOW)

def _run_ps(cmd):
    try:
        res = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True, timeout=8, creationflags=CREATE_NO_WINDOW)
        return res.stdout.strip()
    except Exception:
        return ""

def check_internet(timeout=4):
    for url in ("https://www.baidu.com", "https://www.microsoft.com"):
        try:
            urllib.request.urlopen(url, timeout=timeout)
            return True
        except Exception: continue
    return False

def get_windows_display_version():
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion")
        def _val(name):
            try: return winreg.QueryValueEx(key, name)[0]
            except Exception: return ""
        product = _val("ProductName")
        display = _val("DisplayVersion")
        winreg.CloseKey(key)
        build = int(platform.version().split(".")[-1])
        if build >= 22000 and "Windows 10" in product:
            product = product.replace("Windows 10", "Windows 11")
        if display: return f"{product} {display}"
        return product or "Windows"
    except Exception:
        return platform.system() + " " + platform.release()

# ============================================================
# UI 组件
# ============================================================
def mk_btn(parent, text, command, kind="normal", padx=12, pady=8):
    if kind == "danger": bg, fg, hover = THEME.get("danger_bg"), THEME.get("danger_fg"), THEME.get("danger_hover")
    elif kind == "primary": bg, fg, hover = THEME.get("btn_bg"), THEME.get("green"), THEME.get("btn_hover")
    else: bg, fg, hover = THEME.get("btn_bg"), THEME.get("text"), THEME.get("btn_hover")

    btn = tk.Button(parent, text=text, command=command, bg=bg, fg=fg, activebackground=hover, activeforeground=fg,
                    font=("Microsoft YaHei UI", 10), relief="flat", bd=0, cursor="hand2", highlightthickness=0, padx=padx, pady=pady)
    btn.bind("<Enter>", lambda e: btn.configure(bg=hover))
    btn.bind("<Leave>", lambda e: btn.configure(bg=bg))
    return btn

def make_card(parent, title):
    wrap = tk.Frame(parent, bg=THEME.get("border"))
    box = tk.Frame(wrap, bg=THEME.get("card"))
    box.pack(fill="both", expand=True, padx=1, pady=1)

    tk.Label(box, text=title, bg=THEME.get("card"), fg=THEME.get("text"), font=("Microsoft YaHei UI", 10, "bold"), anchor="w").pack(fill="x", padx=14, pady=(12, 8))
    tk.Frame(box, bg=THEME.get("border"), height=1).pack(fill="x")
    body = tk.Frame(box, bg=THEME.get("card"))
    body.pack(fill="both", expand=True, padx=14, pady=14)
    return wrap, body

# ============================================================
# WebView 独立弹窗
# ============================================================
class WebWindow(tk.Toplevel):
    def __init__(self, master, title, url, width=980, height=680):
        super().__init__(master)
        self.title(title)
        self.geometry(f"{width}x{height}")
        self.configure(bg=THEME.get("bg"))
        self.resizable(True, True)
        
        if not _HAS_TKWRY:
            messagebox.showerror("缺少依赖", "此功能需要 tkwry。\n\n请先运行：pip install tkwry", parent=self)
            self.destroy()
            return

        if not check_internet():
            messagebox.showwarning("未联网", "你尚未接入互联网。", parent=self)
            self.destroy()
            return

        container = tk.Frame(self, bg=THEME.get("bg"))
        container.pack(fill="both", expand=True)

        try:
            self.web = WebView(container, url=url)
            self.web.pack(fill="both", expand=True)
        except Exception as e:
            messagebox.showerror("WebView2 初始化失败", f"无法创建 WebView2 视图。\n\n错误：{e}", parent=self)
            self.destroy()

# ============================================================
# 设备信息弹窗
# ============================================================
class DeviceInfoWindow(tk.Toplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title("设备信息")
        self.geometry("640x580")
        self.configure(bg=THEME.get("bg"))
        self.transient(master)
        self.resizable(True, True)
        
        self.loading_label = tk.Label(self, text="正在获取设备信息，请稍候...", bg=THEME.get("bg"), fg=THEME.get("text"), font=("Microsoft YaHei UI", 10))
        self.loading_label.pack(expand=True)
        threading.Thread(target=self._load_data, daemon=True).start()

    def _load_data(self):
        system_lines, hardware_lines = [], []
        system_lines.append(("Windows 版本", get_windows_display_version()))
        system_lines.append(("内部版本", platform.version()))
        system_lines.append(("计算机名", platform.node()))

        cpu_name = _run_ps("Get-CimInstance Win32_Processor | Select-Object -ExpandProperty Name")
        if cpu_name:
            cpu_name = " ".join(cpu_name.split())
            if _HAS_PSUTIL:
                try: cpu_name += f"  ({psutil.cpu_count(logical=False)}核{psutil.cpu_count(logical=True)}线程)"
                except: pass
        else: cpu_name = platform.processor() or "未知"
        hardware_lines.append(("CPU", cpu_name))

        mem_bytes = _run_ps("Get-CimInstance Win32_ComputerSystem | Select-Object -ExpandProperty TotalPhysicalMemory")
        if mem_bytes and mem_bytes.isdigit(): hardware_lines.append(("内存", f"{int(mem_bytes) / (1024 ** 3):.1f} GB"))
        elif _HAS_PSUTIL:
            try: hardware_lines.append(("内存", f"{psutil.virtual_memory().total / (1024 ** 3):.1f} GB"))
            except: hardware_lines.append(("内存", "未知"))
        else: hardware_lines.append(("内存", "未知"))

        disk_out = _run_ps('Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3" | ForEach-Object { "{0} 总 {1:N0} GB 可用 {2:N0} GB" -f $_.DeviceID, ($_.Size/1GB), ($_.FreeSpace/1GB) }')
        if disk_out: hardware_lines.append(("硬盘", "\n".join(disk_out.splitlines())))

        gpu_out = _run_ps("Get-CimInstance Win32_VideoController | Select-Object -ExpandProperty Name")
        if gpu_out:
            gpus = [l.strip() for l in gpu_out.splitlines() if l.strip()]
            if gpus:
                hardware_lines.append(("显卡", "\n".join(gpus)))
                hardware_lines.append(("", "（可能包含虚拟设备）"))
                
        self.after(0, self._render_info, system_lines, hardware_lines)

    def _render_info(self, system_lines, hardware_lines):
        self.loading_label.destroy()
        sys_card = tk.Frame(self, bg=THEME.get("card"), highlightthickness=1, highlightbackground=THEME.get("border"))
        sys_card.pack(fill="x", padx=14, pady=(14, 8))

        tk.Label(sys_card, text="系统", bg=THEME.get("card"), fg=THEME.get("text"), font=("Microsoft YaHei UI", 10, "bold"), anchor="w").pack(fill="x", padx=12, pady=(10, 4))
        for key, val in system_lines:
            row = tk.Frame(sys_card, bg=THEME.get("card"))
            row.pack(fill="x", padx=12, pady=2)
            if key: tk.Label(row, text=key, bg=THEME.get("card"), fg=THEME.get("subtle"), width=12, anchor="w", font=("Microsoft YaHei UI", 9)).pack(side="left")
            tk.Label(row, text=val, bg=THEME.get("card"), fg=THEME.get("text"), anchor="w", justify="left", font=("Microsoft YaHei UI", 9)).pack(side="left", fill="x", expand=True)

        hw_card = tk.Frame(self, bg=THEME.get("card"), highlightthickness=1, highlightbackground=THEME.get("border"))
        hw_card.pack(fill="both", expand=True, padx=14, pady=(0, 14))
        tk.Label(hw_card, text="硬件", bg=THEME.get("card"), fg=THEME.get("text"), font=("Microsoft YaHei UI", 10, "bold"), anchor="w").pack(fill="x", padx=12, pady=(10, 4))
        for key, val in hardware_lines:
            row = tk.Frame(hw_card, bg=THEME.get("card"))
            row.pack(fill="x", padx=12, pady=3)
            if key: tk.Label(row, text=key, bg=THEME.get("card"), fg=THEME.get("subtle"), width=8, anchor="nw", font=("Microsoft YaHei UI", 9)).pack(side="left", anchor="n")
            tk.Label(row, text=val, bg=THEME.get("card"), fg=THEME.get("text"), anchor="w", justify="left", wraplength=500, font=("Microsoft YaHei UI", 9)).pack(side="left", fill="x", expand=True)

# ============================================================
# 关于 / 主题设置
# ============================================================
class AboutWindow(tk.Toplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title("关于")
        self.geometry("360x240")
        self.configure(bg=THEME.get("bg"))
        self.transient(master)
        self.resizable(False, False)

        tk.Label(self, text="系统小工具", bg=THEME.get("bg"), fg=THEME.get("text"), font=("Microsoft YaHei UI", 14, "bold")).pack(pady=(20, 4))
        tk.Label(self, text="版本 v2.2\n\n本软件为开源项目。", bg=THEME.get("bg"), fg=THEME.get("subtle"), font=("Microsoft YaHei UI", 10), justify="center").pack(pady=10)

        link_btn = tk.Label(self, text="访问开源仓库", bg=THEME.get("bg"), fg=THEME.get("progress_fill"), font=("Microsoft YaHei UI", 10, "underline"), cursor="hand2")
        link_btn.pack()
        link_btn.bind("<Button-1>", lambda e: WebWindow(self, "开源仓库", "https://github.com/rmjcwdf49f-ux/myweb", 900, 700))

class ThemeWindow(tk.Toplevel):
    def __init__(self, master, on_apply):
        super().__init__(master)
        self.title("主题设置")
        self.geometry("340x240")
        self.configure(bg=THEME.get("bg"))
        self.transient(master)
        self.resizable(False, False)
        self.on_apply = on_apply

        tk.Label(self, text="外观模式", bg=THEME.get("bg"), fg=THEME.get("text"), font=("Microsoft YaHei UI", 10, "bold"), anchor="w").pack(fill="x", padx=18, pady=(16, 4))
        self.mode_var = tk.StringVar(value=THEME.mode)
        mode_frame = tk.Frame(self, bg=THEME.get("bg"))
        mode_frame.pack(fill="x", padx=18)
        for val, text in (("system", "跟随系统"), ("light", "浅色"), ("dark", "深色")):
            tk.Radiobutton(mode_frame, text=text, variable=self.mode_var, value=val, bg=THEME.get("bg"), fg=THEME.get("text"), selectcolor=THEME.get("card"), activebackground=THEME.get("bg"), activeforeground=THEME.get("text"), font=("Microsoft YaHei UI", 10), anchor="w").pack(side="left", padx=(0, 12))

        tk.Button(self, text="应用", command=self._apply, bg=THEME.get("btn_bg"), fg=THEME.get("green"), relief="flat", font=("Microsoft YaHei UI", 10, "bold"), cursor="hand2", padx=24, pady=8).pack(pady=(30, 14))

    def _apply(self):
        THEME.mode = self.mode_var.get()
        THEME.refresh()
        self.on_apply()
        self.destroy()

# ============================================================
# 主程序
# ============================================================
class SysTool:
    def __init__(self, root):
        self.root = root
        self.remain = None
        self._after_id = None
        
        self.last_net_io = psutil.net_io_counters() if _HAS_PSUTIL else None
        self._build()

    def _build(self):
        self.root.title("系统小工具 v2.2")
        self.root.configure(bg=THEME.get("bg"))
        self.root.resizable(False, False)

        menubar = tk.Menu(self.root, tearoff=0, bg=THEME.get("card"), fg=THEME.get("text"))
        menubar.add_command(label="主题", command=lambda: ThemeWindow(self.root, self._rebuild_ui))
        menubar.add_command(label="关于", command=lambda: AboutWindow(self.root))
        self.root.config(menu=menubar)

        self.container = tk.Frame(self.root, bg=THEME.get("bg"))
        self.container.pack()
        self._build_body()

        if _HAS_PSUTIL and _HAS_PYNVML:
            try: pynvml.nvmlInit()
            except: pass
        self._update_monitor()

    def _rebuild_ui(self):
        for w in self.container.winfo_children():
            w.destroy()
        self.root.configure(bg=THEME.get("bg"))
        self._build_body()

    def _build_body(self):
        outer = tk.Frame(self.container, bg=THEME.get("bg"))
        outer.pack(padx=14, pady=14)

        # ====== 左侧：系统操作 ======
        wrap_l, body_l = make_card(outer, "系统操作")
        wrap_l.grid(row=0, column=0, rowspan=3, sticky="nsew", padx=(0, 12))
        body_l.columnconfigure(0, weight=1)
        body_l.columnconfigure(1, weight=1)

        mk_btn(body_l, "重启资源管理器", self.restart_explorer).grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        mk_btn(body_l, "关机", self.shutdown, kind="danger").grid(row=1, column=0, sticky="ew", padx=(0, 5), pady=5)
        mk_btn(body_l, "重启", self.reboot).grid(row=1, column=1, sticky="ew", padx=(5, 0), pady=5)
        mk_btn(body_l, "注销", self.logoff).grid(row=2, column=0, sticky="ew", padx=(0, 5), pady=5)
        mk_btn(body_l, "锁定", self.lock).grid(row=2, column=1, sticky="ew", padx=(5, 0), pady=5)
        mk_btn(body_l, "任务管理器", self.open_taskmgr).grid(row=3, column=0, sticky="ew", padx=(0, 5), pady=5)
        mk_btn(body_l, "命令提示符", self.open_cmd).grid(row=3, column=1, sticky="ew", padx=(5, 0), pady=5)
        mk_btn(body_l, "命令提示符（管理员）", self.open_cmd_admin).grid(row=4, column=0, columnspan=2, sticky="ew", pady=5)
        mk_btn(body_l, "进入 BIOS", self.open_bios).grid(row=5, column=0, columnspan=2, sticky="ew", pady=(5, 0))

        # ====== 右侧第一块：定时关机 ======
        wrap_r1, body_r1 = make_card(outer, "定时关机")
        wrap_r1.grid(row=0, column=1, sticky="nsew", pady=(0, 10))
        body_r1.columnconfigure(0, weight=1)

        tk.Label(body_r1, text="输入秒数后点击「确定」：", bg=THEME.get("card"), fg=THEME.get("subtle"), font=("Microsoft YaHei UI", 9), anchor="w").grid(row=0, column=0, columnspan=2, sticky="ew")
        self.entry = tk.Entry(body_r1, font=("Microsoft YaHei UI", 10), justify="center", relief="flat", bd=0, highlightthickness=1, highlightbackground=THEME.get("border"), highlightcolor=THEME.get("progress_fill"), bg=THEME.get("bg"), fg=THEME.get("text"), insertbackground=THEME.get("text"), width=14)
        self.entry.grid(row=1, column=0, sticky="ew", pady=(6, 0), padx=(0, 8), ipady=6)
        self.entry.insert(0, "60")
        self.entry.bind("<Return>", lambda e: self.apply_entry())
        mk_btn(body_r1, "确定", self.apply_entry, kind="primary", padx=18).grid(row=1, column=1, sticky="nsew", pady=(6, 0))

        tk.Frame(body_r1, bg=THEME.get("border"), height=1).grid(row=2, column=0, columnspan=2, sticky="ew", pady=10)
        tk.Label(body_r1, text="快捷设置：", bg=THEME.get("card"), fg=THEME.get("subtle"), font=("Microsoft YaHei UI", 9), anchor="w").grid(row=3, column=0, columnspan=2, sticky="ew")
        
        mk_btn(body_r1, "1 分钟", lambda: self.quick(60)).grid(row=4, column=0, sticky="ew", padx=(0, 5), pady=5)
        mk_btn(body_r1, "5 分钟", lambda: self.quick(300)).grid(row=4, column=1, sticky="ew", padx=(5, 0), pady=5)
        mk_btn(body_r1, "1 小时", lambda: self.quick(3600)).grid(row=5, column=0, sticky="ew", padx=(0, 5), pady=5)
        mk_btn(body_r1, "取消定时关机", self.cancel_timer, kind="danger").grid(row=5, column=1, sticky="ew", padx=(5, 0), pady=5)

        self.status_var = tk.StringVar(value="当前未设置定时关机")
        tk.Label(body_r1, textvariable=self.status_var, bg=THEME.get("card"), fg=THEME.get("green"), font=("Microsoft YaHei UI", 9), anchor="w", justify="left").grid(row=6, column=0, columnspan=2, sticky="ew", pady=(10, 0))

        # ====== 右侧第二块：实用工具 ======
        wrap_r2, body_r2 = make_card(outer, "实用工具")
        wrap_r2.grid(row=1, column=1, sticky="nsew", pady=(0, 10))
        body_r2.columnconfigure(0, weight=1)
        body_r2.columnconfigure(1, weight=1)
        
        # 设备信息 和 GPU 性能测试
        mk_btn(body_r2, "设备信息", self.open_device_info).grid(row=0, column=0, sticky="ew", padx=(0, 5), pady=(0, 5))
        mk_btn(body_r2, "GPU 性能测试", lambda: WebWindow(self.root, "GPU 性能测试", "https://huyxa.pages.dev/xncs")).grid(row=0, column=1, sticky="ew", padx=(5, 0), pady=(0, 5))
        
        # 更多工具（官网）
        mk_btn(body_r2, "更多工具（官网）", lambda: WebWindow(self.root, "官网", "https://huyxa.pages.dev")).grid(row=1, column=0, columnspan=2, sticky="ew")

        # ====== 右侧第三块：资源监控 ======
        wrap_r3, body_r3 = make_card(outer, "资源监控")
        wrap_r3.grid(row=2, column=1, sticky="nsew")
        
        self.monitors = {}
        def add_monitor(row, label, key):
            tk.Label(body_r3, text=label, bg=THEME.get("card"), fg=THEME.get("text"), width=6, anchor="w", font=("Microsoft YaHei UI", 9)).grid(row=row, column=0, pady=4)
            canvas = tk.Canvas(body_r3, height=14, bg=THEME.get("card"), highlightthickness=0)
            canvas.grid(row=row, column=1, sticky="ew", padx=10)
            body_r3.columnconfigure(1, weight=1)
            
            bg_rect = canvas.create_rectangle(0, 0, 0, 14, fill=THEME.get("progress_bg"), outline="")
            fill_rect = canvas.create_rectangle(0, 0, 0, 14, fill=THEME.get("progress_fill"), outline="")
            txt = canvas.create_text(5, 7, text="0%", anchor="w", fill="white", font=("Microsoft YaHei UI", 8, "bold"))
            
            canvas.bind("<Configure>", lambda e, c=canvas, b=bg_rect, f=fill_rect: c.coords(b, 0, 0, c.winfo_width(), 14))
            self.monitors[key] = {"canvas": canvas, "fill": fill_rect, "txt": txt}

        add_monitor(0, "CPU", "cpu")
        add_monitor(1, "内存", "mem")
        add_monitor(2, "磁盘", "disk")
        add_monitor(3, "网络", "net")
        if _HAS_PYNVML:
            add_monitor(4, "GPU", "gpu")

        # 底部提示横跨两列
        tk.Label(outer, text="提示：执行关机 / 重启 / 注销前，请先保存正在编辑的文件。", bg=THEME.get("bg"), fg=THEME.get("subtle"), font=("Microsoft YaHei UI", 9), anchor="w").grid(row=3, column=0, columnspan=2, sticky="ew", pady=(10, 0))

    def _update_monitor(self):
        if not _HAS_PSUTIL: return
        
        try:
            self._set_progress("cpu", psutil.cpu_percent())
            self._set_progress("mem", psutil.virtual_memory().percent)
            self._set_progress("disk", psutil.disk_usage('C:\\').percent)
            
            current_net = psutil.net_io_counters()
            if self.last_net_io:
                bytes_sent = current_net.bytes_sent - self.last_net_io.bytes_sent
                bytes_recv = current_net.bytes_recv - self.last_net_io.bytes_recv
                net_speed_mb = (bytes_sent + bytes_recv) / (1024 * 1024)
                net_percent = min(100, (net_speed_mb / 10) * 100)
                self._set_progress("net", net_percent, f"{net_speed_mb:.1f} MB/s")
            self.last_net_io = current_net

            if _HAS_PYNVML and "gpu" in self.monitors:
                try:
                    handle = pynvml.nvmlDeviceGetHandleByIndex(0)
                    info = pynvml.nvmlDeviceGetUtilizationRates(handle)
                    self._set_progress("gpu", info.gpu)
                except: pass
        except Exception:
            pass
            
        self.root.after(1000, self._update_monitor)

    def _set_progress(self, key, percent, custom_text=None):
        if key not in self.monitors: return
        m = self.monitors[key]
        c = m["canvas"]
        w = c.winfo_width()
        if w <= 1: return
        
        m["canvas"].itemconfig(m["fill"], fill=THEME.get("progress_fill"))
        c.coords(m["fill"], 0, 0, w * (percent / 100), 14)
        c.itemconfig(m["txt"], text=custom_text or f"{int(percent)}%")

    # ============ 系统操作 ============
    def open_bios(self):
        if messagebox.askyesno("确认", "即将重启电脑并进入 BIOS/UEFI 设置界面。\n请确保已保存所有未保存的工作，是否继续？", icon="warning"):
            try:
                from ctypes import windll
                EWX_RESTART = 0x00000002
                EWX_FORCE = 0x00000004
                windll.user32.ExitWindowsEx(EWX_RESTART | EWX_FORCE, 0)
            except Exception:
                run_cmd("shutdown /r /fw /t 0")

    def restart_explorer(self):
        run_cmd("taskkill /f /im explorer.exe", capture=True)
        self.root.after(800, lambda: subprocess.Popen("explorer.exe", shell=True))

    def shutdown(self):
        if messagebox.askyesno("确认关机", "确定要立即关闭计算机吗？", icon="warning"):
            self._stop_countdown()
            self.status_var.set("正在关机…")
            run_cmd("shutdown /s /t 0")

    def reboot(self):
        if messagebox.askyesno("确认重启", "确定要立即重启计算机吗？", icon="warning"):
            self._stop_countdown()
            self.status_var.set("正在重启…")
            run_cmd("shutdown /r /t 0")

    def logoff(self):
        if messagebox.askyesno("确认注销", "确定要注销当前用户吗？", icon="warning"):
            self._stop_countdown()
            self.status_var.set("正在注销…")
            run_cmd("shutdown /l")

    def lock(self):
        run_cmd("rundll32.exe user32.dll,LockWorkStation")

    def open_taskmgr(self):
        try: subprocess.Popen("taskmgr.exe", shell=True, creationflags=CREATE_NO_WINDOW)
        except Exception as e: messagebox.showerror("打开失败", f"无法打开任务管理器：\n{e}")

    def open_cmd(self):
        try: subprocess.Popen('start "" cmd.exe', shell=True)
        except Exception as e: messagebox.showerror("打开失败", f"无法打开命令提示符：\n{e}")

    def open_cmd_admin(self):
        try:
            from ctypes import windll
            ret = windll.shell32.ShellExecuteW(None, "runas", "cmd.exe", None, None, 1)
            if ret <= 32:
                if ret == 5: messagebox.showinfo("已取消", "已取消管理员授权。")
                else: messagebox.showerror("打开失败", f"错误码 {ret}")
        except Exception as e: messagebox.showerror("打开失败", f"无法以管理员身份打开命令提示符：\n{e}")

    def open_device_info(self):
        DeviceInfoWindow(self.root)

    # ============ 定时关机 ============
    def apply_entry(self):
        raw = self.entry.get().strip()
        if not raw.isdigit():
            messagebox.showwarning("输入有误", "请输入纯数字的秒数，例如 600")
            return
        seconds = int(raw)
        if seconds <= 0:
            messagebox.showwarning("输入有误", "秒数必须大于 0")
            return
        self.set_timer(seconds)

    def quick(self, seconds):
        self.entry.delete(0, "end")
        self.entry.insert(0, str(seconds))
        self.set_timer(seconds)

    def set_timer(self, seconds):
        result = run_cmd(f"shutdown /s /t {int(seconds)}", capture=True)
        if result.returncode != 0:
            msg = (result.stderr or result.stdout or "未知错误").strip()
            messagebox.showerror("设置失败", f"无法设置定时关机：\n{msg}")
            return
        self._start_countdown(int(seconds))

    def cancel_timer(self):
        result = run_cmd("shutdown /a", capture=True)
        self._stop_countdown()
        if result.returncode == 0: self.status_var.set("✅ 已取消定时关机")
        else: self.status_var.set("当前没有进行中的关机计划")

    def _start_countdown(self, seconds):
        self._stop_countdown()
        self.remain = seconds
        self._render_status()
        self._after_id = self.root.after(1000, self._tick)

    def _tick(self):
        self._after_id = None
        if self.remain is None: return
        self.remain -= 1
        if self.remain <= 0:
            self.remain = None
            self.status_var.set("⏰ 时间到，正在关机…")
            return
        self._render_status()
        self._after_id = self.root.after(1000, self._tick)

    def _render_status(self):
        if self.remain is None: self.status_var.set("当前未设置定时关机")
        else: self.status_var.set(f"⏳ 将在 {self.remain // 60} 分 {self.remain % 60} 秒后关机")

    def _stop_countdown(self):
        if self._after_id is not None:
            try: self.root.after_cancel(self._after_id)
            except Exception: pass
            self._after_id = None
        self.remain = None


def main():
    if sys.platform != "win32":
        print("该工具仅支持 Windows 系统。")
        return
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

    root = tk.Tk()
    SysTool(root)
    root.mainloop()

if __name__ == "__main__":
    main()