#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RBMK-1500 SCADA Simulator v5.0 ULTRA-REALISM
Complete, runnable version with fixed indentation and key bindings.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import random
import math
from collections import deque


class RBMKSimulatorV5Ultra:
    def __init__(self, root):
        self.root = root
        self.root.title("⚛ TRUNG TÂM ĐIỀU KHIỂN RBMK-1500 (SCADA v5.0 ULTRA-REALISM)")
        self.base_x, self.base_y = 30, 20
        self.root.geometry(f"1480x910+{self.base_x}+{self.base_y}")
        self.root.configure(bg="#090d12")

        self.init_variables()
        self.build_ui()
        self.bind_shortcuts()
        self.reset_simulation("standard")
        self.game_loop()

    def init_variables(self):
        self.running = True
        self.ticks = 0
        self.reputation = 1000
        self.scenario = "standard"
        self.meltdown = False

        # ================= 1. HỆ THỐNG ĐIỆN (3 TẦNG THANH CÁI) =================
        self.ext_grid_ok = True          # Lưới 330kV bên ngoài
        self.srt_breaker = True          # Máy biến áp khởi động/dự phòng (lấy từ lưới)
        self.uat_breaker = False         # Máy biến áp tự dùng (lấy từ máy phát)
        self.gen_excitation = False      # Hệ thống kích từ máy phát
        self.main_breaker = False        # Máy cắt đầu cực hòa lưới 330kV
        self.bus_ac_powered = True       # Thanh cái tự dùng 6kV có điện
        self.bus_dc_voltage = 220.0      # Thanh cái ắc quy DC 220V (sập dưới 175V -> mất điều khiển)
        self.dc_charger = True

        # 2 Máy phát Diesel khẩn cấp (EDG)
        self.edg_state = ["OFF", "OFF"]  # OFF, STARTING, READY, ONLINE
        self.edg_timer = [0.0, 0.0]
        self.diesel_fuel = 100.0

        self.grid_output_mw = 0.0
        self.aux_load_mw = 12.0
        self.grid_demand_mw = 600.0
        self.grid_freq = 50.00
        self.synchro_angle = 0.0         # Góc lệch pha đồng bộ (0 = trùng pha)

        # ================= 2. VÙNG HOẠT & VẬT LÝ HẠT NHÂN =================
        self.reactivity_pct = 0.0        # Độ phản ứng (% dk/k), > +0.65% là tới hạn tức thời!
        self.void_coeff = 0.0
        self.core_temp = 50.0            # Max 2800 C
        self.pressure = 0.10             # Max 16.0 MPa
        self.thermal_mw = 0.0
        self.iodine = 0.0                # Tiền chất phân rã ra Xenon (%)
        self.xenon = 0.0                 # Nhiễm độc Xenon-135 (%)
        self.boron_ppm = 0.0

        # Thanh điều khiển & Kênh làm mát CPS
        self.rod_pos = 0.0               # 0 - 350 cm (rút ra)
        self.rods_jammed = False         # Kẹt thanh điều khiển do mất làm mát CPS
        self.cps_pump = False            # Bơm làm mát kênh thanh điều khiển
        self.cps_temp = 35.0             # > 95 C gây kẹt thanh điều khiển!
        self.auto_rod = False
        self.az5_triggered = False
        self.az5_timer = 0.0
        self.graphite_spike_applied = False

        # ================= 3. HỆ THỐNG LÀM MÁT 3 VÒNG =================
        # Vòng 1: 2 Kênh (Loop A: Bơm 1,2 | Loop B: Bơm 3,4) & 2 Trống tách hơi
        self.mcp_pumps = [False, False, False, False]
        self.mcp_airlock = [False, False, False, False]
        self.mcp_speed = 1               # 0: THẤP, 1: CHUẨN, 2: QUÁ TẢI
        self.drum_level_a = 50.0         # Mức nước trống tách hơi Trái (%)
        self.drum_level_b = 50.0         # Mức nước trống tách hơi Phải (%)
        self.flow_loop_a = 0.0
        self.flow_loop_b = 0.0

        # Vòng 2: Bình ngưng -> Bơm ngưng -> Bình khử khí -> Bơm cấp nước (MFP)
        self.cwp_pump = False            # Bơm nước tuần hoàn giải nhiệt bình ngưng
        self.cooling_tower = False       # Quạt tháp giải nhiệt
        self.condenser_temp = 30.0       # Max 115 C
        self.condenser_vacuum = 92.0     # Độ chân không (kPa, chuẩn > 85 kPa)
        self.condensate_pump = False     # Bơm nước ngưng đẩy lên bình khử khí
        self.deaerator_level = 50.0      # Mức nước bình khử khí (%)
        self.mfp_a = False               # Bơm cấp nước chính A (cấp cho Trống A)
        self.mfp_b = False               # Bơm cấp nước chính B (cấp cho Trống B)

        # Vòng 3: Làm mát khẩn cấp & Ngăn chặn
        self.eccs_armed = True
        self.eccs_active = False
        self.eccs_water = 100.0          # Bể chứa nước ECCS (%)
        self.srv_open = False
        self.containment_isolated = False
        self.hydrogen = 0.0
        self.radiation = 0.12
        self.room_temp = 28.0
        self.bubbler_cooldown = 0

        # Tuabin & Điều độ
        self.turbine_rpm = 0.0
        self.steam_valve = 0.0
        self.safety_override = False
        self.telex_active = False
        self.telex_target = 600
        self.telex_timer = 0
        self.telex_cooldown = 45

        self.black_box = deque(maxlen=60)
        self.last_actions = deque(maxlen=12)

    def build_ui(self):
        bg_dark = "#090d12"
        bg_panel = "#111720"
        accent_blue = "#38bdf8"
        accent_green = "#00ff88"
        accent_warn = "#f59e0b"

        # --- HEADER ---
        header = tk.Frame(self.root, bg="#161f2c", pady=6, padx=10)
        header.pack(fill="x")

        tk.Label(header, text="⚛ RBMK-1500 SCADA v5.0 ULTRA",
                 font=("Consolas", 13, "bold"), fg=accent_blue, bg="#161f2c").pack(side="left")

        self.lbl_status = tk.Label(header, text="TRẠNG THÁI: AN TOÀN", font=("Consolas", 11, "bold"),
                                   fg=accent_green, bg="#161f2c", padx=18)
        self.lbl_status.pack(side="left")

        btn_f = tk.Frame(header, bg="#161f2c")
        btn_f.pack(side="right")
        scenarios = [
            ("🎯 Chuẩn (600MW)", "standard", "#1f2937", "white"),
            ("☢ Đêm (Xe 72%)", "night_test", "#3b1d2a", "#fca5a5"),
            ("⚡ Mất điện lưới (SBO)", "sbo", "#451a03", "#fde047"),
            ("🔥 Cao điểm (1150MW)", "summer", "#3b2614", "#fcd34d"),
        ]
        for txt, sc, bgc, fgc in scenarios:
            tk.Button(btn_f, text=txt, bg=bgc, fg=fgc, font=("Consolas", 8, "bold"),
                      command=lambda s=sc: self.reset_simulation(s)).pack(side="left", padx=2)

        tk.Button(btn_f, text="📘 Quy trình V5", bg="#064e3b", fg="#6ee7b7", font=("Consolas", 8, "bold"),
                  command=self.open_cold_start_guide).pack(side="left", padx=4)
        tk.Button(btn_f, text="🔧 SỬA (-150đ)", bg="#1e3a8a", fg="white", font=("Consolas", 8, "bold"),
                  command=self.repair_all).pack(side="left", padx=2)

        # --- BODY: 3 CỘT CHÍNH ---
        body = tk.Frame(self.root, bg=bg_dark, padx=6, pady=6)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=11, uniform="col")
        body.columnconfigure(1, weight=14, uniform="col")
        body.columnconfigure(2, weight=13, uniform="col")
        body.rowconfigure(0, weight=1)

        # =====================================================================
        # CỘT 0: VÙNG HOẠT LÒ PHẢN ỨNG & ĐIỀU KHIỂN THANH HẤP THỤ
        # =====================================================================
        col0 = tk.Frame(body, bg=bg_panel, padx=8, pady=8, highlightbackground="#1e293b", highlightthickness=1)
        col0.grid(row=0, column=0, sticky="nsew", padx=(0, 4))

        tk.Label(col0, text="☢ VÙNG HOẠT & VẬT LÝ HẠT NHÂN", font=("Consolas", 10, "bold"),
                 fg=accent_blue, bg=bg_panel).pack(anchor="w")

        self.lbl_core_metrics = tk.Label(col0, text="", font=("Consolas", 9), fg="#e2e8f0",
                                         bg="#0b1017", justify="left", anchor="nw", padx=8, pady=6)
        self.lbl_core_metrics.pack(fill="x", pady=4)

        # Điều khiển thanh hấp thụ
        rod_frame = tk.LabelFrame(col0, text="THANH ĐIỀU KHIỂN (0 - 350 cm)", font=("Consolas", 9, "bold"),
                                  fg=accent_warn, bg=bg_panel, padx=6, pady=6)
        rod_frame.pack(fill="x", pady=4)

        self.lbl_rod = tk.Label(rod_frame, text="Vị trí rút: 0.0 cm | Kẹt: KHÔNG", font=("Consolas", 9, "bold"),
                                fg=accent_green, bg=bg_panel)
        self.lbl_rod.pack(anchor="w")

        r_btns = tk.Frame(rod_frame, bg=bg_panel)
        r_btns.pack(fill="x", pady=4)
        for txt, delta, bgc in [
            ("⬇ -20", -20, "#1e3a8a"), ("⬇ -5", -5, "#1d4ed8"),
            ("⬆ +5", 5, "#b45309"), ("⬆ +20", 20, "#991b1b")
        ]:
            tk.Button(r_btns, text=txt, bg=bgc, fg="white", font=("Consolas", 8, "bold"), width=6,
                      command=lambda d=delta: self.move_rods(d)).pack(side="left", padx=2, expand=True, fill="x")

        self.btn_auto_rod = tk.Button(rod_frame, text="🤖 TỰ ĐỘNG GIỮ CÔNG SUẤT: TẮT", bg="#1f2937", fg="#94a3b8",
                                      font=("Consolas", 8, "bold"), command=self.toggle_auto_rod)
        self.btn_auto_rod.pack(fill="x", pady=2)

        # Kênh làm mát thanh điều khiển CPS & Boron
        cps_frame = tk.LabelFrame(col0, text="KÊNH THANH ĐIỀU KHIỂN (CPS) & BORON", font=("Consolas", 9, "bold"),
                                  fg="#38bdf8", bg=bg_panel, padx=6, pady=6)
        cps_frame.pack(fill="x", pady=4)

        self.btn_cps = tk.Button(cps_frame, text="💧 BƠM LÀM MÁT CPS: TẮT", bg="#1f2937", fg="white",
                                 font=("Consolas", 8, "bold"), command=self.toggle_cps)
        self.btn_cps.pack(fill="x", pady=2)

        b_row = tk.Frame(cps_frame, bg=bg_panel)
        b_row.pack(fill="x", pady=2)
        tk.Button(b_row, text="🧪 Bơm Axit Boric (+50ppm)", bg="#312e81", fg="#c7d2fe", font=("Consolas", 8, "bold"),
                  command=lambda: self.adjust_boron(50)).pack(side="left", fill="x", expand=True, padx=(0, 2))
        tk.Button(b_row, text="🚿 Rửa Boron (-50ppm)", bg="#1f2937", fg="#94a3b8", font=("Consolas", 8, "bold"),
                  command=lambda: self.adjust_boron(-50)).pack(side="left", fill="x", expand=True, padx=(2, 0))

        # Tuabin & Van hơi
        turb_frame = tk.LabelFrame(col0, text="TUABIN HƠI & ĐIỀU TỐC (3000 RPM)", font=("Consolas", 9, "bold"),
                                   fg="#a855f7", bg=bg_panel, padx=6, pady=6)
        turb_frame.pack(fill="x", pady=4)
        self.lbl_turb = tk.Label(turb_frame, text="Tốc độ: 0 RPM | Van hơi: 0%", font=("Consolas", 9, "bold"),
                                 fg="#e9d5ff", bg=bg_panel)
        self.lbl_turb.pack(anchor="w")
        t_btns = tk.Frame(turb_frame, bg=bg_panel)
        t_btns.pack(fill="x", pady=3)
        for txt, dv in [("Đóng -15%", -15), ("Đóng -5%", -5), ("Mở +5%", 5), ("Mở +15%", 15)]:
            tk.Button(t_btns, text=txt, bg="#3b0764", fg="#f3e8ff", font=("Consolas", 8, "bold"),
                      command=lambda d=dv: self.adjust_steam_valve(d)).pack(side="left", padx=2, expand=True, fill="x")

        # Nút AZ-5 SCRAM
        self.btn_az5 = tk.Button(col0, text="🚨 AZ-5 (SCRAM KHẨN CẤP - PHÍM SPACE)", bg="#991b1b", fg="white",
                                 font=("Consolas", 10, "bold"), pady=10, command=self.trigger_az5)
        self.btn_az5.pack(fill="x", side="bottom", pady=(6, 0))

        # =====================================================================
        # CỘT 1: TABS HỆ THỐNG ĐIỆN (3 TẦNG) & LÀM MÁT (3 VÒNG)
        # =====================================================================
        col1 = tk.Frame(body, bg=bg_panel, padx=6, pady=6, highlightbackground="#1e293b", highlightthickness=1)
        col1.grid(row=0, column=1, sticky="nsew", padx=4)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook", background=bg_panel, borderwidth=0)
        style.configure("TNotebook.Tab", background="#1e293b", foreground="#cbd5e1",
                        font=("Consolas", 9, "bold"), padding=[10, 4])
        style.map("TNotebook.Tab", background=[("selected", "#0284c7")], foreground=[("selected", "white")])

        nb = ttk.Notebook(col1)
        nb.pack(fill="both", expand=True)

        tab_elec = tk.Frame(nb, bg=bg_panel, padx=6, pady=6)
        tab_cool = tk.Frame(nb, bg=bg_panel, padx=6, pady=6)
        nb.add(tab_elec, text="⚡ HỆ THỐNG ĐIỆN (3 TẦNG BUS)")
        nb.add(tab_cool, text="❄️ LÀM MÁT (3 VÒNG / LOOP A-B)")

        # --- TAB 1: ĐIỆN 3 TẦNG ---
        self.lbl_elec_status = tk.Label(tab_elec, text="", font=("Consolas", 9), fg="#fef08a",
                                        bg="#0b1017", justify="left", anchor="nw", padx=8, pady=6)
        self.lbl_elec_status.pack(fill="x", pady=4)

        # Tầng 1: Lưới & Biến áp
        f_bus1 = tk.LabelFrame(tab_elec, text="TẦNG 1: LƯỚI 330kV & BIẾN ÁP TỰ DÙNG 6kV", font=("Consolas", 8, "bold"),
                               fg="#38bdf8", bg=bg_panel, padx=6, pady=6)
        f_bus1.pack(fill="x", pady=4)

        self.btn_srt = tk.Button(f_bus1, text="🔌 Máy cắt Biến áp Khởi động (SRT - Lưới 330kV): ĐÓNG",
                                 bg="#065f46", fg="white", font=("Consolas", 8, "bold"), command=self.toggle_srt)
        self.btn_srt.pack(fill="x", pady=2)

        self.btn_uat = tk.Button(f_bus1, text="🔌 Máy cắt Biến áp Tự dùng (UAT - Đầu cực Máy phát): MỞ",
                                 bg="#1f2937", fg="white", font=("Consolas", 8, "bold"), command=self.toggle_uat)
        self.btn_uat.pack(fill="x", pady=2)

        # Tầng 2: Máy phát & Hòa lưới
        f_bus2 = tk.LabelFrame(tab_elec, text="TẦNG 2: MÁY PHÁT CHÍNH & ĐỒNG BỘ HÒA LƯỚI", font=("Consolas", 8, "bold"),
                               fg="#a855f7", bg=bg_panel, padx=6, pady=6)
        f_bus2.pack(fill="x", pady=4)

        self.btn_exc = tk.Button(f_bus2, text="🧲 Kích từ Máy phát (Excitation): TẮT",
                                 bg="#1f2937", fg="white", font=("Consolas", 8, "bold"), command=self.toggle_excitation)
        self.btn_exc.pack(fill="x", pady=2)

        self.btn_sync = tk.Button(f_bus2, text="⚡ ĐÓNG MÁY CẮT HÒA LƯỚI 330kV (Cần ~3000 RPM + Kích từ)",
                                  bg="#1f2937", fg="white", font=("Consolas", 8, "bold"), command=self.toggle_main_breaker)
        self.btn_sync.pack(fill="x", pady=2)

        # Tầng 3: Diesel EDG & Ắc quy DC 220V
        f_bus3 = tk.LabelFrame(tab_elec, text="TẦNG 3: NGUỒN KHẨN CẤP (EDG-1/2 & ẮC QUY DC 220V)", font=("Consolas", 8, "bold"),
                               fg="#f59e0b", bg=bg_panel, padx=6, pady=6)
        f_bus3.pack(fill="x", pady=4)

        edg_row = tk.Frame(f_bus3, bg=bg_panel)
        edg_row.pack(fill="x", pady=2)
        self.btn_edg1 = tk.Button(edg_row, text="🛢 EDG-1: OFF", bg="#1f2937", fg="white",
                                  font=("Consolas", 8, "bold"), command=lambda: self.toggle_edg(0))
        self.btn_edg1.pack(side="left", fill="x", expand=True, padx=(0, 2))
        self.btn_edg2 = tk.Button(edg_row, text="🛢 EDG-2: OFF", bg="#1f2937", fg="white",
                                  font=("Consolas", 8, "bold"), command=lambda: self.toggle_edg(1))
        self.btn_edg2.pack(side="left", fill="x", expand=True, padx=(2, 0))

        self.btn_dc = tk.Button(f_bus3, text="🔋 Bộ nạp Ắc quy DC 220V: BẬT", bg="#065f46", fg="white",
                                font=("Consolas", 8, "bold"), command=self.toggle_dc_charger)
        self.btn_dc.pack(fill="x", pady=2)

        # --- TAB 2: LÀM MÁT 3 VÒNG ---
        self.lbl_cool_status = tk.Label(tab_cool, text="", font=("Consolas", 9), fg="#bae6fd",
                                        bg="#0b1017", justify="left", anchor="nw", padx=8, pady=6)
        self.lbl_cool_status.pack(fill="x", pady=4)

        # Vòng 1: MCP 1-4
        f_loop1 = tk.LabelFrame(tab_cool, text="VÒNG 1 (SƠ CẤP): BƠM TUẦN HOÀN CHÍNH MCP (LOOP A / B)",
                                font=("Consolas", 8, "bold"), fg="#38bdf8", bg=bg_panel, padx=6, pady=5)
        f_loop1.pack(fill="x", pady=3)

        mcp_row = tk.Frame(f_loop1, bg=bg_panel)
        mcp_row.pack(fill="x", pady=2)
        self.btn_mcps = []
        for i in range(4):
            lbl = f"MCP-{i+1} ({'A' if i < 2 else 'B'})"
            b = tk.Button(mcp_row, text=lbl, bg="#1f2937", fg="white", font=("Consolas", 8, "bold"),
                          command=lambda idx=i: self.toggle_mcp(idx))
            b.pack(side="left", fill="x", expand=True, padx=1)
            self.btn_mcps.append(b)

        spd_row = tk.Frame(f_loop1, bg=bg_panel)
        spd_row.pack(fill="x", pady=2)
        self.btn_mcp_spd = tk.Button(spd_row, text="⚙ Tốc độ MCP: CHUẨN (100%)", bg="#1e3a8a", fg="white",
                                     font=("Consolas", 8, "bold"), command=self.cycle_mcp_speed)
        self.btn_mcp_spd.pack(side="left", fill="x", expand=True, padx=(0, 2))
        tk.Button(spd_row, text="💨 Xả khí kẹt bơm MCP", bg="#374151", fg="#fde047", font=("Consolas", 8, "bold"),
                  command=self.vent_mcp_airlock).pack(side="left", fill="x", expand=True, padx=(2, 0))

        # Vòng 2: Ngưng tụ & Cấp nước
        f_loop2 = tk.LabelFrame(tab_cool, text="VÒNG 2 (THỨ CẤP): BÌNH NGƯNG -> KHỬ KHÍ -> BƠM CẤP MFP",
                                font=("Consolas", 8, "bold"), fg="#34d399", bg=bg_panel, padx=6, pady=5)
        f_loop2.pack(fill="x", pady=3)

        r2_1 = tk.Frame(f_loop2, bg=bg_panel)
        r2_1.pack(fill="x", pady=2)
        self.btn_cwp = tk.Button(r2_1, text="🌊 Bơm giải nhiệt CWP: TẮT", bg="#1f2937", fg="white",
                                 font=("Consolas", 8, "bold"), command=self.toggle_cwp)
        self.btn_cwp.pack(side="left", fill="x", expand=True, padx=(0, 2))
        self.btn_tower = tk.Button(r2_1, text="🌀 Quạt tháp: TẮT", bg="#1f2937", fg="white",
                                   font=("Consolas", 8, "bold"), command=self.toggle_tower)
        self.btn_tower.pack(side="left", fill="x", expand=True, padx=(2, 0))

        r2_2 = tk.Frame(f_loop2, bg=bg_panel)
        r2_2.pack(fill="x", pady=2)
        self.btn_cond_p = tk.Button(r2_2, text="💧 Bơm nước ngưng: TẮT", bg="#1f2937", fg="white",
                                    font=("Consolas", 8, "bold"), command=self.toggle_condensate_pump)
        self.btn_cond_p.pack(side="left", fill="x", expand=True, padx=(0, 2))
        self.btn_mfp_a = tk.Button(r2_2, text="⬆ MFP-A (Trống A): TẮT", bg="#1f2937", fg="white",
                                   font=("Consolas", 8, "bold"), command=lambda: self.toggle_mfp("A"))
        self.btn_mfp_a.pack(side="left", fill="x", expand=True, padx=2)
        self.btn_mfp_b = tk.Button(r2_2, text="⬆ MFP-B (Trống B): TẮT", bg="#1f2937", fg="white",
                                   font=("Consolas", 8, "bold"), command=lambda: self.toggle_mfp("B"))
        self.btn_mfp_b.pack(side="left", fill="x", expand=True, padx=(2, 0))

        # Vòng 3: An toàn & Xả áp
        f_loop3 = tk.LabelFrame(tab_cool, text="VÒNG 3 (AN TOÀN): ECCS & VAN XẢ ÁP SRV",
                                font=("Consolas", 8, "bold"), fg="#f87171", bg=bg_panel, padx=6, pady=5)
        f_loop3.pack(fill="x", pady=3)

        r3_1 = tk.Frame(f_loop3, bg=bg_panel)
        r3_1.pack(fill="x", pady=2)
        self.btn_eccs = tk.Button(r3_1, text="🚨 BƠM KHẨN ECCS: SẴN SÀNG", bg="#7f1d1d", fg="white",
                                  font=("Consolas", 8, "bold"), command=self.toggle_eccs)
        self.btn_eccs.pack(side="left", fill="x", expand=True, padx=(0, 2))
        self.btn_srv = tk.Button(r3_1, text="💨 Van xả áp SRV: ĐÓNG", bg="#1f2937", fg="white",
                                 font=("Consolas", 8, "bold"), command=self.toggle_srv)
        self.btn_srv.pack(side="left", fill="x", expand=True, padx=(2, 0))

        # =====================================================================
        # CỘT 2: SƠ ĐỒ MÔ PHỎNG TRỰC QUAN (CANVAS) & NHẬT KÝ SỰ KIỆN
        # =====================================================================
        col2 = tk.Frame(body, bg=bg_panel, padx=8, pady=8, highlightbackground="#1e293b", highlightthickness=1)
        col2.grid(row=0, column=2, sticky="nsew", padx=(4, 0))

        tk.Label(col2, text="🖥 SƠ ĐỒ TUẦN HOÀN & THANH CÁI THỜI GIAN THỰC", font=("Consolas", 10, "bold"),
                 fg=accent_green, bg=bg_panel).pack(anchor="w")

        self.canvas = tk.Canvas(col2, bg="#070b10", height=430, highlightbackground="#1e293b", highlightthickness=1)
        self.canvas.pack(fill="x", pady=4)

        self.lbl_telex = tk.Label(col2, text="📡 ĐIỀU ĐỘ QUỐC GIA: Yêu cầu phát 600 MW | Uy tín: 1000",
                                  font=("Consolas", 9, "bold"), fg="#fde047", bg="#1e1b4b", padx=6, pady=5)
        self.lbl_telex.pack(fill="x", pady=4)

        tk.Label(col2, text="📜 NHẬT KÝ VẬN HÀNH & CẢNH BÁO SCADA", font=("Consolas", 9, "bold"),
                 fg="#94a3b8", bg=bg_panel).pack(anchor="w")

        self.txt_log = tk.Text(col2, bg="#06090e", fg="#cbd5e1", font=("Consolas", 8),
                               height=15, state="disabled", wrap="word")
        self.txt_log.pack(fill="both", expand=True, pady=(2, 0))

    def bind_shortcuts(self):
        self.root.bind("<space>", lambda e: self.trigger_az5())
        self.root.bind("<Up>", lambda e: self.move_rods(5))
        self.root.bind("<Down>", lambda e: self.move_rods(-5))
        self.root.bind("<Left>", lambda e: self.adjust_steam_valve(-5))
        self.root.bind("<Right>", lambda e: self.adjust_steam_valve(5))

    def log(self, msg):
        t_str = f"[{self.ticks:04d}s] {msg}"
        self.last_actions.append(t_str)
        self.txt_log.configure(state="normal")
        self.txt_log.insert("end", t_str + "\n")
        self.txt_log.see("end")
        self.txt_log.configure(state="disabled")

    # =========================================================================
    # KỊCH BẢN & HƯỚNG DẪN
    # =========================================================================
    def reset_simulation(self, scenario):
        self.init_variables()
        self.scenario = scenario
        self.txt_log.configure(state="normal")
        self.txt_log.delete("1.0", "end")
        self.txt_log.configure(state="disabled")

        if scenario == "standard":
            self.grid_demand_mw = 600.0
            self.log("Khởi tạo kịch bản CHUẨN: Lò nguội, lưới 330kV ổn định. Mục tiêu: 600 MW.")
        elif scenario == "night_test":
            self.grid_demand_mw = 350.0
            self.core_temp = 290.0
            self.pressure = 6.8
            self.thermal_mw = 450.0
            self.xenon = 72.0
            self.iodine = 65.0
            self.rod_pos = 260.0
            self.cps_pump = True
            self.mcp_pumps = [True, True, True, True]
            self.cwp_pump = True
            self.cooling_tower = True
            self.condensate_pump = True
            self.mfp_a = True
            self.mfp_b = True
            self.steam_valve = 35.0
            self.turbine_rpm = 3000.0
            self.gen_excitation = True
            self.main_breaker = True
            self.srt_breaker = False
            self.uat_breaker = True
            self.log("CẢNH BÁO KỊCH BẢN ĐÊM: Hố Xenon 72%! Tránh rút hết thanh điều khiển gây mất ổn định.")
        elif scenario == "sbo":
            self.ext_grid_ok = False
            self.srt_breaker = False
            self.bus_ac_powered = False
            self.core_temp = 310.0
            self.pressure = 7.0
            self.thermal_mw = 180.0
            self.rod_pos = 40.0
            self.grid_demand_mw = 0.0
            self.log("KHẨN CẤP SBO: Mất điện lưới 330kV hoàn toàn! Khởi động ngay EDG-1 & EDG-2 trong khi ắc quy DC còn điện!")
        elif scenario == "summer":
            self.grid_demand_mw = 1150.0
            self.room_temp = 36.0
            self.condenser_temp = 38.0
            self.log("KỊCH BẢN CAO ĐIỂM MÙA HÈ: Yêu cầu công suất cực đại 1150 MW. Theo dõi sát nhiệt độ bình ngưng!")

    def open_cold_start_guide(self):
        guide = (
            "QUY TRÌNH KHỞI ĐỘNG LẠNH RBMK-1500 (V5.0):\n\n"
            "1. KIỂM TRA NGUỒN ĐIỆN:\n"
            "   - Đảm bảo SRT (Biến áp khởi động) ĐÓNG và Bộ nạp DC 220V BẬT.\n"
            "   - Nếu mất điện lưới (SBO), bật ngay EDG-1 & EDG-2 (mất 6s khởi động).\n\n"
            "2. KHỞI ĐỘNG HỆ THỐNG LÀM MÁT 3 VÒNG:\n"
            "   - Bật Bơm làm mát thanh điều khiển (CPS) để tránh kẹt thanh.\n"
            "   - Bật ít nhất 2 Bơm tuần hoàn chính (MCP-1 ở Loop A, MCP-3 ở Loop B).\n"
            "   - Bật Vòng 2: Bơm CWP, Quạt tháp, Bơm nước ngưng và MFP-A/B.\n\n"
            "3. NÂNG CÔNG SUẤT VÙNG HOẠT:\n"
            "   - Rút dần thanh điều khiển (+5/+20 cm), giữ độ phản ứng dương nhẹ (+0.1% đến +0.3%).\n"
            "   - Khi áp suất hơi đạt > 4.0 MPa, mở dần Van hơi để tăng tua Tuabin lên 3000 RPM.\n\n"
            "4. HÒA LƯỚI & CHUYỂN TỰ DÙNG:\n"
            "   - Tại ~3000 RPM: Bật Kích từ (Excitation) -> Đóng Máy cắt hòa lưới 330kV.\n"
            "   - Đóng UAT và mở SRT để chuyển sang tự dùng nội bộ."
        )
        messagebox.showinfo("Quy trình vận hành SCADA V5.0", guide)

    def repair_all(self):
        if self.reputation < 150:
            self.log("Không đủ uy tín (cần 150đ) để gọi đội bảo trì!")
            return
        self.reputation -= 150
        self.rods_jammed = False
        self.mcp_airlock = [False, False, False, False]
        self.cps_temp = 35.0
        self.radiation = 0.12
        self.hydrogen = 0.0
        self.log("Đội kỹ thuật đã bảo trì cơ khí, thông kẹt thanh điều khiển & nạp đầy khí/nước.")

    # =========================================================================
    # HÀNH ĐỘNG ĐIỀU KHIỂN CỦA NGƯỜI VẬN HÀNH
    # =========================================================================
    def check_dc_control(self):
        if self.bus_dc_voltage < 175.0:
            self.log("LỖI: Điện áp ắc quy DC < 175V! Mất nguồn điều khiển đóng cắt!")
            return False
        return True

    def move_rods(self, delta):
        if not self.check_dc_control():
            return
        if self.rods_jammed:
            self.log("CẢNH BÁO: Thanh điều khiển bị KẸT CƠ HỌC do quá nhiệt kênh CPS (>95°C)!")
            return
        if self.az5_triggered:
            self.log("Đang thực hiện AZ-5 SCRAM, không thể rút thanh điều khiển!")
            return
        self.rod_pos = max(0.0, min(350.0, self.rod_pos + delta))

    def toggle_auto_rod(self):
        if self.check_dc_control():
            self.auto_rod = not self.auto_rod

    def toggle_cps(self):
        if self.bus_ac_powered and self.check_dc_control():
            self.cps_pump = not self.cps_pump
        else:
            self.log("Không có điện AC 6kV để chạy bơm CPS!")

    def adjust_boron(self, delta):
        if self.bus_ac_powered and self.check_dc_control():
            self.boron_ppm = max(0.0, min(600.0, self.boron_ppm + delta))
            self.log(f"Điều chỉnh nồng độ Boron vùng hoạt: {self.boron_ppm:.0f} ppm")

    def adjust_steam_valve(self, delta):
        if self.check_dc_control():
            self.steam_valve = max(0.0, min(100.0, self.steam_valve + delta))

    def trigger_az5(self):
        if not self.az5_triggered:
            self.az5_triggered = True
            self.az5_timer = 0.0
            self.auto_rod = False
            self.log("🚨 KÍCH HOẠT AZ-5! Đang thả toàn bộ thanh hấp thụ xuống vùng hoạt...")

    # --- ĐIỀU KHIỂN ĐIỆN ---
    def toggle_srt(self):
        if not self.check_dc_control():
            return
        if not self.srt_breaker and not self.ext_grid_ok:
            self.log("Lưới 330kV đang mất điện, không thể đóng SRT!")
            return
        self.srt_breaker = not self.srt_breaker

    def toggle_uat(self):
        if not self.check_dc_control():
            return
        if not self.uat_breaker and not (self.gen_excitation and self.turbine_rpm > 2700):
            self.log("Máy phát chưa đủ điện áp/vòng tua để cấp nguồn cho UAT!")
            return
        self.uat_breaker = not self.uat_breaker

    def toggle_excitation(self):
        if not self.check_dc_control():
            return
        if not self.gen_excitation and self.turbine_rpm < 2800:
            self.log("Cần nâng tua Tuabin lên > 2800 RPM trước khi đóng Kích từ!")
            return
        self.gen_excitation = not self.gen_excitation

    def toggle_main_breaker(self):
        if not self.check_dc_control():
            return
        if not self.main_breaker:
            if not self.ext_grid_ok:
                self.log("Lưới 330kV mất điện, không thể hòa lưới!")
                return
            if not self.gen_excitation or abs(self.turbine_rpm - 3000) > 60:
                self.log("LỖI ĐỒNG BỘ: Cần tua 2940-3060 RPM và bật Kích từ trước khi hòa lưới!")
                self.reputation = max(0, self.reputation - 30)
                return
            self.main_breaker = True
            self.log("⚡ ĐÃ HÒA LƯỚI 330kV THÀNH CÔNG!")
        else:
            self.main_breaker = False
            self.log("Đã cắt máy cắt đầu cực khỏi lưới 330kV.")

    def toggle_edg(self, idx):
        if not self.check_dc_control():
            return
        if self.edg_state[idx] == "OFF":
            if self.diesel_fuel <= 0:
                self.log(f"EDG-{idx+1} hết nhiên liệu Diesel!")
                return
            self.edg_state[idx] = "STARTING"
            self.edg_timer[idx] = 6.0
            self.log(f"🛢 Khởi động máy phát Diesel EDG-{idx+1} (cần 6 giây lên tua)...")
        else:
            self.edg_state[idx] = "OFF"
            self.edg_timer[idx] = 0.0
            self.log(f"🛢 Đã tắt EDG-{idx+1}.")

    def toggle_dc_charger(self):
        self.dc_charger = not self.dc_charger

    # --- ĐIỀU KHIỂN LÀM MÁT ---
    def toggle_mcp(self, idx):
        if not self.check_dc_control():
            return
        if not self.mcp_pumps[idx] and not self.bus_ac_powered:
            self.log("Mất nguồn AC 6kV, không thể khởi động bơm MCP!")
            return
        if self.mcp_airlock[idx]:
            self.log(f"MCP-{idx+1} đang bị kẹt khí (cavitation), hãy bấm Xả khí!")
            return
        self.mcp_pumps[idx] = not self.mcp_pumps[idx]

    def cycle_mcp_speed(self):
        self.mcp_speed = (self.mcp_speed + 1) % 3

    def vent_mcp_airlock(self):
        self.mcp_airlock = [False, False, False, False]
        self.log("Đã xả khí đường hút các bơm tuần hoàn chính MCP.")

    def toggle_cwp(self):
        if self.bus_ac_powered and self.check_dc_control():
            self.cwp_pump = not self.cwp_pump

    def toggle_tower(self):
        if self.bus_ac_powered and self.check_dc_control():
            self.cooling_tower = not self.cooling_tower

    def toggle_condensate_pump(self):
        if self.bus_ac_powered and self.check_dc_control():
            self.condensate_pump = not self.condensate_pump

    def toggle_mfp(self, loop):
        if not (self.bus_ac_powered and self.check_dc_control()):
            return
        if loop == "A":
            self.mfp_a = not self.mfp_a
        else:
            self.mfp_b = not self.mfp_b

    def toggle_eccs(self):
        if self.check_dc_control():
            self.eccs_active = not self.eccs_active
            if self.eccs_active:
                self.log("🚨 BƠM LÀM MÁT KHẨN CẤP ECCS ĐANG XẢ NƯỚC VÀO VÙNG HOẠT!")

    def toggle_srv(self):
        if self.check_dc_control():
            self.srv_open = not self.srv_open

    # =========================================================================
    # VÒNG LẶP VẬT LÝ & CẬP NHẬT GIAO DIỆN (MỖI 0.5s)
    # =========================================================================
    def game_loop(self):
        if not self.running:
            return
        dt = 0.5
        self.ticks += 1

        self.step_electrical(dt)
        self.step_cooling_and_core(dt)
        self.update_ui()
        self.draw_schematic()

        if not self.meltdown:
            self.root.after(500, self.game_loop)

    def step_electrical(self, dt):
        # 1. Cập nhật Diesel EDG
        for i in range(2):
            if self.edg_state[i] == "STARTING":
                self.edg_timer[i] -= dt
                if self.edg_timer[i] <= 0:
                    self.edg_state[i] = "ONLINE"
                    self.log(f"✅ EDG-{i+1} đã đạt 1500 RPM và đóng điện lên thanh cái sự cố!")
            elif self.edg_state[i] == "ONLINE":
                self.diesel_fuel = max(0.0, self.diesel_fuel - 0.08 * dt)
                if self.diesel_fuel <= 0:
                    self.edg_state[i] = "OFF"
                    self.log(f"⚠️ EDG-{i+1} dừng hoạt động do cạn dầu!")

        # 2. Kiểm tra nguồn cấp cho thanh cái tự dùng AC 6kV
        grid_feed = self.ext_grid_ok and self.srt_breaker
        gen_feed = self.uat_breaker and self.gen_excitation and (self.turbine_rpm > 2600)
        edg_feed = ("ONLINE" in self.edg_state)
        self.bus_ac_powered = grid_feed or gen_feed or edg_feed

        if not self.bus_ac_powered:
            # Cắt các bơm AC khi mất điện tự dùng
            self.mcp_pumps = [False, False, False, False]
            self.cps_pump = False
            self.cwp_pump = False
            self.cooling_tower = False
            self.condensate_pump = False
            self.mfp_a = False
            self.mfp_b = False

        # 3. Ắc quy DC 220V
        if self.bus_ac_powered and self.dc_charger:
            self.bus_dc_voltage = min(225.0, self.bus_dc_voltage + 0.5 * dt)
        else:
            self.bus_dc_voltage = max(140.0, self.bus_dc_voltage - 0.35 * dt)

        # 4. Công suất phát & Tần số
        if self.turbine_rpm < 2500:
            self.gen_excitation = False
            self.main_breaker = False

        if self.main_breaker and self.ext_grid_ok:
            gross_mw = max(0.0, (self.thermal_mw * 0.34) * (self.condenser_vacuum / 92.0))
            self.aux_load_mw = 8.0 + sum(self.mcp_pumps) * 4.5 + (3.0 if self.mfp_a else 0) + (3.0 if self.mfp_b else 0)
            self.grid_output_mw = max(0.0, gross_mw - self.aux_load_mw)
            self.grid_freq = 50.00 + (self.grid_output_mw - self.grid_demand_mw) * 0.0004
        else:
            self.grid_output_mw = 0.0
            self.grid_freq = 50.00 if self.ext_grid_ok else 0.0

    def step_cooling_and_core(self, dt):
        # 1. AZ-5 SCRAM & Hiệu ứng mũi than chì (Graphite tip spike)
        if self.az5_triggered:
            self.az5_timer += dt
            if not self.rods_jammed:
                # Trong 2s đầu khi thanh điều khiển từ vị trí cao (>250cm) hạ xuống,
                # đầu than chì đẩy nước ra làm tăng nhẹ độ phản ứng
                if self.rod_pos > 240 and not self.graphite_spike_applied:
                    self.graphite_spike_applied = True
                    self.log("⚠️ Cảnh báo vật lý RBMK: Hiệu ứng đầu than chì (Graphite Tip Spike)!")
                self.rod_pos = max(0.0, self.rod_pos - 35.0 * dt)
                if self.rod_pos <= 0.1:
                    self.az5_triggered = False
                    self.graphite_spike_applied = False
                    self.log("✅ Toàn bộ thanh điều khiển đã hạ hoàn toàn (0 cm).")

        # 2. Kênh làm mát thanh điều khiển CPS
        if self.cps_pump:
            self.cps_temp = max(32.0, self.cps_temp - (1.8 * dt) + (self.thermal_mw * 0.0003 * dt))
        else:
            self.cps_temp += (0.4 + self.thermal_mw * 0.0012) * dt
        if self.cps_temp > 95.0 and not self.rods_jammed:
            self.rods_jammed = True
            self.log("🔥 NGUY HIỂM: Kênh CPS > 95°C! Thanh điều khiển bị biến dạng và KẸT CƠ HỌC!")

        # 3. Lưu lượng Vòng 1 (Loop A & Loop B)
        spd_mult = [0.6, 1.0, 1.35][self.mcp_speed]
        self.flow_loop_a = (int(self.mcp_pumps[0]) + int(self.mcp_pumps[1])) * 50.0 * spd_mult
        self.flow_loop_b = (int(self.mcp_pumps[2]) + int(self.mcp_pumps[3])) * 50.0 * spd_mult
        total_flow = self.flow_loop_a + self.flow_loop_b  # Max ~270%

        # Kiểm tra xâm thực (cavitation) nếu bơm chạy khi áp suất thấp & nhiệt cao
        for i in range(4):
            if self.mcp_pumps[i] and self.core_temp > 110 and self.pressure < 0.8 and random.random() < 0.03:
                self.mcp_airlock[i] = True
                self.mcp_pumps[i] = False
                self.log(f"⚠️ MCP-{i+1} bị xâm thực hơi nước (Airlock)! Cần xả khí.")

        # 4. Vật lý Hạt nhân: Iodine-135 -> Xenon-135 & Độ phản ứng
        # Sinh Iodine theo công suất nhiệt, phân rã thành Xenon, Xenon bị đốt cháy bởi thông lượng neutron
        self.iodine += (self.thermal_mw / 3200.0 * 1.4 - self.iodine * 0.015) * dt
        self.iodine = max(0.0, min(100.0, self.iodine))

        xenon_burn = (self.thermal_mw / 3200.0) * (self.xenon / 100.0) * 1.8
        self.xenon += (self.iodine * 0.014 - self.xenon * 0.008 - xenon_burn) * dt
        self.xenon = max(0.0, min(100.0, self.xenon))

        # Hệ số rỗng hơi dương đặc trưng của RBMK (tăng khi nhiệt cao & lưu lượng thấp)
        steam_void = max(0.0, (self.core_temp - 100.0) / 300.0) * max(0.2, (150.0 - total_flow) / 100.0)
        self.void_coeff = min(1.2, steam_void * 0.45)

        spike = 0.35 if (self.graphite_spike_applied and self.az5_triggered) else 0.0
        rod_reac = (self.rod_pos - 140.0) * 0.0038
        xenon_reac = -self.xenon * 0.0065
        boron_reac = -self.boron_ppm * 0.0012
        doppler_reac = -(self.core_temp - 50.0) * 0.00025
        self.reactivity_pct = rod_reac + self.void_coeff + xenon_reac + boron_reac + doppler_reac + spike

        # Cập nhật công suất nhiệt (MWth)
        if self.rod_pos > 5 or self.thermal_mw > 1.0:
            growth = math.exp(max(-0.5, min(0.6, self.reactivity_pct * 0.85)) * dt)
            base_neutron = 0.8 if self.rod_pos > 30 else 0.0
            self.thermal_mw = max(0.0, min(5500.0, self.thermal_mw * growth + base_neutron * dt))
        else:
            self.thermal_mw = max(0.0, self.thermal_mw * 0.92)

        # Tự động điều chỉnh thanh hấp thụ giữ công suất nếu bật
        if self.auto_rod and not self.rods_jammed and not self.az5_triggered:
            target_th = (self.grid_demand_mw + self.aux_load_mw) / 0.33
            if self.thermal_mw < target_th - 30 and self.reactivity_pct < 0.15:
                self.rod_pos = min(350.0, self.rod_pos + 1.5 * dt)
            elif self.thermal_mw > target_th + 30 and self.reactivity_pct > -0.15:
                self.rod_pos = max(0.0, self.rod_pos - 1.5 * dt)

        # 5. Nhiệt độ vùng hoạt, Áp suất & 2 Trống tách hơi
        cooling_power = (total_flow * 14.5) + (1800.0 if self.eccs_active and self.eccs_water > 0 else 0.0)
        net_heat = self.thermal_mw - cooling_power
        self.core_temp = max(28.0, self.core_temp + (net_heat * 0.011) * dt)

        # Bể nước ECCS
        if self.eccs_active and self.eccs_water > 0:
            self.eccs_water = max(0.0, self.eccs_water - 1.2 * dt)
            if self.eccs_water <= 0:
                self.eccs_active = False
                self.log("⚠️ Bể chứa nước khẩn cấp ECCS đã cạn kiệt!")

        # Áp suất hơi (MPa)
        steam_gen = max(0.0, (self.core_temp - 95.0) * 0.022)
        steam_out = (self.steam_valve / 100.0) * (self.pressure * 0.55) + (1.8 if self.srv_open else 0.0)
        self.pressure = max(0.10, self.pressure + (steam_gen - steam_out) * 0.25 * dt)

        # Mức nước 2 Trống tách hơi (Drum A / Drum B)
        evap_each = steam_gen * 0.18
        feed_a = 1.4 if self.mfp_a and self.deaerator_level > 5 else 0.0
        feed_b = 1.4 if self.mfp_b and self.deaerator_level > 5 else 0.0
        self.drum_level_a = max(0.0, min(100.0, self.drum_level_a + (feed_a - evap_each) * dt))
        self.drum_level_b = max(0.0, min(100.0, self.drum_level_b + (feed_b - evap_each) * dt))

        if abs(self.drum_level_a - self.drum_level_b) > 25.0 and self.ticks % 10 == 0:
            self.log("⚠️ CẢNH BÁO: Lệch mức nước Trống tách hơi A/B > 25%! Nguy cơ ứng suất nhiệt.")

        # 6. Vòng 2: Tuabin, Bình ngưng & Bình khử khí
        target_rpm = min(3400.0, (self.steam_valve / 100.0) * self.pressure * 520.0)
        if self.main_breaker and self.ext_grid_ok:
            # Lưới giữ tốc độ đồng bộ quanh 3000 RPM
            self.turbine_rpm += (3000.0 - self.turbine_rpm) * 0.4 * dt
        else:
            self.turbine_rpm += (target_rpm - self.turbine_rpm) * 0.18 * dt

        cond_heat = (self.steam_valve / 100.0) * self.pressure * 3.2
        cond_cool = (4.5 if self.cwp_pump else 0.3) + (3.5 if self.cooling_tower else 0.0)
        self.condenser_temp = max(26.0, self.condenser_temp + (cond_heat - cond_cool) * 0.35 * dt)
        self.condenser_vacuum = max(20.0, min(96.0, 96.0 - max(0.0, self.condenser_temp - 32.0) * 1.1))

        cond_flow = 1.6 if (self.condensate_pump and self.condenser_vacuum > 50) else 0.0
        self.deaerator_level = max(0.0, min(100.0, self.deaerator_level + (cond_flow - (feed_a + feed_b) * 0.5) * dt))

        # 7. Kiểm tra điều kiện sự cố nghiêm trọng
        if self.core_temp >= 2800.0 or self.pressure >= 16.0:
            self.meltdown = True
            self.lbl_status.configure(text="☢ TAN CHẢY VÙNG HOẠT (MELTDOWN)", fg="#ef4444")
            self.log("💥 THẢM HỌA: Nhiệt độ/Áp suất vượt ngưỡng phá hủy kết cấu lò phản ứng!")
            messagebox.showerror("THẢM HỌA HẠT NHÂN", "Vùng hoạt RBMK-1500 đã bị phá hủy hoàn toàn!")

    # =========================================================================
    # CẬP NHẬT TEXT & VẼ SƠ ĐỒ CANVAS
    # =========================================================================
    def update_ui(self):
        # Trạng thái tổng
        if not self.meltdown:
            if self.reactivity_pct > 0.65 or self.core_temp > 1200 or self.pressure > 11.0:
                self.lbl_status.configure(text="TRẠNG THÁI: NGUY HIỂM TỚI HẠN!", fg="#ef4444")
            elif not self.bus_ac_powered or self.core_temp > 550:
                self.lbl_status.configure(text="TRẠNG THÁI: CẢNH BÁO VẬN HÀNH", fg="#f59e0b")
            else:
                self.lbl_status.configure(text="TRẠNG THÁI: AN TOÀN / ỔN ĐỊNH", fg="#00ff88")

        # Cột 0: Vùng hoạt
        core_txt = (
            f"Công suất Nhiệt : {self.thermal_mw:7.1f} MWth (Max 4800)\n"
            f"Nhiệt độ Lõi    : {self.core_temp:7.1f} °C   (Max 2800)\n"
            f"Áp suất Hơi     : {self.pressure:7.2f} MPa  (Max 16.0)\n"
            f"Độ phản ứng (ρ) : {self.reactivity_pct:+7.3f} %dk/k (>+0.65%!)\n"
            f"Hệ số rỗng hơi  : {self.void_coeff:+7.3f} %    | Boron: {self.boron_ppm:.0f} ppm\n"
            f"Iodine-135      : {self.iodine:6.1f} %     | Xenon-135: {self.xenon:.1f} %\n"
            f"Nhiệt kênh CPS  : {self.cps_temp:6.1f} °C    (>95°C kẹt thanh)"
        )
        self.lbl_core_metrics.configure(text=core_txt)

        jam_str = "KẸT CƠ HỌC!" if self.rods_jammed else "Bình thường"
        self.lbl_rod.configure(text=f"Vị trí rút: {self.rod_pos:.1f} cm | {jam_str}",
                               fg="#ef4444" if self.rods_jammed else "#00ff88")

        self.btn_auto_rod.configure(
            text=f"🤖 TỰ ĐỘNG GIỮ CÔNG SUẤT: {'BẬT' if self.auto_rod else 'TẮT'}",
            bg="#065f46" if self.auto_rod else "#1f2937",
            fg="white" if self.auto_rod else "#94a3b8"
        )
        self.btn_cps.configure(
            text=f"💧 BƠM LÀM MÁT CPS: {'ĐANG CHẠY' if self.cps_pump else 'TẮT'}",
            bg="#0284c7" if self.cps_pump else "#1f2937"
        )
        self.lbl_turb.configure(text=f"Tốc độ: {self.turbine_rpm:.0f} RPM | Van hơi: {self.steam_valve:.0f}%")

        # Cột 1 - Tab Điện
        elec_txt = (
            f"Lưới 330kV : {'CÓ ĐIỆN' if self.ext_grid_ok else 'MẤT ĐIỆN (SBO)'} | Tần số: {self.grid_freq:.2f} Hz\n"
            f"Thanh cái AC 6kV : {'CÓ ĐIỆN' if self.bus_ac_powered else 'MẤT ĐIỆN!'} | Tải tự dùng: {self.aux_load_mw:.1f} MW\n"
            f"Ắc quy DC 220V   : {self.bus_dc_voltage:.1f} V (<175V mất điều khiển)\n"
            f"Phát lên lưới    : {self.grid_output_mw:.1f} MW / Yêu cầu: {self.grid_demand_mw:.0f} MW\n"
            f"Nhiên liệu Diesel: {self.diesel_fuel:.1f} %"
        )
        self.lbl_elec_status.configure(text=elec_txt)

        self.btn_srt.configure(text=f"🔌 Máy cắt Biến áp Khởi động (SRT): {'ĐÓNG' if self.srt_breaker else 'MỞ'}",
                               bg="#065f46" if self.srt_breaker else "#1f2937")
        self.btn_uat.configure(text=f"🔌 Máy cắt Biến áp Tự dùng (UAT): {'ĐÓNG' if self.uat_breaker else 'MỞ'}",
                               bg="#065f46" if self.uat_breaker else "#1f2937")
        self.btn_exc.configure(text=f"🧲 Kích từ Máy phát (Excitation): {'BẬT' if self.gen_excitation else 'TẮT'}",
                               bg="#6d28d9" if self.gen_excitation else "#1f2937")
        self.btn_sync.configure(text=f"⚡ MÁY CẮT HÒA LƯỚI 330kV: {'ĐÃ HÒA LƯỚI' if self.main_breaker else 'MỞ'}",
                                bg="#059669" if self.main_breaker else "#1f2937")

        for i, btn in enumerate([self.btn_edg1, self.btn_edg2]):
            st = self.edg_state[i]
            t_info = f" ({self.edg_timer[i]:.1f}s)" if st == "STARTING" else ""
            bgc = "#059669" if st == "ONLINE" else ("#b45309" if st == "STARTING" else "#1f2937")
            btn.configure(text=f"🛢 EDG-{i+1}: {st}{t_info}", bg=bgc)

        self.btn_dc.configure(text=f"🔋 Bộ nạp Ắc quy DC 220V: {'BẬT' if self.dc_charger else 'TẮT'}",
                              bg="#065f46" if self.dc_charger else "#7f1d1d")

        # Cột 1 - Tab Làm mát
        cool_txt = (
            f"Lưu lượng Vòng 1 : Loop A = {self.flow_loop_a:.0f}% | Loop B = {self.flow_loop_b:.0f}%\n"
            f"Mức Trống tách hơi: Trái (A) = {self.drum_level_a:.1f}% | Phải (B) = {self.drum_level_b:.1f}%\n"
            f"Bình ngưng       : {self.condenser_temp:.1f} °C | Chân không: {self.condenser_vacuum:.1f} kPa\n"
            f"Bình khử khí     : {self.deaerator_level:.1f} %   | Bể ECCS: {self.eccs_water:.1f} %"
        )
        self.lbl_cool_status.configure(text=cool_txt)

        for i, b in enumerate(self.btn_mcps):
            if self.mcp_airlock[i]:
                b.configure(text=f"MCP-{i+1} KẸT KHÍ", bg="#b45309")
            elif self.mcp_pumps[i]:
                b.configure(text=f"MCP-{i+1} CHẠY", bg="#0284c7")
            else:
                b.configure(text=f"MCP-{i+1} TẮT", bg="#1f2937")

        spd_names = ["THẤP (60%)", "CHUẨN (100%)", "QUÁ TẢI (135%)"]
        self.btn_mcp_spd.configure(text=f"⚙ Tốc độ MCP: {spd_names[self.mcp_speed]}")

        self.btn_cwp.configure(text=f"🌊 Bơm giải nhiệt CWP: {'CHẠY' if self.cwp_pump else 'TẮT'}",
                               bg="#0284c7" if self.cwp_pump else "#1f2937")
        self.btn_tower.configure(text=f"🌀 Quạt tháp: {'CHẠY' if self.cooling_tower else 'TẮT'}",
                                 bg="#0284c7" if self.cooling_tower else "#1f2937")
        self.btn_cond_p.configure(text=f"💧 Bơm nước ngưng: {'CHẠY' if self.condensate_pump else 'TẮT'}",
                                  bg="#059669" if self.condensate_pump else "#1f2937")
        self.btn_mfp_a.configure(text=f"⬆ MFP-A: {'CHẠY' if self.mfp_a else 'TẮT'}",
                                 bg="#059669" if self.mfp_a else "#1f2937")
        self.btn_mfp_b.configure(text=f"⬆ MFP-B: {'CHẠY' if self.mfp_b else 'TẮT'}",
                                 bg="#059669" if self.mfp_b else "#1f2937")
        self.btn_eccs.configure(text=f"🚨 ECCS: {'ĐANG BƠM!' if self.eccs_active else 'SẴN SÀNG'}",
                                bg="#dc2626" if self.eccs_active else "#7f1d1d")
        self.btn_srv.configure(text=f"💨 Van xả áp SRV: {'MỞ XẢ' if self.srv_open else 'ĐÓNG'}",
                               bg="#d97706" if self.srv_open else "#1f2937")

        # Cột 2: Telex
        self.lbl_telex.configure(
            text=f"📡 ĐIỀU ĐỘ: Phát {self.grid_output_mw:.0f}/{self.grid_demand_mw:.0f} MW | Uy tín: {self.reputation}"
        )

    def draw_schematic(self):
        c = self.canvas
        c.delete("all")
        w = c.winfo_width() or 420
        h = 430

        # 1. Vẽ Vùng hoạt Lò phản ứng ở trung tâm
        cx, cy = w // 2, 230
        core_color = "#1e293b"
        if self.core_temp > 1200:
            core_color = "#dc2626"
        elif self.core_temp > 400:
            core_color = "#d97706"
        elif self.thermal_mw > 50:
            core_color = "#0284c7"

        c.create_rectangle(cx - 45, cy - 55, cx + 45, cy + 55, fill=core_color, outline="#38bdf8", width=2)
        c.create_text(cx, cy - 66, text=f"LÕI RBMK ({self.core_temp:.0f}°C)", fill="#e2e8f0", font=("Consolas", 8, "bold"))

        # Vẽ thanh điều khiển hạ xuống trong lõi
        rod_depth = int((1.0 - self.rod_pos / 350.0) * 95)
        for dx in (-24, -8, 8, 24):
            c.create_line(cx + dx, cy - 52, cx + dx, cy - 52 + rod_depth, fill="#facc15", width=3)

        # 2. Vẽ 2 Trống tách hơi (Drum A trái, Drum B phải)
        for side, lvl, lbl, x_off in [("A", self.drum_level_a, "TRỐNG A", -130),
                                      ("B", self.drum_level_b, "TRỐNG B", 130)]:
            dx = cx + x_off
            dy = 135
            c.create_rectangle(dx - 35, dy - 22, dx + 35, dy + 22, fill="#0f172a", outline="#64748b", width=2)
            fill_h = int((lvl / 100.0) * 40)
            c.create_rectangle(dx - 33, dy + 20 - fill_h, dx + 33, dy + 20, fill="#0284c7", outline="")
            c.create_text(dx, dy - 31, text=f"{lbl}: {lvl:.0f}%", fill="#bae6fd", font=("Consolas", 8, "bold"))
            # Đường ống nối Lõi -> Trống tách hơi
            pipe_col = "#ef4444" if self.pressure > 5.0 else "#38bdf8"
            c.create_line(cx + (45 if x_off > 0 else -45), cy - 20, dx, dy + 22, fill=pipe_col, width=2)

        # 3. Vẽ 4 Bơm tuần hoàn chính MCP (Loop A trái, Loop B phải)
        mcp_coords = [(cx - 145, 315), (cx - 95, 315), (cx + 95, 315), (cx + 145, 315)]
        for i, (mx, my) in enumerate(mcp_coords):
            p_col = "#00ff88" if self.mcp_pumps[i] else ("#f59e0b" if self.mcp_airlock[i] else "#334155")
            c.create_oval(mx - 14, my - 14, mx + 14, my + 14, fill=p_col, outline="white")
            c.create_text(mx, my, text=f"M{i+1}", fill="#090d12", font=("Consolas", 8, "bold"))
            c.create_line(mx, my - 14, cx + (-35 if i < 2 else 35), cy + 45, fill=p_col, width=2)

        # 4. Vẽ Tuabin & Thanh cái điện phía trên cùng
        c.create_polygon(cx - 50, 45, cx + 50, 30, cx + 50, 75, cx - 50, 60,
                         fill="#4c1d95", outline="#c084fc", width=2)
        c.create_text(cx, 52, text=f"TUABIN\n{self.turbine_rpm:.0f} RPM", fill="white", font=("Consolas", 7, "bold"))

        # Thanh cái AC 6kV & DC 220V dưới đáy Canvas
        ac_col = "#00ff88" if self.bus_ac_powered else "#ef4444"
        dc_col = "#38bdf8" if self.bus_dc_voltage >= 175 else "#ef4444"
        c.create_line(20, 375, w - 20, 375, fill=ac_col, width=4)
        c.create_text(95, 365, text=f"BUS AC 6kV: {'ON' if self.bus_ac_powered else 'DEAD'}",
                      fill=ac_col, font=("Consolas", 8, "bold"))
        c.create_line(20, 405, w - 20, 405, fill=dc_col, width=3)
        c.create_text(105, 395, text=f"BUS DC 220V: {self.bus_dc_voltage:.1f}V",
                      fill=dc_col, font=("Consolas", 8, "bold"))


if __name__ == "__main__":
    root = tk.Tk()
    app = RBMKSimulatorV5Ultra(root)
    root.mainloop()
