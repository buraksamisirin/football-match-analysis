import SwiftUI

private struct Govde<Alt: View>: View {
    let simge: String, baslik: String, metin: String
    @ViewBuilder var alt: Alt
    var body: some View {
        ScrollView {
            VStack(spacing: 18) {
                Image(systemName: simge).font(.system(size: 54, weight: .light)).foregroundStyle(Color(red: 0.95, green: 0.75, blue: 0.08)).accessibilityHidden(true)
                Text(baslik).font(.title2.weight(.semibold)).multilineTextAlignment(.center)
                Text(metin).multilineTextAlignment(.center).foregroundStyle(.white.opacity(0.85))
                alt.padding(.top, 6)
            }
            .foregroundStyle(.white).padding(28).frame(maxWidth: 480).containerRelativeFrame(.vertical, alignment: .center).frame(maxWidth: .infinity)
        }
        .scrollBounceBehavior(.basedOnSize).background(Color("Branda").ignoresSafeArea())
    }
}

private struct Adimlar: View {
    let a: [LocalizedStringKey]
    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            ForEach(a.indices, id: \.self) { i in
                HStack(alignment: .firstTextBaseline, spacing: 12) { Text("\(i + 1)").font(.headline).monospacedDigit().frame(width: 16); Text(a[i]).frame(maxWidth: .infinity, alignment: .leading) }
            }
        }
        .padding(18).background(.white.opacity(0.1), in: .rect(cornerRadius: 14))
    }
}

struct EslesmeEkrani: View {
    @Environment(Baglanti.self) private var bag
    var body: some View {
        Govde(simge: "iphone.and.arrow.forward", baslik: "Önce Mac’inle eşleştir", metin: "Bir kez yapman yeterli. iPhone ile Mac aynı Wi-Fi’de olmalı.") {
            Adimlar(a: ["Mac’te **Maç Analizi** sitesini aç.", "Sağ üstte **Başka cihazda aç**, sonra **iPhone uygulamamı eşleştir** düğmesine bas.", "Çıkan kodu iPhone’un **Kamera** uygulamasıyla okut, çıkan bağlantıya dokun."])
            HStack(spacing: 10) {
                Text("Linki kopyaladıysan").font(.subheadline).foregroundStyle(.white.opacity(0.85))
                PasteButton(payloadType: String.self) { s in
                    guard let t = s.first?.trimmingCharacters(in: .whitespacesAndNewlines), let u = URL(string: t) else { return }
                    Task { @MainActor in bag.linkGeldi(u) }
                }.buttonBorderShape(.capsule).tint(Color(red: 0.17, green: 0.39, blue: 0.31))
            }
        }
    }
}

struct KopukEkrani: View {
    @Environment(Baglanti.self) private var bag
    @State private var sor = false
    var body: some View {
        Group {
            switch bag.durum {
            case .araniyor, .bagli:
                VStack(spacing: 16) { ProgressView().controlSize(.large).tint(.white); Text("Mac’e bağlanıyor") }.foregroundStyle(.white).frame(maxWidth: .infinity, maxHeight: .infinity).background(Color("Branda").ignoresSafeArea())
            case .agYok:
                Govde(simge: "wifi.slash", baslik: "Wi-Fi kapalı", metin: "Maçların Mac’inde duruyor. Mac ile aynı Wi-Fi’ye bağlanınca kendiliğinden açılır.") { dugmeler }
            case .anahtarGecersiz:
                Govde(simge: "key.slash", baslik: "Mac bu telefonu tanımadı", metin: "Mac’teki sitede “Başka cihazda aç”, sonra “iPhone uygulamamı eşleştir” düğmesine basıp kodu yeniden okut.") { dugmeler }
            case .macKapali:
                Govde(simge: "laptopcomputer.slash", baslik: "Mac’e ulaşılamıyor", metin: "Açılınca burası kendiliğinden düzelir, bir şeye basman gerekmez.") {
                    Adimlar(a: ["Mac açık ve uyanık olsun.", "Mac’te **Maç Analizi** dosyasına çift tıkla, açılan pencereyi kapatma.", "iPhone ile Mac aynı Wi-Fi’de olsun.", "Yine olmazsa iPhone’da **Ayarlar > Gizlilik ve Güvenlik > Yerel Ağ** bölümünde Maç Analizi açık mı diye bak."])
                    dugmeler
                }
            }
        }
        .confirmationDialog("Bu Mac unutulsun mu?", isPresented: $sor, titleVisibility: .visible) { Button("Unut", role: .destructive) { bag.unut() } } message: { Text("Maçların Mac’te durur. Yeniden bağlanmak için kodu tekrar okutursun.") }
    }
    private var dugmeler: some View {
        VStack(spacing: 14) {
            Button { bag.yenidenDene() } label: { Text("Şimdi dene").fontWeight(.semibold).foregroundStyle(Color("Branda")).frame(maxWidth: .infinity).padding(.vertical, 13).background(.white, in: .rect(cornerRadius: 12)) }
            Button("Başka Mac’le eşleştir") { sor = true }.foregroundStyle(.white.opacity(0.85))
        }
    }
}

struct IniyorGostergesi: View {
    var body: some View {
        HStack(spacing: 12) { ProgressView(); Text("iPhone’a iniyor") }.padding(.horizontal, 20).padding(.vertical, 14).background(.regularMaterial, in: .capsule).accessibilityElement(children: .combine)
    }
}
