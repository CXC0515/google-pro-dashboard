import Cocoa
import Foundation

private final class CapsuleProgressView: NSView {
    private let fraction: CGFloat
    private let fillColor: NSColor

    init(frame: NSRect, pct: Double, color: NSColor) {
        self.fraction = CGFloat(min(max(pct, 0.0), 100.0) / 100.0)
        self.fillColor = color
        super.init(frame: frame)
    }

    required init?(coder: NSCoder) { fatalError("init(coder:) not implemented") }

    override func draw(_ dirtyRect: NSRect) {
        super.draw(dirtyRect)
        let r = bounds.height / 2.0
        let trackPath = NSBezierPath(roundedRect: bounds, xRadius: r, yRadius: r)
        NSColor.labelColor.withAlphaComponent(0.12).setFill()
        trackPath.fill()

        if fraction > 0.005 {
            let w = max(bounds.height, bounds.width * fraction)
            let fillRect = NSRect(x: 0, y: 0, width: min(w, bounds.width), height: bounds.height)
            let fillPath = NSBezierPath(roundedRect: fillRect, xRadius: r, yRadius: r)
            fillColor.setFill()
            fillPath.fill()
        }
    }
}

final class AppDelegate: NSObject, NSApplicationDelegate {
    private var statusItem: NSStatusItem!
    private var timer: Timer?
    private var hasLoadedOnce = false
    private var consecutiveFailures = 0
    private let baseURL = ProcessInfo.processInfo.environment["FLEET_URL"] ?? "http://127.0.0.1:7788"
    private let fleetBin: String = {
        if let env = ProcessInfo.processInfo.environment["FLEET_BIN"], !env.isEmpty {
            return env
        }
        let appURL = Bundle.main.bundleURL
        let candidate = appURL.deletingLastPathComponent().deletingLastPathComponent().appendingPathComponent("bin/fleet").path
        if FileManager.default.isExecutableFile(atPath: candidate) {
            return candidate
        }
        return "pro"
    }()

    func applicationDidFinishLaunching(_ notification: Notification) {
        statusItem = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
        setBarTitle("G --  C --")
        rebuildMenu(state: nil, errorText: "正在连接本地驾驶舱…")
        refreshState()
        timer = Timer.scheduledTimer(withTimeInterval: 45.0, repeats: true) { [weak self] _ in
            self?.refreshState()
        }
    }

    private func setBarTitle(_ text: String) {
        guard let btn = statusItem.button else { return }
        let font = NSFont.monospacedDigitSystemFont(ofSize: 12.5, weight: .medium)
        btn.attributedTitle = NSAttributedString(string: text, attributes: [.font: font])
    }

    private func fmtTokens(_ n: Double) -> String {
        if n >= 1_000_000_000 { return String(format: "%.2fB", n / 1_000_000_000) }
        if n >= 1_000_000 { return String(format: "%.1fM", n / 1_000_000) }
        if n >= 1_000 { return String(format: "%.1fK", n / 1_000) }
        return "\(Int(n))"
    }

    private func dotColor(forPct pct: Double?) -> NSColor {
        guard let p = pct else { return NSColor.secondaryLabelColor }
        if p >= 40 { return NSColor.systemGreen }
        if p >= 15 { return NSColor.systemOrange }
        return NSColor.systemRed
    }

    private func infoRow(
        dot: NSColor? = nil,
        label: String,
        value: String = "",
        bold: Bool = false,
        secondary: Bool = false
    ) -> NSMenuItem {
        let item = NSMenuItem()
        let width: CGFloat = 310
        let height: CGFloat = 24
        let container = NSView(frame: NSRect(x: 0, y: 0, width: width, height: height))

        let attr = NSMutableAttributedString()
        let font = NSFont.monospacedDigitSystemFont(ofSize: 13, weight: bold ? .semibold : .regular)
        let valFont = NSFont.monospacedDigitSystemFont(ofSize: 13, weight: .semibold)
        let primaryColor = secondary ? NSColor.secondaryLabelColor : NSColor.labelColor

        if let c = dot {
            attr.append(NSAttributedString(string: "●  ", attributes: [
                .font: NSFont.systemFont(ofSize: 10),
                .foregroundColor: c,
                .baselineOffset: 1.0
            ]))
        }
        attr.append(NSAttributedString(string: label, attributes: [
            .font: font,
            .foregroundColor: primaryColor
        ]))
        if !value.isEmpty {
            attr.append(NSAttributedString(string: "  \(value)", attributes: [
                .font: valFont,
                .foregroundColor: NSColor.labelColor
            ]))
        }

        let tf = NSTextField(labelWithAttributedString: attr)
        tf.lineBreakMode = .byTruncatingTail
        tf.frame = NSRect(x: 14, y: 3, width: width - 28, height: 18)
        container.addSubview(tf)
        item.view = container
        return item
    }

    private func progressRow(
        label: String,
        value: String,
        pct: Double?,
        color: NSColor
    ) -> NSMenuItem {
        let item = NSMenuItem()
        let width: CGFloat = 310
        let height: CGFloat = 38
        let padX: CGFloat = 14
        let innerW = width - padX * 2
        let container = NSView(frame: NSRect(x: 0, y: 0, width: width, height: height))

        let titleLbl = NSTextField(labelWithString: label)
        titleLbl.font = NSFont.systemFont(ofSize: 12.5, weight: .medium)
        titleLbl.textColor = NSColor.labelColor
        titleLbl.frame = NSRect(x: padX, y: 17, width: 110, height: 16)
        container.addSubview(titleLbl)

        let valLbl = NSTextField(labelWithString: value)
        valLbl.font = NSFont.monospacedDigitSystemFont(ofSize: 12.0, weight: .semibold)
        valLbl.textColor = NSColor.secondaryLabelColor
        valLbl.alignment = .right
        valLbl.lineBreakMode = .byTruncatingTail
        valLbl.frame = NSRect(x: padX + 90, y: 17, width: innerW - 90, height: 16)
        container.addSubview(valLbl)

        let bar = CapsuleProgressView(
            frame: NSRect(x: padX, y: 6, width: innerW, height: 6),
            pct: pct ?? 0.0,
            color: color
        )
        container.addSubview(bar)

        item.view = container
        return item
    }

    @objc private func refreshState() {
        guard let url = URL(string: "\(baseURL)/api/state") else { return }
        var req = URLRequest(url: url, timeoutInterval: 20.0)
        req.cachePolicy = .reloadIgnoringLocalCacheData
        URLSession.shared.dataTask(with: req) { [weak self] data, _, err in
            DispatchQueue.main.async {
                guard let self = self else { return }
                if let err = err {
                    self.consecutiveFailures += 1
                    let nsErr = err as NSError
                    // Keep last valid reading on transient timeout while probes refresh
                    if self.hasLoadedOnce && nsErr.code == NSURLErrorTimedOut && self.consecutiveFailures < 3 {
                        return
                    }
                    self.setBarTitle("Pro 离线")
                    self.rebuildMenu(state: nil, errorText: err.localizedDescription)
                    return
                }
                guard let data = data,
                      let obj = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else {
                    self.setBarTitle("Pro 异常")
                    self.rebuildMenu(state: nil, errorText: "无法解析 /api/state")
                    return
                }
                self.hasLoadedOnce = true
                self.consecutiveFailures = 0
                self.updateFromState(obj)
            }
        }.resume()
    }

    private func updateFromState(_ state: [String: Any]) {
        let pools = state["pools"] as? [[String: Any]] ?? []
        var gPct = "--"
        var cPct = "--"
        for p in pools {
            let pid = p["pool"] as? String ?? ""
            let pct5 = p["pct_5h"] as? Double ?? p["pct"] as? Double
            if pid == "agy_gemini_weekly", let v = pct5 {
                gPct = "\(Int(v.rounded()))%"
            } else if pid == "agy_claude_5h", let v = pct5 {
                cPct = "\(Int(v.rounded()))%"
            }
        }
        setBarTitle("G \(gPct)  C \(cPct)")
        rebuildMenu(state: state, errorText: nil)
    }

    private func rebuildMenu(state: [String: Any]?, errorText: String?) {
        let menu = NSMenu()
        menu.autoenablesItems = false

        menu.addItem(infoRow(label: "Google AI Pro Dashboard", bold: true))

        if let err = errorText {
            menu.addItem(infoRow(dot: NSColor.systemRed, label: err, secondary: true))
        } else if let state = state {
            if let routing = state["routing"] as? [String: Any],
               let hl = routing["headline_zh"] as? String, !hl.isEmpty {
                menu.addItem(infoRow(label: hl, secondary: true))
            }
            menu.addItem(NSMenuItem.separator())

            let pools = state["pools"] as? [[String: Any]] ?? []
            for p in pools {
                let pid = p["pool"] as? String ?? ""
                let pct = p["pct_5h"] as? Double ?? p["pct"] as? Double
                let primary = (p["primary"] as? String ?? "").replacingOccurrences(of: " · ", with: "  ")
                switch pid {
                case "agy_gemini_weekly":
                    menu.addItem(progressRow(label: "Gemini", value: primary, pct: pct, color: dotColor(forPct: pct)))
                case "agy_claude_5h":
                    menu.addItem(progressRow(label: "Claude", value: primary, pct: pct, color: dotColor(forPct: pct)))
                case "colab_cu":
                    menu.addItem(progressRow(label: "Colab GPU", value: primary, pct: pct, color: dotColor(forPct: pct)))
                case "paid_gemini_api":
                    if let meta = p["meta"] as? [String: Any], let rem = meta["remaining_usd"] as? Double {
                        let bud = (meta["budget_usd"] as? Double) ?? (meta["monthly_usd"] as? Double) ?? 10.0
                        let gcpPct = pct ?? (bud > 0 ? min(100.0, max(0.0, rem / bud * 100.0)) : 0.0)
                        menu.addItem(progressRow(label: "GCP 赠金", value: String(format: "$%.2f  %.0f%%", rem, gcpPct), pct: gcpPct, color: NSColor.systemBlue))
                    } else {
                        menu.addItem(progressRow(label: "GCP 赠金", value: primary, pct: pct, color: NSColor.systemBlue))
                    }
                case "flow_credits":
                    menu.addItem(progressRow(label: "Flow", value: primary, pct: pct, color: NSColor.systemOrange))
                default:
                    continue
                }
            }

            if let lens = state["lens"] as? [String: Any] {
                menu.addItem(NSMenuItem.separator())
                if let d7 = lens["d7_usd"] as? Double, d7 > 0 {
                    let roi = d7 / 19.99
                    menu.addItem(progressRow(
                        label: "7d 回本",
                        value: String(format: "$%.1f (%.2f×)", d7, roi),
                        pct: min(100.0, roi * 100.0),
                        color: roi >= 1.0 ? NSColor.systemGreen : NSColor.systemBlue
                    ))
                }
                if let tok = lens["all_tokens"] as? Double, tok > 0 {
                    let hit = lens["cache_hit_pct"] as? Double ?? 0
                    menu.addItem(infoRow(dot: NSColor.systemPurple, label: "累计 Token:", value: "\(fmtTokens(tok))  缓存 \(String(format: "%.0f%%", hit))"))
                }
            }
        }

        menu.addItem(NSMenuItem.separator())
        menu.addItem(makeItem("打开驾驶舱", action: #selector(openDashboard), key: "o"))
        menu.addItem(makeItem("打开热力图与调度台", action: #selector(openROI), key: "d"))
        menu.addItem(makeItem("唤醒 5h 池", action: #selector(triggerWakeup), key: "w"))
        menu.addItem(makeItem("立即刷新", action: #selector(refreshState), key: "r"))
        menu.addItem(NSMenuItem.separator())
        menu.addItem(makeItem("退出菜单栏", action: #selector(quitApp), key: "q"))

        statusItem.menu = menu
    }

    private func makeItem(_ title: String, action: Selector, key: String) -> NSMenuItem {
        let item = NSMenuItem(title: title, action: action, keyEquivalent: key)
        item.target = self
        item.isEnabled = true
        return item
    }

    @objc private func openDashboard() {
        if let url = URL(string: baseURL) { NSWorkspace.shared.open(url) }
    }

    @objc private func openROI() {
        if let url = URL(string: "\(baseURL)/#roi") { NSWorkspace.shared.open(url) }
    }

    @objc private func triggerWakeup() {
        DispatchQueue.global(qos: .utility).async { [weak self] in
            guard let self = self else { return }
            let task = Process()
            if self.fleetBin.hasPrefix("/") {
                task.executableURL = URL(fileURLWithPath: self.fleetBin)
                task.arguments = ["wakeup"]
            } else {
                task.executableURL = URL(fileURLWithPath: "/usr/bin/env")
                task.arguments = [self.fleetBin, "wakeup"]
            }
            try? task.run()
            task.waitUntilExit()
            DispatchQueue.main.asyncAfter(deadline: .now() + 1.0) { self.refreshState() }
        }
    }

    @objc private func quitApp() {
        NSApplication.shared.terminate(nil)
    }
}

let app = NSApplication.shared
app.setActivationPolicy(.accessory)
let delegate = AppDelegate()
app.delegate = delegate
app.run()
