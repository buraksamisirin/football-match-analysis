import SwiftUI
import WebKit

/// Mac'teki siteyi gösteren görünüm: indirme, onay kutusu, ekran yönü ve dış bağlantılar burada iPhone'a bağlanır.
@MainActor @Observable final class Site: NSObject {
    private(set) var iniyor = false
    @ObservationIgnored private var dosyalar: [ObjectIdentifier: URL] = [:]
    @ObservationIgnored private var kok: URL?
    @ObservationIgnored private var deneme = 0
    @ObservationIgnored private(set) lazy var web: WKWebView = {
        let c = WKWebViewConfiguration()
        c.allowsInlineMediaPlayback = true; c.mediaTypesRequiringUserActionForPlayback = []
        c.applicationNameForUserAgent = "MacAnaliziUyg/1"
        c.userContentController.add(Ara(self), name: "uyg")
        let w = WKWebView(frame: .zero, configuration: c)
        w.navigationDelegate = self; w.uiDelegate = self
        w.scrollView.contentInsetAdjustmentBehavior = .never
        w.isOpaque = false; w.backgroundColor = UIColor(named: "Branda"); w.allowsLinkPreview = false
        w.allowsBackForwardNavigationGestures = true  // soldan kaydırınca oyuncudan ya da analiz ayrıntısından listeye döner
        #if DEBUG
        w.isInspectable = true
        #if targetEnvironment(simulator)
        Deneme.basla(w)
        #endif
        #endif
        return w
    }()

    func ac(_ konak: String, _ port: Int, _ anahtar: String) async {
        guard let u = URL(string: "http://\(konak):\(port)/") else { return }
        kok = u
        if let c = HTTPCookie(properties: [.domain: konak, .path: "/", .name: "uyg", .value: anahtar, .expires: Date(timeIntervalSinceNow: 86400 * 365), HTTPCookiePropertyKey("HttpOnly"): "TRUE"]) {
            await web.configuration.websiteDataStore.httpCookieStore.setCookie(c)
        }
        web.load(URLRequest(url: u, cachePolicy: .reloadIgnoringLocalCacheData))
    }
    func yenile() { if let k = kok { web.load(URLRequest(url: k, cachePolicy: .reloadIgnoringLocalCacheData)) } }
    /// Mac kapanıp açıldı: yarıda kalan videolar ve yeni maçın durumu hemen tazelensin.
    func geriGeldi() { web.evaluateJavaScript("typeof isBak==='function'&&void isBak()") }
    func bosalt() { web.loadHTMLString("", baseURL: nil); kok = nil }

    fileprivate func mesaj(_ m: [String: Any]) {
        switch m["tur"] as? String {
        case "yon": Temsilci.yon(m["yon"] as? String == "yan" ? .landscape : m["yon"] as? String == "serbest" ? .allButUpsideDown : .portrait)
        case "oynuyor": UIApplication.shared.isIdleTimerDisabled = m["acik"] as? Bool ?? false
        case "titre": UISelectionFeedbackGenerator().selectionChanged()
        default: break
        }
    }
    private var ust: UIViewController? {
        var v = (UIApplication.shared.connectedScenes.first as? UIWindowScene)?.keyWindow?.rootViewController
        while let p = v?.presentedViewController { v = p }
        return v
    }
    private func paylas(_ u: URL) {
        let a = UIActivityViewController(activityItems: [u], applicationActivities: nil)
        a.completionWithItemsHandler = { _, _, _, _ in try? FileManager.default.removeItem(at: u.deletingLastPathComponent()) }
        ust?.present(a, animated: true)
    }
    private func uyar(_ b: String, _ m: String) {
        let a = UIAlertController(title: b, message: m, preferredStyle: .alert); a.addAction(.init(title: "Tamam", style: .default)); ust?.present(a, animated: true)
    }
    /// İçerik denetleyicisi mesaj alıcısını güçlü tutar; döngü olmasın diye araya girer.
    private final class Ara: NSObject, WKScriptMessageHandler {
        weak var s: Site?
        init(_ s: Site) { self.s = s }
        func userContentController(_ c: WKUserContentController, didReceive m: WKScriptMessage) {
            guard m.frameInfo.isMainFrame, let d = m.body as? [String: Any] else { return }
            s?.mesaj(d)
        }
    }
}

extension Site: WKNavigationDelegate {
    func webView(_ w: WKWebView, decidePolicyFor a: WKNavigationAction) async -> WKNavigationActionPolicy {
        if a.shouldPerformDownload { return .download }
        guard let u = a.request.url else { return .cancel }
        if ["about", "blob", "data"].contains(u.scheme) || (u.host() == kok?.host() && u.port == kok?.port) { return .allow }
        if a.navigationType == .linkActivated, ["http", "https"].contains(u.scheme) { await UIApplication.shared.open(u) }
        return .cancel
    }
    func webView(_ w: WKWebView, decidePolicyFor r: WKNavigationResponse) async -> WKNavigationResponsePolicy {
        let ek = (r.response as? HTTPURLResponse)?.value(forHTTPHeaderField: "Content-Disposition")?.hasPrefix("attachment") ?? false
        return ek || !r.canShowMIMEType ? .download : .allow
    }
    func webView(_ w: WKWebView, navigationAction: WKNavigationAction, didBecome d: WKDownload) { d.delegate = self; iniyor = true }
    func webView(_ w: WKWebView, navigationResponse: WKNavigationResponse, didBecome d: WKDownload) { d.delegate = self; iniyor = true }
    func webViewWebContentProcessDidTerminate(_ w: WKWebView) { yenile() }
    func webView(_ w: WKWebView, didFinish n: WKNavigation!) { if w.url?.host() == kok?.host() { deneme = 0 } }
    func webView(_ w: WKWebView, didFailProvisionalNavigation n: WKNavigation!, withError e: Error) { hata(e) }
    func webView(_ w: WKWebView, didFail n: WKNavigation!, withError e: Error) { hata(e) }
    /// 102: sayfa yerine indirme başladı, -999: yerine yenisi yüklendi; ikisi de hata değil.
    private func hata(_ e: Error) {
        let c = (e as NSError).code
        guard c != 102, c != NSURLErrorCancelled, deneme < 5 else { return }
        deneme += 1
        Task { try? await Task.sleep(for: .seconds(2)); yenile() }
    }
}

extension Site: WKDownloadDelegate {
    func download(_ d: WKDownload, decideDestinationUsing r: URLResponse, suggestedFilename ad: String) async -> URL? {
        let k = FileManager.default.temporaryDirectory.appending(path: UUID().uuidString, directoryHint: .isDirectory)
        try? FileManager.default.createDirectory(at: k, withIntermediateDirectories: true)
        let u = k.appending(path: (ad as NSString).lastPathComponent); dosyalar[ObjectIdentifier(d)] = u; return u
    }
    func downloadDidFinish(_ d: WKDownload) { iniyor = false; if let u = dosyalar.removeValue(forKey: ObjectIdentifier(d)) { paylas(u) } }
    func download(_ d: WKDownload, didFailWithError e: Error, resumeData: Data?) { iniyor = false; dosyalar[ObjectIdentifier(d)] = nil; uyar("Kaydedilemedi", "Mac’in açık ve aynı Wi-Fi’de olduğuna bak, sonra yeniden dene.") }
}

extension Site: WKUIDelegate {
    func webView(_ w: WKWebView, runJavaScriptConfirmPanelWithMessage m: String, initiatedByFrame f: WKFrameInfo) async -> Bool {
        await withCheckedContinuation { c in
            let a = UIAlertController(title: nil, message: m, preferredStyle: .alert)
            a.addAction(.init(title: "Vazgeç", style: .cancel) { _ in c.resume(returning: false) })
            a.addAction(.init(title: "Tamam", style: .default) { _ in c.resume(returning: true) })
            if let u = ust { u.present(a, animated: true) } else { c.resume(returning: false) }
        }
    }
    func webView(_ w: WKWebView, createWebViewWith c: WKWebViewConfiguration, for a: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
        if let u = a.request.url, ["http", "https"].contains(u.scheme) { u.host() == kok?.host() ? _ = w.load(a.request) : UIApplication.shared.open(u) }
        return nil
    }
}

struct SiteGorunumu: UIViewRepresentable {
    let site: Site
    func makeUIView(context: Context) -> WKWebView { site.web }
    func updateUIView(_ v: WKWebView, context: Context) {}
}
