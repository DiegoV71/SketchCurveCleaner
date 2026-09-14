"""Build the distributable from an explicit file list; exclude all user data."""
import ast
import hashlib
import json
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
package = root/'SketchCurveCleanerLocalizedAddIn'
manifest = json.loads((package/'SketchCurveCleanerLocalizedAddIn.manifest').read_text(encoding='utf-8'))
tree = ast.parse((package/'SketchCurveCleanerLocalizedAddIn.py').read_text(encoding='utf-8'))
version = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='ADDIN_VERSION' for t in n.targets))
assert version == manifest['version'] == '3.0.0'
files = ['SketchCurveCleanerLocalizedAddIn.py','SketchCurveCleanerLocalizedAddIn.manifest','README.md','INSTALL.md','CHANGELOG.md','LICENSE','install_to_fusion360.bat','install_to_fusion360.ps1','uninstall_from_fusion360.bat']
for name in files:
    assert (package/name).is_file(), name
    if name.endswith('.md'):
        assert '2.39.0' not in (package/name).read_text(encoding='utf-8') or name == 'CHANGELOG.md'
output = root/'dist'
output.mkdir(exist_ok=True)
archive = output/f'SketchCurveCleaner_{version}.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    for name in files:
        z.write(package/name,f'{package.name}/{name}')
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    assert len(z.namelist()) == len(files)
digest = hashlib.sha256(archive.read_bytes()).hexdigest()
archive.with_suffix('.zip.sha256').write_text(f'{digest}  {archive.name}\n',encoding='ascii')
print(json.dumps({'archive':str(archive),'files':len(files),'sha256':digest}))
