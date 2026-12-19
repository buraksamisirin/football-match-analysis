import CoreImage.CIFilterBuiltins
import AppKit
let f = CIFilter.qrCodeGenerator(); f.message = Data(CommandLine.arguments[1].utf8); f.correctionLevel = "M"
let i = f.outputImage!.transformed(by: CGAffineTransform(scaleX: 10, y: 10)), r = NSBitmapImageRep(ciImage: i)
FileHandle.standardOutput.write(r.representation(using: .png, properties: [:])!)
