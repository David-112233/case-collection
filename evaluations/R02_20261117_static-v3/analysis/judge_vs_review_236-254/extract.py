"""只读汇总：读 cases/case-236..254 的 round_final_score.json，抽出接口（流水线）结论与复核定稿结论，按复核理由关键词归类。
不调用接口、不改任何案例文件。用法：python3 -I extract.py（在任意目录）。238-242 没走 Judge 接口，跳过。
归类是关键词启发式，个别条目会归错，见 report.md 的口径说明。"""
import json,glob,re,sys
import os
HERE=os.path.dirname(os.path.abspath(__file__))
base=os.path.join(HERE,'..','..','cases')+'/'
recs=[];scores=[]
def pv(p):
    if isinstance(p,dict): return p.get('verdict'),p.get('deduction',0) or 0,p.get('source','judge') or 'judge'
    return p,None,'judge'
for c in range(236,255):
    if 238<=c<=242: continue
    f=glob.glob(base+f'case-{c}-*/evaluation/round_final_score.json')[0]
    d=json.load(open(f))
    for m,v in d['subjects'].items():
        if 'proposed' in v:
            pipe=v['pipeline'].get('final'); fin=v['proposed'].get('final'); ch=v['proposed'].get('changes',[])
            for a in ch:
                pvv=a.get('pipeline'); pd=a.get('pipeline_deduction')
                recs.append(dict(case=c,model=m,eid=a['evidence_id'],pv=pvv,pd=pd,src='judge',fv=a.get('proposed'),fd=a.get('deduction',0),reason=a.get('reason','')))
        else:
            p=v.get('pipeline',{})
            pipe=p.get('score_unresolved_as_zero',p.get('score'))
            fin=v.get('round_score')
            for a in v.get('adjudications',[]):
                x,y,s=pv(a.get('pipeline'))
                recs.append(dict(case=c,model=m,eid=a['evidence_id'],pv=x,pd=y,src=s,fv=a.get('verdict'),fd=a.get('deduction',0) or 0,reason=a.get('reason','')))
        cnt=v.get('pipeline',{}).get('counts') or v.get('pipeline',{}).get('counts_after_merge')
        scores.append(dict(case=c,model=m,pipe=pipe,final=fin,counts=cnt))
from collections import Counter
print(len(recs))
print(Counter((r['pv'],r['fv']) for r in recs))
print(Counter(r['src'] for r in recs).most_common(20))

import re
from collections import defaultdict
R=recs;S=scores
def has(t,*ks): return any(re.search(k,t) for k in ks)
def cls(r):
    t=r['reason']; pv,fv=r['pv'],r['fv']
    if str(r['src']).startswith('program'): return 'program'
    if pv=='UNRESOLVED': return 'unresolved'
    if pv=='PASS' and fv in('PASS','DUPLICATE'): return 'nochange'
    if pv=='PASS' and fv=='FAIL':
        if has(t,'依赖','下游','DEC-029','无法成立','无从'): return 'L_dep'
        if has(t,'窄屏','宽屏','中等宽度','\\d{3,4} ?宽','宽时','默认状态','播放时','滚到底'): return 'L_view'
        if has(t,'平行投影','正投影','厚度','平躺','平铺','平面','立体','盒子','侧面','侧壁','平的方块','竖直立','透视','近大远小','俯视'): return 'L_3d'
        if has(t,'方向','斜向','向上斜','向右上','向左下','左上斜','朝','相反','画反','镜像','看反','倒'): return 'L_dir'
        if has(t,'倍','分之','%','占','宽高','高约','直径','约为','数量','少于','列','条','个'): return 'L_ratio'
        if has(t,'位置','不在','偏','贴','压','分离','挡','居中','对齐','顶在','悬','伸出','留白','间距','空隙','缝'): return 'L_pos'
        return 'L_look'
    if pv=='FAIL' and fv=='DUPLICATE': return 'S_dup'
    if pv=='FAIL' and fv=='PASS':
        if has(t,'假象','整页截图','字体','环境','云端'): return 'S_artifact'
        if has(t,'不重复','同一事实','已.{0,12}扣','记在','只扣一次'): return 'S_dup'
        if has(t,'看不见的','看不到.{0,6}不','无从'): return 'S_unseen'
        if has(t,'不属于本条','理由是.{0,20}(残缺|位置)','不是色相'): return 'S_scope'
        return 'S_misread'
    if pv=='FAIL' and fv=='FAIL':
        pd=r['pd'] or 0; fd=r['fd'] or 0
        if fd<pd and has(t,'依赖','下游','DEC-029','同一事实','只扣一次'): return 'B_dep'
        if fd<pd: return 'B_lighter'
        if fd>pd: return 'B_heavier'
        return 'nochange'
    return 'other'
for r in R: r['cat']=cls(r); r['dd']=round((r['fd'] or 0)-(r['pd'] or 0),3)
c=Counter(r['cat'] for r in R)
print(c)
for k in sorted(c):
    rs=[r for r in R if r['cat']==k]
    cases=sorted(set(r['case'] for r in rs))
    print(k,len(rs),'dd=',round(sum(r['dd'] for r in rs),2),'cases',cases)
