import Foundation
import CoreImage
let url = URL(fileURLWithPath:"phone.png")
let qr = CIImage(contentsOf:url)!
let detector = CIDetector(ofType:CIDetectorTypeQRCode,context:nil,options:[CIDetectorAccuracy:CIDetectorAccuracyHigh])!
let decoded = (detector.features(in:qr).first as? CIQRCodeFeature)?.messageString
let address = try String(contentsOfFile:"phone.url",encoding:.utf8)
guard decoded == address else {fatalError("QR mismatch")}
print("Decoded QR matches this session")
