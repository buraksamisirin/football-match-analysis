// yuz_bul < dosya listesi -> ad kalite genişlik |yaw| ortaX ortaY
import Vision; import Foundation
while let p=readLine(){ autoreleasepool{ let h=VNImageRequestHandler(url:URL(fileURLWithPath:p)),q=VNDetectFaceCaptureQualityRequest();try? h.perform([q]);let f=(q.results ?? []).max{$0.boundingBox.width<$1.boundingBox.width}
print((p as NSString).lastPathComponent,f?.faceCaptureQuality ?? 0,f.map{Float($0.boundingBox.width)} ?? 0,f.map{abs($0.yaw?.floatValue ?? 1.5)} ?? 9,f.map{Float($0.boundingBox.midX)} ?? 0,f.map{Float($0.boundingBox.midY)} ?? 0)} }
