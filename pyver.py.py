import tkinter as tk
from tkinter import ttk, messagebox
import random
import math
from collections import deque


class RBMKSimulatorV9Apocalypse:
    def __init__(self, root):
        self.root = root
        self.root.title("⚛ RBMK-1500 SCADA v9.0 APOCALYPSE — 100-GROK CONSENSUS")
        self.base_x, self.base_y = 15, 10
        self.root.geometry(f"1720x1020+{self.base_x}+{self.base_y}")
        self.root.configure(bg="#06090e")
        self.root.minsize(1500, 900)

        self.init_variables()
        self.build_ui()
        self.bind_shortcuts()
        self.reset_simulation("standard")
        self.game_loop()

    # =========================================================================
    # STATE
    # =========================================================================
    def init_variables(self):
        self.running = True
        self.ticks = 0
        self.dt = 0.25
        self.reputation = 1500
        self.liability = 0          # 0-100, càng cao càng nguy
        self.scenario = "standard"
        self.meltdown = False
        self.core_destroyed = False
        self.graphite_fire = False
        self.hydrogen_detonated = False
        self.operator_dose_mSv = 0.0
        self.procedure_score = 100
        self.stress = 0.0           # operator stress 0-100
        self.last_action_time = 0

        # Electrical
        self.ext_grid_ok = True
        self.ext_grid_freq = 50.00
        self.srt_breaker = True
        self.uat_breaker = False
        self.gen_excitation = False
        self.main_breaker = False
        self.bus_6kv_ok = True
        self.bus_dc_voltage = 220.0
        self.dc_charger = True
        self.edg_state = ["OFF", "OFF"]
        self.edg_timer = [0.0, 0.0]
        self.edg_fuel = [100.0, 100.0]
        self.edg_health = [100.0, 100.0]
        self.grid_output_mw = 0.0
        self.aux_load_mw = 15.0
        self.grid_demand_mw = 600.0
        self.synchro_angle = 0.0
        self.synchro_diff = 0.0

        # Multi-zone + 2-group kinetics
        self.n_zones = 3
        self.zone_power_frac = [0.43, 0.34, 0.23]
        self.zone_void = [0.0, 0.0, 0.0]
        self.zone_fuel_temp = [50.0, 50.0, 50.0]
        self.zone_graphite_temp = [50.0, 50.0, 50.0]
        self.zone_flow = [0.0, 0.0, 0.0]
        self.zone_xe = [0.0, 0.0, 0.0]          # spatial xenon

        self.reactivity_pcm = 0.0
        self.beta1, self.beta2 = 0.0025, 0.0040   # 2-group
        self.lambda1, self.lambda2 = 0.0124, 0.0305
        self.n_density = 1e-6
        self.c1 = 0.0
        self.c2 = 0.0
        self.prompt_l = 0.001

        self.core_temp = 50.0
        self.graphite_avg = 50.0
        self.pressure = 0.10
        self.thermal_mw = 0.0
        self.void_coeff_pcm = +22.0
        self.doppler_coeff = -2.6
        self.graphite_coeff = +1.1

        self.iodine = 0.0
        self.xenon = 0.0
        self.samarium = 0.0
        self.promethium = 0.0
        self.boron_ppm = 0.0
        self.boron_worth = -8.2

        # Rods 3 banks
        self.rod_manual = 0.0
        self.rod_auto = 180.0
        self.rod_az = 0.0
        self.rods_jammed = False
        self.cps_pump = False
        self.cps_temp = 30.0
        self.auto_rod = False
        self.az5_triggered = False
        self.az5_timer = 0.0
        self.graphite_tip_spike = False
        self.az5_insert_rate = 38.0

        # Primary
        self.mcp_on = [False] * 4
        self.mcp_airlock = [False] * 4
        self.mcp_health = [100.0] * 4
        self.mcp_vibration = [0.0] * 4
        self.mcp_current = [0.0] * 4
        self.mcp_speed = 1
        self.drum_level = [55.0, 55.0]
        self.flow_loop = [0.0, 0.0]
        self.loop_integrity = [100.0, 100.0]
        self.primary_leak_rate = 0.0
        self.loca_level = 0          # 0 none, 1 small, 2 medium, 3 large

        # Secondary
        self.cwp_on = False
        self.tower_on = False
        self.condenser_temp = 26.0
        self.condenser_vacuum = 95.0
        self.condensate_pump = False
        self.deaerator_level = 60.0
        self.mfp_on = [False, False]
        self.steam_valve = 0.0
        self.turbine_rpm = 0.0
        self.turbine_health = 100.0
        self.turbine_vibration = 0.0
        self.srv_open = False
        self.msiv_open = True

        # Safety
        self.eccs_armed = True
        self.eccs_mode = "STANDBY"
        self.eccs_flow = 0.0
        self.eccs_tank = 100.0
        self.containment_isolated = False
        self.hydrogen = 0.0
        self.recombiner_on = False
        self.radiation = 0.06
        self.room_temp = 25.0
        self.az_systems = {"AZ1": False, "AZ2": False, "AZ5": False}

        # Failures & instruments
        self.active_failures = []
        self.cascade_queue = []
        self.sensor_drift = {"pressure": 0.0, "power": 0.0, "level": 0.0, "xe": 0.0}
        self.false_alarm_chance = 0.0
        self.stuck_valves = set()
        self.instrument_failed = set()

        # Procedure checklist (live)
        self.checklist = {
            "cps_on": False,
            "mcp_min2": False,
            "secondary_on": False,
            "rods_controlled": False,
            "sync_ok": False,
            "eccs_ready": True,
        }
        self.checklist_done = set()

        # Trends & logs
        self.black_box = deque(maxlen=200)
        self.alarm_queue = deque(maxlen=50)
        self.trend_power = deque(maxlen=200)
        self.trend_xenon = deque(maxlen=200)
        self.trend_temp = deque(maxlen=200)
        self.trend_pressure = deque(maxlen=200)
        self.trend_reactivity = deque(maxlen=200)

        self.alarm_flash = False
        self.screen_shake = 0

    # =========================================================================
    # UI
    # =========================================================================
    def build_ui(self):
        bg, panel = "#06090e", "#0c1219"
        accent, warn, danger, ok = "#38bdf8", "#f59e0b", "#ef4444", "#22c55e"

        header = tk.Frame(self.root, bg="#0f172a", pady=4, padx=8)
        header.pack(fill="x")
        tk.Label(header, text="⚛ RBMK-1500  •  SCADA v9.0 APOCALYPSE",
                 font=("Consolas", 14, "bold"), fg=accent, bg="#0f172a").pack(side="left")
        self.lbl_status = tk.Label(header, text="● AN TOÀN", font=("Consolas", 11, "bold"),
                                   fg=ok, bg="#0f172a", padx=10)
        self.lbl_status.pack(side="left")
        self.lbl_rep = tk.Label(header, text="Uy tín 1500 | Liability 0 | Stress 0",
                                font=("Consolas", 9), fg="#94a3b8", bg="#0f172a")
        self.lbl_rep.pack(side="left", padx=8)
        self.lbl_dose = tk.Label(header, text="Liều 0.00 mSv", font=("Consolas", 9),
                                 fg="#f87171", bg="#0f172a")
        self.lbl_dose.pack(side="left")

        bf = tk.Frame(header, bg="#0f172a")
        bf.pack(side="right")
        for txt, sc, col in [
            ("Chuẩn", "standard", "#1e293b"),
            ("Xe sâu", "night_test", "#3b1d2a"),
            ("SBO", "sbo", "#451a03"),
            ("26/04 FULL", "chernobyl", "#7f1d1d"),
            ("LOCA-3", "loca3", "#4c1d95"),
            ("Graphite Fire", "gfire", "#9a3412"),
        ]:
            tk.Button(bf, text=txt, bg=col, fg="white", font=("Consolas", 7, "bold"),
                      command=lambda s=sc: self.reset_simulation(s)).pack(side="left", padx=1)
        tk.Button(bf, text="📘 Checklist", bg="#064e3b", fg="#6ee7b7", font=("Consolas", 8, "bold"),
                  command=self.show_checklist).pack(side="left", padx=3)
        tk.Button(bf, text="🔧 Sửa lớn", bg="#1e3a8a", fg="white", font=("Consolas", 8, "bold"),
                  command=self.repair_all).pack(side="left", padx=2)

        self.alarm_banner = tk.Label(self.root, text="", font=("Consolas", 10, "bold"),
                                     fg="white", bg="#7f1d1d", pady=2)
        self.alarm_banner.pack(fill="x")

        self.nb = ttk.Notebook(self.root)
        self.nb.pack(fill="both", expand=True, padx=3, pady=3)
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("TNotebook", background=bg)
        style.configure("TNotebook.Tab", background="#1e293b", foreground="#94a3b8",
                        padding=[8, 3], font=("Consolas", 8, "bold"))
        style.map("TNotebook.Tab", background=[("selected", panel)],
                  foreground=[("selected", accent)])

        # Tabs
        self.tab_ov = tk.Frame(self.nb, bg=panel)
        self.nb.add(self.tab_ov, text=" TỔNG QUAN ")
        self.build_overview(self.tab_ov, panel, accent, ok, warn, danger)

        self.tab_core = tk.Frame(self.nb, bg=panel)
        self.nb.add(self.tab_core, text=" VÙNG HOẠT ")
        self.build_core(self.tab_core, panel, accent, ok, warn, danger)

        self.tab_pri = tk.Frame(self.nb, bg=panel)
        self.nb.add(self.tab_pri, text=" VÒNG 1 MCP ")
        self.build_primary(self.tab_pri, panel, accent, ok, warn, danger)

        self.tab_sec = tk.Frame(self.nb, bg=panel)
        self.nb.add(self.tab_sec, text=" TUABIN ")
        self.build_secondary(self.tab_sec, panel, accent, ok, warn, danger)

        self.tab_el = tk.Frame(self.nb, bg=panel)
        self.nb.add(self.tab_el, text=" ĐIỆN ")
        self.build_electrical(self.tab_el, panel, accent, ok, warn, danger)

        self.tab_safe = tk.Frame(self.nb, bg=panel)
        self.nb.add(self.tab_safe, text=" AN TOÀN ")
        self.build_safety(self.tab_safe, panel, accent, ok, warn, danger)

        self.tab_tr = tk.Frame(self.nb, bg=panel)
        self.nb.add(self.tab_tr, text=" TREND + LOG ")
        self.build_trends(self.tab_tr, panel, accent)

        self.tab_chk = tk.Frame(self.nb, bg=panel)
        self.nb.add(self.tab_chk, text=" CHECKLIST ")
        self.build_checklist_tab(self.tab_chk, panel, accent, ok)

    def build_overview(self, p, panel, accent, ok, warn, danger):
        left = tk.Frame(p, bg=panel, padx=4, pady=4)
        left.pack(side="left", fill="both", expand=True)
        right = tk.Frame(p, bg=panel, padx=4, pady=4)
        right.pack(side="right", fill="both", expand=True)
        self.lbl_ov_core = tk.Label(left, text="", font=("Consolas", 8), fg="#e2e8f0",
                                    bg="#080d14", justify="left", anchor="nw", padx=6, pady=4)
        self.lbl_ov_core.pack(fill="x")
        self.canvas_sch = tk.Canvas(left, bg="#080d14", height=400, highlightthickness=0)
        self.canvas_sch.pack(fill="both", expand=True, pady=2)
        self.lbl_ov_elec = tk.Label(right, text="", font=("Consolas", 8), fg="#e2e8f0",
                                    bg="#080d14", justify="left", anchor="nw", padx=6, pady=4)
        self.lbl_ov_elec.pack(fill="x")
        self.lbl_ov_cool = tk.Label(right, text="", font=("Consolas", 8), fg="#e2e8f0",
                                    bg="#080d14", justify="left", anchor="nw", padx=6, pady=4)
        self.lbl_ov_cool.pack(fill="x")
        self.lbl_alarms = tk.Label(right, text="", font=("Consolas", 8), fg="#fca5a5",
                                   bg="#1a0808", justify="left", anchor="nw", padx=4, pady=3)
        self.lbl_alarms.pack(fill="both", expand=True)

    def build_core(self, p, panel, accent, ok, warn, danger):
        self.lbl_core = tk.Label(p, text="", font=("Consolas", 8), fg="#e2e8f0",
                                 bg="#080d14", justify="left", anchor="nw", padx=6, pady=4)
        self.lbl_core.pack(fill="x", padx=4, pady=2)
        mid = tk.Frame(p, bg=panel, padx=6)
        mid.pack(fill="x")
        # Manual
        f1 = tk.LabelFrame(mid, text="THANH THỦ CÔNG", font=("Consolas", 8, "bold"), fg=warn, bg=panel)
        f1.pack(side="left", fill="both", expand=True, padx=2)
        self.lbl_rod_m = tk.Label(f1, text="0.0 cm", font=("Consolas", 9, "bold"), fg=ok, bg=panel)
        self.lbl_rod_m.pack()
        for t, d in [("⬇-40", -40), ("⬇-8", -8), ("⬆+8", 8), ("⬆+40", 40)]:
            tk.Button(f1, text=t, bg="#1e3a8a" if d < 0 else "#991b1b", fg="white",
                      font=("Consolas", 7, "bold"),
                      command=lambda dd=d: self.move_rods("manual", dd)).pack(side="left", expand=True, padx=1)
        # Auto
        f2 = tk.LabelFrame(mid, text="AR TỰ ĐỘNG", font=("Consolas", 8, "bold"), fg=accent, bg=panel)
        f2.pack(side="left", fill="both", expand=True, padx=2)
        self.lbl_rod_a = tk.Label(f2, text="180 cm", font=("Consolas", 9, "bold"), fg=ok, bg=panel)
        self.lbl_rod_a.pack()
        self.btn_auto = tk.Button(f2, text="AR: OFF", bg="#1f2937", fg="#94a3b8",
                                  font=("Consolas", 8, "bold"), command=self.toggle_auto)
        self.btn_auto.pack(fill="x", padx=3, pady=2)
        # AZ
        f3 = tk.LabelFrame(mid, text="AZ KHẨN CẤP", font=("Consolas", 8, "bold"), fg=danger, bg=panel)
        f3.pack(side="left", fill="both", expand=True, padx=2)
        self.lbl_rod_az = tk.Label(f3, text="AZ 0 cm", font=("Consolas", 9, "bold"), fg=ok, bg=panel)
        self.lbl_rod_az.pack()
        tk.Button(f3, text="☢ AZ-5 SCRAM", bg="#7f1d1d", fg="#fecaca",
                  font=("Consolas", 9, "bold"), command=self.trigger_az5).pack(fill="x", padx=3, pady=3)
        # CPS Boron Xe
        bot = tk.Frame(p, bg=panel, padx=6, pady=4)
        bot.pack(fill="x")
        self.btn_cps = tk.Button(bot, text="CPS: TẮT", bg="#1f2937", fg="white",
                                 font=("Consolas", 8, "bold"), command=self.toggle_cps)
        self.btn_cps.pack(side="left", padx=2)
        tk.Button(bot, text="+60ppm B", bg="#312e81", fg="#c7d2fe", font=("Consolas", 8),
                  command=lambda: self.adjust_boron(60)).pack(side="left", padx=1)
        tk.Button(bot, text="-60ppm B", bg="#1f2937", fg="#94a3b8", font=("Consolas", 8),
                  command=lambda: self.adjust_boron(-60)).pack(side="left", padx=1)
        self.lbl_xe = tk.Label(bot, text="Xe/I/Sm", font=("Consolas", 8), fg="#fbbf24", bg=panel)
        self.lbl_xe.pack(side="left", padx=10)

    def build_primary(self, p, panel, accent, ok, warn, danger):
        self.lbl_pri = tk.Label(p, text="", font=("Consolas", 8), fg="#e2e8f0",
                                bg="#080d14", justify="left", padx=6, pady=4)
        self.lbl_pri.pack(fill="x", padx=4)
        mf = tk.LabelFrame(p, text="4 MCP – Health / Vib / Airlock", font=("Consolas", 8, "bold"),
                           fg=accent, bg=panel, padx=4, pady=4)
        mf.pack(fill="x", padx=6, pady=3)
        self.btn_mcps, self.lbl_mcp = [], []
        row = tk.Frame(mf, bg=panel)
        row.pack(fill="x")
        for i in range(4):
            f = tk.Frame(row, bg=panel)
            f.pack(side="left", expand=True, fill="x", padx=2)
            b = tk.Button(f, text=f"MCP{i+1} OFF", bg="#1f2937", fg="white",
                          font=("Consolas", 7, "bold"), command=lambda x=i: self.toggle_mcp(x))
            b.pack(fill="x")
            self.btn_mcps.append(b)
            lb = tk.Label(f, text="H100 V0", font=("Consolas", 7), fg="#94a3b8", bg=panel)
            lb.pack()
            self.lbl_mcp.append(lb)
        cf = tk.Frame(p, bg=panel, padx=6)
        cf.pack(fill="x")
        self.btn_spd = tk.Button(cf, text="Tốc độ: CHUẨN", bg="#1e3a8a", fg="white",
                                 font=("Consolas", 8, "bold"), command=self.cycle_speed)
        self.btn_spd.pack(side="left", padx=2)
        tk.Button(cf, text="Xả khí", bg="#b45309", fg="white", font=("Consolas", 8),
                  command=self.vent_air).pack(side="left", padx=2)
        self.lbl_drums = tk.Label(p, text="", font=("Consolas", 8), fg="#bae6fd",
                                  bg="#080d14", padx=6, pady=3)
        self.lbl_drums.pack(fill="x", padx=4)

    def build_secondary(self, p, panel, accent, ok, warn, danger):
        self.lbl_sec = tk.Label(p, text="", font=("Consolas", 8), fg="#e2e8f0",
                                bg="#080d14", padx=6, pady=4)
        self.lbl_sec.pack(fill="x", padx=4)
        bf = tk.Frame(p, bg=panel, padx=6)
        bf.pack(fill="x")
        self.btn_cwp = tk.Button(bf, text="CWP", bg="#1f2937", fg="white", font=("Consolas", 8),
                                 command=self.toggle_cwp)
        self.btn_cwp.pack(side="left", padx=1)
        self.btn_tower = tk.Button(bf, text="Tháp", bg="#1f2937", fg="white", font=("Consolas", 8),
                                   command=self.toggle_tower)
        self.btn_tower.pack(side="left", padx=1)
        self.btn_cond = tk.Button(bf, text="Bơm ngưng", bg="#1f2937", fg="white", font=("Consolas", 8),
                                  command=self.toggle_cond)
        self.btn_cond.pack(side="left", padx=1)
        self.btn_mfp0 = tk.Button(bf, text="MFP-A", bg="#1f2937", fg="white", font=("Consolas", 8),
                                  command=lambda: self.toggle_mfp(0))
        self.btn_mfp0.pack(side="left", padx=1)
        self.btn_mfp1 = tk.Button(bf, text="MFP-B", bg="#1f2937", fg="white", font=("Consolas", 8),
                                  command=lambda: self.toggle_mfp(1))
        self.btn_mfp1.pack(side="left", padx=1)
        tf = tk.LabelFrame(p, text="Tuabin & Van", font=("Consolas", 8, "bold"), fg=accent, bg=panel)
        tf.pack(fill="x", padx=6, pady=4)
        self.lbl_turb = tk.Label(tf, text="RPM 0 | Van 0%", font=("Consolas", 9), fg=ok, bg=panel)
        self.lbl_turb.pack()
        for t, d in [("-15", -15), ("-5", -5), ("+5", 5), ("+15", 15)]:
            tk.Button(tf, text=t, bg="#1e3a8a" if int(t) < 0 else "#b45309", fg="white",
                      font=("Consolas", 8),
                      command=lambda dd=int(t): self.adjust_valve(dd)).pack(side="left", expand=True, padx=1)
        self.btn_srv = tk.Button(tf, text="SRV ĐÓNG", bg="#1f2937", fg="white", font=("Consolas", 8),
                                 command=self.toggle_srv)
        self.btn_srv.pack(fill="x", pady=2)
        self.btn_msiv = tk.Button(tf, text="MSIV MỞ", bg="#065f46", fg="white", font=("Consolas", 8),
                                  command=self.toggle_msiv)
        self.btn_msiv.pack(fill="x")

    def build_electrical(self, p, panel, accent, ok, warn, danger):
        self.lbl_el = tk.Label(p, text="", font=("Consolas", 8), fg="#e2e8f0",
                               bg="#080d14", padx=6, pady=4)
        self.lbl_el.pack(fill="x", padx=4)
        bf = tk.Frame(p, bg=panel, padx=6)
        bf.pack(fill="x")
        self.btn_srt = tk.Button(bf, text="SRT", bg="#065f46", fg="white", font=("Consolas", 8),
                                 command=self.toggle_srt)
        self.btn_srt.pack(side="left", padx=1)
        self.btn_uat = tk.Button(bf, text="UAT", bg="#1f2937", fg="white", font=("Consolas", 8),
                                 command=self.toggle_uat)
        self.btn_uat.pack(side="left", padx=1)
        self.btn_exc = tk.Button(bf, text="Kích từ", bg="#1f2937", fg="white", font=("Consolas", 8),
                                 command=self.toggle_exc)
        self.btn_exc.pack(side="left", padx=1)
        self.btn_main = tk.Button(bf, text="Hòa lưới", bg="#1f2937", fg="white", font=("Consolas", 8),
                                  command=self.toggle_main)
        self.btn_main.pack(side="left", padx=1)
        self.btn_dc = tk.Button(bf, text="Nạp DC", bg="#065f46", fg="white", font=("Consolas", 8),
                                command=self.toggle_dc)
        self.btn_dc.pack(side="left", padx=1)
        ef = tk.LabelFrame(p, text="EDG", font=("Consolas", 8, "bold"), fg=warn, bg=panel)
        ef.pack(fill="x", padx=6, pady=4)
        self.btn_edg = []
        for i in range(2):
            b = tk.Button(ef, text=f"EDG{i+1} OFF", bg="#1f2937", fg="white",
                          font=("Consolas", 8, "bold"), command=lambda x=i: self.toggle_edg(x))
            b.pack(side="left", expand=True, fill="x", padx=3)
            self.btn_edg.append(b)
        self.lbl_sync = tk.Label(p, text="Sync —", font=("Consolas", 8), fg="#a78bfa",
                                 bg="#080d14", padx=6, pady=3)
        self.lbl_sync.pack(fill="x", padx=4)

    def build_safety(self, p, panel, accent, ok, warn, danger):
        self.lbl_safe = tk.Label(p, text="", font=("Consolas", 8), fg="#e2e8f0",
                                 bg="#080d14", padx=6, pady=4)
        self.lbl_safe.pack(fill="x", padx=4)
        bf = tk.Frame(p, bg=panel, padx=6)
        bf.pack(fill="x")
        self.btn_eccs = tk.Button(bf, text="ECCS STANDBY", bg="#7f1d1d", fg="#fecaca",
                                  font=("Consolas", 8, "bold"), command=self.toggle_eccs)
        self.btn_eccs.pack(side="left", padx=2)
        self.btn_cont = tk.Button(bf, text="Containment", bg="#1f2937", fg="white",
                                  font=("Consolas", 8), command=self.toggle_contain)
        self.btn_cont.pack(side="left", padx=2)
        self.btn_rec = tk.Button(bf, text="H₂ Recombiner", bg="#1f2937", fg="white",
                                 font=("Consolas", 8), command=self.toggle_recomb)
        self.btn_rec.pack(side="left", padx=2)
        self.lbl_h2 = tk.Label(p, text="", font=("Consolas", 8), fg="#f87171",
                               bg="#080d14", padx=6, pady=3)
        self.lbl_h2.pack(fill="x", padx=4)
        ff = tk.LabelFrame(p, text="Sự cố & Cascade", font=("Consolas", 8, "bold"), fg=danger, bg=panel)
        ff.pack(fill="both", expand=True, padx=6, pady=4)
        self.lbl_fail = tk.Label(ff, text="Không có", font=("Consolas", 8), fg="#94a3b8",
                                 bg=panel, justify="left", anchor="nw")
        self.lbl_fail.pack(fill="both", expand=True)

    def build_trends(self, p, panel, accent):
        left = tk.Frame(p, bg=panel, padx=3, pady=3)
        left.pack(side="left", fill="both", expand=True)
        right = tk.Frame(p, bg=panel, padx=3, pady=3)
        right.pack(side="right", fill="both", expand=True)
        tk.Label(left, text="TREND MW / T / P / Xe / ρ", font=("Consolas", 8, "bold"),
                 fg=accent, bg=panel).pack(anchor="w")
        self.canvas_tr = tk.Canvas(left, bg="#080d14", height=440, highlightthickness=0)
        self.canvas_tr.pack(fill="both", expand=True)
        tk.Label(right, text="BLACK BOX / EVENT LOG", font=("Consolas", 8, "bold"),
                 fg=accent, bg=panel).pack(anchor="w")
        self.txt_log = tk.Text(right, bg="#080d14", fg="#86efac", font=("Consolas", 7),
                               height=30, state="disabled", wrap="word")
        self.txt_log.pack(fill="both", expand=True)

    def build_checklist_tab(self, p, panel, accent, ok):
        tk.Label(p, text="QUY TRÌNH BẮT BUỘC – Điểm live (bỏ sót = trừ uy tín + tăng liability)",
                 font=("Consolas", 9, "bold"), fg=accent, bg=panel).pack(anchor="w", padx=8, pady=4)
        self.lbl_chk = tk.Label(p, text="", font=("Consolas", 9), fg="#e2e8f0",
                                bg="#080d14", justify="left", anchor="nw", padx=8, pady=6)
        self.lbl_chk.pack(fill="both", expand=True, padx=6, pady=4)
        self.lbl_chk_score = tk.Label(p, text="Điểm quy trình: 100", font=("Consolas", 11, "bold"),
                                      fg=ok, bg=panel)
        self.lbl_chk_score.pack(pady=4)

    # =========================================================================
    # BIND / LOG / ALARM
    # =========================================================================
    def bind_shortcuts(self):
        self.root.bind("<Up>", lambda e: self.move_rods("manual", 8))
        self.root.bind("<Down>", lambda e: self.move_rods("manual", -8))
        self.root.bind("<Left>", lambda e: self.adjust_valve(-5))
        self.root.bind("<Right>", lambda e: self.adjust_valve(5))
        self.root.bind("<F5>", lambda e: self.trigger_az5())
        self.root.bind("<space>", lambda e: self.toggle_auto())

    def log(self, msg, level="INFO"):
        t = f"[{self.ticks:05d}s] {msg}"
        self.black_box.append((self.ticks, level, msg))
        try:
            self.txt_log.configure(state="normal")
            self.txt_log.insert("end", t + "\n")
            self.txt_log.see("end")
            self.txt_log.configure(state="disabled")
        except Exception:
            pass
        if level in ("ALARM", "CRIT"):
            self.alarm_queue.appendleft(f"{level}: {msg}")
            self.alarm_flash = True
            self.stress = min(100, self.stress + (8 if level == "CRIT" else 3))

    def raise_alarm(self, msg, prio="HIGH"):
        self.log(msg, "CRIT" if prio == "CRIT" else "ALARM")
        if prio == "CRIT":
            self.screen_shake = 14
            self.liability = min(100, self.liability + 4)

    # =========================================================================
    # RESET / GUIDE / REPAIR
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
            self.grid_demand_mw = 600
            self.log("Kịch bản chuẩn – mục tiêu 600 MW.")
        elif scenario == "night_test":
            self.grid_demand_mw = 200
            self.core_temp = 290
            self.graphite_avg = 450
            self.pressure = 6.6
            self.thermal_mw = 220
            self.xenon = 88
            self.iodine = 72
            self.rod_manual = 290
            self.rod_auto = 210
            self.cps_pump = True
            self.mcp_on = [True, True, True, True]
            self.cwp_on = self.tower_on = self.condensate_pump = True
            self.mfp_on = [True, True]
            self.steam_valve = 15
            self.turbine_rpm = 3000
            self.gen_excitation = self.main_breaker = self.uat_breaker = True
            self.srt_breaker = False
            self.n_density = 0.11
            self.log("Hố Xenon 88% – rút thanh nhanh = prompt critical!", "ALARM")
        elif scenario == "sbo":
            self.ext_grid_ok = False
            self.srt_breaker = False
            self.bus_6kv_ok = False
            self.core_temp = 330
            self.pressure = 7.3
            self.thermal_mw = 160
            self.rod_manual = 25
            self.grid_demand_mw = 0
            self.log("SBO hoàn toàn – EDG + DC là tất cả!", "CRIT")
        elif scenario == "chernobyl":
            self.grid_demand_mw = 200
            self.core_temp = 305
            self.graphite_avg = 510
            self.pressure = 6.9
            self.thermal_mw = 200
            self.xenon = 95
            self.iodine = 80
            self.rod_manual = 320
            self.rod_auto = 230
            self.cps_pump = True
            self.mcp_on = [True, True, False, False]
            self.mcp_speed = 0
            self.cwp_on = True
            self.steam_valve = 10
            self.turbine_rpm = 3000
            self.gen_excitation = self.main_breaker = self.uat_breaker = True
            self.n_density = 0.07
            self.log("26/04 FULL – Test tuabin, chỉ 2 MCP, Xenon cực sâu. Sẵn sàng thảm họa.", "CRIT")
        elif scenario == "loca3":
            self.core_temp = 320
            self.pressure = 7.1
            self.thermal_mw = 900
            self.rod_manual = 100
            self.loop_integrity[0] = 30
            self.loca_level = 3
            self.primary_leak_rate = 80
            self.mcp_on = [True] * 4
            self.log("LOCA lớn Loop A – mức nước giảm cực nhanh!", "CRIT")
        elif scenario == "gfire":
            self.core_temp = 380
            self.graphite_avg = 680
            self.pressure = 5.5
            self.thermal_mw = 400
            self.graphite_fire = True
            self.rod_manual = 80
            self.mcp_on = [True, True, True, False]
            self.log("Graphite đã bắt đầu cháy – nhiệt độ graphite > 650°C!", "CRIT")

    def show_checklist(self):
        msg = (
            "CHECKLIST BẮT BUỘC v9:\n"
            "1. CPS ON trước khi rút thanh\n"
            "2. ≥2 MCP mỗi loop trước khi lên công suất\n"
            "3. Secondary (CWP+Tháp+Cond+MFP) ON\n"
            "4. Giữ |reactivity| < 400 pcm khi lên công suất\n"
            "5. Đồng bộ góc < 12° trước hòa lưới\n"
            "6. ECCS armed\n\n"
            "Bỏ sót → trừ điểm quy trình + tăng liability."
        )
        messagebox.showinfo("Checklist v9 APOCALYPSE", msg)

    def repair_all(self):
        if self.reputation < 250:
            self.log("Cần 250 uy tín để sửa lớn.")
            return
        self.reputation -= 250
        self.rods_jammed = False
        self.mcp_airlock = [False] * 4
        self.mcp_health = [min(100, h + 50) for h in self.mcp_health]
        self.cps_temp = 30
        self.hydrogen = max(0, self.hydrogen - 40)
        self.loop_integrity = [min(100, x + 40) for x in self.loop_integrity]
        self.primary_leak_rate *= 0.2
        self.loca_level = max(0, self.loca_level - 1)
        self.active_failures.clear()
        self.stuck_valves.clear()
        self.instrument_failed.clear()
        self.log("Sửa chữa lớn hoàn tất.")

    # =========================================================================
    # ACTIONS
    # =========================================================================
    def check_dc(self):
        if self.bus_dc_voltage < 175:
            self.log("DC < 175V – mất điều khiển!", "ALARM")
            return False
        return True

    def move_rods(self, bank, delta):
        if not self.check_dc() or self.rods_jammed:
            return
        if bank == "manual":
            self.rod_manual = max(0, min(350, self.rod_manual + delta))
            self.log(f"Manual → {self.rod_manual:.0f} cm")
            if not self.cps_pump and delta > 0:
                self.procedure_score = max(0, self.procedure_score - 5)
                self.liability = min(100, self.liability + 2)
        elif bank == "auto":
            self.rod_auto = max(0, min(350, self.rod_auto + delta))

    def toggle_auto(self):
        self.auto_rod = not self.auto_rod
        self.btn_auto.configure(text=f"AR: {'ON' if self.auto_rod else 'OFF'}",
                                bg="#065f46" if self.auto_rod else "#1f2937",
                                fg="white" if self.auto_rod else "#94a3b8")

    def toggle_cps(self):
        if not self.check_dc():
            return
        self.cps_pump = not self.cps_pump
        if self.cps_pump:
            self.checklist_done.add("cps_on")
        self.log(f"CPS {'ON' if self.cps_pump else 'OFF'}")

    def adjust_boron(self, d):
        self.boron_ppm = max(0, min(2000, self.boron_ppm + d))
        self.log(f"Boron {self.boron_ppm:.0f} ppm")

    def adjust_valve(self, d):
        if "steam_valve" in self.stuck_valves:
            self.log("Van hơi kẹt!")
            return
        self.steam_valve = max(0, min(100, self.steam_valve + d))

    def trigger_az5(self):
        if self.az5_triggered:
            return
        self.az5_triggered = True
        self.az5_timer = 0
        self.graphite_tip_spike = True
        self.az_systems["AZ5"] = True
        self.screen_shake = 20
        self.raise_alarm("AZ-5 SCRAM – Graphite tip spike!", "CRIT")
        self.reputation -= 50
        self.procedure_score -= 20
        self.liability += 8

    def toggle_srt(self):
        if self.check_dc():
            self.srt_breaker = not self.srt_breaker

    def toggle_uat(self):
        if not self.check_dc():
            return
        if not self.uat_breaker and not (self.gen_excitation and self.turbine_rpm > 2700):
            self.log("UAT chưa sẵn sàng.")
            return
        self.uat_breaker = not self.uat_breaker

    def toggle_exc(self):
        if not self.check_dc():
            return
        if not self.gen_excitation and self.turbine_rpm < 2750:
            self.log("RPM thấp.")
            return
        self.gen_excitation = not self.gen_excitation

    def toggle_main(self):
        if not self.check_dc():
            return
        if not self.main_breaker:
            if abs(self.synchro_angle) > 12:
                self.raise_alarm("Hòa lưới lệch pha lớn!", "HIGH")
                self.turbine_health -= 10
                self.liability += 5
            else:
                self.checklist_done.add("sync_ok")
        self.main_breaker = not self.main_breaker

    def toggle_edg(self, i):
        st = self.edg_state[i]
        if st == "OFF":
            self.edg_state[i] = "STARTING"
            self.edg_timer[i] = 0
            self.log(f"EDG{i+1} starting...")
        elif st in ("READY", "ONLINE"):
            self.edg_state[i] = "OFF"
        elif st == "FAILED":
            self.log(f"EDG{i+1} hỏng.")

    def toggle_dc(self):
        self.dc_charger = not self.dc_charger

    def toggle_mcp(self, i):
        if not self.check_dc() or not self.bus_6kv_ok:
            self.log("Không có điện cho MCP.")
            return
        if self.mcp_health[i] < 20:
            self.log(f"MCP{i+1} hỏng nặng.")
            return
        self.mcp_on[i] = not self.mcp_on[i]
        if sum(self.mcp_on) >= 2:
            self.checklist_done.add("mcp_min2")

    def cycle_speed(self):
        self.mcp_speed = (self.mcp_speed + 1) % 3

    def vent_air(self):
        self.mcp_airlock = [False] * 4
        self.log("Xả khí MCP.")

    def toggle_cwp(self):
        self.cwp_on = not self.cwp_on

    def toggle_tower(self):
        self.tower_on = not self.tower_on

    def toggle_cond(self):
        self.condensate_pump = not self.condensate_pump

    def toggle_mfp(self, i):
        self.mfp_on[i] = not self.mfp_on[i]
        if any(self.mfp_on) and self.cwp_on and self.tower_on:
            self.checklist_done.add("secondary_on")

    def toggle_srv(self):
        self.srv_open = not self.srv_open

    def toggle_msiv(self):
        self.msiv_open = not self.msiv_open

    def toggle_eccs(self):
        if self.eccs_mode == "STANDBY":
            self.eccs_mode = "HPIS"
            self.checklist_done.add("eccs_ready")
        else:
            self.eccs_mode = "STANDBY"
            self.eccs_flow = 0

    def toggle_contain(self):
        self.containment_isolated = not self.containment_isolated

    def toggle_recomb(self):
        self.recombiner_on = not self.recombiner_on

    # =========================================================================
    # PHYSICS
    # =========================================================================
    def game_loop(self):
        if not self.running or self.core_destroyed:
            return
        self.ticks += 1
        dt = self.dt
        self.step_electrical(dt)
        self.step_neutronics(dt)
        self.step_thermal(dt)
        self.step_xe_sm(dt)
        self.step_failures(dt)
        self.step_safety(dt)
        self.update_checklist_score()

        self.trend_power.append(self.thermal_mw)
        self.trend_xenon.append(self.xenon)
        self.trend_temp.append(self.core_temp)
        self.trend_pressure.append(self.pressure)
        self.trend_reactivity.append(self.reactivity_pcm)

        self.update_ui()
        if self.screen_shake > 0:
            self.screen_shake -= 1
            self.root.geometry(f"1720x1020+{self.base_x + random.randint(-5,5)}+{self.base_y + random.randint(-4,4)}")
        else:
            self.root.geometry(f"1720x1020+{self.base_x}+{self.base_y}")
        self.root.after(int(dt * 1000), self.game_loop)

    def step_electrical(self, dt):
        for i in range(2):
            if self.edg_state[i] == "STARTING":
                self.edg_timer[i] += dt
                if self.edg_timer[i] > 6.5 + random.uniform(0, 2.5):
                    if self.edg_health[i] > 35 and self.edg_fuel[i] > 3:
                        self.edg_state[i] = "READY"
                        self.log(f"EDG{i+1} READY")
                    else:
                        self.edg_state[i] = "FAILED"
                        self.raise_alarm(f"EDG{i+1} fail start", "CRIT")
            if self.edg_state[i] == "ONLINE":
                self.edg_fuel[i] = max(0, self.edg_fuel[i] - 0.02 * dt)
                if self.edg_fuel[i] <= 0:
                    self.edg_state[i] = "FAILED"
                    self.raise_alarm(f"EDG{i+1} out of fuel", "CRIT")
            if self.edg_state[i] == "READY" and not self.bus_6kv_ok:
                self.edg_state[i] = "ONLINE"

        has_srt = self.ext_grid_ok and self.srt_breaker
        has_uat = self.uat_breaker and self.gen_excitation and self.turbine_rpm > 2550
        self.bus_6kv_ok = has_srt or has_uat or any(s == "ONLINE" for s in self.edg_state)

        if self.dc_charger and self.bus_6kv_ok:
            self.bus_dc_voltage = min(225, self.bus_dc_voltage + 1.5 * dt)
        else:
            drain = 0.4 * dt * (2.8 if not self.bus_6kv_ok else 1)
            self.bus_dc_voltage = max(0, self.bus_dc_voltage - drain)

        if self.main_breaker and self.gen_excitation and self.msiv_open:
            avail = min(self.thermal_mw * 0.34, 1600)
            self.grid_output_mw += (avail - self.grid_output_mw) * 0.1 * dt
        else:
            self.grid_output_mw *= 0.9

        if self.main_breaker:
            self.ext_grid_freq = 50 + (self.grid_output_mw - self.grid_demand_mw) * 0.0007
        self.synchro_angle = (self.synchro_angle + (self.turbine_rpm - 3000) * 0.14 * dt) % 360
        if self.synchro_angle > 180:
            self.synchro_angle -= 360
        self.synchro_diff = abs(self.synchro_angle)

        self.aux_load_mw = 9 + sum(3.4 for o in self.mcp_on if o) + (2.8 if self.cwp_on else 0) + (2.0 if self.tower_on else 0)

    def step_neutronics(self, dt):
        if self.core_destroyed:
            return
        # Reactivity
        rod_reac = (self.rod_manual / 350 * -7800 +
                    self.rod_auto / 350 * -6200 +
                    (1 - self.rod_az / 350) * -12000)
        avg_void = sum(self.zone_void) / 3
        void_reac = avg_void * 100 * self.void_coeff_pcm
        doppler = (self.core_temp - 280) * self.doppler_coeff
        graph_reac = (self.graphite_avg - 280) * self.graphite_coeff
        xe_reac = -self.xenon * 1.25 - sum(self.zone_xe) * 0.3
        sm_reac = -self.samarium * 0.6
        b_reac = self.boron_ppm * self.boron_worth
        tip = 0.0
        if self.graphite_tip_spike and self.az5_triggered:
            tip = 1100 * max(0, 1 - self.az5_timer / 1.5)
            if self.az5_timer > 1.7:
                self.graphite_tip_spike = False
        if self.graphite_fire:
            graph_reac += 180 + (self.graphite_avg - 600) * 0.4

        self.reactivity_pcm = rod_reac + void_reac + doppler + graph_reac + xe_reac + sm_reac + b_reac + tip

        # 2-group delayed
        rho = self.reactivity_pcm * 1e-5
        beta = self.beta1 + self.beta2
        if rho >= beta * 0.92:
            self.n_density *= math.exp(min(10, (rho - beta) / self.prompt_l * dt))
            if self.n_density > 80:
                self.core_destroyed = True
                self.meltdown = True
                self.raise_alarm("PROMPT CRITICAL – CORE DESTROYED", "CRIT")
                self.reputation = 0
                self.liability = 100
        else:
            dn = ((rho - beta) / self.prompt_l * self.n_density +
                  self.lambda1 * self.c1 + self.lambda2 * self.c2) * dt
            dc1 = (self.beta1 / self.prompt_l * self.n_density - self.lambda1 * self.c1) * dt
            dc2 = (self.beta2 / self.prompt_l * self.n_density - self.lambda2 * self.c2) * dt
            self.n_density = max(1e-9, self.n_density + dn)
            self.c1 = max(0, self.c1 + dc1)
            self.c2 = max(0, self.c2 + dc2)

        target = self.n_density * 3400
        self.thermal_mw += (target - self.thermal_mw) * 0.18 * dt
        self.thermal_mw = max(0, min(5000, self.thermal_mw))

        if self.auto_rod and not self.az5_triggered and not self.rods_jammed:
            err = self.thermal_mw - (self.grid_demand_mw / 0.33 if self.main_breaker else 180)
            if abs(err) > 50:
                self.rod_auto = max(0, min(350, self.rod_auto + (-3 if err > 0 else 3) * dt * 5))

        if self.az5_triggered:
            self.az5_timer += dt
            self.rod_az = min(350, self.rod_az + self.az5_insert_rate * dt)
            self.rod_manual = max(0, self.rod_manual - 28 * dt)
            self.rod_auto = max(0, self.rod_auto - 22 * dt)

        if abs(self.reactivity_pcm) < 350 and self.thermal_mw > 50:
            self.checklist_done.add("rods_controlled")

    def step_thermal(self, dt):
        spd = [0.55, 1.0, 1.4][self.mcp_speed]
        fa = fb = 0.0
        for i in range(4):
            if self.mcp_on[i] and not self.mcp_airlock[i] and self.mcp_health[i] > 15:
                f = 26 * spd * (self.mcp_health[i] / 100)
                if i < 2:
                    fa += f
                else:
                    fb += f
                self.mcp_vibration[i] = 0.7 + (3 if self.mcp_speed == 2 else 0) + random.uniform(0, 0.5)
                if self.mcp_health[i] < 60:
                    self.mcp_vibration[i] += 2.5
            else:
                self.mcp_vibration[i] *= 0.92
        self.flow_loop = [fa, fb]
        total = fa + fb + 1e-6
        self.zone_flow = [total * 0.42, total * 0.35, total * 0.23]

        for z in range(3):
            pz = self.thermal_mw * self.zone_power_frac[z]
            cool = max(4, self.zone_flow[z])
            self.zone_void[z] = min(0.9, max(0, (pz / cool - 3.2) * 0.045))
            self.zone_fuel_temp[z] += (pz * 0.95 / cool - (self.zone_fuel_temp[z] - 35) * 0.025) * dt
            self.zone_fuel_temp[z] = max(35, min(2900, self.zone_fuel_temp[z]))
            self.zone_graphite_temp[z] += ((self.zone_fuel_temp[z] - self.zone_graphite_temp[z]) * 0.01 -
                                           (self.zone_graphite_temp[z] - 35) * 0.0012) * dt
            if self.graphite_fire and self.zone_graphite_temp[z] > 600:
                self.zone_graphite_temp[z] += 8 * dt

        self.core_temp = sum(self.zone_fuel_temp) / 3
        self.graphite_avg = sum(self.zone_graphite_temp) / 3
        if self.graphite_avg > 700 and not self.graphite_fire:
            self.graphite_fire = True
            self.raise_alarm("GRAPHITE FIRE STARTED!", "CRIT")

        avg_void = sum(self.zone_void) / 3
        steam_gen = self.thermal_mw * 0.44 * (0.55 + 0.45 * (1 - avg_void))
        steam_out = 0
        if self.msiv_open:
            steam_out = (self.steam_valve / 100) * self.pressure * 58
        if self.srv_open:
            steam_out += self.pressure * 20
        if self.loca_level > 0:
            self.primary_leak_rate = [0, 12, 35, 90][self.loca_level]
            steam_out += self.primary_leak_rate * 0.5
            self.radiation += self.primary_leak_rate * 0.003 * dt

        self.pressure = max(0.05, min(19, self.pressure + (steam_gen - steam_out) * 0.001 * dt))

        feed = sum(30 for o in self.mfp_on if o and self.deaerator_level > 8)
        for i in range(2):
            boil = steam_gen * 0.5
            leak = self.primary_leak_rate * (0.7 if i == 0 else 0.3)
            self.drum_level[i] += (feed * 0.5 - boil - leak * 0.4) * 0.045 * dt
            self.drum_level[i] = max(0, min(100, self.drum_level[i]))

        if self.cwp_on and self.tower_on:
            self.condenser_temp += (steam_out * 0.012 - (self.condenser_temp - 20) * 0.09) * dt
            self.condenser_vacuum = min(98, self.condenser_vacuum + 0.5 * dt)
        else:
            self.condenser_temp += steam_out * 0.05 * dt
            self.condenser_vacuum = max(35, self.condenser_vacuum - 2 * dt)
        self.condenser_temp = max(18, min(135, self.condenser_temp))

        if self.condensate_pump and self.condenser_vacuum > 65:
            self.deaerator_level = min(100, self.deaerator_level + 5 * dt)
        self.deaerator_level = max(0, min(100, self.deaerator_level - feed * 0.035 * dt))

        if self.msiv_open and self.steam_valve > 2 and self.pressure > 1.2:
            tgt = min(3450, (self.steam_valve / 100) * self.pressure * 400)
            self.turbine_rpm += (tgt - self.turbine_rpm) * 0.14 * dt
        else:
            self.turbine_rpm *= 0.98
        self.turbine_rpm = max(0, self.turbine_rpm)
        self.turbine_vibration = 0.4 + abs(self.turbine_rpm - 3000) / 700 + random.uniform(0, 0.4)
        if self.turbine_health < 55:
            self.turbine_vibration += 3.5

        if self.cps_pump and self.bus_6kv_ok:
            self.cps_temp += (self.core_temp * 0.015 - self.cps_temp * 0.18) * dt
        else:
            self.cps_temp += self.core_temp * 0.09 * dt
        self.cps_temp = max(22, min(190, self.cps_temp))
        if self.cps_temp > 100:
            self.rods_jammed = True
            if "CPS HOT" not in self.active_failures:
                self.active_failures.append("CPS HOT – RODS JAMMED")
                self.raise_alarm("CPS quá nhiệt – thanh kẹt!", "CRIT")

        if self.core_temp > 550:
            self.hydrogen += (self.core_temp - 550) * 0.0012 * dt
        if self.recombiner_on:
            self.hydrogen = max(0, self.hydrogen - 1.1 * dt)
        if self.hydrogen > 55 and random.random() < 0.002 * dt and not self.hydrogen_detonated:
            self.hydrogen_detonated = True
            self.raise_alarm("H₂ DETONATION IN CONTAINMENT!", "CRIT")
            self.loop_integrity = [max(0, x - 40) for x in self.loop_integrity]
            self.reputation = max(0, self.reputation - 200)
            self.liability = min(100, self.liability + 25)
            self.screen_shake = 25

        if self.primary_leak_rate > 8 or self.core_temp > 1300:
            self.radiation += 0.08 * dt
        self.operator_dose_mSv += self.radiation * dt / 3600
        self.room_temp += ((self.condenser_temp - 28) * 0.012 - 0.015) * dt
        self.stress = max(0, self.stress - 0.15 * dt)

    def step_xe_sm(self, dt):
        pf = min(1.6, self.thermal_mw / 3200)
        self.iodine += (pf * 3.0 - self.iodine * 0.032) * dt
        self.iodine = max(0, min(130, self.iodine))
        burn = pf * 0.05 * self.xenon
        self.xenon += (self.iodine * 0.03 + pf * 0.45 - burn - self.xenon * 0.007) * dt
        self.xenon = max(0, min(160, self.xenon))
        for z in range(3):
            self.zone_xe[z] += (self.xenon * 0.02 * self.zone_power_frac[z] - self.zone_xe[z] * 0.01) * dt
        self.promethium += (pf * 0.7 - self.promethium * 0.012) * dt
        self.samarium += (self.promethium * 0.01 - self.samarium * 0.0025) * dt
        self.samarium = max(0, min(90, self.samarium))

    def step_failures(self, dt):
        for i in range(4):
            if self.mcp_on[i]:
                self.mcp_health[i] = max(0, self.mcp_health[i] - 0.01 * dt * (1.6 if self.mcp_speed == 2 else 1))
                if self.mcp_vibration[i] > 5 and random.random() < 0.003 * dt:
                    self.mcp_airlock[i] = True
                    self.raise_alarm(f"MCP{i+1} airlock", "HIGH")
                if self.mcp_health[i] < 30 and random.random() < 0.0015 * dt:
                    self.mcp_on[i] = False
                    self.raise_alarm(f"MCP{i+1} trip", "CRIT")
                    self.active_failures.append(f"MCP{i+1} FAILED")
                    self.cascade_queue.append(("mcp_fail", i))

        if self.pressure > 10 and random.random() < 0.001 * dt:
            idx = random.randint(0, 1)
            self.loop_integrity[idx] -= random.uniform(3, 12)
            if self.loop_integrity[idx] < 70 and self.loca_level < 1:
                self.loca_level = 1
                self.raise_alarm("Small LOCA detected", "HIGH")
            if self.loop_integrity[idx] < 40 and self.loca_level < 2:
                self.loca_level = 2
                self.raise_alarm("Medium LOCA!", "CRIT")
            if self.loop_integrity[idx] < 15:
                self.loca_level = 3
                self.raise_alarm("LARGE LOCA!", "CRIT")

        if random.random() < 0.0004 * dt and "steam_valve" not in self.stuck_valves:
            self.stuck_valves.add("steam_valve")
            self.active_failures.append("STEAM VALVE STUCK")
            self.raise_alarm("Van hơi kẹt", "HIGH")

        if random.random() < 0.0006 * dt:
            k = random.choice(list(self.sensor_drift))
            self.sensor_drift[k] += random.uniform(-4, 5)
            if abs(self.sensor_drift[k]) > 8:
                self.instrument_failed.add(k)
                self.raise_alarm(f"Instrument {k} failed / drift", "HIGH")

        if self.turbine_vibration > 6:
            self.turbine_health = max(0, self.turbine_health - 0.08 * dt)

        # Cascade processing
        while self.cascade_queue:
            ev, arg = self.cascade_queue.pop(0)
            if ev == "mcp_fail" and random.random() < 0.4:
                self.loop_integrity[arg // 2] -= 8
                self.log(f"Cascade: MCP fail → integrity drop")

    def step_safety(self, dt):
        if (min(self.drum_level) < 16 or (self.pressure < 3.8 and self.thermal_mw > 80)) and self.eccs_armed and self.eccs_mode == "STANDBY":
            self.eccs_mode = "HPIS"
            self.raise_alarm("ECCS AUTO START", "CRIT")

        if self.eccs_mode in ("HPIS", "LPIS") and self.eccs_tank > 0:
            self.eccs_flow = 50 if self.eccs_mode == "HPIS" else 75
            self.eccs_tank = max(0, self.eccs_tank - 0.15 * dt)
            for i in range(2):
                self.drum_level[i] = min(100, self.drum_level[i] + 2.2 * dt)
            if self.eccs_tank <= 0:
                self.eccs_mode = "EMPTY"
                self.raise_alarm("ECCS tank empty", "CRIT")
        else:
            self.eccs_flow = 0

        if (self.thermal_mw > 4000 or self.core_temp > 1500) and not self.az5_triggered:
            self.trigger_az5()
            self.az_systems["AZ1"] = True

        if self.core_temp > 2300 and not self.meltdown:
            self.meltdown = True
            self.raise_alarm("MELTDOWN BEGINS", "CRIT")
            self.reputation = max(0, self.reputation - 400)
            self.liability = min(100, self.liability + 30)
        if self.core_temp > 2700:
            self.core_destroyed = True
            self.raise_alarm("CORE DESTROYED", "CRIT")

        if len(self.active_failures) > 4:
            self.reputation = max(0, self.reputation - 0.08 * dt)
        if self.radiation > 8:
            self.reputation = max(0, self.reputation - 0.15 * dt)
            self.liability = min(100, self.liability + 0.05 * dt)

    def update_checklist_score(self):
        score = 100
        required = ["cps_on", "mcp_min2", "secondary_on", "rods_controlled", "eccs_ready"]
        for r in required:
            if r not in self.checklist_done:
                score -= 12
        if "sync_ok" not in self.checklist_done and self.main_breaker:
            score -= 15
        self.procedure_score = max(0, min(100, score))
        if self.procedure_score < 50 and self.ticks % 40 == 0:
            self.liability = min(100, self.liability + 1)

    # =========================================================================
    # UI UPDATE
    # =========================================================================
    def update_ui(self):
        if self.core_destroyed:
            st, col = "● CORE DESTROYED", "#7f1d1d"
        elif self.hydrogen_detonated:
            st, col = "● H₂ DETONATION", "#9f1239"
        elif self.meltdown:
            st, col = "● MELTDOWN", "#dc2626"
        elif self.graphite_fire:
            st, col = "● GRAPHITE FIRE", "#ea580c"
        elif self.az5_triggered:
            st, col = "● AZ-5 SCRAM", "#f59e0b"
        elif self.thermal_mw > 40:
            st, col = "● OPERATING", "#22c55e"
        else:
            st, col = "● COLD / SAFE", "#38bdf8"
        self.lbl_status.configure(text=st, fg=col)
        self.lbl_rep.configure(text=f"Uy tín {self.reputation:.0f} | Liability {self.liability:.0f} | Stress {self.stress:.0f}")
        self.lbl_dose.configure(text=f"Liều {self.operator_dose_mSv:.2f} mSv")

        if self.alarm_queue:
            self.alarm_banner.configure(text="  |  ".join(list(self.alarm_queue)[:3]),
                                        bg="#7f1d1d" if self.alarm_flash else "#3f0a0a")
            self.alarm_flash = not self.alarm_flash
        else:
            self.alarm_banner.configure(text="", bg="#06090e")

        # Display values with possible drift
        disp_p = self.pressure + self.sensor_drift.get("pressure", 0)
        disp_mw = self.thermal_mw + self.sensor_drift.get("power", 0)
        disp_xe = self.xenon + self.sensor_drift.get("xe", 0)

        avg_void = sum(self.zone_void) / 3 * 100
        core_txt = (
            f"Pth {disp_mw:7.0f} MW  n={self.n_density:.2e}  ρ={self.reactivity_pcm:+.0f} pcm\n"
            f"Tfuel {self.core_temp:.0f}°C  Graphite {self.graphite_avg:.0f}°C  {'FIRE!' if self.graphite_fire else ''}\n"
            f"P {disp_p:.2f} MPa  Void {avg_void:.1f}%  LOCA lv {self.loca_level}\n"
            f"Zone T {self.zone_fuel_temp[0]:.0f}/{self.zone_fuel_temp[1]:.0f}/{self.zone_fuel_temp[2]:.0f}"
        )
        self.lbl_ov_core.configure(text=core_txt)
        self.lbl_core.configure(text=core_txt)

        elec = (
            f"Grid {'OK' if self.ext_grid_ok else 'DEAD'}  f={self.ext_grid_freq:.2f} Hz\n"
            f"6kV {'ON' if self.bus_6kv_ok else 'OFF'}  DC {self.bus_dc_voltage:.0f}V\n"
            f"SRT/UAT {'Đ' if self.srt_breaker else 'M'}/{'Đ' if self.uat_breaker else 'M'}  "
            f"Exc/Main {'ON' if self.gen_excitation else 'OFF'}/{'Đ' if self.main_breaker else 'M'}\n"
            f"EDG {self.edg_state[0]}/{self.edg_state[1]}  Out {self.grid_output_mw:.0f}/{self.grid_demand_mw:.0f} MW"
        )
        self.lbl_ov_elec.configure(text=elec)
        self.lbl_el.configure(text=elec)

        cool = (
            f"Flow A/B {self.flow_loop[0]:.0f}/{self.flow_loop[1]:.0f}\n"
            f"Drum {self.drum_level[0]:.0f}% / {self.drum_level[1]:.0f}%\n"
            f"Cond {self.condenser_temp:.0f}°C Vac {self.condenser_vacuum:.0f}\n"
            f"Leak {self.primary_leak_rate:.0f}  H₂ {self.hydrogen:.1f}%  {'DETONATED' if self.hydrogen_detonated else ''}"
        )
        self.lbl_ov_cool.configure(text=cool)
        self.lbl_alarms.configure(text="\n".join(list(self.alarm_queue)[:10]) or "No alarms")

        self.lbl_rod_m.configure(text=f"{self.rod_manual:.0f} cm | Kẹt {'CÓ' if self.rods_jammed else 'NO'}")
        self.lbl_rod_a.configure(text=f"{self.rod_auto:.0f} cm")
        self.lbl_rod_az.configure(text=f"AZ {self.rod_az:.0f} cm")
        self.lbl_xe.configure(text=f"Xe {disp_xe:.0f}  I {self.iodine:.0f}  Sm {self.samarium:.0f}  B {self.boron_ppm:.0f}")
        self.btn_cps.configure(text=f"CPS {'ON' if self.cps_pump else 'OFF'} ({self.cps_temp:.0f}°C)",
                               bg="#0284c7" if self.cps_pump else "#1f2937")

        self.lbl_pri.configure(text=f"Speed {['LOW','NOM','OVL'][self.mcp_speed]}  Integrity {self.loop_integrity[0]:.0f}/{self.loop_integrity[1]:.0f}")
        for i, b in enumerate(self.btn_mcps):
            if self.mcp_airlock[i]:
                b.configure(text=f"MCP{i+1} AIR", bg="#b45309")
            elif self.mcp_on[i]:
                b.configure(text=f"MCP{i+1} ON", bg="#0284c7")
            else:
                b.configure(text=f"MCP{i+1} OFF", bg="#1f2937")
            self.lbl_mcp[i].configure(text=f"H{self.mcp_health[i]:.0f} V{self.mcp_vibration[i]:.1f}")
        self.btn_spd.configure(text=f"Tốc độ: {['THẤP','CHUẨN','QUÁ TẢI'][self.mcp_speed]}")
        self.lbl_drums.configure(text=f"Trống A/B: {self.drum_level[0]:.0f}% / {self.drum_level[1]:.0f}%")

        self.lbl_sec.configure(text=f"Cond {self.condenser_temp:.0f}°C  Dea {self.deaerator_level:.0f}%  TurbH {self.turbine_health:.0f}%")
        self.btn_cwp.configure(text=f"CWP {'ON' if self.cwp_on else 'OFF'}", bg="#0284c7" if self.cwp_on else "#1f2937")
        self.btn_tower.configure(text=f"Tháp {'ON' if self.tower_on else 'OFF'}", bg="#0284c7" if self.tower_on else "#1f2937")
        self.btn_cond.configure(text=f"Ngưng {'ON' if self.condensate_pump else 'OFF'}", bg="#059669" if self.condensate_pump else "#1f2937")
        self.btn_mfp0.configure(text=f"MFP-A {'ON' if self.mfp_on[0] else 'OFF'}", bg="#059669" if self.mfp_on[0] else "#1f2937")
        self.btn_mfp1.configure(text=f"MFP-B {'ON' if self.mfp_on[1] else 'OFF'}", bg="#059669" if self.mfp_on[1] else "#1f2937")
        self.lbl_turb.configure(text=f"RPM {self.turbine_rpm:.0f} | Van {self.steam_valve:.0f}% | Vib {self.turbine_vibration:.1f}")
        self.btn_srv.configure(text=f"SRV {'MỞ' if self.srv_open else 'ĐÓNG'}", bg="#d97706" if self.srv_open else "#1f2937")
        self.btn_msiv.configure(text=f"MSIV {'MỞ' if self.msiv_open else 'ĐÓNG'}", bg="#065f46" if self.msiv_open else "#7f1d1d")

        self.btn_srt.configure(text=f"SRT {'Đ' if self.srt_breaker else 'M'}", bg="#065f46" if self.srt_breaker else "#1f2937")
        self.btn_uat.configure(text=f"UAT {'Đ' if self.uat_breaker else 'M'}", bg="#065f46" if self.uat_breaker else "#1f2937")
        self.btn_exc.configure(text=f"Exc {'ON' if self.gen_excitation else 'OFF'}", bg="#065f46" if self.gen_excitation else "#1f2937")
        self.btn_main.configure(text=f"Main {'Đ' if self.main_breaker else 'M'}", bg="#065f46" if self.main_breaker else "#1f2937")
        self.btn_dc.configure(text=f"DC {'ON' if self.dc_charger else 'OFF'}", bg="#065f46" if self.dc_charger else "#7f1d1d")
        for i, b in enumerate(self.btn_edg):
            st = self.edg_state[i]
            col = {"OFF": "#1f2937", "STARTING": "#b45309", "READY": "#0369a1",
                   "ONLINE": "#065f46", "FAILED": "#7f1d1d"}.get(st, "#1f2937")
            b.configure(text=f"EDG{i+1} {st}", bg=col)
        self.lbl_sync.configure(text=f"Góc lệch {self.synchro_angle:+.1f}° (diff {self.synchro_diff:.1f}°)")

        self.lbl_safe.configure(text=(
            f"ECCS {self.eccs_mode} flow {self.eccs_flow:.0f} tank {self.eccs_tank:.0f}%\n"
            f"AZ {self.az_systems}  Cont {'ISO' if self.containment_isolated else 'OPEN'}\n"
            f"Rad {self.radiation:.1f} mSv/h  Room {self.room_temp:.0f}°C"
        ))
        self.btn_eccs.configure(text=f"ECCS {self.eccs_mode}", bg="#dc2626" if self.eccs_mode != "STANDBY" else "#7f1d1d")
        self.btn_cont.configure(text=f"Cont {'ISO' if self.containment_isolated else 'OPEN'}",
                                bg="#7f1d1d" if self.containment_isolated else "#1f2937")
        self.btn_rec.configure(text=f"H₂ Rec {'ON' if self.recombiner_on else 'OFF'}",
                               bg="#065f46" if self.recombiner_on else "#1f2937")
        self.lbl_h2.configure(text=f"H₂ {self.hydrogen:.1f}%  Failures {len(self.active_failures)}  Cascade pending {len(self.cascade_queue)}")
        self.lbl_fail.configure(text="\n".join(self.active_failures) or "Không có sự cố")

        # Checklist
        chk_lines = []
        for k, label in [
            ("cps_on", "1. CPS ON"),
            ("mcp_min2", "2. ≥2 MCP"),
            ("secondary_on", "3. Secondary ON"),
            ("rods_controlled", "4. Reactivity controlled"),
            ("sync_ok", "5. Sync OK before grid"),
            ("eccs_ready", "6. ECCS ready"),
        ]:
            done = k in self.checklist_done
            chk_lines.append(f"{'✓' if done else '✗'} {label}")
        self.lbl_chk.configure(text="\n".join(chk_lines))
        self.lbl_chk_score.configure(text=f"Điểm quy trình: {self.procedure_score}   |   Liability: {self.liability:.0f}")

        self.draw_schematic()
        self.draw_trends()

    def draw_schematic(self):
        c = self.canvas_sch
        c.delete("all")
        w = c.winfo_width() or 540
        h = c.winfo_height() or 400
        cx, cy = w // 2, 150
        col = "#1e293b"
        if self.core_destroyed or self.meltdown:
            col = "#7f1d1d"
        elif self.graphite_fire:
            col = "#ea580c"
        elif self.core_temp > 900:
            col = "#dc2626"
        elif self.thermal_mw > 80:
            col = "#0284c7"
        c.create_rectangle(cx - 48, cy - 55, cx + 48, cy + 55, fill=col, outline="#38bdf8", width=2)
        c.create_text(cx, cy, text=f"CORE\n{self.thermal_mw:.0f}MW\n{self.core_temp:.0f}°C",
                      fill="white", font=("Consolas", 8, "bold"))
        for side, lvl, xo in [("A", self.drum_level[0], -135), ("B", self.drum_level[1], 135)]:
            dx = cx + xo
            c.create_rectangle(dx - 30, 65, dx + 30, 108, fill="#0f172a", outline="#64748b", width=2)
            fh = int(lvl / 100 * 38)
            c.create_rectangle(dx - 28, 106 - fh, dx + 28, 106, fill="#0284c7", outline="")
            c.create_text(dx, 52, text=f"{side} {lvl:.0f}%", fill="#bae6fd", font=("Consolas", 7, "bold"))
        coords = [(cx - 125, 270), (cx - 65, 270), (cx + 65, 270), (cx + 125, 270)]
        for i, (mx, my) in enumerate(coords):
            pc = "#00ff88" if self.mcp_on[i] else ("#f59e0b" if self.mcp_airlock[i] else "#334155")
            c.create_oval(mx - 14, my - 14, mx + 14, my + 14, fill=pc, outline="white")
            c.create_text(mx, my, text=f"M{i+1}", fill="#06090e", font=("Consolas", 7, "bold"))
        c.create_polygon(cx - 42, 20, cx + 42, 8, cx + 42, 48, cx - 42, 36,
                         fill="#4c1d95", outline="#c084fc", width=2)
        c.create_text(cx, 30, text=f"TURB {self.turbine_rpm:.0f}", fill="white", font=("Consolas", 7, "bold"))
        ac = "#00ff88" if self.bus_6kv_ok else "#ef4444"
        dc = "#38bdf8" if self.bus_dc_voltage >= 175 else "#ef4444"
        c.create_line(15, 320, w - 15, 320, fill=ac, width=3)
        c.create_text(80, 308, text=f"6kV {'ON' if self.bus_6kv_ok else 'DEAD'}", fill=ac, font=("Consolas", 7, "bold"))
        c.create_line(15, 345, w - 15, 345, fill=dc, width=2)
        c.create_text(90, 335, text=f"DC {self.bus_dc_voltage:.0f}V", fill=dc, font=("Consolas", 7, "bold"))

    def draw_trends(self):
        c = self.canvas_tr
        c.delete("all")
        w = c.winfo_width() or 620
        h = c.winfo_height() or 440
        if w < 40 or h < 40:
            return

        def plot(data, y0, y1, color, label, mx):
            if len(data) < 2:
                return
            pts = []
            n = len(data)
            for i, v in enumerate(data):
                x = 35 + (w - 45) * i / max(1, n - 1)
                y = y1 - (y1 - y0) * min(1, max(0, v / mx))
                pts.extend([x, y])
            if len(pts) >= 4:
                c.create_line(*pts, fill=color, width=1.4)
            c.create_text(4, (y0 + y1) / 2, text=label, fill=color, font=("Consolas", 6), anchor="w")

        plot(self.trend_power, 5, h * 0.22, "#38bdf8", "MW", 4000)
        plot(self.trend_temp, h * 0.24, h * 0.42, "#f97316", "T", 2500)
        plot(self.trend_pressure, h * 0.44, h * 0.58, "#a78bfa", "P", 18)
        plot(self.trend_xenon, h * 0.60, h * 0.74, "#fbbf24", "Xe", 140)
        plot(self.trend_reactivity, h * 0.76, h * 0.96, "#f472b6", "ρ", 2000)


if __name__ == "__main__":
    root = tk.Tk()
    app = RBMKSimulatorV9Apocalypse(root)
    root.mainloop()
