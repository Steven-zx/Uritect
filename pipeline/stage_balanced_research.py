"""Stage a standalone, development-signed Android research project without release keys."""
import argparse
import hashlib
import json
from pathlib import Path
from shutil import copy2, copytree

APP = Path(__file__).resolve().parents[1] / "uritect_app"


def stage(freeze, out):
    lock = json.loads((freeze / "calibration.json").read_text())
    for name in ["model", "support"]:
        assert hashlib.sha256((freeze / (name + ".json")).read_bytes()).hexdigest() == lock[name + "_sha256"]
    out.mkdir(parents=True, exist_ok=False)
    for path in ["lib", "assets", "android/app/src", "android/gradle"]:
        copytree(APP / path, out / path)
    for path in ["pubspec.yaml", "pubspec.lock", "analysis_options.yaml", "android/gradlew",
                 "android/gradlew.bat", "android/gradle.properties", "android/local.properties",
                 "android/settings.gradle.kts", "android/build.gradle.kts", "android/app/build.gradle.kts"]:
        copy2(APP / path, out / path)
    copy2(freeze / "model.json", out / "assets/production_semiquant_model.json")
    copy2(freeze / "support.json", out / "assets/training_support_policy.json")
    props = out / "android/local.properties"
    paths = [line for line in props.read_text().splitlines() if line.startswith(("sdk.dir=", "flutter.sdk="))]
    props.write_text("\n".join(paths + ["flutter.buildMode=debug", "flutter.versionName=1.5.20-balanced.1",
                                      "flutter.versionCode=1"]) + "\n", encoding="utf-8")
    changes = {
        "android/app/build.gradle.kts": ('applicationId = "ph.edu.wvsu.uritect"', 'applicationId = "ph.edu.wvsu.uritect.balancedresearch"'),
        "android/app/src/main/AndroidManifest.xml": ('android:label="Uritect"', 'android:label="Uritect Balanced Research"'),
        "lib/main.dart": ('home: const AppSplashPage(),', """builder: (context, child) => Banner(
        message: 'Research',
        location: BannerLocation.topEnd,
        child: child!,
      ),
      home: const AppSplashPage(),"""),
    }
    for path, (old, new) in changes.items():
        file = out / path
        source = file.read_text(encoding="utf-8")
        assert source.count(old) == 1
        file.write_text(source.replace(old, new), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("freeze", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    stage(args.freeze, args.out)
