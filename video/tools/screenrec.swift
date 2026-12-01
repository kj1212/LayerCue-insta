// 화면 하나를 녹화한다(ScreenCaptureKit · SCRecordingOutput) — 20편: ffmpeg avfoundation(AVCaptureScreenInput)이 창 없이 바탕만 찍게 되어 바꿨다.
//   screenrec <화면 이름 일부> <out.mov> <seconds> [cursor 0|1]
// 첫 줄에 "start <epoch>" — 녹화가 시작된 순간(time.time() 과 같은 시계). 화면이 안 바뀌는 동안은 프레임이 없어(가변 프레임) record.py 가 30 fps 로 고친다.
import Foundation
import ScreenCaptureKit
import AVFoundation
import AppKit

let args = CommandLine.arguments
guard args.count >= 4, let secs = Double(args[3]) else { print("usage: screenrec <screen name> <out.mov> <seconds> [cursor]"); exit(2) }
let want = args[1], outURL = URL(fileURLWithPath: args[2]), cursor = args.count < 5 || args[4] != "0"
try? FileManager.default.removeItem(at: outURL)

final class Done: NSObject, SCRecordingOutputDelegate {
    let sema = DispatchSemaphore(value: 0)
    func recordingOutputDidFinishRecording(_ o: SCRecordingOutput) { sema.signal() }
    func recordingOutput(_ o: SCRecordingOutput, didFailWithError e: Error) { FileHandle.standardError.write("rec failed: \(e)\n".data(using: .utf8)!); sema.signal() }
}
let done = Done()
let sema = DispatchSemaphore(value: 0)
Task {
    do {
        guard let scr = NSScreen.screens.first(where: { $0.localizedName.contains(want) }),
              let num = scr.deviceDescription[NSDeviceDescriptionKey("NSScreenNumber")] as? NSNumber else { print("no screen \(want)"); exit(3) }
        let did = num.uint32Value, scale = scr.backingScaleFactor
        let content = try await SCShareableContent.excludingDesktopWindows(false, onScreenWindowsOnly: true)
        guard let disp = content.displays.first(where: { $0.displayID == did }) else { print("no SCDisplay \(did)"); exit(3) }
        let filter = SCContentFilter(display: disp, excludingWindows: [])
        let cfg = SCStreamConfiguration()
        cfg.width = Int((Double(disp.width) * scale).rounded()); cfg.height = Int((Double(disp.height) * scale).rounded())
        cfg.minimumFrameInterval = CMTime(value: 1, timescale: 30); cfg.showsCursor = cursor; cfg.queueDepth = 8
        cfg.pixelFormat = kCVPixelFormatType_32BGRA
        let st = SCStream(filter: filter, configuration: cfg, delegate: nil)
        let rc = SCRecordingOutputConfiguration(); rc.outputURL = outURL; rc.outputFileType = .mov; rc.videoCodecType = .hevc
        let ro = SCRecordingOutput(configuration: rc, delegate: done)
        try st.addRecordingOutput(ro)
        try await st.startCapture()
        print(String(format: "start %.4f %dx%d", Date().timeIntervalSince1970, cfg.width, cfg.height)); fflush(stdout)
        try await Task.sleep(nanoseconds: UInt64(secs * 1e9))
        try await st.stopCapture()
        _ = done.sema.wait(timeout: .now() + 10)
        print("done"); fflush(stdout)
    } catch { print("error \(error)"); exit(1) }
    sema.signal()
}
sema.wait()
