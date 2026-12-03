"""Faces adapter for an already installed canonical board; no wiring ownership."""
import json
import os
from pathlib import Path
import shutil
import tempfile
from apply_xiaozhi import ROOT, COMPONENT, COMPONENT_FILES, InstallError, checked_path, git, sha256, publish

RECEIPT = '.animated-faces-canonical.json'
DATA = ROOT/'examples/xiaozhi/v2.6.0/canonical'


def component_inventory():
    inventory = {}
    for name in COMPONENT_FILES:
        source = ROOT/name
        paths = sorted(source.rglob('*')) if source.is_dir() else [source]
        for path in paths:
            if path.is_file():
                if path.is_symlink():
                    raise InstallError('Refusing linked component source')
                inventory[(COMPONENT/path.relative_to(ROOT)).as_posix()] = sha256(path)
    return inventory


def install(checkout, remove=False):
    if git(checkout,'rev-parse','HEAD') != '4de00aed740595a8713b01f8332b9b2cf30685bc':
        raise InstallError('Canonical integration requires the pinned 2.6.0 base')
    if Path(git(checkout,'rev-parse','--show-toplevel')).resolve() != checkout:
        raise InstallError('Supply checkout root')
    records=json.loads((DATA/'patch-files.json').read_text())
    inventory=component_inventory()
    board=checked_path(checkout,'.board-support-board.json')
    if not board.is_file():
        raise InstallError('Install canonical board support first')
    board_record=json.loads(board.read_text())
    if board_record.get('target') != 'esp32c3':
        raise InstallError('Canonical adapter requires C3')
    guard=Path(git(checkout,'rev-parse','--absolute-git-dir'))/'animated-faces-install.lock'
    guard.mkdir()
    try:
        marker=checked_path(checkout,RECEIPT)
        if remove:
            if not marker.is_file():
                raise InstallError('No canonical Faces receipt')
            receipt=json.loads(marker.read_text())
            if (receipt.keys()!={'format','originals','after','copied'} or receipt['format']!=1
                    or receipt['copied']!=inventory
                    or receipt['after']!={n:r['after'] for n,r in records.items()}
                    or receipt['originals'].keys()!=records.keys()):
                raise InstallError('Invalid canonical Faces receipt')
            import hashlib
            for name,data in receipt['originals'].items():
                if hashlib.sha256(data.encode()).hexdigest()!=records[name]['before']:
                    raise InstallError('Invalid original receipt')
            for name,expected in (receipt['after']|inventory).items():
                file=checked_path(checkout,name)
                if not file.is_file() or sha256(file)!=expected:
                    raise InstallError('Modified installed file: '+name)
            actual={p.relative_to(checkout).as_posix() for p in (checkout/COMPONENT).rglob('*') if p.is_file() or p.is_symlink()}
            if actual!=inventory.keys():
                raise InstallError('Unexpected component files; refusing removal')
            with tempfile.TemporaryDirectory(prefix='.faces-remove-',dir=checkout) as t:
                stage=Path(t)
                for name,data in receipt['originals'].items():
                    f=stage/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(data)
                # Keep the component and receipt recoverable until source restoration
                # completes; no destructive deletion precedes transaction success.
                detached = stage / "removed-component"
                detached_marker = stage / "removed-receipt"
                os.replace(checkout/COMPONENT,detached)
                try:
                    os.replace(marker,detached_marker)
                    try:
                        publish(checkout,stage,list(records))
                    except BaseException:
                        os.replace(detached_marker,marker)
                        raise
                except BaseException:
                    os.replace(detached,checkout/COMPONENT)
                    raise
            return
        if marker.exists() or (checkout/COMPONENT).exists():
            raise InstallError('Faces already installed')
        for name,record in records.items():
            file=checked_path(checkout,name)
            if not file.is_file() or sha256(file)!=record['before']:
                raise InstallError('Incompatible canonical source: '+name)
        originals={n:(checkout/n).read_text() for n in records}
        with tempfile.TemporaryDirectory(prefix='.faces-canonical-',dir=checkout) as t:
            stage=Path(t);git(stage,'init','--quiet','--template=')
            for name,text in originals.items():
                f=stage/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(text)
            git(stage,'apply',str(DATA/'animated-faces.patch'))
            for name,record in records.items():
                if sha256(stage/name)!=record['after']:
                    raise InstallError('Canonical patch hash mismatch')
            for name,expected in inventory.items():
                target=stage/name;target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(ROOT/Path(name).relative_to(COMPONENT),target)
                if sha256(target)!=expected:raise InstallError('Component changed during staging')
            receipt={'format':1,'originals':originals,'after':{n:r['after'] for n,r in records.items()},'copied':inventory}
            (stage/RECEIPT).write_text(json.dumps(receipt,indent=2)+'\n')
            for name,record in records.items():
                if sha256(checked_path(checkout,name))!=record['before']:
                    raise InstallError('Source changed during staging')
            # Individual files give publish's existing rollback transaction a flat inventory.
            publish(checkout,stage,[*records,*inventory,RECEIPT])
    finally:
        guard.rmdir()
