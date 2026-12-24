import javax.swing.*;
import java.awt.*;

public class RBMKSimulatorV9 extends JFrame {
    // Trang thai vat ly
    private double nDensity = 1e-6, c1 = 0.0, c2 = 0.0;
    private final double beta1 = 0.0025, beta2 = 0.0040, l1 = 0.0124, l2 = 0.0305, promptL = 0.001;
    private double reactivityPcm = 0.0, thermalMw = 0.0, coreTemp = 50.0, graphiteTemp = 50.0;
    private double pressure = 0.10, voidFrac = 0.0, drumLevel = 55.0;
    private double iodine = 0.0, xenon = 0.0, boronPpm = 0.0;

    // Dieu khien
    private double rodManual = 0.0, rodAz = 350.0, steamValve = 0.0, turbineRpm = 0.0, gridMw = 0.0;
    private boolean cpsOn = false, secondaryOn = false, gridSynced = false;
    private boolean az5Triggered = false, coreDestroyed = false;
    private double az5Timer = 0.0;
    private int mcpCount = 0;

    // Thanh phan giao dien
    private JLabel lblStatus, lblCore, lblCool, lblElec, lblLog;
    private JButton btnCps, btnMcp, btnSec, btnSync;

    public RBMKSimulatorV9() {
        setTitle("RBMK-1500 SCADA v9.0 - JAVA EDITION");
        setSize(880, 560);
        setDefaultCloseOperation(EXIT_ON_CLOSE);
        setLocationRelativeTo(null);
        getContentPane().setBackground(new Color(6, 9, 14));
        setLayout(new BorderLayout(8, 8));

        buildUI();

        // Vong lap vat ly 250ms (dt = 0.25s)
        Timer timer = new Timer(250, e -> {
            stepPhysics(0.25);
            updateUI();
        });
        timer.start();
    }

    private void buildUI() {
        JPanel topPanel = new JPanel(new FlowLayout(FlowLayout.LEFT, 15, 8));
        topPanel.setBackground(new Color(15, 23, 42));
        JLabel title = new JLabel("RBMK-1500 SCADA v9.0 (JAVA)");
        title.setFont(new Font("Consolas", Font.BOLD, 16));
        title.setForeground(new Color(56, 189, 248));
        lblStatus = new JLabel("● SAN SANG VAN HANH");
        lblStatus.setFont(new Font("Consolas", Font.BOLD, 14));
        lblStatus.setForeground(new Color(34, 197, 94));
        topPanel.add(title);
        topPanel.add(lblStatus);
        add(topPanel, BorderLayout.NORTH);

        JPanel centerPanel = new JPanel(new GridLayout(1, 3, 8, 8));
        centerPanel.setBackground(new Color(6, 9, 14));
        centerPanel.setBorder(BorderFactory.createEmptyBorder(5, 10, 5, 10));

        lblCore = createMonitorLabel("VUNG HOAT");
        lblCool = createMonitorLabel("LAM MAT & LO HOI");
        lblElec = createMonitorLabel("TUABIN & LUOI DIEN");

        centerPanel.add(lblCore);
        centerPanel.add(lblCool);
        centerPanel.add(lblElec);
        add(centerPanel, BorderLayout.CENTER);

        JPanel bottomPanel = new JPanel(new BorderLayout(5, 5));
        bottomPanel.setBackground(new Color(12, 18, 25));
        bottomPanel.setBorder(BorderFactory.createEmptyBorder(8, 10, 10, 10));

        JPanel ctrlGrid = new JPanel(new GridLayout(3, 4, 6, 6));
        ctrlGrid.setBackground(new Color(12, 18, 25));

        btnCps = createBtn("CPS: OFF", new Color(31, 41, 55), e -> {
            cpsOn = !cpsOn;
            log(cpsOn ? "Da bat bom lam mat thanh dieu khien (CPS)." : "Da tat CPS.");
        });

        btnMcp = createBtn("MCP: 0/4", new Color(31, 41, 55), e -> {
            mcpCount = (mcpCount + 1) % 5;
            log("So bom tuan hoan chinh MCP dang chay: " + mcpCount);
        });

        btnSec = createBtn("He thu cap: OFF", new Color(31, 41, 55), e -> {
            secondaryOn = !secondaryOn;
            log(secondaryOn ? "Da bat CWP + Thap + Bom cap MFP." : "Da tat he thu cap.");
        });

        JButton btnAz5 = createBtn("AZ-5 SCRAM", new Color(153, 27, 27), e -> {
            if (!az5Triggered) {
                az5Triggered = true;
                az5Timer = 0.0;
                log("CANH BAO: KICH HOAT AZ-5! Xung dau thanh than chi (+1100 pcm)!");
            }
        });

        JButton btnRodDown = createBtn("Cam thanh (-10cm)", new Color(30, 58, 138), e -> rodManual = Math.max(0, rodManual - 10));
        JButton btnRodUp = createBtn("Rut thanh (+10cm)", new Color(180, 83, 9), e -> {
            if (!cpsOn) log("CANH BAO: Phai bat CPS truoc khi rut thanh!");
            rodManual = Math.min(350, rodManual + 10);
        });

        JButton btnValveDown = createBtn("Van hoi -5%", new Color(30, 58, 138), e -> steamValve = Math.max(0, steamValve - 5));
        JButton btnValveUp = createBtn("Van hoi +5%", new Color(180, 83, 9), e -> steamValve = Math.min(100, steamValve + 5));

        JButton btnBoronPlus = createBtn("+60 ppm Boron", new Color(49, 46, 129), e -> boronPpm = Math.min(2000, boronPpm + 60));
        JButton btnBoronMinus = createBtn("-60 ppm Boron", new Color(31, 41, 55), e -> boronPpm = Math.max(0, boronPpm - 60));

        btnSync = createBtn("Hoa luoi: CHUA", new Color(31, 41, 55), e -> {
            if (turbineRpm >= 2750) {
                gridSynced = !gridSynced;
                log(gridSynced ? "Da hoa luoi dien quoc gia thanh cong!" : "Da ngat hoa luoi.");
            } else {
                log("LOI: Tuabin can dat >= 2750 RPM moi duoc hoa luoi!");
            }
        });

        JButton btnReset = createBtn("Reset Lo", new Color(6, 95, 70), e -> resetSim());

        ctrlGrid.add(btnCps); ctrlGrid.add(btnMcp); ctrlGrid.add(btnSec); ctrlGrid.add(btnAz5);
        ctrlGrid.add(btnRodDown); ctrlGrid.add(btnRodUp); ctrlGrid.add(btnValveDown); ctrlGrid.add(btnValveUp);
        ctrlGrid.add(btnBoronPlus); ctrlGrid.add(btnBoronMinus); ctrlGrid.add(btnSync); ctrlGrid.add(btnReset);

        lblLog = new JLabel("Event Log: Thuc hien quy trinh: Bat CPS -> Bat >=2 MCP -> Bat He thu cap -> Rut thanh.");
        lblLog.setFont(new Font("Consolas", Font.PLAIN, 12));
        lblLog.setForeground(new Color(134, 239, 172));

        bottomPanel.add(ctrlGrid, BorderLayout.CENTER);
        bottomPanel.add(lblLog, BorderLayout.SOUTH);
        add(bottomPanel, BorderLayout.SOUTH);
    }

    private JLabel createMonitorLabel(String title) {
        JLabel lbl = new JLabel();
        lbl.setFont(new Font("Consolas", Font.PLAIN, 13));
        lbl.setForeground(new Color(226, 232, 240));
        lbl.setBackground(new Color(8, 13, 20));
        lbl.setOpaque(true);
        lbl.setVerticalAlignment(SwingConstants.TOP);
        lbl.setBorder(BorderFactory.createTitledBorder(
                BorderFactory.createLineBorder(new Color(51, 65, 85)), title,
                0, 0, new Font("Consolas", Font.BOLD, 12), new Color(56, 189, 248)));
        return lbl;
    }

    private JButton createBtn(String text, Color bg, java.awt.event.ActionListener al) {
        JButton b = new JButton(text);
        b.setBackground(bg);
        b.setForeground(Color.WHITE);
        b.setFont(new Font("Consolas", Font.BOLD, 12));
        b.setFocusPainted(false);
        b.addActionListener(al);
        return b;
    }

    private void log(String msg) {
        lblLog.setText("Event Log: " + msg);
    }

    private void resetSim() {
        nDensity = 1e-6; c1 = 0; c2 = 0;
        reactivityPcm = 0; thermalMw = 0; coreTemp = 50; graphiteTemp = 50;
        pressure = 0.10; voidFrac = 0; drumLevel = 55;
        iodine = 0; xenon = 0; boronPpm = 0;
        rodManual = 0; rodAz = 350; steamValve = 0; turbineRpm = 0; gridMw = 0;
        cpsOn = false; secondaryOn = false; gridSynced = false;
        az5Triggered = false; coreDestroyed = false; az5Timer = 0; mcpCount = 0;
        log("Da khoi dong lai mo phong ve trang thai nguoi.");
    }

    private void stepPhysics(double dt) {
        if (coreDestroyed) return;

        double flow = Math.max(2.0, mcpCount * 26.0);
        voidFrac = Math.max(0.0, Math.min(0.90, (thermalMw / flow - 3.2) * 0.045));

        double rodReac = ((350.0 - rodManual) / 350.0) * -7800.0 + ((350.0 - rodAz) / 350.0) * -12000.0;
        double voidReac = voidFrac * 100.0 * 22.0;
        double doppler = (coreTemp - 280.0) * -2.6;
        double graphReac = (graphiteTemp - 280.0) * 1.1;
        double xeReac = -xenon * 1.25;
        double bReac = boronPpm * -8.2;
        double tipSpike = (az5Triggered && az5Timer < 1.7) ? 1100.0 * Math.max(0, 1.0 - az5Timer / 1.5) : 0.0;

        reactivityPcm = rodReac + voidReac + doppler + graphReac + xeReac + bReac + tipSpike;

        double rho = reactivityPcm * 1e-5;
        double beta = beta1 + beta2;
        if (rho >= beta * 0.92) {
            nDensity *= Math.exp(Math.min(10.0, (rho - beta) / promptL * dt));
            if (nDensity > 80.0) {
                coreDestroyed = true;
                log("THAM HOA: PROMPT CRITICAL - VUNG HOAT DA PHAT NO!");
            }
        } else {
            double dn = ((rho - beta) / promptL * nDensity + l1 * c1 + l2 * c2) * dt;
            double dc1 = (beta1 / promptL * nDensity - l1 * c1) * dt;
            double dc2 = (beta2 / promptL * nDensity - l2 * c2) * dt;
            nDensity = Math.max(1e-9, nDensity + dn);
            c1 = Math.max(0, c1 + dc1);
            c2 = Math.max(0, c2 + dc2);
        }

        double targetMw = nDensity * 3400.0;
        thermalMw = Math.max(0, Math.min(5000, thermalMw + (targetMw - thermalMw) * 0.18 * dt));

        coreTemp = Math.max(35, Math.min(2900, coreTemp + (thermalMw * 0.95 / flow - (coreTemp - 35) * 0.025) * dt));
        graphiteTemp += ((coreTemp - graphiteTemp) * 0.01 - (graphiteTemp - 35) * 0.0012) * dt;

        double steamGen = thermalMw * 0.44 * (0.55 + 0.45 * (1.0 - voidFrac));
        double steamOut = (steamValve / 100.0) * pressure * 58.0;
        pressure = Math.max(0.05, Math.min(19.0, pressure + (steamGen - steamOut) * 0.001 * dt));

        double feed = secondaryOn ? 60.0 : 0.0;
        drumLevel = Math.max(0, Math.min(100, drumLevel + (feed - steamGen) * 0.045 * dt));

        if (steamValve > 2.0 && pressure > 1.2) {
            double tgtRpm = Math.min(3450.0, (steamValve / 100.0) * pressure * 400.0);
            turbineRpm += (tgtRpm - turbineRpm) * 0.14 * dt;
        } else {
            turbineRpm *= 0.98;
        }

        if (gridSynced) {
            double avail = Math.min(thermalMw * 0.34, 1600.0);
            gridMw += (avail - gridMw) * 0.1 * dt;
        } else {
            gridMw *= 0.9;
        }

        double pf = Math.min(1.6, thermalMw / 3200.0);
        iodine = Math.max(0, Math.min(130, iodine + (pf * 3.0 - iodine * 0.032) * dt));
        xenon = Math.max(0, Math.min(160, xenon + (iodine * 0.03 + pf * 0.45 - pf * 0.05 * xenon - xenon * 0.007) * dt));

        if (az5Triggered) {
            az5Timer += dt;
            rodAz = Math.max(0, rodAz - 38.0 * dt);
            rodManual = Math.max(0, rodManual - 28.0 * dt);
        }
    }

    private void updateUI() {
        if (coreDestroyed) {
            lblStatus.setText("● CORE DESTROYED");
            lblStatus.setForeground(Color.RED);
        } else if (coreTemp > 2300) {
            lblStatus.setText("● MELTDOWN");
            lblStatus.setForeground(Color.ORANGE);
        } else if (thermalMw > 40) {
            lblStatus.setText("● DANG VAN HANH");
            lblStatus.setForeground(new Color(34, 197, 94));
        } else {
            lblStatus.setText("● SAN SANG / NGUOI");
            lblStatus.setForeground(new Color(56, 189, 248));
        }

        lblCore.setText(String.format(
            "<html><body style='padding:6px;'>" +
            "Cong suat nhiet: <b>%.0f MW</b><br><br>" +
            "Do phan ung (p): <b>%+.0f pcm</b><br><br>" +
            "Mat do Neutron : %.2e<br><br>" +
            "Nhiet Fuel     : %.0f C<br><br>" +
            "Nhiet Graphite : %.0f C<br><br>" +
            "Thanh Manual   : %.0f / 350 cm<br><br>" +
            "Xenon / Boron  : %.1f%% / %.0f ppm" +
            "</body></html>",
            thermalMw, reactivityPcm, nDensity, coreTemp, graphiteTemp, rodManual, xenon, boronPpm
        ));

        lblCool.setText(String.format(
            "<html><body style='padding:6px;'>" +
            "Ap suat lo     : <b>%.2f MPa</b><br><br>" +
            "Do rong (Void) : <b>%.1f %%</b><br><br>" +
            "Muc trong hoi  : <b>%.1f %%</b><br><br>" +
            "Bom MCP chay   : %d / 4 bom<br><br>" +
            "Lam mat CPS    : %s<br><br>" +
            "He thu cap     : %s" +
            "</body></html>",
            pressure, voidFrac * 100, drumLevel, mcpCount, cpsOn ? "BAT" : "TAT", secondaryOn ? "BAT" : "TAT"
        ));

        lblElec.setText(String.format(
            "<html><body style='padding:6px;'>" +
            "Do mo van hoi  : <b>%.0f %%</b><br><br>" +
            "Toc do Tuabin  : <b>%.0f RPM</b><br><br>" +
            "Trang thai luoi: <b>%s</b><br><br>" +
            "Cong suat phat : <b>%.0f / 600 MW</b>" +
            "</body></html>",
            steamValve, turbineRpm, gridSynced ? "DA HOA LUOI" : "CHUA HOA", gridMw
        ));

        btnCps.setText("CPS: " + (cpsOn ? "ON" : "OFF"));
        btnCps.setBackground(cpsOn ? new Color(2, 132, 199) : new Color(31, 41, 55));
        btnMcp.setText("MCP: " + mcpCount + "/4");
        btnMcp.setBackground(mcpCount >= 2 ? new Color(2, 132, 199) : new Color(31, 41, 55));
        btnSec.setText("He thu cap: " + (secondaryOn ? "ON" : "OFF"));
        btnSec.setBackground(secondaryOn ? new Color(5, 150, 105) : new Color(31, 41, 55));
        btnSync.setText("Hoa luoi: " + (gridSynced ? "DA HOA" : "CHUA"));
        btnSync.setBackground(gridSynced ? new Color(6, 95, 70) : new Color(31, 41, 55));
    }

    public static void main(String[] args) {
        SwingUtilities.invokeLater(() -> new RBMKSimulatorV9().setVisible(true));
    }
}
