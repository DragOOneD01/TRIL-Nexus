"""Loopback-only Ollama generation client. Used only by the offline runner."""

from hashlib import sha256
import json
from pathlib import Path
import time
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener


DEFAULT_MODEL = 'qwen3.5:4b-q4_K_M'
ALLOWED_MODELS = frozenset(('qwen3.5:4b', DEFAULT_MODEL.casefold()))
URL = 'http://127.0.0.1:11434'
OPTIONS = dict(num_ctx=4096, temperature=.3, num_predict=420)
FORMAT = dict(type='object', additionalProperties=False, required=['context', 'utterance'],
              properties=dict(context=dict(type='array', maxItems=3, items=dict(type='string', maxLength=320)),
                              utterance=dict(type='string', minLength=4, maxLength=420)))
PROMPT_VERSION = 1
SYSTEM = """You provide English realizations for a separate linguistic experiment.
Use only the supplied synthetic background and communicative intent.
Produce a natural English utterance without announcing the task or giving the requested answer.
Keep every asserted quantity, entity identity, action, direction, polarity and time reference.
Preserve the exact spelling of the synthetic identifiers. Do not copy operation labels.
Write explicit quantities as digits to preserve their native copy targets.
When context is requested, emit one or two short preceding English turns that ground the reference.
For an ambiguous objective the preceding turns must leave both owners plausible.
When context is not requested, emit an empty context array. For action and quantity tasks,
the final utterance should state the specified event or premise. A directed edge represents
a one-way direct route. negated_init denies the stated amount; it does not assert zero.
An attribute_query asks for the stated property. @identity asserts a category membership.
Return only JSON with context (an array of strings) and utterance (a string)."""


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, message, headers, new_url):
        return None


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def fingerprint(value):
    return sha256(encode(value).encode('utf-8')).hexdigest()


def write(path, value):
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(encode(value) + '\n')


class Ollama:
    def __init__(self, timeout, model=DEFAULT_MODEL):
        if model.casefold() not in ALLOWED_MODELS:
            raise ValueError(f'Unsupported Qwen 3.5 4B teacher tag: {model}')
        self.timeout = timeout
        self.requested_model = model
        self.http = build_opener(ProxyHandler({}), NoRedirect())
        self.calls = 0
        self.model = None
        self.model_tag = None
        self.configure = {}

    def request(self, path, body=None):
        data = None if body is None else encode(body).encode('utf-8')
        request = Request(URL + path, data=data, headers={'Content-Type': 'application/json'})
        try:
            with self.http.open(request, timeout=self.timeout) as response:
                data = response.read(4 * 1024 * 1024 + 1)
                if len(data) > 4 * 1024 * 1024:
                    raise ValueError(f'Unexpected response size from Ollama {path}')
                result = json.loads(data)
        except HTTPError as exc:
            raise RuntimeError(f'Ollama {path} HTTP {exc.code}: {exc.read(2048).decode(errors="replace")}') from exc
        except URLError as exc:
            raise RuntimeError(f'Cannot reach local Ollama at {URL}: {exc.reason}') from exc
        if not isinstance(result, dict) or result.get('error'):
            raise ValueError(f'Unexpected Ollama {path} response')
        return result

    def preflight(self):
        version = self.request('/api/version')
        installed = self.request('/api/tags').get('models', [])
        matches = [r for r in installed if (r.get('name') or r.get('model') or '').casefold()
                   == self.requested_model.casefold()]
        if len(matches) != 1 or not matches[0].get('digest'):
            available = ', '.join(r.get('name') or r.get('model') or '?' for r in installed)
            raise ValueError(f'Expected one installed local tag {self.requested_model} with a digest. '
                             f'Available: {available}')
        self.model = matches[0]
        self.model_tag = self.model.get('name') or self.model['model']
        meta = self.request('/api/show', {'model': self.model_tag})
        if any(model.get(field) for model in (self.model, meta) for field in ('remote_model', 'remote_host')):
            raise ValueError('Cloud-backed teacher tags are outside this experiment')
        if not meta.get('model_info') or 'completion' not in meta.get('capabilities', ['completion']):
            raise ValueError('The installed tag does not advertise local completion support')
        enabled = meta.get('thinking')
        enabled = enabled if isinstance(enabled, dict) else {}
        self.configure = {'think': False} if False in enabled.get('values', []) or (
            not enabled and 'thinking' in meta.get('capabilities', [])) else {}
        return dict(version=version, model=self.model, model_tag=self.model_tag, requested_tag=self.requested_model,
                    capabilities=meta.get('capabilities'),
                    thinking=enabled, requested_options=dict(OPTIONS, **self.configure),
                    context_advertised={key: value for key, value in meta['model_info'].items()
                                        if key.endswith('.context_length')})

    def resident(self):
        return self.request('/api/ps').get('models', [])

    def is_resident(self, rows):
        return any((row.get('name') or row.get('model') or '').casefold() == self.model_tag.casefold()
                   or row.get('digest') == self.model['digest'] for row in rows)

    def unload(self):
        self.request('/api/generate', {'model': self.model_tag, 'keep_alive': 0, 'stream': False})
        remaining = self.resident()
        if self.is_resident(remaining):
            raise RuntimeError('The teacher is still resident after the unload request')
        return remaining

    def generate(self, world, cache):
        fields = {k: v for k, v in world.items() if k != 'contrasts'}
        payload = dict(model=self.model_tag, system=SYSTEM, prompt=encode(fields), format=FORMAT,
                       options=OPTIONS, keep_alive='2m', stream=False, **self.configure)
        key = fingerprint(dict(model=self.model['digest'], protocol=PROMPT_VERSION, request=payload))
        path = cache / f'{key}.json'
        if path.is_file():
            saved = json.loads(path.read_bytes())
            if saved['key'] != key or saved['response_hash'] != fingerprint(saved['response']):
                raise ValueError(f'Teacher cache integrity mismatch: {path}')
            return dict(saved, cached=True)
        started = time.monotonic()
        self.calls += 1
        reply = self.request('/api/generate', payload)
        record = dict(key=key, response=reply.get('response'), response_hash=fingerprint(reply.get('response')),
                      model_digest=self.model['digest'], finished=reply.get('done') is True,
                      finish_reason=reply.get('done_reason'), seconds=round(time.monotonic() - started, 3),
                      generation_tokens=reply.get('eval_count'), generation_ns=reply.get('eval_duration'),
                      prompt_tokens=reply.get('prompt_eval_count'), thinking_output=bool(reply.get('thinking')))
        write(path, record)
        return dict(record, cached=False)
