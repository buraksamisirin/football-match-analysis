// insan_bul'un hızlı sürümü: yalnızca hareket olan parçaları tarar, 720p girdiyi kendisi 1080p'ye ölçekler.
// insan_bul2 video adım  -> kare,x,y,w,h,güven (1920x1080 koordinatlarında)
import Vision; import AVFoundation; import CoreImage
let a=CommandLine.arguments; let step=Int(a[2])!
let asset=AVURLAsset(url:URL(fileURLWithPath:a[1])); let tr=asset.tracks(withMediaType:.video)[0]
let W=Int(tr.naturalSize.width),H=Int(tr.naturalSize.height),S=1920.0/Double(W)
let fmt=[kCVPixelBufferPixelFormatTypeKey as String:kCVPixelFormatType_32BGRA]
let G=4, gw=1920/G, gh=1080/G   // 1080p koordinatında 4 piksellik ızgara
func izgara(_ pb:CVPixelBuffer)->[UInt8]{ CVPixelBufferLockBaseAddress(pb,.readOnly); defer{CVPixelBufferUnlockBaseAddress(pb,.readOnly)}
 let p=CVPixelBufferGetBaseAddress(pb)!.assumingMemoryBound(to:UInt8.self),bpr=CVPixelBufferGetBytesPerRow(pb); var o=[UInt8](repeating:0,count:gw*gh*3)
 for y in 0..<gh{ let sy=min(H-1,Int(Double(y*G+2)/S)); for x in 0..<gw{ let q=sy*bpr+min(W-1,Int(Double(x*G+2)/S))*4,k=(y*gw+x)*3; o[k]=p[q];o[k+1]=p[q+1];o[k+2]=p[q+2] } }
 return o }
// boş saha: videoya yayılmış 61 karenin ortancası
let dur=CMTimeGetSeconds(asset.duration); var orn=[[UInt8]]()
for i in 0..<61{ let t=dur*(Double(i)+0.5)/61; let r=try! AVAssetReader(asset:asset); r.timeRange=CMTimeRange(start:CMTime(seconds:t,preferredTimescale:600),duration:CMTime(seconds:0.2,preferredTimescale:600))
 let o=AVAssetReaderTrackOutput(track:tr,outputSettings:fmt); r.add(o); r.startReading(); if let s=o.copyNextSampleBuffer(),let pb=CMSampleBufferGetImageBuffer(s){orn.append(izgara(pb))}; r.cancelReading() }
var bg=[UInt8](repeating:0,count:gw*gh*3); for k in 0..<bg.count{ bg[k]=orn.map{$0[k]}.sorted()[orn.count/2] }
var tiles:[(Double,Double,Double,Double,Double)]=[(0,0,1920,1080,1),(0,250,700,600,2),(600,250,700,600,2),(1200,250,700,600,2),(400,90,420,330,3),(640,60,360,300,3)]
for x in stride(from:840.0,through:1640,by:160){tiles.append((x,30,280,260,4))}
let rd=try! AVAssetReader(asset:asset); let o=AVAssetReaderTrackOutput(track:tr,outputSettings:fmt); rd.add(o); rd.startReading()
let ctx=CIContext(); var i=0,tar=0,top=0
while let s=o.copyNextSampleBuffer(){ defer{i+=1}; if i%step != 0 {continue}
 autoreleasepool{ guard let pb=CMSampleBufferGetImageBuffer(s) else{return}; let g=izgara(pb); var har=[Bool](repeating:false,count:gw*gh)
  for k in 0..<(gw*gh){ let m=max(abs(Int(g[k*3])-Int(bg[k*3])),abs(Int(g[k*3+1])-Int(bg[k*3+1])),abs(Int(g[k*3+2])-Int(bg[k*3+2]))); har[k]=m>28 }
  let ci=CIImage(cvPixelBuffer:pb).transformed(by:CGAffineTransform(scaleX:S,y:S))
  for (x,y,w,h,k) in tiles{ top+=1
   if k>1{ var n=0; for yy in Int(y)/G..<min(gh,Int(y+h)/G){ for xx in Int(x)/G..<min(gw,Int(x+w)/G){ if har[yy*gw+xx]{n+=1} } }; if n<10{continue} }
   tar+=1; let yb=1080-y-h
   let t=ci.cropped(to:CGRect(x:x,y:yb,width:w,height:h)).transformed(by:CGAffineTransform(translationX:-x,y:-yb)).transformed(by:CGAffineTransform(scaleX:k,y:k))
   guard let cg=ctx.createCGImage(t,from:CGRect(x:0,y:0,width:w*k,height:h*k)) else{continue}
   let q=VNDetectHumanRectanglesRequest(); q.upperBodyOnly=false; try? VNImageRequestHandler(cgImage:cg).perform([q])
   for r in q.results ?? []{ let b=r.boundingBox; let m=0.006; if k>1 && (b.minX<m || b.maxX>1-m){continue}
    print("\(i),\(x+b.minX*w),\(y+(1-b.maxY)*h),\(b.width*w),\(b.height*h),\(r.confidence)") } } } }
FileHandle.standardError.write("taranan parça \(tar)/\(top)\n".data(using:.utf8)!)
