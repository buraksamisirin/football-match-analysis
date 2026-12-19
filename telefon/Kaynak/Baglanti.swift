import Foundation
import Network
import Observation
import Security

/// Mac'in ağdaki yeri. `yerel` ad değişmez (….local), `ip` değişebilir; ikisi de denenir.
struct Adres: Codable, Equatable {
    var yerel: String, ip: String, port: Int, anahtar: String
    var ad: String { yerel.isEmpty ? ip : yerel.replacingOccurrences(of: ".local", with: "") }
    var konaklar: [String] { [yerel, ip].filter { !$0.isEmpty } }

    /// Yalnızca ev ağındaki adresler kabul edilir.
    init?(link: URL) {
        guard link.scheme == "macanalizi", link.host() == "esle", let q = URLComponents(url: link, resolvingAgainstBaseURL: false)?.queryItems else { return nil }
        func d(_ n: String) -> String { q.first { $0.name == n }?.value ?? "" }
        let y = d("a"), i = d("i"), k = d("k")
        guard let p = Int(d("p")), (1...65535).contains(p), k.range(of: "^[A-Za-z0-9_-]{16,}$", options: .regularExpression) != nil else { return nil }
        yerel = y.range(of: #"^[A-Za-z0-9-]+\.local$"#, options: .regularExpression) != nil ? y.lowercased() : ""   // WebKit adresi küçük harfe çevirir, karşılaştırma tutsun
        ip = Self.evAgi(i) ? i : ""; port = p; anahtar = k
        if konaklar.isEmpty { return nil }
    }
    static func evAgi(_ s: String) -> Bool {
        let p = s.split(separator: ".", omittingEmptySubsequences: false).compactMap { UInt8($0) }
        guard p.count == 4, s.split(separator: ".").count == 4 else { return false }
        return p[0] == 10 || (p[0] == 172 && (16...31).contains(p[1])) || (p[0] == 192 && p[1] == 168)
    }
}

enum Durum: Equatable { case araniyor, bagli, macKapali, agYok, anahtarGecersiz }

@MainActor @Observable final class Baglanti {
    private(set) var adres: Adres?
    private(set) var durum = Durum.araniyor
    private(set) var acildi = false
    var bekleyen: Adres?
    var kodHatali = false
    let site = Site()
    @ObservationIgnored private var dongu: Task<Void, Never>?
    @ObservationIgnored private var konak: String?
    @ObservationIgnored private let izleyici = NWPathMonitor()
    @ObservationIgnored private var evAgiVar = true
    @ObservationIgnored private let oturum: URLSession = {
        let c = URLSessionConfiguration.ephemeral
        c.timeoutIntervalForRequest = 5; c.waitsForConnectivity = false; c.httpCookieStorage = nil; c.allowsCellularAccess = false
        return URLSession(configuration: c)
    }()

    init() {
        adres = Kasa.oku()
        izleyici.pathUpdateHandler = { [weak self] y in
            let v = y.usesInterfaceType(.wifi) || y.usesInterfaceType(.wiredEthernet)
            Task { @MainActor in guard let self, self.evAgiVar != v else { return }; self.evAgiVar = v; self.yenidenDene() }
        }
        izleyici.start(queue: .main)
    }

    func linkGeldi(_ u: URL) {
        guard let a = Adres(link: u) else { kodHatali = true; return }
        if adres == nil || adres?.anahtar == a.anahtar { esle(a) } else { bekleyen = a }
    }
    func esle(_ a: Adres) { Kasa.yaz(a); adres = a; konak = nil; acildi = false; durum = .araniyor; site.bosalt(); basla() }
    func unut() { dur(); Kasa.sil(); adres = nil; konak = nil; acildi = false; durum = .araniyor; site.bosalt() }
    func yenidenDene() { if adres != nil { if durum != .bagli { durum = .araniyor }; basla() } }
    func dur() { dongu?.cancel(); dongu = nil }

    /// Bağlıyken 8, kopukken 3 saniyede bir bakar. Tek bir gecikme uyarı çıkarmasın diye iki kez üst üste ulaşılamaması beklenir.
    func basla() {
        dur(); guard adres != nil else { return }
        dongu = Task { [weak self] in
            var kayip = 0
            while !Task.isCancelled {
                guard let self, let a = self.adres else { return }
                let s = await self.ara(a)
                if Task.isCancelled { return }
                switch s {
                case .bagli: kayip = 0; if self.durum != .bagli, self.acildi { self.site.geriGeldi() }; self.durum = .bagli
                case .macKapali where self.durum == .bagli && kayip == 0: kayip = 1
                default: self.durum = s
                }
                try? await Task.sleep(for: .seconds(self.durum == .bagli ? (kayip > 0 ? 1 : 8) : 3))
            }
        }
    }

    private func ara(_ a: Adres) async -> Durum {
        var gecersiz = false
        let sira = (konak.map { [$0] } ?? []) + a.konaklar.filter { $0 != konak }
        for h in sira {
            guard let u = URL(string: "http://\(h):\(a.port)/nabiz") else { continue }
            var r = URLRequest(url: u); r.setValue("uyg=\(a.anahtar)", forHTTPHeaderField: "Cookie"); r.cachePolicy = .reloadIgnoringLocalCacheData
            guard let (_, y) = try? await oturum.data(for: r), let k = (y as? HTTPURLResponse)?.statusCode else { continue }
            if k == 200 {
                if konak != h || !acildi { konak = h; await site.ac(h, a.port, a.anahtar); acildi = true }
                return .bagli
            }
            if k == 403 { gecersiz = true }
        }
        return gecersiz ? .anahtarGecersiz : evAgiVar ? .macKapali : .agYok
    }
}

/// Eşleşme anahtarı telefonun Anahtar Zinciri'nde durur.
enum Kasa {
    private static let s: [String: Any] = [kSecClass as String: kSecClassGenericPassword, kSecAttrService as String: "mac-eslesme", kSecAttrAccount as String: "mac"]
    static func oku() -> Adres? {
        var c: CFTypeRef?
        guard SecItemCopyMatching(s.merging([kSecReturnData as String: true]) { $1 } as CFDictionary, &c) == errSecSuccess, let d = c as? Data else { return nil }
        return try? JSONDecoder().decode(Adres.self, from: d)
    }
    static func yaz(_ a: Adres) {
        sil(); guard let d = try? JSONEncoder().encode(a) else { return }
        SecItemAdd(s.merging([kSecValueData as String: d, kSecAttrAccessible as String: kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly]) { $1 } as CFDictionary, nil)
    }
    static func sil() { SecItemDelete(s as CFDictionary) }
}
