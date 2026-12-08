"""1.2.2 corrected identity type checks: no expected counts, strings, styles or geometry."""
from __future__ import annotations
import copy


def validate_bindings(certificate, registry, resolver_config):
    result = copy.deepcopy(certificate)
    targets = result['targets']
    byid = {c['candidate_id']: c for c in result['inventory']['candidates']}
    audit = []

    def within(c, parent):
        current = c.get('owner_id') if c.get('kind') != 'element' else c.get('parent_id')
        seen = set()
        while current and current not in seen:
            if current == parent: return True
            seen.add(current)
            current = byid.get(current, {}).get('parent_id')
        return False

    def role(c, family):
        tag = c.get('tag'); aria = c.get('attributes', {}).get('role')
        if family == 'link': return tag == 'a' or aria == 'link'
        if family == 'select': return tag == 'select' or aria == 'combobox'
        if family == 'input': return tag in {'input', 'textarea'} or aria == 'textbox'
        if family == 'button': return tag == 'button' or aria == 'button' or (tag == 'input' and c.get('attributes', {}).get('type') in {'button','submit','reset'})
        if family == 'control': return bool(c.get('control_type')) or aria in {'combobox','textbox','button'}
        if family == 'text':
            owner = byid.get(c.get('owner_id'), c)
            return not role(owner, 'link') and not role(owner, 'control') and (
                c.get('kind') in {'text_run','text_segment'} or c.get('has_direct_text'))
        return False

    def probe(c, prior=None):
        value = {k:c[k] for k in ('candidate_id','selector','kind','text_node_index','start_utf16','end_utf16') if k in c}
        if prior and prior.get('parent_member_id'): value['parent_member_id'] = prior['parent_member_id']
        value['identity_basis'] = 'TYPE_ROLE_VALIDATION_1_2_2'
        return value

    for key, spec in resolver_config['targets'].items():
        current = targets[key]
        if current['status'] != 'RESOLVED': continue
        before = [m['candidate_id'] for m in current['members']]
        candidates = [byid[i] for i in before if i in byid]
        family = spec.get('family'); mode = spec.get('mode')
        gap = None; selected = candidates
        if family in {'select','input','button','control'}:
            selected = []
            for c in candidates:
                choices = [c] if role(c, family) else [d for d in byid.values()
                    if d.get('kind') == 'element' and within(d,c['candidate_id']) and role(d,family)]
                if len(choices) != 1:
                    gap = 'CONTROL_TYPE_MISSING_OR_AMBIGUOUS'; break
                selected.extend(choices)
        elif mode == 'links':
            parent = targets.get(spec.get('scope'), {})
            excluded = [targets.get(k,{}) for k in spec.get('exclude',[])]
            if parent.get('status') != 'RESOLVED' or any(t.get('status')!='RESOLVED' for t in excluded):
                gap = 'GROUP_SCOPE_UNRESOLVED'
            else:
                parents = [m['candidate_id'] for m in parent['members']]
                exclusions = {m['candidate_id'] for t in excluded for m in t['members']}
                selected = [d for d in byid.values() if d.get('kind')=='element' and role(d,'link')
                    and any(within(d,p) for p in parents)
                    and not any(d['candidate_id']==e or within(d,e) for e in exclusions)]
                if not selected: gap = 'GROUP_ROLE_NOT_ESTABLISHED'
        elif mode == 'options':
            parent = targets.get(spec.get('scope'), {})
            if parent.get('status') != 'RESOLVED': gap = 'CONTROL_SCOPE_UNRESOLVED'
            else:
                parents = [m['candidate_id'] for m in parent['members']]
                selected = [d for d in byid.values() if d.get('tag')=='option' and d.get('kind')=='element'
                            and any(within(d,p) for p in parents)]
                if not selected: gap = 'OPTION_ROLE_NOT_ESTABLISHED'
        elif family == 'text' and spec.get('noninteractive_text') is True and any(not role(c,'text') for c in candidates):
            parent = targets.get(spec.get('scope'), {})
            parents = [m['candidate_id'] for m in parent.get('members',[])]
            # Direct text children are semantic text, without a literal-text match.
            selected = [d for d in byid.values() if d.get('kind')=='text_run'
                        and d.get('owner_id') in parents and role(d,'text')
                        and d.get('text_raw','').strip()]
            if parent.get('status')!='RESOLVED' or len(selected)!=1:
                gap = 'TEXT_ROLE_MISSING_OR_AMBIGUOUS'
        else: continue
        selected = sorted({c['candidate_id']:c for c in selected}.values(),key=lambda c:c.get('document_order',0))
        if not selected or (registry['targets'][key]['cardinality']=='single' and len(selected)!=1):
            gap = gap or 'TYPE_ROLE_SCOPE_NOT_CERTIFIED'
        after = [c['candidate_id'] for c in selected]
        if gap:
            current.update(status='UNRESOLVED',scope_complete=False,members=[],reason=gap,absence_certified=False)
        elif after != before:
            current.update(members=[probe(c) for c in selected],method='TYPE_ROLE_NORMALIZED',
                           reason='Actual element types/roles; no expected value filtering',scope_complete=True)
        if gap or after != before:
            audit.append({'target':key,'before':before,'after':[] if gap else after,'status':current['status'],'reason':current['reason']})
    result.setdefault('type_role_validation',[]).extend(audit)
    result['type_role_validation_version'] = 'binding-types/1.2.2-r2'
    return result
