"""Finite declared-property adapters for the multi-case observation schema."""
from __future__ import annotations
from .. import deterministic_evaluator as base
from ...preparation.multi_case.compat import isolated

PADDING={f'computed_padding_{side.lower()}_px':'padding'+side for side in ('Top','Left','Right','Bottom')}
LAYOUT={'layout.untransformed_border_box.width_px':'offset_width',
        'layout.untransformed_border_box.height_px':'offset_height'}


def scalar(facts, assertion, sample, node):
    prop=assertion['property']; predicate=assertion['predicate']; context={}
    if prop not in PADDING and prop not in LAYOUT and prop!='raw_owned_text' and not (predicate=='rem_close' and prop in {'rect.width_px','rect.height_px'}):
        return base.scalar(facts,assertion,sample,node)
    try:
        base.visible(node)
        if prop in PADDING:actual=base.number(node.get('computed_style',{}).get(PADDING[prop]))
        elif prop in LAYOUT:
            if node.get('kind') in {'text_run','text_segment','placeholder','selected_text'}:
                raise base.FactGap('Owner layout extent cannot measure a projected text target')
            actual=base.number(node.get('layout',{}).get(LAYOUT[prop]))
        elif prop=='raw_owned_text':actual=node.get('text_raw')
        else:
            actual=base.rect(node)['width' if prop=='rect.width_px' else 'height']
            context['root_font_px']=sample['snapshot']['state'].get('root_font_px')
        result=base.primitive(predicate,actual,assertion.get('expected'),tolerance=assertion.get('tolerance'),context=context)
        return base.trace(result['verdict'],result['reason'],result.get('observed'),node=node,sample=sample)
    except (base.FactGap,KeyError,TypeError,ValueError) as exc:
        return base.trace('UNRESOLVED',str(exc),node=node,sample=sample)


def relational(facts,assertion,sample):
    prop=assertion['property']
    if assertion['predicate']!='ratio_close' or prop not in {'card_width_vs_viewport_width','card_height_vs_viewport_width'}:
        return base.relational(facts,assertion,sample)
    try:
        nodes=facts.nodes(sample,assertion['targets'][0]);reference=sample['snapshot']['state']['viewport']['width']
        output=[]
        for node in nodes:
            base.visible(node)
            actual=base.rect(node)['width' if prop=='card_width_vs_viewport_width' else 'height']
            result=base.primitive('ratio_close',actual,assertion['expected'],tolerance=assertion.get('tolerance'),context={'reference_extent_px':reference})
            output.append(base.trace(result['verdict'],result['reason'],result.get('observed'),node=node,sample=sample))
        return output
    except (base.FactGap,KeyError,TypeError,ValueError) as exc:
        return [base.trace('UNRESOLVED',str(exc),sample=sample)]


evaluate=isolated(base.evaluate,scalar=scalar,relational=relational)
