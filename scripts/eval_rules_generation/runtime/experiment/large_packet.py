"""Parse large immutable packets without an additional whole-file text copy."""
from pathlib import Path
from ..common import read


def read_packet(path, *, threshold_bytes=64*1024*1024):
    path=Path(path)
    if path.stat().st_size<threshold_bytes:return read(path)
    import ijson
    with path.open('rb') as stream:
        objects=ijson.items(stream,'',use_float=True)
        value=next(objects)
        sentinel=object()
        if next(objects,sentinel) is not sentinel:raise ValueError('Multiple packet JSON roots')
    if not isinstance(value,dict):raise ValueError('Packet JSON must be an object')
    return value


def read_packet_ancestry(path):
    """Read only the two ancestry fields, never build ancestor sample arrays."""
    import ijson
    from ijson.common import ObjectBuilder
    wanted={'subject','supplement_provenance'};result={};builder=None;depth=0;key=None
    with Path(path).open('rb') as stream:
        for prefix,event,value in ijson.parse(stream,use_float=True):
            if builder is not None:
                builder.event(event,value)
                if event in {'start_map','start_array'}:depth+=1
                elif event in {'end_map','end_array'}:depth-=1
                if depth==0:
                    result[key]=builder.value;builder=None
                    if set(result)==wanted:break
            elif prefix in wanted and event in {'start_map','start_array'}:
                key=prefix;builder=ObjectBuilder();builder.event(event,value);depth=1
            elif prefix in wanted and event in {'null','boolean','string','number'}:
                result[prefix]=value
    if 'subject' not in result:raise ValueError('Ancestor packet has no subject identity')
    return result
