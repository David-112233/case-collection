"""Fail-closed CNY accounting and explicitly profiled Judge transport.

The ledger records reservations before dispatch. Unknown billing retains the
reservation and stops calls. Prices are repository assumptions, not an invoice.
One ledger has one exclusive process owner, and one serial transport at a time.
"""
from __future__ import annotations
import json
import copy
import math
import os
import threading
import time
import base64
import struct
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit
from .common import ROOT, write, read, now, fingerprint
from .api_judge import BudgetExhausted, TransportError

PRICES = {'input': 12, 'cached_input': 2.4, 'output': 36}
PRICE_SOURCE = 'scripts/model_output_generation/generate_qwen_output.py (2026-10-19 local schedule; not online verified)'
CREDENTIAL_PROFILES = {'legacy':'scripts/.env','qwen':'scripts/.env.qwen',
                       'judge_kimi_k3':'scripts/.env.judge-kimi-k3'}
MODEL_PRICES = {'qwen3.8-max': PRICES,
                'kimi-k3': {'input': 20, 'cached_input': 2, 'output': 100}}
MODEL_PRICE_SOURCES = {'qwen3.8-max': PRICE_SOURCE,
                       'kimi-k3': 'https://help.aliyun.com/zh/model-studio/kimi-k3 (Beijing, 2026-12-01)'}


def cost(usage, prices=PRICES):
    for key in ('prompt_tokens', 'completion_tokens'):
        if type(usage.get(key)) is not int or usage[key] < 0: raise ValueError('missing/invalid usage')
    cached = (usage.get('prompt_tokens_details') or {}).get('cached_tokens', 0) or 0
    if type(cached) is not int or not 0 <= cached <= usage['prompt_tokens']: raise ValueError('invalid cache usage')
    return float((Decimal(usage['prompt_tokens']-cached)*Decimal(str(prices['input']))
                  + Decimal(cached)*Decimal(str(prices['cached_input']))
                  + Decimal(usage['completion_tokens'])*Decimal(str(prices['output'])))/Decimal(1000000))


# Calibrated token bounds (user 2026-12-27 "两处都改"). Measured offline on 484 settled Judge requests of
# case-243..254 whose exact prompt was rebuilt from the run records (prompt_sha256 matched the ledger):
# provider text tokens <= 0.442 per character (median 0.407) and image tokens <= 0.77 per 28x28 patch
# (median 0.749). The bounds below keep about 1.5x (text) and 1.3x (images) headroom over those maxima.
# The old byte-based bound reserved 4-5x the real charge (0.73 CNY for a 0.15 CNY request), so a 3 CNY
# subject cap stopped with 0.5-0.7 CNY unused. Models without a calibration keep the old bound.
TOKEN_BOUNDS = {'qwen3.8-max': {'text_tokens_per_character': 0.66, 'image_patch_px': 28, 'image_tokens_extra': 256}}
# Ledger rows whose reservation is not held: known cost, never sent, or refused by the endpoint with
# HTTP 400 (user 2026-12-22 09:51Z on case-254: "按没计费，继续接口判").
NOT_HELD_STATUSES = frozenset({'SETTLED', 'NOT_SENT', 'REJECTED_UNBILLED'})


def held_reserved_cny(attempts):
    """Reservations still occupying a cap; runners summing several ledgers should use this."""
    return sum(a['reserved_cny'] for a in attempts if a['status'] not in NOT_HELD_STATUSES)


def reservation(prompt, images, config):
    # Text: calibrated characters-to-tokens bound where measured, else UTF-8 bytes (very conservative).
    # Images: a large explicit service-cap allowance (never estimated from base64 character size),
    # narrowed by PNG dimensions.
    bounds = TOKEN_BOUNDS.get(config.get('model', 'qwen3.8-max'))
    image_tokens=0
    for url in images:
        # PNG dimensions allow a conservative patch-count bound without sending
        # base64 through a text tokenizer. Unknown formats use the full allowance.
        bound=config.get('image_token_reservation',16384)
        try:
            header=base64.b64decode(url.split(',',1)[1][:44])
            if header[:8]==b'\x89PNG\r\n\x1a\n':
                w,h=struct.unpack('>II',header[16:24])
                if bounds:
                    px=bounds['image_patch_px']
                    bound=min(bound,((w+px-1)//px)*((h+px-1)//px)+bounds['image_tokens_extra'])
                else:
                    bound=min(bound,((w+13)//14)*((h+13)//14)+2048)
        except Exception:pass
        image_tokens+=bound
    if bounds:
        text_tokens = math.ceil(len(prompt) * bounds['text_tokens_per_character'])
    else:
        text_tokens = len(prompt.encode('utf8'))
    tokens = text_tokens + 1024 + image_tokens
    prices = MODEL_PRICES[config.get('model', 'qwen3.8-max')]
    return (tokens*prices['input'] + config['max_output_tokens']*prices['output'])/1000000


class CostClient:
    def __init__(self, config, ledger, transport=None):
        self.model = config.get('model')
        if self.model not in MODEL_PRICES or config.get('accepted_response_models') != [self.model]:
            raise ValueError('Unsupported model or accepted response models')
        if config.get('enabled') is not True: raise ValueError('API is disabled')
        if type(config.get('enable_thinking', False)) is not bool:
            raise ValueError('enable_thinking must be boolean')
        self.credential_profile=config.get('credential_profile','legacy')
        if not isinstance(self.credential_profile,str) or self.credential_profile not in CREDENTIAL_PROFILES:
            raise ValueError('Unknown credential profile')
        if (self.model == 'kimi-k3') != (self.credential_profile == 'judge_kimi_k3'):
            raise ValueError('Model and credential profile do not match')
        self.credential_profile_path=CREDENTIAL_PROFILES[self.credential_profile]
        self.prices = MODEL_PRICES[self.model]
        self.config = copy.deepcopy(config); self.ledger = Path(ledger); self.transport = transport
        self.lock = threading.Lock(); self.halted = False; self.calls = 0; self.handle = None; self.dispatched=False
        self.ledger.parent.mkdir(parents=True, exist_ok=True)
        # O_EXCL prevents two processes from resetting/spending the same budget.
        self.handle = os.open(str(self.ledger)+'.lock', os.O_CREAT|os.O_EXCL|os.O_WRONLY)
        if self.ledger.exists():
            self.state = read(self.ledger)
            self.calls = len(self.state['attempts'])
            if self.state['config_sha256'] != fingerprint(config):
                self.close(); raise ValueError('budget config changed')
            self.halted = any(a['status'] not in NOT_HELD_STATUSES for a in self.state['attempts'])
        else:
            self.state = {'budget_cny': config.get('budget_cny',9.5), 'config_sha256':fingerprint(config),
                          'credential_profile':self.credential_profile,'credential_profile_path':self.credential_profile_path,
                          'pricing_cny_per_million':self.prices, 'pricing_source':MODEL_PRICE_SOURCES[self.model],
                          'cost_basis':'provider usage times local price schedule; not provider invoice', 'attempts':[]}
            try:
                self.save()
            except Exception:
                self.close()
                raise

    def close(self):
        if self.handle is not None:
            os.close(self.handle); self.handle = None
            Path(str(self.ledger)+'.lock').unlink(missing_ok=True)

    def _update_totals(self):
        self.state['settled_cny'] = sum(a.get('cost_cny',0) for a in self.state['attempts'])
        self.state['unknown_reserved_cny'] = held_reserved_cny(self.state['attempts'])

    def save(self):
        self._update_totals()
        temporary = self.ledger.with_suffix('.tmp')
        write(temporary, self.state)
        # Windows readers/virus scanners may briefly deny replacement. Retain
        # the old ledger and prepared file; never delete the destination first.
        for attempt in range(5):
            try:
                os.replace(temporary,self.ledger)
                break
            except PermissionError:
                if attempt == 4:
                    raise
                time.sleep(0.05 * (2 ** attempt))

    def _send(self, prompt, images):
        content = [{'type':'text','text':prompt}] + [
            {'type':'image_url','image_url':{'url':im,'detail':'high'}} for im in images]
        return self._send_content(content, legacy=(prompt, images))

    def _send_content(self, content, legacy=None, response_format=None):
        # Load only the explicitly authorized file, ignoring process overrides,
        # other .env.* files, provider fallback settings and proxy environment.
        if self.transport:
            self.dispatched=True
            if legacy is not None:
                return self.transport(*legacy)
            if response_format and response_format['type'] == 'json_schema':
                return self.transport(content, response_format=response_format)
            return self.transport(content)
        values = {}
        for line in (ROOT/self.credential_profile_path).read_text(encoding='utf-8-sig').splitlines():
            key, sep, val = line.partition('=')
            if sep and key.strip() in {'LLM_API_KEY','LLM_BASE_URL','LLM_MODEL_NAME'}:
                values[key.strip()] = val.strip().strip('"').strip("'")
        if self.credential_profile=='qwen' and 'LLM_MODEL_NAME' in values and values['LLM_MODEL_NAME']!='qwen3.8-max':
            raise ValueError('Qwen credential profile model does not match the fixed qwen3.8-max transport')
        if self.credential_profile=='judge_kimi_k3' and values.get('LLM_MODEL_NAME') != self.model:
            raise ValueError('Judge credential profile model does not match configured model')
        base = values.get('LLM_BASE_URL','').rstrip('/')
        parsed = urlsplit(base)
        if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError('Invalid configured API endpoint')
        if not values.get('LLM_API_KEY'): raise ValueError('Configured credential unavailable')
        import httpx
        from openai import OpenAI
        with httpx.Client(trust_env=False, follow_redirects=False, timeout=self.config['timeout_seconds']) as http:
            with OpenAI(api_key=values['LLM_API_KEY'],base_url=base,max_retries=0,http_client=http) as api:
                try:
                    self.dispatched=True
                    extra_body = {'enable_thinking': self.config.get('enable_thinking', False)}
                    if 'thinking_budget' in self.config:
                        extra_body['thinking_budget'] = self.config['thinking_budget']
                    response = api.chat.completions.create(model=self.model,messages=[{'role':'user','content':content}],
                        temperature=0,response_format=response_format or {'type':'json_object'},max_tokens=self.request_limit,
                        extra_body=extra_body)
                    return {'content':response.choices[0].message.content,'model':response.model,
                            'usage':response.usage.model_dump() if response.usage else {},'request_id':response.id,
                            'reasoning_present': bool(getattr(response.choices[0].message, 'reasoning_content', None)),
                            'finish_reason':response.choices[0].finish_reason}
                except Exception as exc:
                    raise TransportError(exc, {'message':'Configured endpoint request failed; secret-bearing provider text omitted'}) from None

    def __call__(self, prompt, images):
        return self.request(prompt,images)

    def affordable(self,prompt,images,max_output_tokens=None):
        config={**self.config,'max_output_tokens':min(max_output_tokens or self.config['max_output_tokens'],self.config['max_output_tokens'])}
        spent=self.state.get('settled_cny',0)+self.state.get('unknown_reserved_cny',0)
        return not self.halted and spent+reservation(prompt,images,config)<self.state['budget_cny']

    def request(self,prompt,images,max_output_tokens=None):
        return self._request(prompt,images,max_output_tokens,lambda:self._send(prompt,images))

    @staticmethod
    def _content_parts(content):
        if not isinstance(content,list) or not content:
            raise ValueError('Multimodal content must be a nonempty list')
        texts=[];images=[]
        for part in content:
            if part.get('type')=='text' and isinstance(part.get('text'),str):
                texts.append(part['text'])
            elif part.get('type')=='image_url' and isinstance(part.get('image_url'),dict) and isinstance(part['image_url'].get('url'),str):
                images.append(part['image_url']['url'])
            else:raise ValueError('Unsupported multimodal content block')
        return '\n'.join(texts),images

    def _response_format(self, value):
        """Schema support must be declared before use; never probe or fall back."""
        if value is None:
            return None, ''
        if not isinstance(value, dict):
            raise ValueError('Invalid response_format')
        value = copy.deepcopy(value)
        if value == {'type': 'json_object'}:
            return value, ''
        if value.get('type') != 'json_schema':
            raise ValueError('Unsupported response_format')
        if not (self.config.get('structured_output') == 'json_schema'
                and self.config.get('supports_json_schema') is True):
            raise ValueError('JSON Schema support has not been explicitly configured')
        schema = value.get('json_schema')
        if not isinstance(schema, dict) or not isinstance(schema.get('name'), str) or not schema['name'].strip() \
                or not isinstance(schema.get('schema'), dict):
            raise ValueError('Invalid JSON Schema response_format')
        return value, '\nRESPONSE_FORMAT\n' + json.dumps(value, ensure_ascii=False, separators=(',', ':'))

    def affordable_content(self,content,max_output_tokens=None,*,response_format=None):
        prompt,images=self._content_parts(content)
        _,schema_text=self._response_format(response_format)
        return self.affordable(prompt+schema_text,images,max_output_tokens)

    def request_content(self,content,max_output_tokens=None,*,response_format=None):
        prompt,images=self._content_parts(content)
        response_format,schema_text=self._response_format(response_format)
        # Preserve block order for the cache prefix; log only a digest, never base64.
        return self._request(prompt,images,max_output_tokens,
                             lambda:self._send_content(content,response_format=response_format),
                             content_sha256=fingerprint(content),response_format=response_format,
                             reservation_text=prompt+schema_text)

    def _request(self,prompt,images,max_output_tokens,send,content_sha256=None,
                 response_format=None,reservation_text=None):
        with self.lock:
            self.request_limit=min(max_output_tokens or self.config['max_output_tokens'],self.config['max_output_tokens'])
            amount = reservation(reservation_text if reservation_text is not None else prompt,
                                 images,{**self.config,'max_output_tokens':self.request_limit})
            spent = self.state.get('settled_cny',0)+self.state.get('unknown_reserved_cny',0)
            if (self.halted or self.calls >= self.config.get('max_calls_per_run',100)
                or spent+amount >= self.state['budget_cny']):
                self.halted = True; raise BudgetExhausted()
            row = {'number':self.calls+1,'at':now(),'reserved_cny':amount,'status':'RESERVED',
                   'prompt_sha256':fingerprint(prompt),'image_count':len(images),'max_output_tokens':self.request_limit}
            if content_sha256 is not None:row['content_sha256']=content_sha256
            if response_format is not None:
                row['response_format_type']=response_format['type']
                row['response_format_sha256']=fingerprint(response_format)
                row['request_sha256']=fingerprint({'content_sha256':content_sha256,'response_format':response_format})
            self.dispatched=False
            self.state['attempts'].append(row); self.calls+=1
            try:
                self.save()
            except Exception as exc:
                # This new attempt provably never entered send. Historical
                # RESERVED rows without this marker are not retroactively freed.
                row.update(status='NOT_SENT', dispatch_status='NOT_DISPATCHED_RESERVATION_SAVE_FAILED',
                           persistence_error_type=type(exc).__name__)
                self._update_totals()
                self.halted=True
                raise
            try:
                raw = send()
                usage = raw['usage']; actual = cost(usage, self.prices)
            except Exception as exc:
                if self.dispatched and isinstance(exc, TransportError) and exc.status_code == 400:
                    # The endpoint refused the request outright (no usage returned); counted as unbilled
                    # per the user's decision. The run still stops; a retry is a new, deliberate run.
                    row.update(status='REJECTED_UNBILLED', http_status=400)
                else:
                    row['status'] = 'BILLING_UNKNOWN' if self.dispatched else 'NOT_SENT'
                self.halted = True; self.save(); raise
            row.update(status='SETTLED',usage=usage,cost_cny=actual,model=raw.get('model'),request_id=raw.get('request_id'))
            if actual > amount or raw.get('model') != self.model: self.halted = True
            try:
                self.save()
            except Exception as exc:
                # Usage is known. A disk fault cannot turn it into unknown
                # billing or count both the actual charge and its reservation.
                row['persistence_error_type']=type(exc).__name__
                self.halted=True
                raise
            return raw
