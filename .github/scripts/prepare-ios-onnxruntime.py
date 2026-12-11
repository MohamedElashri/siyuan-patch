import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


PACKAGE = "onnxruntime-swift-package-manager"
VENDOR = Path(__file__).resolve().parents[2] / "vendor" / PACKAGE
WORKSPACE = Path("siyuan-ios.xcodeproj/project.xcworkspace")
PROJECT = WORKSPACE.parent / "project.pbxproj"
RESOLVED = WORKSPACE / "xcshareddata/swiftpm/Package.resolved"
REMOTE_REFERENCE = re.compile(
    r"^(?P<indent>[ \t]*)(?P<header>[0-9A-Fa-f]{24}[^\n]* = \{)\n"
    r"[ \t]*isa = XCRemoteSwiftPackageReference;\n"
    r"(?P<settings>.*?)^(?P=indent)\};",
    re.MULTILINE | re.DOTALL,
)


def prepare_package():
    project = PROJECT.read_text()
    lock = json.loads(RESOLVED.read_text()) if RESOLVED.exists() else {"pins": []}
    pins = [pin for pin in lock["pins"] if pin["identity"] == PACKAGE]

    references = []
    for reference in REMOTE_REFERENCE.finditer(project):
        url = re.search(r'repositoryURL = "?([^";\n]+)"?;', reference["settings"])
        if url and url[1].rsplit("/", 1)[-1].removesuffix(".git") == PACKAGE:
            references.append(reference)

    if not pins and not references:
        print("No remote ONNX Runtime Swift package to replace.")
        return
    if len(references) != 1 or len(pins) != 1:
        raise SystemExit(f"Expected one {PACKAGE} Xcode reference and one Package.resolved pin.")

    versions = json.loads((VENDOR / "artifacts.json").read_text())
    state = pins[0]["state"]
    revision = state.get("revision")
    if revision not in versions:
        raise SystemExit(
            f"Upstream ONNX Runtime Swift package is {state.get('version')} ({revision}). "
            "No vendored wrapper matches this revision. "
            "Review the wrapper and matching iOS frameworks before building this release."
        )
    manifest = versions[revision]

    with tempfile.TemporaryDirectory(dir=Path.cwd()) as temp:
        package = Path(temp) / PACKAGE
        shutil.copytree(VENDOR / manifest["source"], package)
        frameworks = package / "Frameworks"
        frameworks.mkdir()
        for filename, expected_hash in manifest["sha256"].items():
            archive = frameworks / filename
            url = f"{manifest['download_url']}/{filename}"
            subprocess.run(
                ["curl", "--fail", "--silent", "--show-error", "--location",
                 "--retry", "3", "--max-time", "300", "--output", archive, url],
                check=True,
            )
            with archive.open("rb") as stream:
                actual_hash = hashlib.file_digest(stream, "sha256").hexdigest()
            if actual_hash != expected_hash:
                raise SystemExit(f"SHA-256 mismatch for {filename}: {actual_hash}")
            print(f"Verified {filename} ({actual_hash})")
        package.rename(PACKAGE)

    reference = references[0]
    indent = reference["indent"]
    local_reference = (
        f"{indent}{reference['header']}\n"
        f"{indent}\tisa = XCLocalSwiftPackageReference;\n"
        f'{indent}\trelativePath = "{PACKAGE}";\n'
        f"{indent}}};"
    )
    PROJECT.write_text(project[:reference.start()] + local_reference + project[reference.end():])
    lock["pins"].remove(pins[0])
    if lock["pins"]:
        RESOLVED.write_text(json.dumps(lock, indent=2) + "\n")
    else:
        RESOLVED.unlink()


if __name__ == "__main__":
    prepare_package()
