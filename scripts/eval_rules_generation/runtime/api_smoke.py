"""One inexpensive synthetic vision transport probe; not Judge reliability."""
from __future__ import annotations
import argparse
import base64
import json
import secrets
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from .api_judge import Client
from .common import read,write,new_directory,error_record,now,sha

def run(config_path,out):
    out=new_directory(out);config=read(config_path)
    config={**config,'enabled':True,'max_output_tokens':4000,'timeout_seconds':180,'max_attempts':1}
    code=str(secrets.randbelow(900000)+100000)
    image=Image.new('RGB',(600,300),'white');draw=ImageDraw.Draw(image)
    draw.rectangle((20,20,280,280),fill=(220,30,40))
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',50)
    draw.text((305,115),code,font=font,fill='black')
    path=out/'synthetic.png';image.save(path)
    prompt='Inspect the attached synthetic test image. Return only JSON with visible_code (all printed digits as string) and large_rectangle_color (one simple English color name). Do not infer unseen content.'
    write(out/'request.json',{'model':config['model'],'prompt':prompt,'image_sha256':sha(path),'purpose':'synthetic transport only','max_output_tokens':4000})
    try:
        response=Client(config)(prompt,['data:image/png;base64,'+base64.b64encode(path.read_bytes()).decode('ascii')])
        raw={'model':response.model,'content':response.content,'finish_reason':response.finish_reason,
             'usage':response.usage,'request_id':response.request_id,'at':now()}
        write(out/'response.json',raw)
        value=json.loads(response.content)
        passed=response.finish_reason in (None,'stop') and response.model in config['accepted_response_models'] and value.get('visible_code')==code and value.get('large_rectangle_color','').lower()=='red'
        result={'status':'PASS' if passed else 'UNRESOLVED','actual_model':response.model,'usage':response.usage,
                'request_id':response.request_id,'images_sent':1,'synthetic_expected':{'visible_code':code,'large_rectangle_color':'red'},
                'observed':value,'human_agreement':'NOT_TESTED','formal_score':None}
    except Exception as exc:
        result={'status':'UNRESOLVED','error':error_record(exc),'human_agreement':'NOT_TESTED','formal_score':None}
    write(out/'result.json',result);return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();print(json.dumps(run(a.config,a.out),ensure_ascii=False))
