#if DEBUG && targetEnvironment(simulator)
import WebKit

/// Yalnızca simülatörde: tmp/komut.js dosyasına yazılan kodu sayfada çalıştırır, sonucu tmp/sonuc.txt dosyasına yazar. Telefona giden uygulamada yoktur.
@MainActor enum Deneme {
    static func basla(_ w: WKWebView) {
        let t = FileManager.default.temporaryDirectory, k = t.appending(path: "komut.js"), s = t.appending(path: "sonuc.txt")
        w.configuration.userContentController.addUserScript(WKUserScript(source: "window.__h=[];addEventListener('error',e=>__h.push(e.message+' '+(e.filename||'')+':'+e.lineno+':'+e.colno));addEventListener('unhandledrejection',e=>__h.push('söz: '+e.reason))", injectionTime: .atDocumentStart, forMainFrameOnly: true))
        Task {
            while true {
                try? await Task.sleep(for: .milliseconds(200))
                guard let j = try? String(contentsOf: k, encoding: .utf8) else { continue }
                try? FileManager.default.removeItem(at: k)
                Task {
                    var y: String
                    do { y = "\(try await w.callAsyncJavaScript(j, arguments: [:], in: nil, contentWorld: .page) ?? "boş")" } catch { y = "HATA \(error)" }
                    try? y.write(to: s, atomically: true, encoding: .utf8)
                }
            }
        }
    }
}
#endif
