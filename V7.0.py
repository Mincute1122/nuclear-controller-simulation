import tkinter as tk
from tkinter import ttk, messagebox
import random
import math
from collections import deque

class RBMKSimulatorV4:
    def __init__(self, root):
        self.root = root
        self.root.title("⚛ TRUNG TÂM ĐIỀU KHIỂN RBMK-1500 (SCADA v4.0 PRO)")
        self.root.geometry("1420x880")
        self.root.configure(bg="#0b0f14")

        # Lưu tọa độ gốc để làm hiệu ứng rung lắc (Diegetic UI)
        self.base_x = 50
        self.base_y = 30
        self.root.geometry(f"1420x880+{self.base_x}+{self.base_y}")

        self.init_variables()
        self.build_ui()
        self.bind_shortcuts()
        self.reset_simulation("standard")
        self.game_loop()

    def init_variables(self):
        # Trạng thái hệ thống
        self.running = True
        self.ticks = 0
        self.status_text = "AN TOÀN"
        self.reputation = 1000
        self.scenario = "standard"

        # 1. Điện lưới
        self.main_breaker = False
        self.aux_power = True
        self.diesel_active = False
        self.diesel_fuel = 100.0
        self.grid_output_mw = 0.0
        self.grid_demand_mw = 600.0
        self.grid_freq = 50.00
        self.radiation = 0.12  # uSv/h
        self.hydrogen = 0.0    # %

        # 2. Vùng hoạt
        self.void_coeff = 0.0
        self.core_temp = 50.0      # Max 2800 C
        self.pressure = 0.1        # Max 16.0 MPa
        self.thermal_mw = 0.0
        self.xenon = 0.0           # %
        self.drum_water = 50.0     # %

        # 3. Làm mát & Hóa học
        self.pumps = [False, False, False]
        self.pump_airlock = [False, False, False]
        self.pump_speed_mode = 1   # 0: THẤP, 1: CHUẨN, 2: QUÁ TẢI
        self.eccs_active = False
        self.condenser_temp = 32.0 # Max 120 C
        self.cooling_tower = False
        self.feedwater_pump = False
        self.boron_ppm = 0.0
        self.current_flow = 0.0

        # 4. Tuabin & Thanh điều khiển
        self.turbine_rpm = 0.0
        self.steam_valve = 0.0     # 0 - 100%
        self.srv_open = False
        self.rod_pos = 0.0         # 0 - 350 cm (rút ra)
        self.auto_rod = False
        self.az5_triggered = False
        self.az5_timer = 0.0
        self.graphite_spike_applied = False

        # 5. Bảng 5: Ngăn chặn & Hydro
        self.containment_isolated = False
        self.room_temp = 28.0
        self.bubbler_cooldown = 0

        # 7. Bảng 7: Điều độ & Ghi đè
        self.safety_override = False
        self.telex_active = False
        self.telex_target = 600
        self.telex_timer = 0
        self.telex_cooldown = 40

        # Hộp đen 30 giây cuối (lưu tối đa 60 tick * 0.5s = 30s)
        self.black_box = deque(maxlen=60)
        self.last_actions = deque(maxlen=10)

    def build_ui(self):
        bg_dark = "#0b0f14"
        bg_panel = "#131922"
        fg_text = "#e6edf3"
        accent_green = "#00ff88"
        accent_blue = "#38bdf8"
        accent_warn = "#f59e0b"

        # --- HEADER ---
        header = tk.Frame(self.root, bg="#161e29", pady=6, padx=10)
        header.pack(fill="x")

        tk.Label(header, text="⚛ TRUNG TÂM ĐIỀU KHIỂN RBMK-1500 (SCADA v4.0 PRO)",
                 font=("Consolas", 13, "bold"), fg=accent_blue, bg="#161e29").pack(side="left")

        self.lbl_status = tk.Label(header, text="TRẠNG THÁI: AN TOÀN", font=("Consolas", 12, "bold"),
                                   fg=accent_green, bg="#161e29", padx=20)
        self.lbl_status.pack(side="left")

        btn_frame = tk.Frame(header, bg="#161e29")
        btn_frame.pack(side="right")

        tk.Button(btn_frame, text="🎯 Chuẩn (600MW)", bg="#1f2937", fg="white",
                  command=lambda: self.reset_simulation("standard")).pack(side="left", padx=2)
        tk.Button(btn_frame, text="☢ Thử nghiệm đêm (Xe 72%)", bg="#3b1d2a", fg="#fca5a5",
                  command=lambda: self.reset_simulation("night_test")).pack(side="left", padx=2)
        tk.Button(btn_frame, text="🔥 Cao điểm (1150MW)", bg="#3b2614", fg="#fcd34d",
                  command=lambda: self.reset_simulation("summer")).pack(side="left", padx=2)
        tk.Button(btn_frame, text="📘 Khởi động Lạnh", bg="#064e3b", fg="#6ee7b7",
                  command=self.open_cold_start_guide).pack(side="left", padx=6)
        tk.Button(btn_frame, text="🔧 SỬA (-150đ)", bg="#1e3a8a", fg="white",
                  command=self.repair_all).pack(side="left", padx=2)

        # --- MAIN GRID (4 CỘT) ---
        main_frame = tk.Frame(self.root, bg=bg_dark, padx=8, pady=6)
        main_frame.pack(fill="both", expand=True)
        for i in range(4):
            main_frame.columnconfigure(i, weight=1, uniform="col")
        main_frame.rowconfigure(0, weight=1)
        main_frame.rowconfigure(1, weight=1)

        # ================= CỘT 1: BẢNG 1 & BẢNG 7 =================
        col1 = tk.Frame(main_frame, bg=bg_dark)
        col1.grid(row=0, column=0, rowspan=2, sticky="nsew", padx=4)

        p1 = self.create_panel(col1, "1. ĐIỆN LƯỚI & HIỆU SUẤT")
        self.lbl_breaker = tk.Label(p1, text="MAIN BREAKER: OFF | TỰ DÙNG: ON", fg=accent_warn, bg=bg_panel, font=("Consolas", 9, "bold"))
        self.lbl_breaker.pack(anchor="w")
        tk.Button(p1, text="⚡ ĐÓNG / NGẮT MAIN BREAKER", bg="#1e293b", fg="white", command=self.toggle_breaker).pack(fill="x", pady=3)

        self.lbl_grid_mw = self.add_metric(p1, "ĐIỆN HÒA LƯỚI / MỤC TIÊU:", "0 / 600 MW", accent_green)
        self.lbl_freq = self.add_metric(p1, "TẦN SỐ LƯỚI:", "50.00 Hz", accent_blue)
        self.lbl_rad_h2 = self.add_metric(p1, "BỨC XẠ | KHÍ HYDRO:", "0.12 µSv/h | 0.0%", fg_text)
        self.lbl_rep = self.add_metric(p1, "UY TÍN & CẤP BẬC:", "1000 (Kỹ sư)", accent_warn)

        p7 = self.create_panel(col1, "7. TRẠM LIÊN LẠC & ĐIỀU ĐỘ (TELEX)")
        self.txt_telex = tk.Text(p7, height=5, bg="#05080c", fg="#34d399", font=("Consolas", 9), wrap="word")
        self.txt_telex.pack(fill="x", pady=4)
        self.txt_telex.insert("1.0", "[TELEX]: Đường truyền ổn định. Chờ lệnh từ Trung tâm Điều độ Quốc gia...")
        self.txt_telex.config(state="disabled")

        self.btn_override = tk.Button(p7, text="🔒 GHI ĐÈ AN TOÀN (OVERRIDE): TẮT", bg="#1f2937", fg="#9ca3af",
                                      font=("Consolas", 9, "bold"), command=self.toggle_override)
        self.btn_override.pack(fill="x", pady=4)

        p_log = self.create_panel(col1, "📋 NHẬT KÝ VẬN HÀNH (SCADA LOG)")
        self.log_box = tk.Text(p_log, height=9, bg="#05080c", fg="#94a3b8", font=("Consolas", 8), wrap="word")
        self.log_box.pack(fill="both", expand=True)

        # ================= CỘT 2: BẢNG 2 & BẢNG 5 =================
        col2 = tk.Frame(main_frame, bg=bg_dark)
        col2.grid(row=0, column=1, rowspan=2, sticky="nsew", padx=4)

        p2 = self.create_panel(col2, "2. GIÁM SÁT VÙNG HOẠT ☢")
        self.lbl_void = self.add_metric(p2, "HỆ SỐ RỖNG:", "+0.00", accent_warn)
        self.lbl_temp = self.add_metric(p2, "NHIỆT ĐỘ LÒ (Max 2800°C):", "50 °C", accent_green)
        self.lbl_press = self.add_metric(p2, "ÁP SUẤT LÒ (Max 16.0 MPa):", "0.10 MPa", accent_blue)
        self.lbl_thermal = self.add_metric(p2, "CÔNG SUẤT NHIỆT LÒ:", "0 MWt", fg_text)
        self.lbl_xenon = self.add_metric(p2, "NHIỄM ĐỘC XENON-135:", "0.0 %", "#c084fc")
        self.lbl_drum = self.add_metric(p2, "MỨC NƯỚC TRỐNG TÁCH HƠI:", "50.0 %", accent_blue)

        tk.Label(p2, text="⚠ AZ-5 mất 9s. Không rút >260cm khi Xe >35%!", fg="#f87171", bg=bg_panel, font=("Consolas", 8)).pack(pady=4)

        p5 = self.create_panel(col2, "5. AN TOÀN NGĂN CHẶN & HYDRO 🛡")
        self.lbl_room_temp = self.add_metric(p5, "NHIỆT ĐỘ PHÒNG MÁY:", "28.0 °C", fg_text)

        tk.Button(p5, text="🔥 ĐỐT / XẢ KHÍ HYDRO (Giảm H2)", bg="#7c2d12", fg="#fed7aa",
                  font=("Consolas", 9, "bold"), command=self.burn_hydrogen).pack(fill="x", pady=3)
        tk.Button(p5, text="💦 PHUN SƯƠNG BỂ SỦI BỌT (Hạ áp nhanh)", bg="#0369a1", fg="#bae6fd",
                  font=("Consolas", 9, "bold"), command=self.bubbler_spray).pack(fill="x", pady=3)
        self.btn_isolate = tk.Button(p5, text="🚪 CÁCH LY VÙNG HOẠT: MỞ", bg="#1f2937", fg="white",
                                     font=("Consolas", 9, "bold"), command=self.toggle_isolation)
        self.btn_isolate.pack(fill="x", pady=3)

        # ================= CỘT 3: BẢNG 3 & BẢNG 6 =================
        col3 = tk.Frame(main_frame, bg=bg_dark)
        col3.grid(row=0, column=2, rowspan=2, sticky="nsew", padx=4)

        p3 = self.create_panel(col3, "3. LÀM MÁT & HÓA HỌC ❄")
        self.lbl_flow = self.add_metric(p3, "LƯU LƯỢNG LÀM MÁT:", "0 %", accent_blue)

        pump_row = tk.Frame(p3, bg=bg_panel)
        pump_row.pack(fill="x", pady=3)
        self.btn_pumps = []
        for i in range(3):
            b = tk.Button(pump_row, text=f"BƠM {i+1}: TẮT", bg="#1f2937", fg="white", width=11,
                          command=lambda idx=i: self.toggle_pump(idx))
            b.pack(side="left", padx=2, expand=True, fill="x")
            self.btn_pumps.append(b)

        self.btn_eccs = tk.Button(p3, text="❄ LÀM MÁT KHẨN CẤP (ECCS): TẮT", bg="#1e293b", fg="#7dd3fc", command=self.toggle_eccs)
        self.btn_eccs.pack(fill="x", pady=2)

        row_aux = tk.Frame(p3, bg=bg_panel)
        row_aux.pack(fill="x", pady=2)
        self.btn_tower = tk.Button(row_aux, text="🌀 THÁP GIẢI NHIỆT: TẮT", bg="#1f2937", fg="white", command=self.toggle_tower)
        self.btn_tower.pack(side="left", expand=True, fill="x", padx=1)
        self.btn_feed = tk.Button(row_aux, text="💧 BƠM CẤP NƯỚC: TẮT", bg="#1f2937", fg="white", command=self.toggle_feedwater)
        self.btn_feed.pack(side="left", expand=True, fill="x", padx=1)

        self.lbl_cond = self.add_metric(p3, "NHIỆT ĐỘ BÌNH NGƯNG (<120°C):", "32.0 °C", accent_green)
        self.lbl_boron = self.add_metric(p3, "NỒNG ĐỘ AXIT BORIC:", "0 ppm", "#a78bfa")

        boron_row = tk.Frame(p3, bg=bg_panel)
        boron_row.pack(fill="x", pady=2)
        tk.Button(boron_row, text="+ BƠM BORON", bg="#312e81", fg="white", command=lambda: self.adjust_boron(50)).pack(side="left", expand=True, fill="x", padx=2)
        tk.Button(boron_row, text="- XẢ LỌC BORON", bg="#1f2937", fg="white", command=lambda: self.adjust_boron(-50)).pack(side="left", expand=True, fill="x", padx=2)

        p6 = self.create_panel(col3, "6. ĐIỀU TỐC BƠM & SỰ CỐ CỤC BỘ ⚙")
        tk.Label(p6, text="TỐC ĐỘ BƠM TUẦN HOÀN:", fg="#94a3b8", bg=bg_panel, font=("Consolas", 8)).pack(anchor="w")
        speed_row = tk.Frame(p6, bg=bg_panel)
        speed_row.pack(fill="x", pady=3)
        self.btn_speeds = []
        for idx, name in enumerate(["THẤP", "CHUẨN", "QUÁ TẢI"]):
            b = tk.Button(speed_row, text=name, bg="#1f2937", fg="white",
                          command=lambda m=idx: self.set_pump_speed(m))
            b.pack(side="left", expand=True, fill="x", padx=2)
            self.btn_speeds.append(b)
        self.update_speed_buttons()

        tk.Button(p6, text="💨 XẢ KHÍ ĐƯỜNG ỐNG (VENT AIRLOCK)", bg="#0f766e", fg="white",
                  font=("Consolas", 9, "bold"), command=self.vent_airlock).pack(fill="x", pady=3)
        self.btn_diesel = tk.Button(p6, text="⚡ NGUỒN DIESEL KHẨN CẤP: CHỜ (100%)", bg="#374151", fg="#fde047",
                                    font=("Consolas", 9, "bold"), command=self.toggle_diesel)
        self.btn_diesel.pack(fill="x", pady=3)

        # ================= CỘT 4: BẢNG 4 & ĐỒ THỊ TELEMETRY =================
        col4 = tk.Frame(main_frame, bg=bg_dark)
        col4.grid(row=0, column=3, rowspan=2, sticky="nsew", padx=4)

        p4 = self.create_panel(col4, "4. TUABIN & THANH ĐIỀU KHIỂN")
        self.lbl_graphite = self.add_metric(p4, "TRẠNG THÁI ĐẦU THAN CHÌ:", "An toàn", accent_green)
        self.lbl_rpm = self.add_metric(p4, "TỐC ĐỘ TUABIN (2950-3050):", "0 RPM", accent_blue)
        self.lbl_srv = self.add_metric(p4, "VAN XẢ ÁP AN TOÀN (SRV):", "ĐÓNG", fg_text)

        self.lbl_valve = self.add_metric(p4, "VAN HƠI TUABIN:", "0 %", accent_warn)
        v_row = tk.Frame(p4, bg=bg_panel)
        v_row.pack(fill="x", pady=2)
        tk.Button(v_row, text="◀ ĐÓNG VAN (-5%)", bg="#1f2937", fg="white", command=lambda: self.adjust_valve(-5)).pack(side="left", expand=True, fill="x", padx=2)
        tk.Button(v_row, text="MỞ VAN (+5%) ▶", bg="#1f2937", fg="white", command=lambda: self.adjust_valve(5)).pack(side="left", expand=True, fill="x", padx=2)

        self.lbl_rods = self.add_metric(p4, "THANH ĐIỀU KHIỂN (Rút ra):", "0 / 350 cm", accent_green)
        r_row = tk.Frame(p4, bg=bg_panel)
        r_row.pack(fill="x", pady=2)
        tk.Button(r_row, text="◀ HẠ THANH (-10)", bg="#1f2937", fg="white", command=lambda: self.adjust_rods(-10)).pack(side="left", expand=True, fill="x", padx=2)
        self.btn_auto_rod = tk.Button(r_row, text="🤖 TỰ ĐỘNG: TẮT", bg="#1f2937", fg="#93c5fd", command=self.toggle_auto_rod)
        self.btn_auto_rod.pack(side="left", expand=True, fill="x", padx=2)
        tk.Button(r_row, text="NÂNG THANH (+10) ▶", bg="#1f2937", fg="white", command=lambda: self.adjust_rods(10)).pack(side="left", expand=True, fill="x", padx=2)

        self.btn_az5 = tk.Button(p4, text="🛑 DỪNG KHẨN CẤP AZ-5", bg="#991b1b", fg="white",
                                 font=("Consolas", 11, "bold"), pady=6, command=self.trigger_az5)
        self.btn_az5.pack(fill="x", pady=6)

        p_chart = self.create_panel(col4, "📈 TELEMETRY & CẢM BIẾN BỨC XẠ")
        self.canvas_chart = tk.Canvas(p_chart, height=190, bg="#05080c", highlightthickness=1, highlightbackground="#1e293b")
        self.canvas_chart.pack(fill="both", expand=True, pady=4)
        tk.Label(p_chart, text="■ Nhiệt độ   ■ Áp suất   ■ Điện lưới (Nhiễu hạt khi >50 µSv/h)",
                 fg="#94a3b8", bg=bg_panel, font=("Consolas", 8)).pack()

    def create_panel(self, parent, title):
        frame = tk.LabelFrame(parent, text=f" {title} ", font=("Consolas", 9, "bold"),
                              fg="#38bdf8", bg="#131922", bd=1, relief="groove", padx=8, pady=6)
        frame.pack(fill="both", expand=True, pady=4)
        return frame

    def add_metric(self, parent, label_text, default_val, color):
        row = tk.Frame(parent, bg="#131922")
        row.pack(fill="x", pady=1)
        tk.Label(row, text=label_text, fg="#94a3b8", bg="#131922", font=("Consolas", 8)).pack(side="left")
        val_lbl = tk.Label(row, text=default_val, fg=color, bg="#131922", font=("Consolas", 9, "bold"))
        val_lbl.pack(side="right")
        return val_lbl

    def log(self, msg):
        self.log_box.insert("1.0", f"[{self.ticks*0.5:.1f}s] {msg}\n")
        self.last_actions.append(f"[{self.ticks*0.5:.1f}s] {msg}")

    def bind_shortcuts(self):
        self.root.bind("<Up>", lambda e: self.adjust_rods(10))
        self.root.bind("<Down>", lambda e: self.adjust_rods(-10))
        self.root.bind("<Right>", lambda e: self.adjust_valve(5))
        self.root.bind("<Left>", lambda e: self.adjust_valve(-5))
        self.root.bind("<space>", lambda e: self.trigger_az5())

    def reset_simulation(self, scenario):
        self.init_variables()
        self.scenario = scenario
        self.log_box.delete("1.0", "end")
        self.btn_az5.config(text="🛑 DỪNG KHẨN CẤP AZ-5", bg="#991b1b")
        self.btn_override.config(text="🔒 GHI ĐÈ AN TOÀN (OVERRIDE): TẮT", bg="#1f2937", fg="#9ca3af")
        self.btn_isolate.config(text="🚪 CÁCH LY VÙNG HOẠT: MỞ", bg="#1f2937", fg="white")

        if scenario == "standard":
            self.grid_demand_mw = 600.0
            self.log("Khởi tạo kịch bản: Vận hành chuẩn (Mục tiêu 600 MW).")
        elif scenario == "night_test":
            self.grid_demand_mw = 200.0
            self.xenon = 72.0
            self.core_temp = 420.0
            self.pressure = 6.2
            self.rod_pos = 275.0
            self.pumps = [True, True, False]
            self.feedwater_pump = True
            self.cooling_tower = True
            self.log("CẢNH BÁO: Kịch bản Thử nghiệm đêm! Nhiễm độc Xenon 72%, thanh điều khiển rút cao!")
        elif scenario == "summer":
            self.grid_demand_mw = 1150.0
            self.core_temp = 550.0
            self.pressure = 7.5
            self.rod_pos = 190.0
            self.pumps = [True, True, True]
            self.feedwater_pump = True
            self.cooling_tower = True
            self.steam_valve = 55.0
            self.turbine_rpm = 3000.0
            self.main_breaker = True
            self.log("Khởi tạo kịch bản: Cao điểm mùa hè (Mục tiêu 1150 MW).")

    def toggle_breaker(self):
        if not self.main_breaker:
            if 2950 <= self.turbine_rpm <= 3050:
                self.main_breaker = True
                self.log("⚡ ĐÃ HÒA LƯỚI THÀNH CÔNG (Main Breaker ON).")
            else:
                self.reputation -= 50
                self.log("❌ LỖI ĐỒNG BỘ: Tốc độ Tuabin phải đạt 2950-3050 RPM để hòa lưới! (-50đ)")
        else:
            self.main_breaker = False
            self.log("⚡ Đã ngắt kết nối lưới điện (Main Breaker OFF).")

    def toggle_pump(self, idx):
        if not self.has_power():
            self.log("❌ Mất điện tự dùng! Hãy bật Máy phát Diesel khẩn cấp.")
            return
        if self.pump_airlock[idx]:
            self.log(f"⚠ Bơm {idx+1} đang bị kẹt khí (Airlock)! Hãy bấm XẢ KHÍ ĐƯỜNG ỐNG.")
            return
        self.pumps[idx] = not self.pumps[idx]
        self.log(f"Bơm tuần hoàn {idx+1}: {'BẬT' if self.pumps[idx] else 'TẮT'}.")

    def set_pump_speed(self, mode):
        self.pump_speed_mode = mode
        self.update_speed_buttons()
        names = ["THẤP", "CHUẨN", "QUÁ TẢI"]
        self.log(f"Đặt tốc độ bơm tuần hoàn: {names[mode]}.")

    def update_speed_buttons(self):
        for i, b in enumerate(self.btn_speeds):
            b.config(bg="#0284c7" if i == self.pump_speed_mode else "#1f2937")

    def vent_airlock(self):
        if any(self.pump_airlock):
            self.pump_airlock = [False, False, False]
            self.log("💨 Đã xả khí đường ống! Khắc phục thành công lỗi kẹt khí (Airlock) các bơm.")
        else:
            self.log("Đường ống bơm không có bọt khí kẹt.")

    def toggle_diesel(self):
        if self.diesel_fuel <= 0:
            self.log("❌ Máy phát Diesel đã hết nhiên liệu!")
            return
        self.diesel_active = not self.diesel_active
        self.log(f"⚡ Máy phát Diesel dự phòng: {'KÍCH HOẠT' if self.diesel_active else 'TẮT'}.")

    def toggle_eccs(self):
        self.eccs_active = not self.eccs_active
        self.log(f"❄ Hệ thống làm mát khẩn cấp ECCS: {'BẬT' if self.eccs_active else 'TẮT'}.")

    def toggle_tower(self):
        self.cooling_tower = not self.cooling_tower
        self.log(f"🌀 Tháp giải nhiệt: {'BẬT' if self.cooling_tower else 'TẮT'}.")

    def toggle_feedwater(self):
        self.feedwater_pump = not self.feedwater_pump
        self.log(f"💧 Bơm cấp nước bình ngưng: {'BẬT' if self.feedwater_pump else 'TẮT'}.")

    def adjust_boron(self, delta):
        self.boron_ppm = max(0, min(2000, self.boron_ppm + delta))
        self.log(f"Điều chỉnh Axit Boric: {self.boron_ppm} ppm.")

    def adjust_valve(self, delta):
        self.steam_valve = max(0, min(100, self.steam_valve + delta))

    def adjust_rods(self, delta):
        if self.az5_triggered:
            return
        self.rod_pos = max(0, min(350, self.rod_pos + delta))

    def toggle_auto_rod(self):
        self.auto_rod = not self.auto_rod
        self.btn_auto_rod.config(text=f"🤖 TỰ ĐỘNG: {'BẬT' if self.auto_rod else 'TẮT'}",
                                 bg="#065f46" if self.auto_rod else "#1f2937")

    def trigger_az5(self):
        if not self.az5_triggered:
            self.az5_triggered = True
            self.az5_timer = 9.0
            self.auto_rod = False
            self.log("🛑 KÍCH HOẠT DỪNG KHẨN CẤP AZ-5! Thanh điều khiển đang hạ (9 giây)...")

            if self.rod_pos > 260 and self.xenon > 35:
                self.graphite_spike_applied = True
                self.thermal_mw += 1800
                self.core_temp += 850
                self.pressure += 5.5
                self.log("☢ CẢNH BÁO ĐỎ: HIỆU ỨNG ĐẦU THAN CHÌ! Công suất tăng vọt do Xenon cao + thanh rút >260cm!")

    def burn_hydrogen(self):
        if self.hydrogen > 0.1:
            self.hydrogen = max(0.0, self.hydrogen - 1.8)
            self.room_temp += 4.0
            self.log("🔥 Đã kích hoạt bộ đốt xúc tác Hydro! Nồng độ H2 giảm mạnh.")
        else:
            self.log("Nồng độ khí Hydro đang ở mức thấp, không cần đốt.")

    def bubbler_spray(self):
        if self.bubbler_cooldown > 0:
            self.log(f"💦 Bể sủi bọt đang hồi áp ({self.bubbler_cooldown}s)...")
            return
        self.pressure = max(0.1, self.pressure - 2.8)
        self.drum_water = min(100.0, self.drum_water + 8.0)
        self.bubbler_cooldown = 15
        self.log("💦 PHUN SƯƠNG BỂ SỦI BỌT: Áp suất lò giảm nhanh -2.8 MPa!")

    def toggle_isolation(self):
        self.containment_isolated = not self.containment_isolated
        self.btn_isolate.config(
            text=f"🚪 CÁCH LY VÙNG HOẠT: {'ĐÓNG KÍN' if self.containment_isolated else 'MỞ'}",
            bg="#b45309" if self.containment_isolated else "#1f2937"
        )
        self.log(f"🚪 Van cách ly vùng hoạt: {'ĐÓNG KÍN (Chặn phóng xạ, tăng nhiệt phòng)' if self.containment_isolated else 'MỞ'}.")

    def toggle_override(self):
        self.safety_override = not self.safety_override
        self.btn_override.config(
            text=f"🔒 GHI ĐÈ AN TOÀN (OVERRIDE): {'ĐANG BẬT!' if self.safety_override else 'TẮT'}",
            bg="#dc2626" if self.safety_override else "#1f2937",
            fg="white" if self.safety_override else "#9ca3af"
        )
        self.log("⚠ CẢNH BÁO: Đã BẬT Ghi đè an toàn! Mọi giới hạn tự động bảo vệ đã bị vô hiệu hóa!" if self.safety_override else "Đã khôi phục hệ thống bảo vệ tự động.")

    def repair_all(self):
        if self.reputation >= 150:
            self.reputation -= 150
            self.pump_airlock = [False, False, False]
            self.condenser_temp = max(32.0, self.condenser_temp - 30)
            self.room_temp = 28.0
            self.log("🔧 Đã gọi đội kỹ thuật sửa chữa toàn diện (-150 điểm uy tín).")
        else:
            self.log("❌ Không đủ 150 điểm uy tín để gọi đội sửa chữa!")

    def has_power(self):
        return self.main_breaker or self.diesel_active or (self.thermal_mw > 100 and self.turbine_rpm > 2000)

    def game_loop(self):
        if self.running:
            self.ticks += 1
            dt = 0.5
            self.update_physics(dt)
            self.update_telex(dt)
            self.record_black_box()
            self.update_ui()
            self.check_catastrophe()

        self.root.after(500, self.game_loop)

    def update_physics(self, dt):
        if self.diesel_active:
            self.diesel_fuel = max(0.0, self.diesel_fuel - 0.4 * dt)
            if self.diesel_fuel == 0:
                self.diesel_active = False
                self.log("⚠ Máy phát Diesel đã cạn nhiên liệu!")

        self.aux_power = self.has_power()
        if not self.aux_power:
            self.pumps = [False, False, False]
            self.feedwater_pump = False

        if self.az5_triggered:
            self.az5_timer = max(0.0, self.az5_timer - dt)
            self.rod_pos = max(0.0, self.rod_pos - (350.0 / 9.0) * dt)
            if self.rod_pos <= 0:
                self.az5_triggered = False
                self.log("✅ Thanh điều khiển AZ-5 đã hạ hết xuống đáy lò.")
        elif self.auto_rod and not self.safety_override:
            target_th = self.grid_demand_mw * 2.8
            if self.thermal_mw < target_th - 50:
                self.rod_pos = min(255.0, self.rod_pos + 2.0)
            elif self.thermal_mw > target_th + 50:
                self.rod_pos = max(0.0, self.rod_pos - 2.0)

        active_pumps = sum(1 for i in range(3) if self.pumps[i] and not self.pump_airlock[i])
        speed_mult = [0.6, 1.0, 1.45][self.pump_speed_mode]
        flow_pct = min(150.0, active_pumps * 33.3 * speed_mult + (50.0 if self.eccs_active else 0.0))
        self.current_flow = flow_pct

        if self.pump_speed_mode == 2 and active_pumps > 0 and self.core_temp > 650:
            if random.random() < 0.08:
                idx = random.choice([i for i in range(3) if self.pumps[i]])
                self.pump_airlock[idx] = True
                self.pumps[idx] = False
                self.log(f"💥 SỰ CỐ BƠM {idx+1}: Chạy quá tải khi nước quá nóng gây xâm thực & kẹt khí (Airlock)!")

        steam_void = max(0.0, (self.core_temp - 280.0) / 800.0) * (1.0 - flow_pct / 160.0)
        self.void_coeff = max(-0.05, min(0.15, steam_void))

        if self.thermal_mw < 800 and self.core_temp > 150:
            self.xenon = min(100.0, self.xenon + 0.15 * dt)
        elif self.thermal_mw >= 800:
            self.xenon = max(0.0, self.xenon - 0.25 * dt)

        reactivity = (self.rod_pos / 350.0) * 3800.0
        reactivity -= (self.xenon * 18.0)
        reactivity -= (self.boron_ppm * 1.2)
        reactivity += (self.void_coeff * 4500.0)
        target_mw = max(0.0, reactivity)
        self.thermal_mw += (target_mw - self.thermal_mw) * 0.25 * dt

        heat_gen = self.thermal_mw * 0.045
        cooling = (flow_pct * 0.85) + (12.0 if self.cooling_tower else 2.0)
        self.core_temp = max(50.0, self.core_temp + (heat_gen - cooling) * dt)

        target_press = 0.1 + (self.core_temp - 50.0) * 0.015 - (self.steam_valve * 0.035)
        self.pressure = max(0.1, self.pressure + (target_press - self.pressure) * 0.3 * dt)

        if self.pressure > 13.5 and not self.safety_override:
            self.srv_open = True
            self.pressure -= 0.6 * dt
            self.radiation += 0.8 * dt
        else:
            self.srv_open = False

        evap = (self.thermal_mw / 3200.0) * 1.8
        refill = (2.2 if self.feedwater_pump else 0.0) + (1.5 if self.eccs_active else 0.0)
        self.drum_water = max(0.0, min(100.0, self.drum_water + (refill - evap) * dt))
        if self.drum_water < 15.0:
            self.core_temp += 35.0 * dt

        cond_heat = (self.steam_valve / 100.0) * (self.pressure * 1.8)
        cond_cool = 14.0 if self.cooling_tower else 3.0
        self.condenser_temp = max(32.0, self.condenser_temp + (cond_heat - cond_cool) * dt)

        steam_flow = (self.steam_valve / 100.0) * max(0.0, self.pressure - 1.0)
        target_rpm = min(3400.0, steam_flow * 480.0)
        self.turbine_rpm += (target_rpm - self.turbine_rpm) * 0.2 * dt

        if self.main_breaker:
            self.grid_output_mw = max(0.0, (self.turbine_rpm / 3000.0) * steam_flow * 165.0)
            diff = self.grid_output_mw - self.grid_demand_mw
            self.grid_freq = 50.00 + (diff / 2500.0)
            if abs(diff) < 45:
                self.reputation = min(2000, self.reputation + 1)
        else:
            self.grid_output_mw = 0.0
            self.grid_freq = 50.00

        if self.core_temp > 1100.0:
            self.hydrogen = min(10.0, self.hydrogen + ((self.core_temp - 1100.0) / 1500.0) * 0.35 * dt)

        if self.core_temp > 900.0 or self.srv_open:
            leak = 15.0 if not self.containment_isolated else 0.5
            self.radiation += leak * dt
        else:
            self.radiation = max(0.12, self.radiation - 1.5 * dt)

        if self.containment_isolated:
            self.room_temp += 0.8 * dt
        else:
            self.room_temp = max(28.0, self.room_temp - 0.5 * dt)

        if self.bubbler_cooldown > 0:
            self.bubbler_cooldown -= 1

    def update_telex(self, dt):
        if not self.telex_active:
            self.telex_cooldown -= dt
            if self.telex_cooldown <= 0:
                self.telex_active = True
                self.telex_target = random.choice([450, 750, 950, 1100])
                self.telex_timer = 90
                self.grid_demand_mw = float(self.telex_target)
                msg = f"⚡ [LỆNH ĐIỀU ĐỘ KHẨN]: Sự cố trạm biến áp khu vực! Yêu cầu điều chỉnh công suất hòa lưới đạt {self.telex_target} MW (±50 MW) trong 90 giây!"
                self.set_telex_text(msg)
                self.log(f"📟 Nhận điện tín mới: Mục tiêu {self.telex_target} MW.")
        else:
            self.telex_timer -= dt
            if self.main_breaker and abs(self.grid_output_mw - self.telex_target) <= 50:
                self.telex_active = False
                self.telex_cooldown = 50
                self.reputation += 120
                self.set_telex_text(f"✅ [HOÀN THÀNH LỆNH]: Đã ổn định lưới ở mức {self.telex_target} MW! (+120 điểm uy tín)")
                self.log(f"🏆 Hoàn thành lệnh điều độ {self.telex_target} MW (+120đ).")
            elif self.telex_timer <= 0:
                self.telex_active = False
                self.telex_cooldown = 45
                self.reputation = max(0, self.reputation - 100)
                self.set_telex_text("❌ [QUÁ HẠN LỆNH]: Không đạt công suất yêu cầu đúng giờ! (-100 điểm uy tín)")
                self.log("⚠ Trễ hạn lệnh điều độ lưới điện (-100đ).")

    def set_telex_text(self, text):
        self.txt_telex.config(state="normal")
        self.txt_telex.delete("1.0", "end")
        self.txt_telex.insert("1.0", text)
        self.txt_telex.config(state="disabled")

    def record_black_box(self):
        self.black_box.append({
            "t": self.ticks * 0.5,
            "temp": self.core_temp,
            "press": self.pressure,
            "mw": self.thermal_mw,
            "h2": self.hydrogen,
            "xenon": self.xenon,
            "rods": self.rod_pos
        })

    def update_ui(self):
        self.lbl_breaker.config(
            text=f"MAIN BREAKER: {'ON' if self.main_breaker else 'OFF'} | TỰ DÙNG: {'ON' if self.aux_power else 'MẤT ĐIỆN!'}",
            fg="#00ff88" if self.aux_power else "#ef4444"
        )
        self.lbl_grid_mw.config(text=f"{self.grid_output_mw:.0f} / {self.grid_demand_mw:.0f} MW")
        self.lbl_freq.config(text=f"{self.grid_freq:.2f} Hz")
        self.lbl_rad_h2.config(
            text=f"{self.radiation:.1f} µSv/h | H2: {self.hydrogen:.2f}%",
            fg="#ef4444" if (self.hydrogen > 2.5 or self.radiation > 50) else "#e6edf3"
        )
        rank = "Chuyên gia" if self.reputation >= 1200 else ("Kỹ sư" if self.reputation >= 600 else "Tập sự")
        self.lbl_rep.config(text=f"{self.reputation} ({rank})")

        self.lbl_void.config(text=f"{self.void_coeff:+.2f}")
        self.lbl_temp.config(text=f"{self.core_temp:.0f} °C", fg="#ef4444" if self.core_temp > 1800 else "#00ff88")
        self.lbl_press.config(text=f"{self.pressure:.2f} MPa", fg="#ef4444" if self.pressure > 13.5 else "#38bdf8")
        self.lbl_thermal.config(text=f"{self.thermal_mw:.0f} MWt")
        self.lbl_xenon.config(text=f"{self.xenon:.1f} %")
        self.lbl_drum.config(text=f"{self.drum_water:.1f} %", fg="#ef4444" if self.drum_water < 20 else "#38bdf8")

        self.lbl_flow.config(text=f"{self.current_flow:.0f} %")
        for i in range(3):
            if self.pump_airlock[i]:
                self.btn_pumps[i].config(text=f"BƠM {i+1}: KẸT KHÍ!", bg="#b45309")
            else:
                self.btn_pumps[i].config(text=f"BƠM {i+1}: {'BẬT' if self.pumps[i] else 'TẮT'}",
                                         bg="#065f46" if self.pumps[i] else "#1f2937")

        self.btn_eccs.config(text=f"❄ LÀM MÁT KHẨN CẤP (ECCS): {'BẬT' if self.eccs_active else 'TẮT'}",
                             bg="#0284c7" if self.eccs_active else "#1e293b")
        self.btn_tower.config(text=f"🌀 THÁP GIẢI NHIỆT: {'BẬT' if self.cooling_tower else 'TẮT'}",
                              bg="#065f46" if self.cooling_tower else "#1f2937")
        self.btn_feed.config(text=f"💧 BƠM CẤP NƯỚC: {'BẬT' if self.feedwater_pump else 'TẮT'}",
                             bg="#065f46" if self.feedwater_pump else "#1f2937")
        self.lbl_cond.config(text=f"{self.condenser_temp:.1f} °C")
        self.lbl_boron.config(text=f"{self.boron_ppm:.0f} ppm")
        self.btn_diesel.config(
            text=f"⚡ DIESEL KHẨN CẤP: {'ĐANG CHẠY' if self.diesel_active else 'CHỜ'} ({self.diesel_fuel:.0f}%)",
            bg="#ca8a04" if self.diesel_active else "#374151"
        )

        self.lbl_room_temp.config(text=f"{self.room_temp:.1f} °C", fg="#ef4444" if self.room_temp > 65 else "#e6edf3")
        tip_warn = (self.rod_pos > 260 and self.xenon > 35)
        self.lbl_graphite.config(text="NGUY HIỂM (Xe>35%)" if tip_warn else "An toàn",
                                 fg="#ef4444" if tip_warn else "#00ff88")
        self.lbl_rpm.config(text=f"{self.turbine_rpm:.0f} RPM", fg="#ef4444" if self.turbine_rpm > 3100 else "#38bdf8")
        self.lbl_srv.config(text="ĐANG XẢ ÁP!" if self.srv_open else "ĐÓNG", fg="#f59e0b" if self.srv_open else "#e6edf3")
        self.lbl_valve.config(text=f"{self.steam_valve:.0f} %")
        self.lbl_rods.config(text=f"{self.rod_pos:.0f} / 350 cm")

        danger = (self.core_temp > 1800 or self.pressure > 14.0 or self.hydrogen > 2.5 or self.turbine_rpm > 3100)
        if danger:
            self.lbl_status.config(text="TRẠNG THÁI: BÁO ĐỘNG ĐỎ!", fg="#ef4444")
            dx = random.randint(-5, 5)
            dy = random.randint(-5, 5)
            self.root.geometry(f"1420x880+{self.base_x + dx}+{self.base_y + dy}")
        else:
            self.lbl_status.config(text="TRẠNG THÁI: AN TOÀN", fg="#00ff88")
            self.root.geometry(f"1420x880+{self.base_x}+{self.base_y}")

        self.draw_telemetry()

    def draw_telemetry(self):
        c = self.canvas_chart
        c.delete("all")
        w = c.winfo_width() or 300
        h = c.winfo_height() or 180

        for y in range(0, h, 36):
            c.create_line(0, y, w, y, fill="#111827")

        if len(self.black_box) > 1:
            pts_temp, pts_press, pts_mw = [], [], []
            for i, d in enumerate(self.black_box):
                x = (i / 60.0) * w
                y_t = h - min(h, (d["temp"] / 2800.0) * h)
                y_p = h - min(h, (d["press"] / 16.0) * h)
                y_m = h - min(h, (d["mw"] / 3500.0) * h)
                pts_temp.extend([x, y_t])
                pts_press.extend([x, y_p])
                pts_mw.extend([x, y_m])

            c.create_line(pts_temp, fill="#ef4444", width=2)
            c.create_line(pts_press, fill="#38bdf8", width=2)
            c.create_line(pts_mw, fill="#00ff88", width=2)

        if self.radiation > 50:
            dots = min(450, int((self.radiation - 50) * 2.5))
            for _ in range(dots):
                rx = random.randint(0, w)
                ry = random.randint(0, h)
                col = random.choice(["#ffffff", "#9ca3af", "#4b5563"])
                c.create_rectangle(rx, ry, rx+2, ry+2, fill=col, outline="")

    def check_catastrophe(self):
        cause = None
        title = ""

        if self.core_temp >= 2800.0:
            title = "💥 SỰ CỐ NÓNG CHẢY VÙNG HOẠT (MELTDOWN)!"
            if self.graphite_spike_applied:
                cause = "NGUYÊN NHÂN VẬT LÝ: Bạn đã ấn AZ-5 khi nhiễm độc Xenon > 35% và thanh điều khiển rút quá 260 cm. Đầu than chì đẩy nước làm mát ra ngoài, tạo xung phản ứng dương làm công suất nhiệt tăng vọt phá hủy vùng hoạt (Tái hiện thảm họa Chernobyl 1986)."
            elif self.drum_water < 15.0:
                cause = "NGUYÊN NHÂN VẬT LÝ: Cạn nước trong trống tách hơi (Mức nước < 15%). Vùng hoạt mất chất tải nhiệt dẫn đến nóng chảy thanh nhiên liệu."
            else:
                cause = "NGUYÊN NHÂN VẬT LÝ: Công suất nhiệt vượt quá khả năng giải nhiệt của hệ thống bơm tuần hoàn, đẩy nhiệt độ vùng hoạt vượt giới hạn 2800°C."

        elif self.hydrogen >= 4.0:
            title = "🔥 NỔ KHÍ HYDRO HÓA HỌC!"
            cause = "NGUYÊN NHÂN VẬT LÝ: Nhiệt độ vỏ thanh nhiên liệu Zirconi vượt 1100°C phản ứng với hơi nước sinh khí Hydro. Nồng độ H2 vượt ngưỡng nổ 4.0% do không kích hoạt nút ĐỐT / XẢ KHÍ HYDRO kịp thời (Tương tự sự cố Fukushima)."

        elif self.pressure >= 16.0:
            title = "💣 NỔ ÁP SUẤT LÒ PHẢN ỨNG!"
            cause = "NGUYÊN NHÂN VẬT LÝ: Áp suất hơi trong vùng hoạt vượt 16.0 MPa làm vỡ các ống áp lực. Cần mở rộng Van hơi tuabin hoặc kích hoạt Phun sương bể sủi bọt để giảm áp khẩn cấp."

        elif self.turbine_rpm >= 3350.0:
            title = "⚙ VỠ CÁNH TUABIN VƯỢT TỐC!"
            cause = "NGUYÊN NHÂN VẬT LÝ: Tốc độ quay Tuabin vượt ngưỡng cơ học 3350 RPM do mở van hơi quá lớn khi chưa hòa lưới tạo tải."

        elif self.condenser_temp >= 120.0:
            title = "🌡 QUÁ NHIỆT BÌNH NGƯNG!"
            cause = "NGUYÊN NHÂN VẬT LÝ: Nhiệt độ bình ngưng vượt 120°C làm mất chân không ngưng tụ hơi nước. Hãy bật Tháp giải nhiệt và Bơm cấp nước sớm hơn."

        if cause:
            self.running = False
            self.reputation = 0
            self.lbl_status.config(text=title, fg="#ef4444")
            self.show_black_box_replay(title, cause)

    def show_black_box_replay(self, title, cause):
        win = tk.Toplevel(self.root)
        win.title("⬛ HỘP ĐEN PHÂN TÍCH NGUYÊN NHÂN (BLACK BOX REPLAY)")
        win.geometry("760x540")
        win.configure(bg="#0b0f14")

        tk.Label(win, text=title, font=("Consolas", 14, "bold"), fg="#ef4444", bg="#0b0f14", pady=10).pack()

        box_cause = tk.Frame(win, bg="#1f1216", padx=12, pady=10, bd=1, relief="solid")
        box_cause.pack(fill="x", padx=15, pady=5)
        tk.Label(box_cause, text=cause, font=("Consolas", 10), fg="#fca5a5", bg="#1f1216", wraplength=700, justify="left").pack()

        tk.Label(win, text="📊 BIỂU ĐỒ DỮ LIỆU 30 GIÂY CUỐI CÙNG TRƯỚC SỰ CỐ:", font=("Consolas", 10, "bold"), fg="#38bdf8", bg="#0b0f14").pack(anchor="w", padx=15, pady=(10, 2))

        cv = tk.Canvas(win, height=200, bg="#05080c", highlightthickness=1, highlightbackground="#334155")
        cv.pack(fill="x", padx=15)

        if len(self.black_box) > 1:
            w, h = 720, 200
            pts_t, pts_p, pts_h2 = [], [], []
            for i, d in enumerate(self.black_box):
                x = (i / max(1, len(self.black_box) - 1)) * w
                pts_t.extend([x, h - min(h, (d["temp"] / 2800.0) * h)])
                pts_p.extend([x, h - min(h, (d["press"] / 16.0) * h)])
                pts_h2.extend([x, h - min(h, (d["h2"] / 4.0) * h)])
            cv.create_line(pts_t, fill="#ef4444", width=2)
            cv.create_line(pts_p, fill="#38bdf8", width=2)
            cv.create_line(pts_h2, fill="#f59e0b", width=2)

        tk.Label(win, text="■ Nhiệt độ (°C)   ■ Áp suất (MPa)   ■ Khí Hydro (%)", fg="#94a3b8", bg="#0b0f14", font=("Consolas", 9)).pack()

        tk.Label(win, text="📜 NHẬT KÝ THAO TÁC CUỐI CÙNG:", font=("Consolas", 10, "bold"), fg="#38bdf8", bg="#0b0f14").pack(anchor="w", padx=15, pady=(8, 2))
        txt = tk.Text(win, height=5, bg="#05080c", fg="#cbd5e1", font=("Consolas", 9))
        txt.pack(fill="x", padx=15)
        txt.insert("1.0", "\n".join(self.last_actions))
        txt.config(state="disabled")

        tk.Button(win, text="↻ KHỞI ĐỘNG LẠI HỆ THỐNG", bg="#065f46", fg="white", font=("Consolas", 11, "bold"),
                  pady=6, command=lambda: [win.destroy(), self.reset_simulation(self.scenario)]).pack(pady=12)

    def open_cold_start_guide(self):
        guide = tk.Toplevel(self.root)
        guide.title("📘 HƯỚNG DẪN KHỞI ĐỘNG LẠNH (COLD START CHECKLIST)")
        guide.geometry("540x460")
        guide.configure(bg="#0f172a")

        tk.Label(guide, text="QUY TRÌNH ĐƯA LÒ TỪ 50°C LÊN HÒA LƯỚI AN TOÀN",
                 font=("Consolas", 11, "bold"), fg="#38bdf8", bg="#0f172a", pady=10).pack()

        steps = [
            "1. Bật [🌀 THÁP GIẢI NHIỆT] và [💧 BƠM CẤP NƯỚC] ở Bảng 3 để chuẩn bị bình ngưng.",
            "2. Bật ít nhất 2 bơm làm mát ([BƠM 1], [BƠM 2]) ở tốc độ [CHUẨN].",
            "3. Rút từ từ [THANH ĐIỀU KHIỂN] lên khoảng 150 - 180 cm (Bấm NÂNG THANH hoặc phím ↑).",
            "4. Quan sát Nhiệt độ lò tăng lên ~450°C và Áp suất đạt ~6.0 - 7.0 MPa.",
            "5. Mở dần [VAN HƠI TUABIN] lên khoảng 35% - 45% (Phím →) để đẩy Tuabin lên 3000 RPM.",
            "6. Khi Tốc độ Tuabin nằm trong dải 2950 - 3050 RPM, bấm [⚡ ĐÓNG MAIN BREAKER] để hòa lưới!",
            "7. Điều chỉnh Thanh điều khiển & Van hơi để khớp với mục tiêu MW của Trung tâm Điều độ."
        ]

        frame = tk.Frame(guide, bg="#1e293b", padx=12, pady=10)
        frame.pack(fill="both", expand=True, padx=14, pady=6)

        for step in steps:
            var = tk.BooleanVar()
            cb = tk.Checkbutton(frame, text=step, variable=var, wraplength=470, justify="left",
                                bg="#1e293b", fg="#e2e8f0", selectcolor="#0f172a",
                                activebackground="#1e293b", activeforeground="#38bdf8",
                                font=("Consolas", 9), pady=4)
            cb.pack(anchor="w")

        tk.Button(guide, text="ĐÓNG HƯỚNG DẪN", bg="#0284c7", fg="white", command=guide.destroy, pady=4).pack(pady=8)

if __name__ == "__main__":
    root = tk.Tk()
    app = RBMKSimulatorV4(root)
    root.mainloop()
