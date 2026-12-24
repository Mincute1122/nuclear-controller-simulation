#include <iostream>
#include <iomanip>
#include <cmath>
#include <string>
#include <algorithm>

#ifdef _WIN32
#include <conio.h>
#include <windows.h>
#else
#include <unistd.h>
#include <termios.h>
#include <fcntl.h>
#endif

using namespace std;

char getKeyNonBlocking() {
#ifdef _WIN32
    if (_kbhit()) return _getch();
    return 0;
#else
    struct termios oldt, newt;
    int ch, oldf;
    tcgetattr(STDIN_FILENO, &oldt);
    newt = oldt;
    newt.c_lflag &= ~(ICANON | ECHO);
    tcsetattr(STDIN_FILENO, TCSANOW, &newt);
    oldf = fcntl(STDIN_FILENO, F_GETFL, 0);
    fcntl(STDIN_FILENO, F_SETFL, oldf | O_NONBLOCK);
    ch = getchar();
    tcsetattr(STDIN_FILENO, TCSANOW, &oldt);
    fcntl(STDIN_FILENO, F_SETFL, oldf);
    if (ch != EOF) return (char)ch;
    return 0;
#endif
}

void sleepMs(int ms) {
#ifdef _WIN32
    Sleep(ms);
#else
    usleep(ms * 1000);
#endif
}

struct RBMKState {
    bool running = true;
    bool core_destroyed = false;
    bool meltdown = false;
    double time_s = 0.0;

    // Vung hoat & Dong hoc 2 nhom
    double n_density = 1e-6;
    double c1 = 0.0, c2 = 0.0;
    double beta1 = 0.0025, beta2 = 0.0040;
    double lambda1 = 0.0124, lambda2 = 0.0305;
    double prompt_l = 0.001;

    double reactivity_pcm = 0.0;
    double thermal_mw = 0.0;
    double core_temp = 50.0;
    double graphite_temp = 50.0;
    double pressure = 0.10;
    double void_frac = 0.0;

    // Doc to & Dieu khien
    double iodine = 0.0, xenon = 0.0, boron_ppm = 0.0;
    double rod_manual = 0.0;   // 0..350 cm (0 = cam sau, 350 = rut het)
    double rod_az = 350.0;     // 350 = rut tren dinh
    bool az5_triggered = false;
    double az5_timer = 0.0;

    // Lam mat & Tuabin & Dien
    bool cps_on = false;
    int mcp_count = 0;         // 0..4
    bool secondary_on = false;
    double drum_level = 55.0;
    double steam_valve = 0.0;  // 0..100%
    double turbine_rpm = 0.0;
    bool grid_synced = false;
    double grid_mw = 0.0;
    bool bus_6kv = true;
    bool edg_on = false;
    string last_event = "San sang van hanh. Bam [C] CPS, [M] MCP, [S] Secondary.";
};

void stepPhysics(RBMKState& s, double dt) {
    if (s.core_destroyed) return;
    s.time_s += dt;

    // 1. Dien & Lam mat
    double flow = s.bus_6kv ? (s.mcp_count * 26.0) : 0.0;
    if (flow < 1.0) flow = 2.0;

    s.void_frac = clamp((s.thermal_mw / flow - 3.2) * 0.045, 0.0, 0.90);

    // 2. Do phan ung (Reactivity)
    double rod_reac = ((350.0 - s.rod_manual) / 350.0) * -7800.0
                    + ((350.0 - s.rod_az) / 350.0) * -12000.0;
    double void_reac = s.void_frac * 100.0 * 22.0;
    double doppler = (s.core_temp - 280.0) * -2.6;
    double graph_reac = (s.graphite_temp - 280.0) * 1.1;
    double xe_reac = -s.xenon * 1.25;
    double b_reac = s.boron_ppm * -8.2;

    double tip_spike = 0.0;
    if (s.az5_triggered && s.az5_timer < 1.7) {
        tip_spike = 1100.0 * max(0.0, 1.0 - s.az5_timer / 1.5);
    }

    s.reactivity_pcm = rod_reac + void_reac + doppler + graph_reac + xe_reac + b_reac + tip_spike;

    // 3. Dong hoc Neutron 2 nhom
    double rho = s.reactivity_pcm * 1e-5;
    double beta = s.beta1 + s.beta2;
    if (rho >= beta * 0.92) {
        s.n_density *= exp(min(10.0, (rho - beta) / s.prompt_l * dt));
        if (s.n_density > 80.0) {
            s.core_destroyed = true;
            s.meltdown = true;
            s.last_event = "THAM HOA: PROMPT CRITICAL - VUNG HOAT PHAT NO!";
        }
    } else {
        double dn = ((rho - beta) / s.prompt_l * s.n_density + s.lambda1 * s.c1 + s.lambda2 * s.c2) * dt;
        double dc1 = (s.beta1 / s.prompt_l * s.n_density - s.lambda1 * s.c1) * dt;
        double dc2 = (s.beta2 / s.prompt_l * s.n_density - s.lambda2 * s.c2) * dt;
        s.n_density = max(1e-9, s.n_density + dn);
        s.c1 = max(0.0, s.c1 + dc1);
        s.c2 = max(0.0, s.c2 + dc2);
    }

    double target_mw = s.n_density * 3400.0;
    s.thermal_mw = clamp(s.thermal_mw + (target_mw - s.thermal_mw) * 0.18 * dt, 0.0, 5000.0);

    // 4. Nhiet do, Ap suat & Trong hoi
    s.core_temp = clamp(s.core_temp + (s.thermal_mw * 0.95 / flow - (s.core_temp - 35.0) * 0.025) * dt, 35.0, 2900.0);
    s.graphite_temp += ((s.core_temp - s.graphite_temp) * 0.01 - (s.graphite_temp - 35.0) * 0.0012) * dt;

    double steam_gen = s.thermal_mw * 0.44 * (0.55 + 0.45 * (1.0 - s.void_frac));
    double steam_out = (s.steam_valve / 100.0) * s.pressure * 58.0;
    s.pressure = clamp(s.pressure + (steam_gen - steam_out) * 0.001 * dt, 0.05, 19.0);

    double feed = s.secondary_on ? 60.0 : 0.0;
    s.drum_level = clamp(s.drum_level + (feed - steam_gen) * 0.045 * dt, 0.0, 100.0);

    // 5. Tuabin & Dien
    if (s.steam_valve > 2.0 && s.pressure > 1.2) {
        double tgt_rpm = min(3450.0, (s.steam_valve / 100.0) * s.pressure * 400.0);
        s.turbine_rpm += (tgt_rpm - s.turbine_rpm) * 0.14 * dt;
    } else {
        s.turbine_rpm *= 0.98;
    }

    if (s.grid_synced) {
        double avail = min(s.thermal_mw * 0.34, 1600.0);
        s.grid_mw += (avail - s.grid_mw) * 0.1 * dt;
    } else {
        s.grid_mw *= 0.9;
    }

    // 6. Xenon-135
    double pf = min(1.6, s.thermal_mw / 3200.0);
    s.iodine = clamp(s.iodine + (pf * 3.0 - s.iodine * 0.032) * dt, 0.0, 130.0);
    double burn = pf * 0.05 * s.xenon;
    s.xenon = clamp(s.xenon + (s.iodine * 0.03 + pf * 0.45 - burn - s.xenon * 0.007) * dt, 0.0, 160.0);

    if (s.az5_triggered) {
        s.az5_timer += dt;
        s.rod_az = max(0.0, s.rod_az - 38.0 * dt);
        s.rod_manual = max(0.0, s.rod_manual - 28.0 * dt);
    }

    if (s.core_temp > 2300.0 && !s.meltdown) {
        s.meltdown = true;
        s.last_event = "CANH BAO DO: TAN CHAY VUNG HOAT (MELTDOWN)!";
    }
}

void renderUI(const RBMKState& s) {
    cout << "\033[H\033[J";
    cout << "====================================================================\n";
    cout << "  RBMK-1500 SCADA v9.0 (C++ ENGINE)  |  Thoi gian: " << fixed << setprecision(1) << s.time_s << "s\n";
    cout << "====================================================================\n";
    cout << " Trang thai : " << (s.core_destroyed ? "[NO VUNG HOAT]" : (s.meltdown ? "[MELTDOWN]" : "[VAN HANH]")) << "\n";
    cout << " Cong suat  : " << setprecision(0) << s.thermal_mw << " MWth  |  Phat luoi: " << s.grid_mw << " / 600 MWe\n";
    cout << " Phan ung   : " << showpos << s.reactivity_pcm << noshowpos << " pcm  |  n-density: " << scientific << setprecision(2) << s.n_density << fixed << "\n";
    cout << " Nhiet Fuel : " << setprecision(0) << s.core_temp << " C     |  Graphite : " << s.graphite_temp << " C\n";
    cout << " Ap suat    : " << setprecision(2) << s.pressure << " MPa   |  Void TB  : " << setprecision(1) << s.void_frac * 100.0 << " %\n";
    cout << " Muc Drum   : " << setprecision(1) << s.drum_level << " %     |  Xenon-135: " << s.xenon << " % | Boron: " << setprecision(0) << s.boron_ppm << " ppm\n";
    cout << "--------------------------------------------------------------------\n";
    cout << " Thanh Manual: " << s.rod_manual << "/350 cm | Thanh AZ: " << s.rod_az << "/350 cm | CPS: " << (s.cps_on ? "ON" : "OFF") << "\n";
    cout << " Bom MCP     : " << s.mcp_count << "/4 chay    | Secondary: " << (s.secondary_on ? "ON" : "OFF") << " | Dien 6kV: " << (s.bus_6kv ? "ON" : "MAT") << "\n";
    cout << " Van hoi     : " << s.steam_valve << " %      | Tuabin   : " << s.turbine_rpm << " RPM | Hoa luoi: " << (s.grid_synced ? "DA HOA" : "CHUA") << "\n";
    cout << "--------------------------------------------------------------------\n";
    cout << " LOG: " << s.last_event << "\n";
    cout << "--------------------------------------------------------------------\n";
    cout << " PHIM DIEU KHIEN:\n";
    cout << "  [W/S] Rut/Cam thanh (+10/-10cm) | [A/D] Dong/Mo van hoi (-5/+5%)\n";
    cout << "  [C] Bat/Tat CPS   | [M] Them/Bot bom MCP | [F] Bat/Tat Secondary\n";
    cout << "  [B/N] +/-60 Boron | [G] Hoa/Ngat luoi    | [X] AZ-5 SCRAM | [Q] Thoat\n";
}

int main() {
    RBMKState s;
    const double dt = 0.25;

    while (s.running) {
        char k = getKeyNonBlocking();
        if (k != 0) {
            k = toupper(k);
            if (k == 'Q') s.running = false;
            else if (k == 'W') {
                if (!s.cps_on) s.last_event = "CANH BAO: Bat CPS [C] truoc khi rut thanh!";
                s.rod_manual = min(350.0, s.rod_manual + 10.0);
            }
            else if (k == 'S') s.rod_manual = max(0.0, s.rod_manual - 10.0);
            else if (k == 'D') s.steam_valve = min(100.0, s.steam_valve + 5.0);
            else if (k == 'A') s.steam_valve = max(0.0, s.steam_valve - 5.0);
            else if (k == 'C') { s.cps_on = !s.cps_on; s.last_event = s.cps_on ? "CPS da bat." : "CPS da tat."; }
            else if (k == 'M') { s.mcp_count = (s.mcp_count + 1) % 5; s.last_event = "So bom MCP: " + to_string(s.mcp_count); }
            else if (k == 'F') { s.secondary_on = !s.secondary_on; s.last_event = s.secondary_on ? "He thu cap ON." : "He thu cap OFF."; }
            else if (k == 'B') s.boron_ppm = min(2000.0, s.boron_ppm + 60.0);
            else if (k == 'N') s.boron_ppm = max(0.0, s.boron_ppm - 60.0);
            else if (k == 'G') {
                if (s.turbine_rpm >= 2750.0) {
                    s.grid_synced = !s.grid_synced;
                    s.last_event = s.grid_synced ? "DA HOA LUOI THANH CONG!" : "Da ngat ket noi luoi.";
                } else {
                    s.last_event = "Loi: Tuabin chua dat 2750 RPM de hoa luoi!";
                }
            }
            else if (k == 'X') {
                if (!s.az5_triggered) {
                    s.az5_triggered = true;
                    s.az5_timer = 0.0;
                    s.last_event = "AZ-5 SCRAM KICH HOAT! Xung dau thanh than chi (+1100 pcm)!";
                }
            }
        }

        stepPhysics(s, dt);
        renderUI(s);
        sleepMs(250);
    }
    return 0;
}
