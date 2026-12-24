#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RBMK-1500 SCADA Simulator v8.0 EXTREME / DIRTY ULTRA
====================================================
Siêu nâng cấp bẩn: multi-zone core, delayed-neutron kinetics, full Xe-I-Sm,
graphite temperature + tip effect, individual MCP health, stochastic failures,
detailed ECCS, multi-bus electrical, trends, priority alarms, procedure scoring.
Càng phức tạp càng tốt – vận hành sai là nổ / meltdown / reputation về 0.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import random
import math
from collections import deque
from copy import deepcopy


class RBMKSimulatorV8Extreme:
    def __init__(self, root):
        self.root = root
        self.root.title("⚛ RBMK-1500 SCADA v8.0 EXTREME — DIRTY ULTRA REALISM")
        self.base_x, self.base_y = 20, 15
        self.root.geometry(f"1680x980+{self.base_x}+{self.base_y}")
        self.root.configure(bg="#070b10")
        self.root.minsize(1400, 850)

        self.init_variables()
        self.build_ui()
        self.bind_shortcuts()
        self.reset_simulation("standard")
        self.game_loop()

    # =========================================================================
    # BIẾN TRẠNG THÁI SIÊU PHỨC TẠP
    # =========================================================================
    def init_variables(self):
        self.running = True
        self.ticks = 0
        self.dt = 0.25                    # s / tick
        self.reputation = 1200
        self.scenario = "standard"
        self.meltdown = False
        self.core_destroyed = False
        self.operator_dose_mSv = 0.0
        self.procedure_score = 100
        self.last_action_time = 0

        # ---------- 1. ĐIỆN (multi-bus) ----------
        self.ext_grid_ok = True
        self.ext_grid_freq = 50.00
        self.srt_breaker = True           # Startup / Reserve Transformer
        self.uat_breaker = False          # Unit Aux Transformer
        self.gen_excitation = False
        self.main_breaker = False
        self.bus_6kv_ok = True
        self.bus_04kv_ok = True
        self.bus_dc_voltage = 220.0
        self.dc_charger = True
        self.ups_ok = True
        self.edg_state = ["OFF", "OFF"]   # OFF / STARTING / READY / ONLINE / FAILED
        self.edg_timer = [0.0, 0.0]
        self.edg_fuel = [100.0, 100.0]
        self.edg_health = [100.0, 100.0]
        self.grid_output_mw = 0.0
        self.aux_load_mw = 14.5
        self.grid_demand_mw = 600.0
        self.synchro_angle = 0.0
        self.synchro_diff = 0.0
        self.load_shed_level = 0

        # ---------- 2. VÙNG HOẠT MULTI-ZONE + KINETICS ----------
        # 3 zone radial: 0=center (high power), 1=intermediate, 2=periphery
        self.n_zones = 3
        self.zone_power_frac = [0.42, 0.35, 0.23]   # nominal share
        self.zone_void = [0.0, 0.0, 0.0]            # void fraction 0-1
        self.zone_fuel_temp = [50.0, 50.0, 50.0]
        self.zone_graphite_temp = [50.0, 50.0, 50.0]
        self.zone_flow = [0.0, 0.0, 0.0]

        self.reactivity_pcm = 0.0          # pcm (1 pcm = 1e-5 dk/k)
        self.prompt_neutron_lifetime = 1.0e-3
        self.beta_eff = 0.0065             # delayed neutron fraction
        self.lambda_d = 0.08              # average delayed constant
        self.n_density = 1e-6              # relative neutron density
        self.c_delayed = 0.0              # delayed precursor

        self.core_temp = 50.0             # average fuel
        self.graphite_avg = 50.0
        self.pressure = 0.10              # MPa
        self.thermal_mw = 0.0
        self.void_coeff_pcm = +18.0       # positive void (RBMK classic) pcm/%void
        self.doppler_coeff = -2.8         # pcm/°C
        self.graphite_coeff = +0.9        # pcm/°C (positive at low T)

        # Xenon – Iodine – Samarium
        self.iodine = 0.0
        self.xenon = 0.0
        self.samarium = 0.0
        self.promethium = 0.0

        self.boron_ppm = 0.0
        self.boron_worth = -8.5           # pcm/ppm

        # Rods – 3 banks
        self.rod_manual = 0.0             # 0-350 cm withdrawn
        self.rod_auto = 175.0             # AR (automatic regulator)
        self.rod_az = 0.0                 # emergency bank (inserted = 0)
        self.rods_jammed = False
        self.rod_worth_manual = -22.0     # pcm/cm average
        self.rod_worth_auto = -18.0
        self.rod_worth_az = -35.0
        self.cps_pump = False
        self.cps_temp = 32.0
        self.cps_flow = 0.0
        self.auto_rod = False
        self.az5_triggered = False
        self.az5_timer = 0.0
        self.graphite_tip_spike = False   # positive spike when AZ rods start inserting
        self.az5_insert_rate = 40.0       # cm/s

        # ---------- 3. PRIMARY COOLANT (4 MCP + individual health) ----------
        self.mcp_on = [False, False, False, False]
        self.mcp_airlock = [False, False, False, False]
        self.mcp_health = [100.0, 100.0, 100.0, 100.0]
        self.mcp_vibration = [0.0, 0.0, 0.0, 0.0]
        self.mcp_current = [0.0, 0.0, 0.0, 0.0]
        self.mcp_seal_leak = [0.0, 0.0, 0.0, 0.0]
        self.mcp_speed = 1                # 0 low / 1 nominal / 2 overload
        self.drum_level = [50.0, 50.0]    # A, B
        self.drum_pressure = [0.1, 0.1]
        self.flow_loop = [0.0, 0.0]       # A (MCP 0,1), B (MCP 2,3)
        self.loop_integrity = [100.0, 100.0]  # <80 = leak starting
        self.primary_leak_rate = 0.0      # kg/s equivalent

        # ---------- 4. SECONDARY + TURBINE ----------
        self.cwp_on = False
        self.tower_on = False
        self.condenser_temp = 28.0
        self.condenser_vacuum = 94.0
        self.condensate_pump = False
        self.deaerator_level = 55.0
        self.mfp_on = [False, False]
        self.feed_temp = 165.0
        self.steam_valve = 0.0
        self.turbine_rpm = 0.0
        self.turbine_health = 100.0
        self.turbine_vibration = 0.0
        self.srv_open = False
        self.msiv_open = True             # main steam isolation

        # ---------- 5. ECCS & SAFETY ----------
        self.eccs_armed = True
        self.eccs_mode = "STANDBY"        # STANDBY / LPIS / HPIS / ACCUM
        self.eccs_flow = 0.0
        self.eccs_tank = 100.0
        self.accum_pressure = 4.5
        self.containment_isolated = False
        self.hydrogen = 0.0
        self.recombiner_on = False
        self.radiation = 0.08             # mSv/h control room
        self.room_temp = 26.0
        self.bubbler_level = 80.0
        self.az_systems = {"AZ1": False, "AZ2": False, "AZ5": False}

        # ---------- 6. FAILURES & RANDOM ----------
        self.failure_timer = 0.0
        self.active_failures = []         # list of strings
        self.sensor_drift = {
            "pressure": 0.0, "power": 0.0, "level_a": 0.0, "xenon": 0.0
        }
        self.stuck_valves = set()
        self.black_box = deque(maxlen=120)
        self.alarm_queue = deque(maxlen=40)
        self.last_actions = deque(maxlen=20)
        self.trend_power = deque(maxlen=180)
        self.trend_xenon = deque(maxlen=180)
        self.trend_temp = deque(maxlen=180)
        self.trend_pressure = deque(maxlen=180)

        # ---------- 7. UI FLAGS ----------
        self.alarm_flash = False
        self.screen_shake = 0
        self.guide_open = False

    # =========================================================================
    # UI – NOTEBOOK NHIỀU TAB
    # =========================================================================
    def build_ui(self):
        bg = "#070b10"
        panel = "#0e141c"
        accent = "#38bdf8"
        warn = "#f59e0b"
        danger = "#ef4444"
        ok = "#22c55e"

        # Header
        header = tk.Frame(self.root, bg="#0f172a", pady=5, padx=8)
        header.pack(fill="x")
        tk.Label(header, text="⚛ RBMK-1500  •  SCADA v8.0 EXTREME",
                 font=("Consolas", 14, "bold"), fg=accent, bg="#0f172a").pack(side="left")
        self.lbl_status = tk.Label(header, text="● TRẠNG THÁI: AN TOÀN",
                                   font=("Consolas", 11, "bold"), fg=ok, bg="#0f172a", padx=12)
        self.lbl_status.pack(side="left")
        self.lbl_rep = tk.Label(header, text="Uy tín: 1200 | Điểm quy trình: 100",
                                font=("Consolas", 9), fg="#94a3b8", bg="#0f172a")
        self.lbl_rep.pack(side="left", padx=10)
        self.lbl_dose = tk.Label(header, text="Liều: 0.00 mSv",
                                 font=("Consolas", 9), fg="#f87171", bg="#0f172a")
        self.lbl_dose.pack(side="left")

        btn_f = tk.Frame(header, bg="#0f172a")
        btn_f.pack(side="right")
        scenarios = [
            ("Chuẩn 600MW", "standard", "#1e293b"),
            ("Đêm Xe sâu", "night_test", "#3b1d2a"),
            ("SBO", "sbo", "#451a03"),
            ("Cao điểm 1200", "summer", "#3b2614"),
            ("Test 26/04", "chernobyl", "#7f1d1d"),
            ("LOCA+", "loca", "#4c1d95"),
        ]
        for txt, sc, bgc in scenarios:
            tk.Button(btn_f, text=txt, bg=bgc, fg="white", font=("Consolas", 7, "bold"),
                      command=lambda s=sc: self.reset_simulation(s)).pack(side="left", padx=1)
        tk.Button(btn_f, text="📘 Quy trình", bg="#064e3b", fg="#6ee7b7", font=("Consolas", 8, "bold"),
                  command=self.open_guide).pack(side="left", padx=3)
        tk.Button(btn_f, text="🔧 Sửa (-200)", bg="#1e3a8a", fg="white", font=("Consolas", 8, "bold"),
                  command=self.repair_all).pack(side="left", padx=2)

        # Alarm banner
        self.alarm_banner = tk.Label(self.root, text="", font=("Consolas", 10, "bold"),
                                     fg="white", bg="#7f1d1d", pady=3)
        self.alarm_banner.pack(fill="x")

        # Body notebook
        self.nb = ttk.Notebook(self.root)
        self.nb.pack(fill="both", expand=True, padx=4, pady=4)

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("TNotebook", background=bg, borderwidth=0)
        style.configure("TNotebook.Tab", background="#1e293b", foreground="#94a3b8",
                        padding=[10, 4], font=("Consolas", 9, "bold"))
        style.map("TNotebook.Tab", background=[("selected", "#0e141c")],
                  foreground=[("selected", accent)])

        # ----- TAB 0: OVERVIEW -----
        tab0 = tk.Frame(self.nb, bg=panel)
        self.nb.add(tab0, text="  TỔNG QUAN  ")
        self.build_tab_overview(tab0, panel, accent, ok, warn, danger)

        # ----- TAB 1: CORE & RODS -----
        tab1 = tk.Frame(self.nb, bg=panel)
        self.nb.add(tab1, text="  VÙNG HOẠT & THANH  ")
        self.build_tab_core(tab1, panel, accent, ok, warn, danger)

        # ----- TAB 2: PRIMARY -----
        tab2 = tk.Frame(self.nb, bg=panel)
        self.nb.add(tab2, text="  VÒNG 1 – MCP  ")
        self.build_tab_primary(tab2, panel, accent, ok, warn, danger)

        # ----- TAB 3: SECONDARY + TURBINE -----
        tab3 = tk.Frame(self.nb, bg=panel)
        self.nb.add(tab3, text="  VÒNG 2 – TUABIN  ")
        self.build_tab_secondary(tab3, panel, accent, ok, warn, danger)

        # ----- TAB 4: ELECTRICAL -----
        tab4 = tk.Frame(self.nb, bg=panel)
        self.nb.add(tab4, text="  ĐIỆN & EDG  ")
        self.build_tab_electrical(tab4, panel, accent, ok, warn, danger)

        # ----- TAB 5: SAFETY / ECCS -----
        tab5 = tk.Frame(self.nb, bg=panel)
        self.nb.add(tab5, text="  AN TOÀN / ECCS  ")
        self.build_tab_safety(tab5, panel, accent, ok, warn, danger)

        # ----- TAB 6: TRENDS + LOG -----
        tab6 = tk.Frame(self.nb, bg=panel)
        self.nb.add(tab6, text="  TREND & LOG  ")
        self.build_tab_trends(tab6, panel, accent)

    def build_tab_overview(self, parent, panel, accent, ok, warn, danger):
        left = tk.Frame(parent, bg=panel, padx=6, pady=6)
        left.pack(side="left", fill="both", expand=True)
        right = tk.Frame(parent, bg=panel, padx=6, pady=6)
        right.pack(side="right", fill="both", expand=True)

        self.lbl_ov_core = tk.Label(left, text="", font=("Consolas", 9), fg="#e2e8f0",
                                    bg="#0a0f16", justify="left", anchor="nw", padx=8, pady=6)
        self.lbl_ov_core.pack(fill="x", pady=2)

        self.canvas_schematic = tk.Canvas(left, bg="#0a0f16", height=380, highlightthickness=0)
        self.canvas_schematic.pack(fill="both", expand=True, pady=4)

        self.lbl_ov_elec = tk.Label(right, text="", font=("Consolas", 9), fg="#e2e8f0",
                                    bg="#0a0f16", justify="left", anchor="nw", padx=8, pady=6)
        self.lbl_ov_elec.pack(fill="x", pady=2)

        self.lbl_ov_cool = tk.Label(right, text="", font=("Consolas", 9), fg="#e2e8f0",
                                    bg="#0a0f16", justify="left", anchor="nw", padx=8, pady=6)
        self.lbl_ov_cool.pack(fill="x", pady=2)

        self.lbl_alarms = tk.Label(right, text="ALARM LOG", font=("Consolas", 8), fg="#fca5a5",
                                   bg="#1c0a0a", justify="left", anchor="nw", padx=6, pady=4)
        self.lbl_alarms.pack(fill="both", expand=True, pady=4)

    def build_tab_core(self, parent, panel, accent, ok, warn, danger):
        top = tk.Frame(parent, bg=panel, padx=8, pady=6)
        top.pack(fill="x")
        self.lbl_core_detail = tk.Label(top, text="", font=("Consolas", 9), fg="#e2e8f0",
                                        bg="#0a0f16", justify="left", anchor="nw", padx=8, pady=6)
        self.lbl_core_detail.pack(fill="x")

        mid = tk.Frame(parent, bg=panel, padx=8)
        mid.pack(fill="x", pady=4)

        # Manual rods
        rod_f = tk.LabelFrame(mid, text="THANH ĐIỀU KHIỂN THỦ CÔNG (0-350 cm)",
                              font=("Consolas", 9, "bold"), fg=warn, bg=panel)
        rod_f.pack(side="left", fill="both", expand=True, padx=2)
        self.lbl_rod_m = tk.Label(rod_f, text="Manual: 0.0 cm", font=("Consolas", 9, "bold"),
                                  fg=ok, bg=panel)
        self.lbl_rod_m.pack(anchor="w", padx=4)
        bf = tk.Frame(rod_f, bg=panel)
        bf.pack(fill="x", pady=2)
        for txt, d in [("⬇-50", -50), ("⬇-10", -10), ("⬆+10", 10), ("⬆+50", 50)]:
            tk.Button(bf, text=txt, bg="#1e3a8a" if d < 0 else "#991b1b", fg="white",
                      font=("Consolas", 8, "bold"), width=6,
                      command=lambda dd=d: self.move_rods("manual", dd)).pack(side="left", padx=1, expand=True)

        # Auto rods
        auto_f = tk.LabelFrame(mid, text="THANH TỰ ĐỘNG (AR)", font=("Consolas", 9, "bold"),
                               fg=accent, bg=panel)
        auto_f.pack(side="left", fill="both", expand=True, padx=2)
        self.lbl_rod_a = tk.Label(auto_f, text="AR: 175.0 cm", font=("Consolas", 9, "bold"),
                                  fg=ok, bg=panel)
        self.lbl_rod_a.pack(anchor="w", padx=4)
        self.btn_auto = tk.Button(auto_f, text="🤖 AR MODE: OFF", bg="#1f2937", fg="#94a3b8",
                                  font=("Consolas", 8, "bold"), command=self.toggle_auto_rod)
        self.btn_auto.pack(fill="x", padx=4, pady=2)
        for txt, d in [("AR -20", -20), ("AR +20", 20)]:
            tk.Button(auto_f, text=txt, bg="#312e81", fg="#c7d2fe", font=("Consolas", 8),
                      command=lambda dd=d: self.move_rods("auto", dd)).pack(fill="x", padx=4, pady=1)

        # AZ bank
        az_f = tk.LabelFrame(mid, text="THANH KHẨN CẤP (AZ)", font=("Consolas", 9, "bold"),
                             fg=danger, bg=panel)
        az_f.pack(side="left", fill="both", expand=True, padx=2)
        self.lbl_rod_az = tk.Label(az_f, text="AZ: 0.0 cm (rút)", font=("Consolas", 9, "bold"),
                                   fg=ok, bg=panel)
        self.lbl_rod_az.pack(anchor="w", padx=4)
        self.btn_az5 = tk.Button(az_f, text="☢ AZ-5 SCRAM", bg="#7f1d1d", fg="#fecaca",
                                 font=("Consolas", 10, "bold"), command=self.trigger_az5)
        self.btn_az5.pack(fill="x", padx=4, pady=4)

        # CPS + Boron
        bot = tk.Frame(parent, bg=panel, padx=8, pady=6)
        bot.pack(fill="x")
        cps_f = tk.LabelFrame(bot, text="CPS + BORON + XENON", font=("Consolas", 9, "bold"),
                              fg=accent, bg=panel)
        cps_f.pack(fill="x")
        self.btn_cps = tk.Button(cps_f, text="💧 BƠM CPS: TẮT", bg="#1f2937", fg="white",
                                 font=("Consolas", 8, "bold"), command=self.toggle_cps)
        self.btn_cps.pack(side="left", padx=4, pady=4)
        tk.Button(cps_f, text="🧪 +80 ppm B", bg="#312e81", fg="#c7d2fe", font=("Consolas", 8, "bold"),
                  command=lambda: self.adjust_boron(80)).pack(side="left", padx=2)
        tk.Button(cps_f, text="🚿 -80 ppm B", bg="#1f2937", fg="#94a3b8", font=("Consolas", 8, "bold"),
                  command=lambda: self.adjust_boron(-80)).pack(side="left", padx=2)
        self.lbl_xe = tk.Label(cps_f, text="Xe / I / Sm: —", font=("Consolas", 9), fg="#fbbf24", bg=panel)
        self.lbl_xe.pack(side="left", padx=12)

    def build_tab_primary(self, parent, panel, accent, ok, warn, danger):
        top = tk.Frame(parent, bg=panel, padx=8, pady=6)
        top.pack(fill="x")
        self.lbl_primary = tk.Label(top, text="", font=("Consolas", 9), fg="#e2e8f0",
                                    bg="#0a0f16", justify="left", anchor="nw", padx=8, pady=6)
        self.lbl_primary.pack(fill="x")

        mcp_f = tk.LabelFrame(parent, text="4 BƠM TUẦN HOÀN CHÍNH (MCP) – HEALTH / VIBRATION / LEAK",
                              font=("Consolas", 9, "bold"), fg=accent, bg=panel, padx=6, pady=6)
        mcp_f.pack(fill="x", padx=8, pady=4)
        self.btn_mcps = []
        self.lbl_mcp_info = []
        row = tk.Frame(mcp_f, bg=panel)
        row.pack(fill="x")
        for i in range(4):
            f = tk.Frame(row, bg=panel)
            f.pack(side="left", expand=True, fill="x", padx=3)
            b = tk.Button(f, text=f"MCP-{i+1} TẮT", bg="#1f2937", fg="white",
                          font=("Consolas", 8, "bold"), command=lambda idx=i: self.toggle_mcp(idx))
            b.pack(fill="x")
            self.btn_mcps.append(b)
            lb = tk.Label(f, text="H100% V0.0 L0", font=("Consolas", 7), fg="#94a3b8", bg=panel)
            lb.pack()
            self.lbl_mcp_info.append(lb)

        ctrl = tk.Frame(parent, bg=panel, padx=8)
        ctrl.pack(fill="x", pady=4)
        self.btn_mcp_spd = tk.Button(ctrl, text="⚙ Tốc độ MCP: CHUẨN", bg="#1e3a8a", fg="white",
                                     font=("Consolas", 8, "bold"), command=self.cycle_mcp_speed)
        self.btn_mcp_spd.pack(side="left", padx=2)
        tk.Button(ctrl, text="💨 XẢ KHÍ MCP", bg="#b45309", fg="white", font=("Consolas", 8, "bold"),
                  command=self.vent_mcp_airlock).pack(side="left", padx=2)
        tk.Button(ctrl, text="🩹 SỬA MCP (-80đ)", bg="#1e3a8a", fg="white", font=("Consolas", 8, "bold"),
                  command=self.repair_mcp).pack(side="left", padx=2)

        self.lbl_drums = tk.Label(parent, text="", font=("Consolas", 9), fg="#bae6fd",
                                  bg="#0a0f16", justify="left", padx=8, pady=6)
        self.lbl_drums.pack(fill="x", padx=8, pady=4)

    def build_tab_secondary(self, parent, panel, accent, ok, warn, danger):
        top = tk.Frame(parent, bg=panel, padx=8, pady=6)
        top.pack(fill="x")
        self.lbl_sec = tk.Label(top, text="", font=("Consolas", 9), fg="#e2e8f0",
                                bg="#0a0f16", justify="left", anchor="nw", padx=8, pady=6)
        self.lbl_sec.pack(fill="x")

        bf = tk.Frame(parent, bg=panel, padx=8)
        bf.pack(fill="x", pady=4)
        self.btn_cwp = tk.Button(bf, text="🌊 CWP: TẮT", bg="#1f2937", fg="white",
                                 font=("Consolas", 8, "bold"), command=self.toggle_cwp)
        self.btn_cwp.pack(side="left", padx=2)
        self.btn_tower = tk.Button(bf, text="🌀 THÁP: TẮT", bg="#1f2937", fg="white",
                                   font=("Consolas", 8, "bold"), command=self.toggle_tower)
        self.btn_tower.pack(side="left", padx=2)
        self.btn_cond = tk.Button(bf, text="💧 BƠM NGƯNG: TẮT", bg="#1f2937", fg="white",
                                  font=("Consolas", 8, "bold"), command=self.toggle_condensate)
        self.btn_cond.pack(side="left", padx=2)
        self.btn_mfp_a = tk.Button(bf, text="⬆ MFP-A", bg="#1f2937", fg="white",
                                   font=("Consolas", 8, "bold"), command=lambda: self.toggle_mfp(0))
        self.btn_mfp_a.pack(side="left", padx=2)
        self.btn_mfp_b = tk.Button(bf, text="⬆ MFP-B", bg="#1f2937", fg="white",
                                   font=("Consolas", 8, "bold"), command=lambda: self.toggle_mfp(1))
        self.btn_mfp_b.pack(side="left", padx=2)

        turb = tk.LabelFrame(parent, text="TUABIN & VAN HƠI", font=("Consolas", 9, "bold"),
                             fg=accent, bg=panel, padx=6, pady=6)
        turb.pack(fill="x", padx=8, pady=4)
        self.lbl_turb = tk.Label(turb, text="RPM: 0 | Van: 0%", font=("Consolas", 9, "bold"),
                                 fg=ok, bg=panel)
        self.lbl_turb.pack(anchor="w")
        vf = tk.Frame(turb, bg=panel)
        vf.pack(fill="x", pady=2)
        for txt, d in [("-20%", -20), ("-5%", -5), ("+5%", 5), ("+20%", 20)]:
            tk.Button(vf, text=txt, bg="#1e3a8a" if d < 0 else "#b45309", fg="white",
                      font=("Consolas", 8, "bold"),
                      command=lambda dd=d: self.adjust_steam_valve(dd)).pack(side="left", padx=2, expand=True)
        self.btn_srv = tk.Button(turb, text="💨 SRV: ĐÓNG", bg="#1f2937", fg="white",
                                 font=("Consolas", 8, "bold"), command=self.toggle_srv)
        self.btn_srv.pack(fill="x", pady=2)
        self.btn_msiv = tk.Button(turb, text="🔒 MSIV: MỞ", bg="#065f46", fg="white",
                                  font=("Consolas", 8, "bold"), command=self.toggle_msiv)
        self.btn_msiv.pack(fill="x", pady=1)

    def build_tab_electrical(self, parent, panel, accent, ok, warn, danger):
        top = tk.Frame(parent, bg=panel, padx=8, pady=6)
        top.pack(fill="x")
        self.lbl_elec = tk.Label(top, text="", font=("Consolas", 9), fg="#e2e8f0",
                                 bg="#0a0f16", justify="left", anchor="nw", padx=8, pady=6)
        self.lbl_elec.pack(fill="x")

        bf = tk.Frame(parent, bg=panel, padx=8)
        bf.pack(fill="x", pady=4)
        self.btn_srt = tk.Button(bf, text="SRT: ĐÓNG", bg="#065f46", fg="white",
                                 font=("Consolas", 8, "bold"), command=self.toggle_srt)
        self.btn_srt.pack(side="left", padx=2)
        self.btn_uat = tk.Button(bf, text="UAT: MỞ", bg="#1f2937", fg="white",
                                 font=("Consolas", 8, "bold"), command=self.toggle_uat)
        self.btn_uat.pack(side="left", padx=2)
        self.btn_exc = tk.Button(bf, text="KÍCH TỪ: TẮT", bg="#1f2937", fg="white",
                                 font=("Consolas", 8, "bold"), command=self.toggle_excitation)
        self.btn_exc.pack(side="left", padx=2)
        self.btn_main = tk.Button(bf, text="HÒA LƯỚI 330kV: MỞ", bg="#1f2937", fg="white",
                                  font=("Consolas", 8, "bold"), command=self.toggle_main_breaker)
        self.btn_main.pack(side="left", padx=2)
        self.btn_dc = tk.Button(bf, text="NẠP DC: BẬT", bg="#065f46", fg="white",
                                font=("Consolas", 8, "bold"), command=self.toggle_dc_charger)
        self.btn_dc.pack(side="left", padx=2)

        edg_f = tk.LabelFrame(parent, text="DIESEL KHẨN CẤP (EDG)", font=("Consolas", 9, "bold"),
                              fg=warn, bg=panel, padx=6, pady=6)
        edg_f.pack(fill="x", padx=8, pady=4)
        self.btn_edg = []
        for i in range(2):
            b = tk.Button(edg_f, text=f"EDG-{i+1}: OFF", bg="#1f2937", fg="white",
                          font=("Consolas", 9, "bold"),
                          command=lambda idx=i: self.toggle_edg(idx))
            b.pack(side="left", expand=True, fill="x", padx=4)
            self.btn_edg.append(b)

        self.lbl_synchro = tk.Label(parent, text="Đồng bộ: —", font=("Consolas", 9),
                                    fg="#a78bfa", bg="#0a0f16", padx=8, pady=4)
        self.lbl_synchro.pack(fill="x", padx=8)

    def build_tab_safety(self, parent, panel, accent, ok, warn, danger):
        top = tk.Frame(parent, bg=panel, padx=8, pady=6)
        top.pack(fill="x")
        self.lbl_safety = tk.Label(top, text="", font=("Consolas", 9), fg="#e2e8f0",
                                   bg="#0a0f16", justify="left", anchor="nw", padx=8, pady=6)
        self.lbl_safety.pack(fill="x")

        bf = tk.Frame(parent, bg=panel, padx=8)
        bf.pack(fill="x", pady=4)
        self.btn_eccs = tk.Button(bf, text="🚨 ECCS: STANDBY", bg="#7f1d1d", fg="#fecaca",
                                  font=("Consolas", 9, "bold"), command=self.toggle_eccs)
        self.btn_eccs.pack(side="left", padx=2)
        self.btn_contain = tk.Button(bf, text="🏛 CONTAINMENT: MỞ", bg="#1f2937", fg="white",
                                     font=("Consolas", 8, "bold"), command=self.toggle_containment)
        self.btn_contain.pack(side="left", padx=2)
        self.btn_recomb = tk.Button(bf, text="H₂ RECOMBINER: TẮT", bg="#1f2937", fg="white",
                                    font=("Consolas", 8, "bold"), command=self.toggle_recombiner)
        self.btn_recomb.pack(side="left", padx=2)

        self.lbl_h2 = tk.Label(parent, text="", font=("Consolas", 9), fg="#f87171",
                               bg="#0a0f16", padx=8, pady=6)
        self.lbl_h2.pack(fill="x", padx=8)

        fail_f = tk.LabelFrame(parent, text="SỰ CỐ ĐANG HOẠT ĐỘNG / HƯ HỎNG", font=("Consolas", 9, "bold"),
                               fg=danger, bg=panel, padx=6, pady=6)
        fail_f.pack(fill="both", expand=True, padx=8, pady=4)
        self.lbl_failures = tk.Label(fail_f, text="Không có sự cố", font=("Consolas", 8),
                                     fg="#94a3b8", bg=panel, justify="left", anchor="nw")
        self.lbl_failures.pack(fill="both", expand=True)

    def build_tab_trends(self, parent, panel, accent):
        left = tk.Frame(parent, bg=panel, padx=4, pady=4)
        left.pack(side="left", fill="both", expand=True)
        right = tk.Frame(parent, bg=panel, padx=4, pady=4)
        right.pack(side="right", fill="both", expand=True)

        tk.Label(left, text="TREND CÔNG SUẤT / NHIỆT ĐỘ / ÁP SUẤT / XENON",
                 font=("Consolas", 9, "bold"), fg=accent, bg=panel).pack(anchor="w")
        self.canvas_trend = tk.Canvas(left, bg="#0a0f16", height=420, highlightthickness=0)
        self.canvas_trend.pack(fill="both", expand=True, pady=4)

        tk.Label(right, text="EVENT LOG / BLACK BOX", font=("Consolas", 9, "bold"),
                 fg=accent, bg=panel).pack(anchor="w")
        self.txt_log = tk.Text(right, bg="#0a0f16", fg="#86efac", font=("Consolas", 8),
                               height=28, state="disabled", wrap="word")
        self.txt_log.pack(fill="both", expand=True)
        sb = tk.Scrollbar(self.txt_log, command=self.txt_log.yview)
        sb.pack(side="right", fill="y")
        self.txt_log.configure(yscrollcommand=sb.set)

    # =========================================================================
    # BINDINGS
    # =========================================================================
    def bind_shortcuts(self):
        self.root.bind("<Up>", lambda e: self.move_rods("manual", 10))
        self.root.bind("<Down>", lambda e: self.move_rods("manual", -10))
        self.root.bind("<Left>", lambda e: self.adjust_steam_valve(-5))
        self.root.bind("<Right>", lambda e: self.adjust_steam_valve(5))
        self.root.bind("<F5>", lambda e: self.trigger_az5())
        self.root.bind("<space>", lambda e: self.toggle_auto_rod())

    # =========================================================================
    # LOGGING & ALARMS
    # =========================================================================
    def log(self, msg, level="INFO"):
        t_str = f"[{self.ticks:05d}s] {msg}"
        self.last_actions.append(t_str)
        self.black_box.append((self.ticks, level, msg))
        try:
            self.txt_log.configure(state="normal")
            self.txt_log.insert("end", t_str + "\n")
            self.txt_log.see("end")
            self.txt_log.configure(state="disabled")
        except Exception:
            pass
        if level in ("ALARM", "CRIT"):
            self.alarm_queue.appendleft(f"{level}: {msg}")
            self.alarm_flash = True

    def raise_alarm(self, msg, priority="HIGH"):
        self.log(msg, "ALARM" if priority == "HIGH" else "CRIT")
        if priority == "CRIT":
            self.screen_shake = 12

    # =========================================================================
    # RESET & GUIDE
    # =========================================================================
    def reset_simulation(self, scenario):
        self.init_variables()
        self.scenario = scenario
        try:
            self.txt_log.configure(state="normal")
            self.txt_log.delete("1.0", "end")
            self.txt_log.configure(state="disabled")
        except Exception:
            pass

        if scenario == "standard":
            self.grid_demand_mw = 600.0
            self.log("Kịch bản CHUẨN: Lò nguội, lưới ổn. Mục tiêu 600 MW.")
        elif scenario == "night_test":
            self.grid_demand_mw = 200.0
            self.core_temp = 285.0
            self.graphite_avg = 420.0
            self.pressure = 6.5
            self.thermal_mw = 200.0
            self.xenon = 85.0
            self.iodine = 70.0
            self.rod_manual = 280.0
            self.rod_auto = 200.0
            self.cps_pump = True
            self.mcp_on = [True, True, True, True]
            self.cwp_on = True
            self.tower_on = True
            self.condensate_pump = True
            self.mfp_on = [True, True]
            self.steam_valve = 18.0
            self.turbine_rpm = 3000.0
            self.gen_excitation = True
            self.main_breaker = True
            self.uat_breaker = True
            self.srt_breaker = False
            self.n_density = 0.12
            self.log("CẢNH BÁO: Hố Xenon sâu 85%! Rút thanh mạnh = prompt critical!", "ALARM")
        elif scenario == "sbo":
            self.ext_grid_ok = False
            self.srt_breaker = False
            self.bus_6kv_ok = False
            self.core_temp = 320.0
            self.pressure = 7.2
            self.thermal_mw = 150.0
            self.rod_manual = 30.0
            self.grid_demand_mw = 0.0
            self.log("SBO – Mất điện lưới hoàn toàn! EDG + DC battery là hy vọng cuối.", "CRIT")
        elif scenario == "summer":
            self.grid_demand_mw = 1200.0
            self.room_temp = 38.0
            self.condenser_temp = 42.0
            self.log("Cao điểm mùa hè – yêu cầu 1200 MW. Bình ngưng dễ quá nhiệt.")
        elif scenario == "chernobyl":
            self.grid_demand_mw = 200.0
            self.core_temp = 300.0
            self.graphite_avg = 480.0
            self.pressure = 6.8
            self.thermal_mw = 200.0
            self.xenon = 92.0
            self.iodine = 78.0
            self.rod_manual = 310.0
            self.rod_auto = 220.0
            self.cps_pump = True
            self.mcp_on = [True, True, False, False]  # chỉ 2 bơm – giống test
            self.mcp_speed = 0
            self.cwp_on = True
            self.steam_valve = 12.0
            self.turbine_rpm = 3000.0
            self.gen_excitation = True
            self.main_breaker = True
            self.uat_breaker = True
            self.n_density = 0.08
            self.log("KỊCH BẢN 26/04: Test tuabin – Xenon cực sâu, chỉ 2 MCP, sẵn sàng thảm họa.", "CRIT")
        elif scenario == "loca":
            self.core_temp = 310.0
            self.pressure = 7.0
            self.thermal_mw = 800.0
            self.rod_manual = 120.0
            self.loop_integrity[0] = 55.0
            self.primary_leak_rate = 35.0
            self.mcp_on = [True, True, True, True]
            self.log("LOCA trung bình Loop A – mức nước trống giảm nhanh!", "CRIT")

    def open_guide(self):
        guide = (
            "QUY TRÌNH VẬN HÀNH RBMK-1500 v8.0 EXTREME\n\n"
            "1. NGUỒN ĐIỆN: SRT đóng, DC charger ON. SBO → khởi động EDG ngay (6-10s).\n"
            "2. LÀM MÁT: CPS ON → ≥2 MCP mỗi loop → CWP + Tháp + Condensate + MFP.\n"
            "3. NÂNG CÔNG SUẤT: Rút thanh từ từ, giữ reactivity < +300 pcm. "
            "Xenon sâu → tuyệt đối không rút nhanh.\n"
            "4. HÒA LƯỚI: 3000 RPM → Excitation → Main breaker (góc lệch < 10°).\n"
            "5. AZ-5: Chỉ dùng khi thật sự cần. Graphite tip gây spike dương ngắn!\n"
            "6. ECCS: Tự kích hoạt khi mức trống < 15% hoặc áp < 4 MPa sau LOCA.\n\n"
            "Uy tín giảm khi: SCRAM không cần thiết, quá nhiệt, leak kéo dài, "
            "bỏ qua alarm. Điểm quy trình giảm nếu bỏ bước."
        )
        messagebox.showinfo("Quy trình SCADA v8.0 EXTREME", guide)

    def repair_all(self):
        if self.reputation < 200:
            self.log("Không đủ uy tín (cần 200) để gọi đội sửa chữa lớn!")
            return
        self.reputation -= 200
        self.rods_jammed = False
        self.mcp_airlock = [False] * 4
        self.mcp_health = [100.0] * 4
        self.mcp_seal_leak = [0.0] * 4
        self.cps_temp = 32.0
        self.radiation = 0.08
        self.hydrogen = max(0, self.hydrogen - 30)
        self.loop_integrity = [100.0, 100.0]
        self.primary_leak_rate = 0.0
        self.active_failures.clear()
        self.log("Đội bảo trì lớn đã can thiệp – thiết bị cơ bản được phục hồi.")

    def repair_mcp(self):
        if self.reputation < 80:
            self.log("Cần 80 uy tín để sửa MCP.")
            return
        self.reputation -= 80
        for i in range(4):
            self.mcp_health[i] = min(100.0, self.mcp_health[i] + 40)
            self.mcp_seal_leak[i] *= 0.3
            self.mcp_airlock[i] = False
        self.log("Sửa chữa MCP cục bộ hoàn tất.")

    # =========================================================================
    # OPERATOR ACTIONS
    # =========================================================================
    def check_dc(self):
        if self.bus_dc_voltage < 175.0:
            self.log("DC < 175V – mất điều khiển đóng cắt!", "ALARM")
            return False
        return True

    def move_rods(self, bank, delta):
        if not self.check_dc() or self.rods_jammed:
            if self.rods_jammed:
                self.log("Thanh bị kẹt do CPS quá nhiệt / mất làm mát!")
            return
        if bank == "manual":
            self.rod_manual = max(0.0, min(350.0, self.rod_manual + delta))
            self.log(f"Thanh thủ công → {self.rod_manual:.1f} cm")
        elif bank == "auto":
            self.rod_auto = max(0.0, min(350.0, self.rod_auto + delta))
            self.log(f"Thanh AR → {self.rod_auto:.1f} cm")

    def toggle_auto_rod(self):
        self.auto_rod = not self.auto_rod
        self.btn_auto.configure(text=f"🤖 AR MODE: {'ON' if self.auto_rod else 'OFF'}",
                                bg="#065f46" if self.auto_rod else "#1f2937",
                                fg="white" if self.auto_rod else "#94a3b8")
        self.log(f"Chế độ AR {'BẬT' if self.auto_rod else 'TẮT'}")

    def toggle_cps(self):
        if not self.check_dc():
            return
        self.cps_pump = not self.cps_pump
        self.log(f"Bơm CPS {'BẬT' if self.cps_pump else 'TẮT'}")

    def adjust_boron(self, delta):
        self.boron_ppm = max(0.0, min(2000.0, self.boron_ppm + delta))
        self.log(f"Boron → {self.boron_ppm:.0f} ppm")

    def adjust_steam_valve(self, delta):
        if "steam_valve" in self.stuck_valves:
            self.log("Van hơi bị kẹt!")
            return
        self.steam_valve = max(0.0, min(100.0, self.steam_valve + delta))
        self.log(f"Van hơi → {self.steam_valve:.0f}%")

    def trigger_az5(self):
        if self.az5_triggered:
            return
        self.az5_triggered = True
        self.az5_timer = 0.0
        self.graphite_tip_spike = True
        self.az_systems["AZ5"] = True
        self.screen_shake = 18
        self.raise_alarm("AZ-5 SCRAM KÍCH HOẠT – Graphite tip spike đang xảy ra!", "CRIT")
        self.reputation -= 40
        self.procedure_score -= 15

    def toggle_srt(self):
        if not self.check_dc():
            return
        self.srt_breaker = not self.srt_breaker
        self.log(f"SRT {'ĐÓNG' if self.srt_breaker else 'MỞ'}")

    def toggle_uat(self):
        if not self.check_dc():
            return
        if not self.uat_breaker and not (self.gen_excitation and self.turbine_rpm > 2700):
            self.log("Không thể đóng UAT – máy phát chưa sẵn sàng.")
            return
        self.uat_breaker = not self.uat_breaker
        self.log(f"UAT {'ĐÓNG' if self.uat_breaker else 'MỞ'}")

    def toggle_excitation(self):
        if not self.check_dc():
            return
        if not self.gen_excitation and self.turbine_rpm < 2800:
            self.log("RPM quá thấp để kích từ.")
            return
        self.gen_excitation = not self.gen_excitation
        self.log(f"Kích từ {'BẬT' if self.gen_excitation else 'TẮT'}")

    def toggle_main_breaker(self):
        if not self.check_dc():
            return
        if not self.main_breaker:
            if not self.gen_excitation or abs(self.turbine_rpm - 3000) > 80:
                self.log("Không hòa lưới – RPM lệch quá nhiều.")
                return
            if abs(self.synchro_angle) > 15:
                self.log("Góc lệch pha quá lớn – nguy cơ hư hỏng!", "ALARM")
                self.reputation -= 30
                self.turbine_health -= 8
        self.main_breaker = not self.main_breaker
        self.log(f"Máy cắt hòa lưới {'ĐÓNG' if self.main_breaker else 'MỞ'}")

    def toggle_edg(self, idx):
        st = self.edg_state[idx]
        if st == "OFF":
            self.edg_state[idx] = "STARTING"
            self.edg_timer[idx] = 0.0
            self.log(f"EDG-{idx+1} đang khởi động...")
        elif st in ("READY", "ONLINE"):
            self.edg_state[idx] = "OFF"
            self.log(f"EDG-{idx+1} tắt.")
        elif st == "FAILED":
            self.log(f"EDG-{idx+1} hỏng – cần sửa.")

    def toggle_dc_charger(self):
        self.dc_charger = not self.dc_charger
        self.log(f"Bộ nạp DC {'BẬT' if self.dc_charger else 'TẮT'}")

    def toggle_mcp(self, idx):
        if not self.check_dc() or not self.bus_6kv_ok:
            self.log("Không có điện 6kV / DC để khởi động MCP.")
            return
        if self.mcp_health[idx] < 25:
            self.log(f"MCP-{idx+1} hỏng nặng – không khởi động được.")
            return
        self.mcp_on[idx] = not self.mcp_on[idx]
        self.log(f"MCP-{idx+1} {'CHẠY' if self.mcp_on[idx] else 'TẮT'}")

    def cycle_mcp_speed(self):
        self.mcp_speed = (self.mcp_speed + 1) % 3
        names = ["THẤP 60%", "CHUẨN 100%", "QUÁ TẢI 135%"]
        self.log(f"Tốc độ MCP → {names[self.mcp_speed]}")

    def vent_mcp_airlock(self):
        self.mcp_airlock = [False] * 4
        self.log("Đã xả khí tất cả MCP.")

    def toggle_cwp(self):
        self.cwp_on = not self.cwp_on
        self.log(f"CWP {'CHẠY' if self.cwp_on else 'TẮT'}")

    def toggle_tower(self):
        self.tower_on = not self.tower_on
        self.log(f"Quạt tháp {'CHẠY' if self.tower_on else 'TẮT'}")

    def toggle_condensate(self):
        self.condensate_pump = not self.condensate_pump
        self.log(f"Bơm ngưng {'CHẠY' if self.condensate_pump else 'TẮT'}")

    def toggle_mfp(self, idx):
        self.mfp_on[idx] = not self.mfp_on[idx]
        self.log(f"MFP-{'A' if idx==0 else 'B'} {'CHẠY' if self.mfp_on[idx] else 'TẮT'}")

    def toggle_srv(self):
        self.srv_open = not self.srv_open
        self.log(f"SRV {'MỞ' if self.srv_open else 'ĐÓNG'}")

    def toggle_msiv(self):
        self.msiv_open = not self.msiv_open
        self.log(f"MSIV {'MỞ' if self.msiv_open else 'ĐÓNG'}")

    def toggle_eccs(self):
        if self.eccs_mode == "STANDBY":
            self.eccs_mode = "HPIS"
            self.eccs_armed = True
            self.log("ECCS chuyển sang HPIS thủ công.")
        else:
            self.eccs_mode = "STANDBY"
            self.eccs_flow = 0.0
            self.log("ECCS về STANDBY.")

    def toggle_containment(self):
        self.containment_isolated = not self.containment_isolated
        self.log(f"Containment {'CÔ LẬP' if self.containment_isolated else 'MỞ'}")

    def toggle_recombiner(self):
        self.recombiner_on = not self.recombiner_on
        self.log(f"Hydrogen recombiner {'BẬT' if self.recombiner_on else 'TẮT'}")

    # =========================================================================
    # PHYSICS ENGINE
    # =========================================================================
    def game_loop(self):
        if not self.running or self.core_destroyed:
            return
        self.ticks += 1
        dt = self.dt

        self.step_electrical(dt)
        self.step_neutronics(dt)
        self.step_thermal_hydraulics(dt)
        self.step_xenon_samarium(dt)
        self.step_mechanical_failures(dt)
        self.step_safety_systems(dt)

        # Trends
        self.trend_power.append(self.thermal_mw)
        self.trend_xenon.append(self.xenon)
        self.trend_temp.append(self.core_temp)
        self.trend_pressure.append(self.pressure)

        self.update_ui()
        if self.screen_shake > 0:
            self.screen_shake -= 1
            ox = self.base_x + random.randint(-4, 4)
            oy = self.base_y + random.randint(-3, 3)
            self.root.geometry(f"1680x980+{ox}+{oy}")
        else:
            self.root.geometry(f"1680x980+{self.base_x}+{self.base_y}")

        self.root.after(int(dt * 1000), self.game_loop)

    def step_electrical(self, dt):
        # EDG start sequence
        for i in range(2):
            if self.edg_state[i] == "STARTING":
                self.edg_timer[i] += dt
                if self.edg_timer[i] > 7.0 + random.uniform(0, 2):
                    if self.edg_health[i] > 40 and self.edg_fuel[i] > 5:
                        self.edg_state[i] = "READY"
                        self.log(f"EDG-{i+1} READY.")
                    else:
                        self.edg_state[i] = "FAILED"
                        self.raise_alarm(f"EDG-{i+1} khởi động thất bại!", "CRIT")
            if self.edg_state[i] == "ONLINE":
                self.edg_fuel[i] = max(0, self.edg_fuel[i] - 0.015 * dt)
                if self.edg_fuel[i] <= 0:
                    self.edg_state[i] = "FAILED"
                    self.raise_alarm(f"EDG-{i+1} hết dầu!", "CRIT")

        # Bus power logic
        has_srt = self.ext_grid_ok and self.srt_breaker
        has_uat = self.uat_breaker and self.gen_excitation and self.turbine_rpm > 2600
        has_edg = any(s == "ONLINE" or s == "READY" for s in self.edg_state)
        # operator must manually put READY → ONLINE by re-click or auto for simplicity
        for i in range(2):
            if self.edg_state[i] == "READY" and not self.bus_6kv_ok:
                self.edg_state[i] = "ONLINE"
                self.log(f"EDG-{i+1} tự ONLINE vì mất bus.")

        self.bus_6kv_ok = has_srt or has_uat or any(s == "ONLINE" for s in self.edg_state)
        self.bus_04kv_ok = self.bus_6kv_ok

        # DC bus
        if self.dc_charger and self.bus_6kv_ok:
            self.bus_dc_voltage = min(225.0, self.bus_dc_voltage + 1.2 * dt)
        else:
            drain = 0.35 * dt
            if not self.bus_6kv_ok:
                drain *= 2.5
            self.bus_dc_voltage = max(0.0, self.bus_dc_voltage - drain)

        # Generator output
        if self.main_breaker and self.gen_excitation and self.msiv_open:
            avail = min(self.thermal_mw * 0.33, 1500.0)
            self.grid_output_mw += (avail - self.grid_output_mw) * 0.08 * dt
        else:
            self.grid_output_mw *= 0.92

        # Frequency & synchro
        if self.main_breaker:
            load_err = self.grid_output_mw - self.grid_demand_mw
            self.ext_grid_freq = 50.0 + load_err * 0.0008
        self.synchro_angle = (self.synchro_angle + (self.turbine_rpm - 3000) * 0.12 * dt) % 360
        if self.synchro_angle > 180:
            self.synchro_angle -= 360
        self.synchro_diff = abs(self.synchro_angle)

        # Aux load
        self.aux_load_mw = 8.0
        self.aux_load_mw += sum(3.2 for on in self.mcp_on if on)
        self.aux_load_mw += 2.5 if self.cwp_on else 0
        self.aux_load_mw += 1.8 if self.tower_on else 0
        self.aux_load_mw += 1.2 * sum(1 for on in self.mfp_on if on)

    def step_neutronics(self, dt):
        if self.core_destroyed:
            return

        # --- Reactivity calculation (pcm) ---
        # Rods (withdrawn positive for manual/auto, AZ inserted = negative)
        rod_reac = (self.rod_manual * self.rod_worth_manual +
                    self.rod_auto * self.rod_worth_auto +
                    (350.0 - self.rod_az) * self.rod_worth_az * 0.01)  # AZ mostly inserted at 0
        # actually AZ=0 means fully inserted → full negative worth
        rod_reac = (self.rod_manual * self.rod_worth_manual / 350.0 * 350 +
                    self.rod_auto * self.rod_worth_auto / 350.0 * 350 +
                    (1.0 - self.rod_az / 350.0) * self.rod_worth_az * 350)

        # Void (positive)
        avg_void = sum(self.zone_void) / 3.0
        void_reac = avg_void * 100.0 * self.void_coeff_pcm

        # Doppler
        doppler = (self.core_temp - 300.0) * self.doppler_coeff

        # Graphite
        graphite_reac = (self.graphite_avg - 300.0) * self.graphite_coeff

        # Xenon & Samarium & Boron
        xe_reac = -self.xenon * 1.15
        sm_reac = -self.samarium * 0.55
        b_reac = self.boron_ppm * self.boron_worth

        # Graphite tip spike (first ~1.5 s of AZ-5)
        tip = 0.0
        if self.graphite_tip_spike and self.az5_triggered:
            tip = 850.0 * max(0, 1.0 - self.az5_timer / 1.6)
            if self.az5_timer > 1.8:
                self.graphite_tip_spike = False

        self.reactivity_pcm = rod_reac + void_reac + doppler + graphite_reac + xe_reac + sm_reac + b_reac + tip

        # Point kinetics (very simplified)
        rho = self.reactivity_pcm * 1e-5          # absolute
        if rho >= self.beta_eff * 0.95:
            # prompt critical – exponential runaway
            self.n_density *= math.exp(min(8.0, (rho - self.beta_eff) / self.prompt_neutron_lifetime * dt))
            if self.n_density > 50:
                self.core_destroyed = True
                self.meltdown = True
                self.raise_alarm("PROMPT CRITICAL – LÕI BỊ PHÁ HỦY!", "CRIT")
                self.reputation = 0
        else:
            # delayed approximation
            dn = ((rho - self.beta_eff) / self.prompt_neutron_lifetime * self.n_density +
                  self.lambda_d * self.c_delayed) * dt
            dc = (self.beta_eff / self.prompt_neutron_lifetime * self.n_density -
                  self.lambda_d * self.c_delayed) * dt
            self.n_density = max(1e-8, self.n_density + dn)
            self.c_delayed = max(0.0, self.c_delayed + dc)

        # Thermal power from neutron density (scaled)
        target_mw = self.n_density * 3200.0
        self.thermal_mw += (target_mw - self.thermal_mw) * 0.15 * dt
        self.thermal_mw = max(0.0, min(4500.0, self.thermal_mw))

        # Auto rod control
        if self.auto_rod and not self.az5_triggered and not self.rods_jammed:
            err = self.thermal_mw - (self.grid_demand_mw / 0.33 if self.main_breaker else 200.0)
            if abs(err) > 40:
                step = -2.5 if err > 0 else 2.5
                self.rod_auto = max(0, min(350, self.rod_auto + step * dt * 4))

        # AZ-5 insertion
        if self.az5_triggered:
            self.az5_timer += dt
            self.rod_az = min(350.0, self.rod_az + self.az5_insert_rate * dt)
            # also drive manual rods in
            self.rod_manual = max(0.0, self.rod_manual - 25.0 * dt)
            self.rod_auto = max(0.0, self.rod_auto - 20.0 * dt)

    def step_thermal_hydraulics(self, dt):
        # Flow from MCPs
        spd_factor = [0.60, 1.00, 1.35][self.mcp_speed]
        flow_a = 0.0
        flow_b = 0.0
        for i in range(4):
            if self.mcp_on[i] and not self.mcp_airlock[i] and self.mcp_health[i] > 20:
                f = 25.0 * spd_factor * (self.mcp_health[i] / 100.0)
                if i < 2:
                    flow_a += f
                else:
                    flow_b += f
                self.mcp_current[i] = 180 + random.uniform(-10, 15) * spd_factor
                self.mcp_vibration[i] = 0.8 + (2.5 if self.mcp_speed == 2 else 0) + random.uniform(0, 0.4)
                if self.mcp_health[i] < 70:
                    self.mcp_vibration[i] += 2.0
            else:
                self.mcp_current[i] = 0.0
                self.mcp_vibration[i] *= 0.9

        self.flow_loop[0] = flow_a
        self.flow_loop[1] = flow_b
        total_flow = flow_a + flow_b + 1e-6

        # Zone flows (rough)
        self.zone_flow = [total_flow * 0.4, total_flow * 0.35, total_flow * 0.25]

        # Void fraction (function of power / flow)
        for z in range(3):
            power_z = self.thermal_mw * self.zone_power_frac[z]
            cool = max(5.0, self.zone_flow[z])
            self.zone_void[z] = min(0.85, max(0.0, (power_z / cool - 3.5) * 0.04))
            # fuel temp
            self.zone_fuel_temp[z] += (power_z * 0.9 / cool - (self.zone_fuel_temp[z] - 40) * 0.02) * dt
            self.zone_fuel_temp[z] = max(40.0, min(2800.0, self.zone_fuel_temp[z]))
            # graphite
            self.zone_graphite_temp[z] += ((self.zone_fuel_temp[z] - self.zone_graphite_temp[z]) * 0.008 -
                                           (self.zone_graphite_temp[z] - 40) * 0.001) * dt

        self.core_temp = sum(self.zone_fuel_temp) / 3.0
        self.graphite_avg = sum(self.zone_graphite_temp) / 3.0

        # Pressure & steam generation
        steam_gen = self.thermal_mw * 0.42 * (0.6 + 0.4 * (1 - avg_void if (avg_void := sum(self.zone_void)/3) else 1))
        steam_out = 0.0
        if self.msiv_open:
            steam_out = (self.steam_valve / 100.0) * self.pressure * 55.0
        if self.srv_open:
            steam_out += self.pressure * 18.0

        # Primary leak
        if self.loop_integrity[0] < 80:
            self.primary_leak_rate = (80 - self.loop_integrity[0]) * 1.2
            steam_out += self.primary_leak_rate * 0.4
            self.radiation += self.primary_leak_rate * 0.002 * dt

        dP = (steam_gen - steam_out) * 0.0009 * dt
        self.pressure = max(0.05, min(18.0, self.pressure + dP))

        # Drum levels
        feed = 0.0
        if self.mfp_on[0] and self.deaerator_level > 10:
            feed += 28.0
        if self.mfp_on[1] and self.deaerator_level > 10:
            feed += 28.0
        for i in range(2):
            boil = steam_gen * 0.5 / max(1, (1 + self.zone_void[i]))
            leak = self.primary_leak_rate * 0.5 if i == 0 else 0
            self.drum_level[i] += (feed * 0.5 - boil - leak * 0.3) * 0.04 * dt
            self.drum_level[i] = max(0.0, min(100.0, self.drum_level[i]))
            self.drum_pressure[i] = self.pressure * (0.95 + 0.05 * random.random())

        # Secondary
        if self.cwp_on and self.tower_on:
            self.condenser_temp += (steam_out * 0.015 - (self.condenser_temp - 22) * 0.08) * dt
            self.condenser_vacuum = min(98.0, self.condenser_vacuum + 0.4 * dt)
        else:
            self.condenser_temp += steam_out * 0.04 * dt
            self.condenser_vacuum = max(40.0, self.condenser_vacuum - 1.5 * dt)
        self.condenser_temp = max(20.0, min(130.0, self.condenser_temp))

        if self.condensate_pump and self.condenser_vacuum > 70:
            self.deaerator_level = min(100.0, self.deaerator_level + 4.0 * dt)
        self.deaerator_level -= (feed * 0.03) * dt
        self.deaerator_level = max(0.0, min(100.0, self.deaerator_level))

        # Turbine
        if self.msiv_open and self.steam_valve > 1 and self.pressure > 1.5:
            target_rpm = min(3400, (self.steam_valve / 100) * self.pressure * 380)
            self.turbine_rpm += (target_rpm - self.turbine_rpm) * 0.12 * dt
        else:
            self.turbine_rpm *= 0.985
        self.turbine_rpm = max(0, self.turbine_rpm)
        self.turbine_vibration = 0.5 + abs(self.turbine_rpm - 3000) / 800 + random.uniform(0, 0.3)
        if self.turbine_health < 60:
            self.turbine_vibration += 3.0

        # CPS cooling
        if self.cps_pump and self.bus_6kv_ok:
            self.cps_flow = 12.0
            self.cps_temp += (self.core_temp * 0.02 - self.cps_temp * 0.15) * dt
        else:
            self.cps_flow = 0.0
            self.cps_temp += (self.core_temp * 0.08) * dt
        self.cps_temp = max(25.0, min(180.0, self.cps_temp))
        if self.cps_temp > 98.0:
            self.rods_jammed = True
            if "CPS OVERHEAT" not in self.active_failures:
                self.active_failures.append("CPS OVERHEAT – RODS JAMMED")
                self.raise_alarm("CPS quá nhiệt – thanh điều khiển kẹt!", "CRIT")

        # Hydrogen from radiolysis / high temp
        if self.core_temp > 600:
            self.hydrogen += (self.core_temp - 600) * 0.0008 * dt
        if self.recombiner_on:
            self.hydrogen = max(0, self.hydrogen - 0.8 * dt)
        if self.hydrogen > 45:
            self.raise_alarm("Nồng độ H₂ nguy hiểm trong containment!", "CRIT")

        # Radiation to control room
        if self.primary_leak_rate > 5 or self.core_temp > 1200:
            self.radiation += 0.05 * dt
        self.operator_dose_mSv += self.radiation * dt / 3600.0

        # Room temp
        self.room_temp += ((self.condenser_temp - 30) * 0.01 - 0.02) * dt

    def step_xenon_samarium(self, dt):
        # Simplified Xe-135 / I-135
        power_frac = min(1.5, self.thermal_mw / 3200.0)
        # Iodine production ∝ power, decay → Xe
        self.iodine += (power_frac * 2.8 - self.iodine * 0.035) * dt
        self.iodine = max(0, min(120, self.iodine))
        # Xenon: from I decay + direct, burned by flux
        burn = power_frac * 0.045 * self.xenon
        self.xenon += (self.iodine * 0.028 + power_frac * 0.4 - burn - self.xenon * 0.008) * dt
        self.xenon = max(0, min(150, self.xenon))

        # Samarium (simplified)
        self.promethium += (power_frac * 0.6 - self.promethium * 0.01) * dt
        self.samarium += (self.promethium * 0.008 - self.samarium * 0.002) * dt
        self.samarium = max(0, min(80, self.samarium))

    def step_mechanical_failures(self, dt):
        self.failure_timer += dt
        # Random MCP degradation
        for i in range(4):
            if self.mcp_on[i]:
                wear = 0.008 * dt * (1.5 if self.mcp_speed == 2 else 1.0)
                self.mcp_health[i] = max(0, self.mcp_health[i] - wear)
                if self.mcp_vibration[i] > 4.5 and random.random() < 0.002 * dt:
                    self.mcp_airlock[i] = True
                    self.raise_alarm(f"MCP-{i+1} airlock!", "HIGH")
                if self.mcp_health[i] < 35 and random.random() < 0.001 * dt:
                    self.mcp_on[i] = False
                    self.raise_alarm(f"MCP-{i+1} trip do hỏng!", "CRIT")
                    self.active_failures.append(f"MCP-{i+1} FAILED")

        # Loop integrity slow degradation under high pressure / vibration
        if self.pressure > 9.0 and random.random() < 0.0008 * dt:
            self.loop_integrity[random.randint(0, 1)] -= random.uniform(2, 8)
            self.raise_alarm("Phát hiện rò rỉ nhỏ vòng 1!", "HIGH")

        # Sensor drift
        if self.failure_timer > 30 and random.random() < 0.0005 * dt:
            k = random.choice(list(self.sensor_drift.keys()))
            self.sensor_drift[k] += random.uniform(-3, 3)
            self.log(f"Sensor drift: {k}")

        # Stuck valve occasional
        if random.random() < 0.0003 * dt and "steam_valve" not in self.stuck_valves:
            if random.random() < 0.4:
                self.stuck_valves.add("steam_valve")
                self.active_failures.append("STEAM VALVE STUCK")
                self.raise_alarm("Van hơi bị kẹt!", "HIGH")

        # Turbine health
        if self.turbine_vibration > 5:
            self.turbine_health = max(0, self.turbine_health - 0.05 * dt)

    def step_safety_systems(self, dt):
        # Automatic ECCS
        low_level = min(self.drum_level) < 18.0
        low_press = self.pressure < 4.2 and self.thermal_mw > 100
        if (low_level or low_press) and self.eccs_armed and self.eccs_mode == "STANDBY":
            self.eccs_mode = "HPIS"
            self.raise_alarm("ECCS TỰ ĐỘNG KÍCH HOẠT!", "CRIT")

        if self.eccs_mode in ("HPIS", "LPIS", "ACCUM") and self.eccs_tank > 0:
            self.eccs_flow = 45.0 if self.eccs_mode == "HPIS" else 70.0
            self.eccs_tank = max(0, self.eccs_tank - 0.12 * dt)
            for i in range(2):
                self.drum_level[i] = min(100, self.drum_level[i] + 1.8 * dt)
            if self.eccs_tank <= 0:
                self.eccs_mode = "EMPTY"
                self.raise_alarm("Bể ECCS cạn!", "CRIT")
        else:
            self.eccs_flow = 0.0

        # AZ-1 / AZ-2 auto (simplified)
        if self.thermal_mw > 3800 or self.core_temp > 1400:
            if not self.az5_triggered:
                self.trigger_az5()
                self.az_systems["AZ1"] = True

        # Meltdown progression
        if self.core_temp > 2200 and not self.meltdown:
            self.meltdown = True
            self.raise_alarm("NHIỆT ĐỘ LÕI > 2200°C – BẮT ĐẦU MELTDOWN!", "CRIT")
            self.reputation = max(0, self.reputation - 300)
        if self.core_temp > 2600:
            self.core_destroyed = True
            self.raise_alarm("LÕI PHÁ HỦY HOÀN TOÀN", "CRIT")

        # Reputation drain
        if len(self.active_failures) > 3:
            self.reputation = max(0, self.reputation - 0.05 * dt)
        if self.radiation > 5:
            self.reputation = max(0, self.reputation - 0.1 * dt)

    # =========================================================================
    # UI UPDATE
    # =========================================================================
    def update_ui(self):
        # Status
        if self.core_destroyed:
            st, col = "● LÕI PHÁ HỦY", "#7f1d1d"
        elif self.meltdown:
            st, col = "● MELTDOWN", "#dc2626"
        elif self.az5_triggered:
            st, col = "● AZ-5 SCRAM", "#f59e0b"
        elif self.thermal_mw > 50:
            st, col = "● ĐANG VẬN HÀNH", "#22c55e"
        else:
            st, col = "● AN TOÀN / NGUỘI", "#38bdf8"
        self.lbl_status.configure(text=st, fg=col)
        self.lbl_rep.configure(text=f"Uy tín: {self.reputation:.0f} | Điểm QT: {self.procedure_score}")
        self.lbl_dose.configure(text=f"Liều: {self.operator_dose_mSv:.2f} mSv")

        # Alarm banner
        if self.alarm_queue:
            txt = "  |  ".join(list(self.alarm_queue)[:3])
            self.alarm_banner.configure(text=txt, bg="#7f1d1d" if self.alarm_flash else "#450a0a")
            self.alarm_flash = not self.alarm_flash
        else:
            self.alarm_banner.configure(text="", bg="#070b10")

        # Overview labels
        avg_void = sum(self.zone_void) / 3 * 100
        core_txt = (
            f"Công suất nhiệt : {self.thermal_mw:7.1f} MW    |  n-density: {self.n_density:.3e}\n"
            f"Nhiệt độ nhiên liệu: {self.core_temp:6.1f} °C  |  Graphite: {self.graphite_avg:.0f} °C\n"
            f"Áp suất chính   : {self.pressure:6.2f} MPa   |  Void TB: {avg_void:.1f}%\n"
            f"Reactivity      : {self.reactivity_pcm:+7.0f} pcm  |  βeff: {self.beta_eff*100:.2f}%\n"
            f"Zone Tfuel      : {self.zone_fuel_temp[0]:.0f} / {self.zone_fuel_temp[1]:.0f} / {self.zone_fuel_temp[2]:.0f} °C"
        )
        self.lbl_ov_core.configure(text=core_txt)

        elec_txt = (
            f"Lưới 330kV : {'OK' if self.ext_grid_ok else 'MẤT'}  |  Freq: {self.ext_grid_freq:.2f} Hz\n"
            f"Bus 6kV    : {'CÓ ĐIỆN' if self.bus_6kv_ok else 'CHẾT'}  |  DC: {self.bus_dc_voltage:.1f} V\n"
            f"SRT/UAT    : {'Đ' if self.srt_breaker else 'M'}/{'Đ' if self.uat_breaker else 'M'}  |  "
            f"Exc/Main: {'ON' if self.gen_excitation else 'OFF'}/{'ĐÓNG' if self.main_breaker else 'MỞ'}\n"
            f"EDG        : {self.edg_state[0]} / {self.edg_state[1]}  |  Fuel: {self.edg_fuel[0]:.0f}%/{self.edg_fuel[1]:.0f}%\n"
            f"Phát lưới  : {self.grid_output_mw:.0f} / {self.grid_demand_mw:.0f} MW  |  Aux: {self.aux_load_mw:.1f} MW"
        )
        self.lbl_ov_elec.configure(text=elec_txt)

        cool_txt = (
            f"Flow Loop A/B : {self.flow_loop[0]:.0f} / {self.flow_loop[1]:.0f} %\n"
            f"Drum A/B level: {self.drum_level[0]:.1f}% / {self.drum_level[1]:.1f}%\n"
            f"Condenser     : {self.condenser_temp:.1f}°C  Vac {self.condenser_vacuum:.0f} kPa\n"
            f"Deaerator     : {self.deaerator_level:.1f}%  |  ECCS tank: {self.eccs_tank:.0f}%\n"
            f"Leak rate     : {self.primary_leak_rate:.1f}  |  H₂: {self.hydrogen:.1f}%"
        )
        self.lbl_ov_cool.configure(text=cool_txt)

        al_txt = "\n".join(list(self.alarm_queue)[:8]) or "Không có alarm"
        self.lbl_alarms.configure(text=al_txt)

        # Core tab
        self.lbl_core_detail.configure(text=core_txt)
        self.lbl_rod_m.configure(text=f"Manual: {self.rod_manual:.1f} cm | Kẹt: {'CÓ' if self.rods_jammed else 'KHÔNG'}")
        self.lbl_rod_a.configure(text=f"AR: {self.rod_auto:.1f} cm")
        self.lbl_rod_az.configure(text=f"AZ: {self.rod_az:.1f} cm (rút)")
        self.lbl_xe.configure(text=f"Xe: {self.xenon:.1f}  I: {self.iodine:.1f}  Sm: {self.samarium:.1f}  B: {self.boron_ppm:.0f} ppm")
        self.btn_cps.configure(text=f"💧 BƠM CPS: {'BẬT' if self.cps_pump else 'TẮT'}  ({self.cps_temp:.0f}°C)",
                               bg="#0284c7" if self.cps_pump else "#1f2937")

        # Primary
        self.lbl_primary.configure(text=(
            f"Tốc độ MCP: {['THẤP', 'CHUẨN', 'QUÁ TẢI'][self.mcp_speed]}  |  "
            f"Integrity Loop A/B: {self.loop_integrity[0]:.0f}% / {self.loop_integrity[1]:.0f}%"
        ))
        for i, b in enumerate(self.btn_mcps):
            if self.mcp_airlock[i]:
                b.configure(text=f"MCP-{i+1} KẸT KHÍ", bg="#b45309")
            elif self.mcp_on[i]:
                b.configure(text=f"MCP-{i+1} CHẠY", bg="#0284c7")
            else:
                b.configure(text=f"MCP-{i+1} TẮT", bg="#1f2937")
            self.lbl_mcp_info[i].configure(
                text=f"H{self.mcp_health[i]:.0f}% V{self.mcp_vibration[i]:.1f} L{self.mcp_seal_leak[i]:.1f}"
            )
        self.btn_mcp_spd.configure(text=f"⚙ Tốc độ MCP: {['THẤP 60%', 'CHUẨN 100%', 'QUÁ TẢI 135%'][self.mcp_speed]}")
        self.lbl_drums.configure(text=(
            f"Trống A: {self.drum_level[0]:.1f}% ({self.drum_pressure[0]:.2f} MPa)   |   "
            f"Trống B: {self.drum_level[1]:.1f}% ({self.drum_pressure[1]:.2f} MPa)"
        ))

        # Secondary
        self.lbl_sec.configure(text=(
            f"Condenser {self.condenser_temp:.1f}°C / Vac {self.condenser_vacuum:.0f}  |  "
            f"Deaerator {self.deaerator_level:.0f}%  |  Turbine health {self.turbine_health:.0f}%"
        ))
        self.btn_cwp.configure(text=f"🌊 CWP: {'CHẠY' if self.cwp_on else 'TẮT'}",
                               bg="#0284c7" if self.cwp_on else "#1f2937")
        self.btn_tower.configure(text=f"🌀 THÁP: {'CHẠY' if self.tower_on else 'TẮT'}",
                                 bg="#0284c7" if self.tower_on else "#1f2937")
        self.btn_cond.configure(text=f"💧 BƠM NGƯNG: {'CHẠY' if self.condensate_pump else 'TẮT'}",
                                bg="#059669" if self.condensate_pump else "#1f2937")
        self.btn_mfp_a.configure(text=f"⬆ MFP-A: {'CHẠY' if self.mfp_on[0] else 'TẮT'}",
                                 bg="#059669" if self.mfp_on[0] else "#1f2937")
        self.btn_mfp_b.configure(text=f"⬆ MFP-B: {'CHẠY' if self.mfp_on[1] else 'TẮT'}",
                                 bg="#059669" if self.mfp_on[1] else "#1f2937")
        self.lbl_turb.configure(text=f"RPM: {self.turbine_rpm:.0f}  |  Van hơi: {self.steam_valve:.0f}%  |  Vib: {self.turbine_vibration:.1f}")
        self.btn_srv.configure(text=f"💨 SRV: {'MỞ' if self.srv_open else 'ĐÓNG'}",
                               bg="#d97706" if self.srv_open else "#1f2937")
        self.btn_msiv.configure(text=f"🔒 MSIV: {'MỞ' if self.msiv_open else 'ĐÓNG'}",
                                bg="#065f46" if self.msiv_open else "#7f1d1d")

        # Electrical
        self.lbl_elec.configure(text=elec_txt)
        self.btn_srt.configure(text=f"SRT: {'ĐÓNG' if self.srt_breaker else 'MỞ'}",
                               bg="#065f46" if self.srt_breaker else "#1f2937")
        self.btn_uat.configure(text=f"UAT: {'ĐÓNG' if self.uat_breaker else 'MỞ'}",
                               bg="#065f46" if self.uat_breaker else "#1f2937")
        self.btn_exc.configure(text=f"KÍCH TỪ: {'BẬT' if self.gen_excitation else 'TẮT'}",
                               bg="#065f46" if self.gen_excitation else "#1f2937")
        self.btn_main.configure(text=f"HÒA LƯỚI 330kV: {'ĐÓNG' if self.main_breaker else 'MỞ'}",
                                bg="#065f46" if self.main_breaker else "#1f2937")
        self.btn_dc.configure(text=f"NẠP DC: {'BẬT' if self.dc_charger else 'TẮT'}",
                              bg="#065f46" if self.dc_charger else "#7f1d1d")
        for i, b in enumerate(self.btn_edg):
            st = self.edg_state[i]
            col = {"OFF": "#1f2937", "STARTING": "#b45309", "READY": "#0369a1",
                   "ONLINE": "#065f46", "FAILED": "#7f1d1d"}.get(st, "#1f2937")
            b.configure(text=f"EDG-{i+1}: {st}", bg=col)
        self.lbl_synchro.configure(text=f"Góc lệch pha: {self.synchro_angle:+.1f}°  (diff {self.synchro_diff:.1f}°)")

        # Safety
        self.lbl_safety.configure(text=(
            f"ECCS mode: {self.eccs_mode}  Flow: {self.eccs_flow:.0f}  Tank: {self.eccs_tank:.0f}%\n"
            f"AZ systems: {self.az_systems}  |  Containment: {'CÔ LẬP' if self.containment_isolated else 'MỞ'}\n"
            f"Radiation CR: {self.radiation:.2f} mSv/h  |  Room: {self.room_temp:.1f}°C"
        ))
        self.btn_eccs.configure(text=f"🚨 ECCS: {self.eccs_mode}",
                                bg="#dc2626" if self.eccs_mode != "STANDBY" else "#7f1d1d")
        self.btn_contain.configure(text=f"🏛 CONTAINMENT: {'CÔ LẬP' if self.containment_isolated else 'MỞ'}",
                                   bg="#7f1d1d" if self.containment_isolated else "#1f2937")
        self.btn_recomb.configure(text=f"H₂ RECOMBINER: {'BẬT' if self.recombiner_on else 'TẮT'}",
                                  bg="#065f46" if self.recombiner_on else "#1f2937")
        self.lbl_h2.configure(text=f"Hydrogen: {self.hydrogen:.1f}%   |   Active failures: {len(self.active_failures)}")
        self.lbl_failures.configure(text="\n".join(self.active_failures) or "Không có sự cố đang hoạt động")

        self.draw_schematic()
        self.draw_trends()

    def draw_schematic(self):
        c = self.canvas_schematic
        c.delete("all")
        w = c.winfo_width() or 520
        h = c.winfo_height() or 380
        cx, cy = w // 2, 160

        # Core
        col = "#1e293b"
        if self.core_temp > 1200:
            col = "#dc2626"
        elif self.core_temp > 500:
            col = "#d97706"
        elif self.thermal_mw > 100:
            col = "#0284c7"
        c.create_rectangle(cx - 50, cy - 60, cx + 50, cy + 60, fill=col, outline="#38bdf8", width=2)
        c.create_text(cx, cy, text=f"LÕI\n{self.thermal_mw:.0f} MW\n{self.core_temp:.0f}°C",
                      fill="white", font=("Consolas", 8, "bold"))

        # Drums
        for side, lvl, xoff in [("A", self.drum_level[0], -140), ("B", self.drum_level[1], 140)]:
            dx = cx + xoff
            c.create_rectangle(dx - 32, 70, dx + 32, 115, fill="#0f172a", outline="#64748b", width=2)
            fh = int(lvl / 100 * 40)
            c.create_rectangle(dx - 30, 113 - fh, dx + 30, 113, fill="#0284c7", outline="")
            c.create_text(dx, 58, text=f"TRỐNG {side}\n{lvl:.0f}%", fill="#bae6fd",
                          font=("Consolas", 7, "bold"))
            c.create_line(cx + (40 if xoff > 0 else -40), cy - 20, dx, 115, fill="#38bdf8", width=2)

        # MCPs
        coords = [(cx - 130, 280), (cx - 70, 280), (cx + 70, 280), (cx + 130, 280)]
        for i, (mx, my) in enumerate(coords):
            pcol = "#00ff88" if self.mcp_on[i] else ("#f59e0b" if self.mcp_airlock[i] else "#334155")
            c.create_oval(mx - 16, my - 16, mx + 16, my + 16, fill=pcol, outline="white")
            c.create_text(mx, my, text=f"M{i+1}", fill="#070b10", font=("Consolas", 8, "bold"))

        # Turbine
        c.create_polygon(cx - 45, 25, cx + 45, 12, cx + 45, 55, cx - 45, 42,
                         fill="#4c1d95", outline="#c084fc", width=2)
        c.create_text(cx, 35, text=f"TUABIN {self.turbine_rpm:.0f}", fill="white",
                      font=("Consolas", 7, "bold"))

        # Buses
        ac = "#00ff88" if self.bus_6kv_ok else "#ef4444"
        dc = "#38bdf8" if self.bus_dc_voltage >= 175 else "#ef4444"
        c.create_line(20, 330, w - 20, 330, fill=ac, width=4)
        c.create_text(90, 318, text=f"BUS 6kV {'ON' if self.bus_6kv_ok else 'DEAD'}",
                      fill=ac, font=("Consolas", 8, "bold"))
        c.create_line(20, 355, w - 20, 355, fill=dc, width=3)
        c.create_text(100, 345, text=f"DC {self.bus_dc_voltage:.0f}V", fill=dc, font=("Consolas", 8, "bold"))

    def draw_trends(self):
        c = self.canvas_trend
        c.delete("all")
        w = c.winfo_width() or 600
        h = c.winfo_height() or 400
        if w < 50 or h < 50:
            return

        def plot(data, y0, y1, color, label, max_val):
            if len(data) < 2:
                return
            pts = []
            n = len(data)
            for i, v in enumerate(data):
                x = 40 + (w - 50) * i / max(1, n - 1)
                y = y1 - (y1 - y0) * min(1.0, max(0.0, v / max_val))
                pts.extend([x, y])
            if len(pts) >= 4:
                c.create_line(*pts, fill=color, width=1.5)
            c.create_text(8, (y0 + y1) / 2, text=label, fill=color, font=("Consolas", 7), anchor="w")

        plot(self.trend_power, 10, h * 0.28, "#38bdf8", "MW", 3500)
        plot(self.trend_temp, h * 0.30, h * 0.55, "#f97316", "T°C", 2000)
        plot(self.trend_pressure, h * 0.57, h * 0.75, "#a78bfa", "MPa", 16)
        plot(self.trend_xenon, h * 0.77, h * 0.97, "#fbbf24", "Xe", 120)


if __name__ == "__main__":
    root = tk.Tk()
    app = RBMKSimulatorV8Extreme(root)
    root.mainloop()
