# ONNX Runtime Swift package for SiYuan iOS

The wrapper comes from ONNX Runtime Swift Package Manager revision
`b7fb7f7dea8a2469e6335d95a61b8f36d0dc83b2` (1.24.2), recovered from the
[mirror of the Microsoft repository](https://github.com/dominionapps/onnxruntime-swift-package-manager/tree/1.24.2).
The wrapper source and tests match that revision. `Package.swift`
uses local framework archives supplied by the release workflow.

The dependency release contains the original `runtimes/ios/native/*.xcframework.zip`
entries from [Microsoft.ML.OnnxRuntime 1.24.2](https://www.nuget.org/packages/Microsoft.ML.OnnxRuntime/1.24.2)
and [Microsoft.ML.OnnxRuntime.Extensions 0.13.0](https://www.nuget.org/packages/Microsoft.ML.OnnxRuntime.Extensions/0.13.0),
along with their license and third-party notices. `artifacts.json` records the release URL and expected checksums.

When upstream changes the ONNX pin in `Package.resolved`, add the wrapper sources
in a new version directory and check both binary versions in its `Package.swift`. Extract the
matching iOS archives from the Microsoft packages and publish them under a new
dependency release tag. Add the revision to `artifacts.json` and dispatch `release-ios` with
`publish=false` to validate the build before publishing an IPA.
