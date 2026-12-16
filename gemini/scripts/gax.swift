// gax — background accessibility driver for the Gemini for Mac app (com.google.GeminiMacOS).
// Never activates the app or moves the user's pointer: every action is an AX action or AX value
// set on the app's own elements. Subcommands:
//   gax dump [maxDepth]          role|title|value|desc of every element in the main window (read-only)
//   gax press <title>            AXPress the first button whose title or description equals <title>
//   gax settext <text-file>      put the file's text into the prompt box (AXValue on the AXTextArea)
//   gax submit                   AXPress the prompt's Submit button
//   gax menu <menu> <item>       AXPress a menu-bar item (View > Switch to Task)
//   gax placeholder              the prompt box's description: "Assign a task" in Task mode (read-only)
//   gax busy                     "busy" while a Stop response button is shown, else "idle" (read-only)
//   gax text                     the conversation's static text, in reading order (read-only)
//   gax host <exe> [args]        run <exe> as a child, so it inherits this binary's Accessibility grant
import ApplicationServices
import Foundation

let bundle = "com.google.GeminiMacOS"
func fail(_ s: String) -> Never { FileHandle.standardError.write((s + "\n").data(using: .utf8)!); exit(2) }
if CommandLine.arguments.count > 2 && CommandLine.arguments[1] == "host" {
  let p = Process(); p.executableURL = URL(fileURLWithPath: CommandLine.arguments[2])
  p.arguments = Array(CommandLine.arguments.dropFirst(3))
  signal(SIGTERM, SIG_IGN)
  let src = DispatchSource.makeSignalSource(signal: SIGTERM, queue: .main)
  src.setEventHandler { p.terminate() }; src.resume()
  do { try p.run() } catch { FileHandle.standardError.write("GAX_ERROR host: \(error)\n".data(using: .utf8)!); exit(2) }
  DispatchQueue.global().async { p.waitUntilExit(); exit(p.terminationStatus) }
  dispatchMain()
}
guard AXIsProcessTrusted() else { fail("GAX_ERROR not_trusted: accessibility permission missing for this process") }
guard let app = NSRunningApplicationShim.pid(bundle) else { fail("GAX_ERROR not_running: Gemini app is not running") }
let root = AXUIElementCreateApplication(app)

enum NSRunningApplicationShim {
  static func pid(_ id: String) -> pid_t? {
    let p = Process(); p.executableURL = URL(fileURLWithPath: "/usr/bin/pgrep")
    p.arguments = ["-x", "Gemini"]; let o = Pipe(); p.standardOutput = o
    try? p.run(); p.waitUntilExit()
    let s = String(data: o.fileHandleForReading.readDataToEndOfFile(), encoding: .utf8) ?? ""
    return s.split(separator: "\n").compactMap { pid_t($0) }.first
  }
}
func attr(_ e: AXUIElement, _ a: String) -> AnyObject? {
  var v: AnyObject?; return AXUIElementCopyAttributeValue(e, a as CFString, &v) == .success ? v : nil
}
func str(_ e: AXUIElement, _ a: String) -> String { (attr(e, a) as? String) ?? "" }
func kids(_ e: AXUIElement) -> [AXUIElement] { (attr(e, kAXChildrenAttribute) as? [AXUIElement]) ?? [] }
func mainWindow() -> AXUIElement {
  if let w = attr(root, kAXMainWindowAttribute) { return w as! AXUIElement }
  if let ws = attr(root, kAXWindowsAttribute) as? [AXUIElement], let w = ws.first { return w }
  fail("GAX_ERROR no_window: Gemini has no window")
}
func walk(_ e: AXUIElement, _ d: Int, _ maxD: Int, _ f: (AXUIElement, Int) -> Bool) {
  if !f(e, d) || d >= maxD { return }
  for k in kids(e) { walk(k, d + 1, maxD, f) }
}
func find(_ pred: (AXUIElement) -> Bool) -> AXUIElement? {
  var hit: AXUIElement?
  walk(mainWindow(), 0, 60) { e, _ in if hit == nil && pred(e) { hit = e }; return hit == nil }
  return hit
}
let args = CommandLine.arguments
switch args.count > 1 ? args[1] : "" {
case "dump":
  let maxD = args.count > 2 ? Int(args[2]) ?? 40 : 40
  walk(mainWindow(), 0, maxD) { e, d in
    let line = [str(e, kAXRoleAttribute), str(e, kAXTitleAttribute), str(e, kAXDescriptionAttribute),
                String(str(e, kAXValueAttribute).prefix(80))].joined(separator: "|")
    print(String(repeating: " ", count: d) + line.replacingOccurrences(of: "\n", with: "⏎")); return true }
case "press":
  guard args.count > 2 else { fail("usage: gax press <title>") }; let t = args[2]
  guard let b = find({ str($0, kAXRoleAttribute) == "AXButton" && (str($0, kAXTitleAttribute) == t || str($0, kAXDescriptionAttribute) == t) })
  else { fail("GAX_ERROR no_button: \(t)") }
  let r = AXUIElementPerformAction(b, kAXPressAction as CFString); print(r == .success ? "pressed" : "press_failed \(r.rawValue)")
case "settext":
  guard args.count > 2 else { fail("usage: gax settext <file>") }; let path = args[2]
  guard let text = try? String(contentsOfFile: path, encoding: .utf8) else { fail("GAX_ERROR unreadable: \(path)") }
  guard let ta = find({ str($0, kAXRoleAttribute) == "AXTextArea" }) else { fail("GAX_ERROR no_prompt_box") }
  let r = AXUIElementSetAttributeValue(ta, kAXValueAttribute as CFString, text as CFString)
  print(r == .success ? "set \(text.count) chars" : "set_failed \(r.rawValue)")
case "submit":
  guard let b = find({ str($0, kAXRoleAttribute) == "AXButton" && (str($0, kAXTitleAttribute) == "Submit" || str($0, kAXDescriptionAttribute) == "Submit") })
  else { fail("GAX_ERROR no_submit") }
  let r = AXUIElementPerformAction(b, kAXPressAction as CFString); print(r == .success ? "submitted" : "submit_failed \(r.rawValue)")
case "menu":
  // gax menu <Top> <Item>: AXPress a menu-bar item by title, without activating the app.
  guard args.count > 3 else { fail("usage: gax menu <menu> <item>") }
  guard let bar = attr(root, kAXMenuBarAttribute) else { fail("GAX_ERROR no_menubar") }
  let top = kids(bar as! AXUIElement).first { str($0, kAXTitleAttribute) == args[2] }
  guard let menu = top.flatMap({ kids($0).first }) else { fail("GAX_ERROR no_menu: \(args[2])") }
  guard let item = kids(menu).first(where: { str($0, kAXTitleAttribute) == args[3] }) else { fail("GAX_ERROR no_item: \(args[3])") }
  let r = AXUIElementPerformAction(item, kAXPressAction as CFString); print(r == .success ? "pressed" : "press_failed \(r.rawValue)")
case "placeholder":
  guard let ta = find({ str($0, kAXRoleAttribute) == "AXTextArea" }) else { fail("GAX_ERROR no_prompt_box") }
  print(str(ta, kAXDescriptionAttribute))
case "busy":
  print(find({ str($0, kAXRoleAttribute) == "AXButton" && str($0, kAXDescriptionAttribute) == "Stop response" }) != nil ? "busy" : "idle")
case "text":
  walk(mainWindow(), 0, 80) { e, _ in
    if str(e, kAXRoleAttribute) == "AXStaticText" { let v = str(e, kAXValueAttribute); if !v.isEmpty { print(v) } }
    return true }
default: fail("usage: gax dump|press|menu|settext|submit|placeholder|busy|text")
}
