import SwiftUI

@main struct MacAnaliziUygulamasi: App {
    @UIApplicationDelegateAdaptor(Temsilci.self) private var temsilci
    @State private var bag = Baglanti()
    @Environment(\.scenePhase) private var evre
    var body: some Scene {
        WindowGroup {
            Kok().environment(bag)
                .onOpenURL { bag.linkGeldi($0) }
                .onChange(of: evre, initial: true) { _, e in e == .active ? bag.basla() : (e == .background ? bag.dur() : ()) }
        }
    }
}

/// Uygulama dik durur; video tam ekran olunca yan döner, 3 boyutlu ekranda ikisi de serbesttir.
final class Temsilci: NSObject, UIApplicationDelegate {
    static var yonler: UIInterfaceOrientationMask = .portrait
    func application(_ a: UIApplication, supportedInterfaceOrientationsFor w: UIWindow?) -> UIInterfaceOrientationMask { Self.yonler }
    static func yon(_ m: UIInterfaceOrientationMask) {
        guard m != yonler, let s = UIApplication.shared.connectedScenes.first as? UIWindowScene else { return }
        yonler = m
        s.keyWindow?.rootViewController?.setNeedsUpdateOfSupportedInterfaceOrientations()
        if m != .allButUpsideDown { s.requestGeometryUpdate(.iOS(interfaceOrientations: m)) { _ in } }
    }
}

struct Kok: View {
    @Environment(Baglanti.self) private var bag
    var body: some View {
        @Bindable var bag = bag
        ZStack {
            Color("Branda").ignoresSafeArea()
            if bag.adres == nil { EslesmeEkrani() }
            else {
                if bag.acildi { SiteGorunumu(site: bag.site).ignoresSafeArea().accessibilityHidden(bag.durum != .bagli) }
                if bag.durum != .bagli { KopukEkrani().transition(.opacity) }
            }
            if bag.site.iniyor { IniyorGostergesi() }
        }
        .animation(.easeOut(duration: 0.2), value: bag.durum)
        .preferredColorScheme(.dark)   // durum çubuğu koyu yeşilde beyaz yazsın; sitenin kendi renkleri sabit
        .alert("Bu Mac’e geçilsin mi?", isPresented: Binding(get: { bag.bekleyen != nil }, set: { if !$0 { bag.bekleyen = nil } }), presenting: bag.bekleyen) { a in
            Button("Geç") { bag.esle(a) }
            Button("Vazgeç", role: .cancel) {}
        } message: { Text("Uygulama bundan sonra \($0.ad) adresindeki Mac’e bağlanır.") }
        .alert("Kod okunamadı", isPresented: $bag.kodHatali) { Button("Tamam") {} } message: { Text("Mac’teki sitede “Başka cihazda aç”, sonra “iPhone uygulamamı eşleştir” düğmesine basıp çıkan kodu yeniden okut.") }
    }
}
