// insan_bul'un hızlı sürümü: yalnızca hareket olan parçaları tarar, 720p girdiyi kendisi 1080p'ye ölçekler.
// insan_bul3 video adım pts.txt bas_kare son_kare -> kare,x,y,w,h,güven (1920x1080 koordinatlarında). Kare no gerçek zaman damgasından bulunur.
import Vision; import AVFoundation; import CoreImage
let a=CommandLine.arguments; let step=Int(a[2])!
let pts=try! String(contentsOfFile:a[3],encoding:.utf8).split(separator:"\n").map{Double($0)!},bas=Int(a[4])!,son=min(Int(a[5])!,pts.count)
let asset=AVURLAsset(url:URL(fileURLWithPath:a[1])); let tr=asset.tracks(withMediaType:.video)[0]
let W=Int(tr.naturalSize.width),H=Int(tr.naturalSize.height),S=1920.0/Double(W)
let fmt=[kCVPixelBufferPixelFormatTypeKey as String:kCVPixelFormatType_32BGRA]
var tiles:[(Double,Double,Double,Double,Double)]=[(0,0,1920,1080,1),(0,250,700,600,2),(600,250,700,600,2),(1200,250,700,600,2),(400,90,420,330,3),(640,60,360,300,3)]
for x in stride(from:840.0,through:1640,by:160){tiles.append((x,30,280,260,4))}
var ilk=0.0
do{ let r=try! AVAssetReader(asset:asset); let o=AVAssetReaderTrackOutput(track:tr,outputSettings:nil); r.add(o); r.startReading(); var m=1e9; for _ in 0..<8{ if let s=o.copyNextSampleBuffer(),CMSampleBufferGetNumSamples(s)>0{ m=min(m,CMTimeGetSeconds(CMSampleBufferGetPresentationTimeStamp(s))) } }; r.cancelReading(); ilk=m }
let kay=ilk-pts[0]
let rd=try! AVAssetReader(asset:asset); if bas>0||son<pts.count{ let t0=max(pts[bas]+kay-0.01,0),t1=pts[son-1]+kay+0.01; rd.timeRange=CMTimeRange(start:CMTime(seconds:t0,preferredTimescale:90000),end:CMTime(seconds:t1,preferredTimescale:90000)) }
let o=AVAssetReaderTrackOutput(track:tr,outputSettings:fmt); rd.add(o); rd.startReading()
func kareNo(_ t:Double)->Int{ var l=0,h=pts.count-1; while l<h{ let m=(l+h)/2; if pts[m]<t{l=m+1}else{h=m} }; return l>0 && abs(pts[l-1]-t)<abs(pts[l]-t) ? l-1:l }
let ctx=CIContext(); var tar=0,top=0,sonYaz=bas
while let s=o.copyNextSampleBuffer(){ let i=kareNo(CMTimeGetSeconds(CMSampleBufferGetPresentationTimeStamp(s))-kay); if i<bas||i>=son||i%step != 0 {continue}
 if i-sonYaz>=600{ sonYaz=i; FileHandle.standardError.write("kare \(i)\n".data(using:.utf8)!) }
 autoreleasepool{ guard let pb=CMSampleBufferGetImageBuffer(s) else{return};
  let ci=CIImage(cvPixelBuffer:pb).transformed(by:CGAffineTransform(scaleX:S,y:S))
  for (x,y,w,h,k) in tiles{ top+=1
   tar+=1; let yb=1080-y-h
   let t=ci.cropped(to:CGRect(x:x,y:yb,width:w,height:h)).transformed(by:CGAffineTransform(translationX:-x,y:-yb)).transformed(by:CGAffineTransform(scaleX:k,y:k))
   guard let cg=ctx.createCGImage(t,from:CGRect(x:0,y:0,width:w*k,height:h*k)) else{continue}
   let q=VNDetectHumanRectanglesRequest(); q.upperBodyOnly=false; try? VNImageRequestHandler(cgImage:cg).perform([q])
   for r in q.results ?? []{ let b=r.boundingBox; let m=0.006; if k>1 && (b.minX<m || b.maxX>1-m){continue}
    print("\(i),\(x+b.minX*w),\(y+(1-b.maxY)*h),\(b.width*w),\(b.height*h),\(r.confidence)") } } } }
FileHandle.standardError.write("taranan parça \(tar)/\(top)\n".data(using:.utf8)!)
