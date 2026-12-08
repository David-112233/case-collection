"""Byte-compatible JSON storage without a second full Unicode buffer."""
import json
from pathlib import Path


def save_json(path: Path, value):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    temporary=path.with_name(path.name+'.writing')
    with temporary.open('w',encoding='utf-8',newline=None) as stream:
        json.dump(value,stream,ensure_ascii=False,indent=2)
        stream.write('\n')
    temporary.replace(path)
