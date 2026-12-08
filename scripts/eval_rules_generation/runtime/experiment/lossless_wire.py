"""Lossless wire encoding for actual large DOM groups in multi-case requests."""
from __future__ import annotations
import copy
import json

from ..common import fingerprint
from .case_gates import pack_inventory,unpack_inventory,_pack_column,_unpack_column

VERSION='actual-dom-lossless-wire/1.0'
DECODE_INSTRUCTIONS='''wire_lossless声明无损编码，不能把压缩理解成抽样。逐样本/目标的实际成员全部保留。
samples[].snapshot.targets[target]及resolution[target].members可能为record_table：table是columnar-lossless/1.0，record_count为实际记录数，fields为全部原字段。
每个columns[field].data解码为字段原值；若有presence则为按记录顺序的布尔掩码，false表示原字段不存在，不能当null。
constant列将value重复需要的记录数；values列逐项原值；runs列为[value,连续次数]；prefix_strings首项完整原字符串，其后[prefix长度,suffix]表示保留前一字符串的指定前缀再接suffix；dict_columns对原字典字段递归还原。
scalar_column包装一列原始列表，count给出元素数。编码内{column_ref:ID}先替换为wire_lossless.shared_columns[ID]，可递归引用。
target_state_units.member_ids_ref替代重复成员ID列表，按wire_lossless.member_scopes解码后还原该unit的完整member_ids。原unit/state及所有引用保持不变。
shared_facts保持原协议；完成上述解码后继续按fact_ref还原完整样式/几何事实。缺失字段、空组、额外成员、原始顺序及所有状态都必须保留。'''


def _records(values):
    if not values:return []
    if all(isinstance(v,dict) for v in values):
        return {'wire_kind':'record_table','table':pack_inventory({'candidates':values})}
    return {'wire_kind':'scalar_column','count':len(values),'column':_pack_column(values)}


def _restore(value):
    if not isinstance(value,dict) or value.get('wire_kind') not in {'record_table','scalar_column'}:return copy.deepcopy(value)
    if value['wire_kind']=='record_table':return unpack_inventory(value['table'])['candidates']
    return _unpack_column(value['column'],value['count'])


def compact_request(request):
    if 'wire_lossless' in request:
        expand_request(request)  # Validate an already compact request without nesting encodings.
        return copy.deepcopy(request)
    result=copy.deepcopy(request); scopes={}; scope_ids={}
    for scope in result.get('resolution',{}).values():
        for key in ('members','candidates'):
            if isinstance(scope.get(key),list):scope[key]=_records(scope[key])
    for sample in result.get('samples',[]):
        targets=sample.get('snapshot',{}).get('targets',{})
        for key,nodes in targets.items():targets[key]=_records(nodes)
    for unit in result.get('target_state_units',[]):
        if 'member_ids' not in unit:continue
        values=unit.pop('member_ids');identity=fingerprint(values)
        if identity not in scope_ids:
            name='members-'+str(len(scopes)+1);scope_ids[identity]=name;scopes[name]=_records(values)
        unit['member_ids_ref']=scope_ids[identity]
    shared={}; identities={}
    def intern(value):
        if isinstance(value,list):return [intern(v) for v in value]
        if not isinstance(value,dict):return value
        is_column=value.get('encoding') in {'values','constant','runs','prefix_strings','dict_columns'}
        if is_column:
            identity=fingerprint(value)
            if identity in identities:return {'column_ref':identities[identity]}
            # Intern nested columns first; shared values form an acyclic graph.
            encoded={k:intern(v) for k,v in value.items()}
            name='column-'+str(len(shared)+1);identities[identity]=name;shared[name]=encoded
            return {'column_ref':name}
        return {k:intern(v) for k,v in value.items()}
    result=intern(result);scopes=intern(scopes)
    result['wire_lossless']={'contract_version':VERSION,'member_scopes':scopes,'shared_columns':shared,
        'original_request_sha256':fingerprint(request),'decode_instructions':DECODE_INSTRUCTIONS}
    if expand_request(result)!=request:raise ValueError('Actual DOM wire encoding changed source facts.')
    return result


def expand_request(request):
    if 'wire_lossless' not in request:return copy.deepcopy(request)
    wire=request['wire_lossless']
    if wire.get('contract_version')!=VERSION:raise ValueError('Unknown actual DOM wire version.')
    shared=wire['shared_columns'];cache={}
    def expand(value,active=()):
        if isinstance(value,list):return [expand(v,active) for v in value]
        if not isinstance(value,dict):return value
        if set(value)=={'column_ref'}:
            name=value['column_ref']
            if name in active:raise ValueError('Cyclic shared column.')
            if name not in cache:cache[name]=expand(shared[name],active+(name,))
            return copy.deepcopy(cache[name])
        return {k:expand(v,active) for k,v in value.items()}
    result=expand({k:v for k,v in request.items() if k!='wire_lossless'})
    for scope in result.get('resolution',{}).values():
        for key in ('members','candidates'):
            if key in scope:scope[key]=_restore(scope[key])
    for sample in result.get('samples',[]):
        targets=sample.get('snapshot',{}).get('targets',{})
        for key,nodes in targets.items():targets[key]=_restore(nodes)
    scopes=expand(wire['member_scopes'])
    for unit in result.get('target_state_units',[]):
        if 'member_ids_ref' in unit:unit['member_ids']=_restore(scopes[unit.pop('member_ids_ref')])
    if fingerprint(result)!=wire['original_request_sha256']:raise ValueError('Actual DOM wire round-trip fingerprint mismatch.')
    return result
