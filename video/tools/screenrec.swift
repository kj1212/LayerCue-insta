// 화면 하나를 녹화한다(ScreenCaptureKit · SCRecordingOutput) — 20편: ffmpeg avfoundation(AVCaptureScreenInput)이 창 없이 바탕만 찍게 되어 바꿨다.
//   screenrec <화면 이름 일부> <out.mov> <seconds> [cursor 0|1]
// 첫 줄에 "start <epoch>" — 녹화가 시작된 순간(time.time() 과 같은 시계). 화면이 안 바뀌는 동안은 프레임이 없어(가변 프레임) record.py 가 30 fps 로 고친다.
import Foundation
import ScreenCaptureKit
import AVFoundation
import AppKit

let args = CommandLine.arguments
guard args.count >= 4, let secs = Double(args[3]) else { print("usage: screenrec <screen name[,name2]> <out.mov[,out2.mov]> <seconds> [cursor[,cursor2]]"); exit(2) }
// 20편: 화면 둘을 한 프로세스에서 — 따로 두 번 띄우면 SCShareableContent 에서 서로 멈췄다
let wants = args[1].components(separatedBy: ","), outs = args[2].components(separatedBy: ",").map { URL(fileURLWithPath: $0) }
let curs = (args.count < 5 ? "1" : args[4]).components(separatedBy: ",").map { $0 != "0" }
for u in outs { try? FileManager.default.removeItem(at: u) }

final class Done: NSObject, SCRecordingOutputDelegate {
    let sema = DispatchSemaphore(value: 0)
    func recordingOutputDidFinishRecording(_ o: SCRecordingOutput) { sema.signal() }
    func recordingOutput(_ o: SCRecordingOutput, didFailWithError e: Error) { FileHandle.standardError.write("rec failed: \(e)\n".data(using: .utf8)!); sema.signal() }
}
let sema = DispatchSemaphore(value: 0)
Task {
    do {
        let content = try await SCShareableContent.excludingDesktopWindows(false, onScreenWindowsOnly: true)
        var streams: [(SCStream, Done)] = []; var sizes: [String] = []
        for (k, want) in wants.enumerated() {
            guard let scr = NSScreen.screens.first(where: { $0.localizedName.contains(want) }),
                  let num = scr.deviceDescription[NSDeviceDescriptionKey("NSScreenNumber")] as? NSNumber else { print("no screen \(want)"); exit(3) }
            let did = num.uint32Value, scale = scr.backingScaleFactor
            guard let disp = content.displays.first(where: { $0.displayID == did }) else { print("no SCDisplay \(did)"); exit(3) }
            let cfg = SCStreamConfiguration()
            cfg.width = Int((Double(disp.width) * scale).rounded()); cfg.height = Int((Double(disp.height) * scale).rounded())
            if cfg.width > 3840 { cfg.height = cfg.height * 3840 / cfg.width; cfg.width = 3840 }     // 20편: 5120 은 무거워 빠른 이동에서 0.4 s 씩 멈췄다
            cfg.minimumFrameInterval = CMTime(value: 1, timescale: 30); cfg.showsCursor = k < curs.count ? curs[k] : curs.last!; cfg.queueDepth = 8
            cfg.pixelFormat = kCVPixelFormatType_32BGRA
            let st = SCStream(filter: SCContentFilter(display: disp, excludingWindows: []), configuration: cfg, delegate: nil)
            let rc = SCRecordingOutputConfiguration(); rc.outputURL = outs[k]; rc.outputFileType = .mov; rc.videoCodecType = .hevc
            let d = Done(); try st.addRecordingOutput(SCRecordingOutput(configuration: rc, delegate: d))
            streams.append((st, d)); sizes.append("\(cfg.width)x\(cfg.height)")
        }
        for (st, _) in streams { try await st.startCapture() }
        print(String(format: "start %.4f ", Date().timeIntervalSince1970) + sizes.joined(separator: " ")); fflush(stdout)
        try await Task.sleep(nanoseconds: UInt64(secs * 1e9))
        for (st, _) in streams { try await st.stopCapture() }
        for (_, d) in streams { _ = d.sema.wait(timeout: .now() + 10) }
        print("done"); fflush(stdout)
    } catch { print("error \(error)"); exit(1) }
    sema.signal()
}
sema.wait()
