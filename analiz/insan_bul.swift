// Videodaki insanları macOS Vision ile bulur. Çıktı: kare,x,y,w,h,güven
import Vision; import AVFoundation; import CoreImage
let a=CommandLine.arguments; let step=Int(a[2])!
let asset=AVURLAsset(url:URL(fileURLWithPath:a[1])); let rd=try! AVAssetReader(asset:asset)
let tr=asset.tracks(withMediaType:.video)[0]
let o=AVAssetReaderTrackOutput(track:tr,outputSettings:[kCVPixelBufferPixelFormatTypeKey as String:kCVPixelFormatType_32BGRA]); rd.add(o); rd.startReading()
// x,y,w,h (sol üst), büyütme
var tiles:[(Double,Double,Double,Double,Double)]=[(0,0,1920,1080,1),(0,250,700,600,2),(600,250,700,600,2),(1200,250,700,600,2),(400,90,420,330,3),(640,60,360,300,3)]
for x in stride(from:840.0,through:1640,by:160){tiles.append((x,30,280,260,4))}
let ctx=CIContext(); var i=0
while let s=o.copyNextSampleBuffer(){ defer{i+=1}; if i%step != 0 {continue}
 autoreleasepool{ guard let pb=CMSampleBufferGetImageBuffer(s) else{return}; let ci=CIImage(cvPixelBuffer:pb)
  for (x,y,w,h,k) in tiles{ let yb=1080-y-h
   let t=ci.cropped(to:CGRect(x:x,y:yb,width:w,height:h)).transformed(by:CGAffineTransform(translationX:-x,y:-yb)).transformed(by:CGAffineTransform(scaleX:k,y:k))
   guard let cg=ctx.createCGImage(t,from:CGRect(x:0,y:0,width:w*k,height:h*k)) else{continue}
   let q=VNDetectHumanRectanglesRequest(); q.upperBodyOnly=false; try? VNImageRequestHandler(cgImage:cg).perform([q])
   for r in q.results ?? []{ let b=r.boundingBox
    // parça kenarına yapışan yarım kutuları at
    let m=0.006; if k>1 && (b.minX<m || b.maxX>1-m){continue}
    print("\(i),\(x+b.minX*w),\(y+(1-b.maxY)*h),\(b.width*w),\(b.height*h),\(r.confidence)") } } } }
