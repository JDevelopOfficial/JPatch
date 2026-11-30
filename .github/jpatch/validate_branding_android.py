"""Compile and link the branding resources with Android SDK aapt2 (no APK inputs)."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--sdk', type=Path, required=True)
args = parser.parse_args()
root = Path(__file__).resolve().parents[2]
tools = sorted((args.sdk / 'build-tools').glob('*/aapt2*'))
platforms = sorted((args.sdk / 'platforms').glob('*/android.jar'))
if not tools or not platforms:
    parser.error('Android SDK aapt2 and an installed platform are required')
with tempfile.TemporaryDirectory(prefix='jpatch-branding-') as directory:
    work = Path(directory)
    res = work / 'res'
    shutil.copytree(root / 'patches/src/main/resources/custom-branding', res)
    manifest = __import__('json').loads((root / 'docs/branding/manifest.json').read_text())
    for name in manifest:
        path = Path(name)
        if 'resources' in path.parts and path.suffix in ('.xml', '.png') and 'custom-branding' not in path.parts:
            target = res / path.parent.name / path.name
            target.parent.mkdir(exist_ok=True)
            shutil.copyfile(root / path, target)
    app = work / 'AndroidManifest.xml'
    app.write_text('<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="app.jpatch.branding.validation"><uses-sdk android:minSdkVersion="26"/><application android:label="JPatch"/></manifest>')
    compiled = work / 'resources.zip'
    subprocess.run([str(tools[-1]), 'compile', '--dir', str(res), '-o', str(compiled)], check=True)
    subprocess.run([str(tools[-1]), 'link', '-I', str(platforms[-1]), '--manifest', str(app), '-o', str(work / 'validation.apk'), str(compiled)], check=True)
    print(f'Android branding resources compiled and linked: {len(list(res.rglob("*.*")))} files, minSdk 26')
