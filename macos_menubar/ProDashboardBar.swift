import Cocoa
import Foundation

final class AppDelegate: NSObject, NSApplicationDelegate {
    private var statusItem: NSStatusItem!
    private var timer: Timer?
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
        rebuildMenu(state: nil, errorText: "Loading…")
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

    @objc private func refreshState() {
        guard let url = URL(string: "\(baseURL)/api/state") else { return }
        var req = URLRequest(url: url, timeoutInterval: 6.0)
        req.cachePolicy = .reloadIgnoringLocalCacheData
        URLSession.shared.dataTask(with: req) { [weak self] data, _, err in
            DispatchQueue.main.async {
                guard let self = self else { return }
                if let err = err {
                    self.setBarTitle("Pro Offline")
                    self.rebuildMenu(state: nil, errorText: err.localizedDescription)
                    return
                }
                guard let data = data,
                      let obj = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else {
                    self.setBarTitle("Pro Err")
                    self.rebuildMenu(state: nil, errorText: "Invalid /api/state JSON")
                    return
                }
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
        let titleItem = NSMenuItem(title: "Google AI Pro Dashboard", action: nil, keyEquivalent: "")
        titleItem.isEnabled = false
        menu.addItem(titleItem)

        if let err = errorText {
            let errItem = NSMenuItem(title: "状态: \(err)", action: nil, keyEquivalent: "")
            errItem.isEnabled = false
            menu.addItem(errItem)
        } else if let state = state {
            if let routing = state["routing"] as? [String: Any],
               let hl = routing["headline_zh"] as? String, !hl.isEmpty {
                let rItem = NSMenuItem(title: hl, action: nil, keyEquivalent: "")
                rItem.isEnabled = false
                menu.addItem(rItem)
            }
            menu.addItem(NSMenuItem.separator())

            let pools = state["pools"] as? [[String: Any]] ?? []
            for p in pools {
                let pid = p["pool"] as? String ?? ""
                let primary = (p["primary"] as? String ?? "").replacingOccurrences(of: " · ", with: " / ")
                let label: String
                switch pid {
                case "agy_gemini_weekly": label = "Gemini: \(primary)"
                case "agy_claude_5h": label = "Claude: \(primary)"
                case "colab_cu": label = "Colab: \(primary)"
                case "paid_gemini_api":
                    if let meta = p["meta"] as? [String: Any], let rem = meta["remaining_usd"] as? Double {
                        label = String(format: "GCP 赠金: $%.2f", rem)
                    } else {
                        label = "GCP 赠金: \(primary)"
                    }
                case "flow_credits": label = "Flow: \(primary)"
                default: continue
                }
                let item = NSMenuItem(title: label, action: nil, keyEquivalent: "")
                item.isEnabled = false
                menu.addItem(item)
            }

            if let lens = state["lens"] as? [String: Any], let d7 = lens["d7_usd"] as? Double, d7 > 0 {
                let roi = d7 / 19.99
                let lItem = NSMenuItem(title: String(format: "7d 回本: $%.1f (%.2f×)", d7, roi), action: nil, keyEquivalent: "")
                lItem.isEnabled = false
                menu.addItem(lItem)
            }
        }

        menu.addItem(NSMenuItem.separator())
        menu.addItem(makeItem("打开驾驶舱", action: #selector(openDashboard), key: "o"))
        menu.addItem(makeItem("打开回本曲线与调度台", action: #selector(openROI), key: "d"))
        menu.addItem(makeItem("唤醒 5h 池", action: #selector(triggerWakeup), key: "w"))
        menu.addItem(makeItem("立即刷新", action: #selector(refreshState), key: "r"))
        menu.addItem(NSMenuItem.separator())
        menu.addItem(makeItem("退出菜单栏", action: #selector(quitApp), key: "q"))

        statusItem.menu = menu
    }

    private func makeItem(_ title: String, action: Selector, key: String) -> NSMenuItem {
        let item = NSMenuItem(title: title, action: action, keyEquivalent: key)
        item.target = self
        return item
    }

    @objc private func openDashboard() {
        if let url = URL(string: baseURL) {
            NSWorkspace.shared.open(url)
        }
    }

    @objc private func openROI() {
        if let url = URL(string: "\(baseURL)/#roi") {
            NSWorkspace.shared.open(url)
        }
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
            DispatchQueue.main.asyncAfter(deadline: .now() + 1.0) {
                self.refreshState()
            }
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
