"""7VID: production."""
import copy, datetime as dt, functools, hashlib, json, os, re, shutil, subprocess, tempfile
from pathlib import Path
import fcntl
from contextlib import contextmanager

ROOT=Path(__file__).resolve().parents[3]  # motor: engine/

PROD=ROOT.parent/'production'  # dados do usuário: production/<canal>/ com brandings/ (identidade do canal) e episodes/<episódio>/


LAYOUT=('assets/audios','assets/images','assets/videos','caches','outputs')

UTC=dt.timezone.utc

def now(): return dt.datetime.now(UTC)

def reject_constant(s): raise ValueError('Número JSON inválido: '+s)

def read(p): return json.loads(p.read_text(encoding='utf8'),parse_constant=reject_constant)

def write(p,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf8',dir=p.parent,delete=False) as f:
        json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False)
        f.write('\n')
        tmp=f.name
    os.replace(tmp,p)

def digest(x): return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def filehash(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()

def engine_hash():
    root=ROOT/'scripts/python'
    return digest([(x.relative_to(root).as_posix(),filehash(x)) for x in sorted([root/'vid.py',* (root/'core').glob('*.py')])])

def config(n): return read(ROOT/'configs'/f'{n}.json')

def hz(): return config('rendering')['audio_hz']

CONTRACT=('production','brief','plan','operations','quote','assets','common')  # schemas do contrato em configs/: raiz, seções e tipos comuns
SCHEMAS=[ROOT/'configs'/f'{n}.json' for n in CONTRACT]

def schema(n='production'):
    require(n in CONTRACT,'Schema desconhecido: '+n)
    return read(ROOT/'configs'/f'{n}.json')

def schemas():
    # Registro das partes do contrato: os $ref entre arquivos (ex.: "brief.json") resolvem pelo nome do arquivo.
    from referencing import Registry
    from referencing.jsonschema import DRAFT202012
    return Registry().with_resources((f.name,DRAFT202012.create_resource(read(f))) for f in SCHEMAS)

def require(cond,msg):
    if not cond: raise ValueError(msg)

NAME=r'[a-z0-9][a-z0-9_-]{0,79}'  # canal ou episódio: letras minúsculas, números, - e _

def directory(id):
    """Pasta da produção pelo ID canal/episódio: production/<canal>/episodes/<episódio>/."""
    require(re.fullmatch(NAME+'/'+NAME,id),'ID da produção inválido: use canal/episódio (letras minúsculas, números, - e _)')
    channel,episode=id.split('/')
    p=PROD/channel/'episodes'/episode
    require(not any(x.is_symlink() for x in (PROD/channel,p.parent,p)),'Pasta da produção não pode ser link simbólico')
    return p

def channel_dir(p): return p.parent.parent  # production/<canal>/

def branding_dir(p): return channel_dir(p)/'brandings'  # branding.md (prompt base do canal), assets/ (mídia da marca) e bookends/

def bookends_dir(p): return branding_dir(p)/'bookends'  # abertura e encerramento opcionais do canal: intro.mp4 e outro.mp4

def watermark(p):
    """Marca d'água opcional do canal (brandings/assets/watermark.png, de preferência com transparência); None quando falta."""
    f=branding_dir(p)/'assets/watermark.png'
    if not f.exists() and not f.is_symlink(): return None
    require(f.is_file() and not f.is_symlink(),'Marca d\'água insegura: '+str(f))
    return f

def states(): return PROD.glob('*/episodes/*/state.json')  # todas as produções de todos os canais

CHANNEL_LAYOUT=('brandings/assets','brandings/bookends','episodes')  # mesma estrutura em todo canal

def create_channel(name):
    """Esqueleto padrão do canal em production/<canal>/; branding.md nasce vazio e precisa ser preenchido antes do init.
    Não apaga nem sobrescreve nada: em canal existente, só completa as pastas que faltam."""
    require(re.fullmatch(NAME,name),'Nome de canal inválido (letras minúsculas, números, - e _)')
    c=PROD/name
    require(not c.is_symlink() and all(not (c/x).is_symlink() for x in (*CHANNEL_LAYOUT,'brandings','brandings/branding.md')),
            'Pasta do canal não pode ser link simbólico')
    for x in CHANNEL_LAYOUT: (c/x).mkdir(parents=True,exist_ok=True)
    (c/'brandings/branding.md').touch(exist_ok=True)
    return c

def local(p,s):
    x=(p/s).resolve()
    require(x.is_relative_to(p.resolve()),f'Caminho fora da produção: {s}')
    return x

def ffbin(name):
    # Instalar dependências é responsabilidade de quem usa o 7VID; o motor só avisa quando falta.
    found=shutil.which(name)
    require(found,f'Dependência ausente: {name}. Instale o FFmpeg (com libass) e deixe-o no PATH para usar o 7VID.')
    return found

def execff(*args):
    subprocess.run([ffbin('ffmpeg'),'-hide_banner','-loglevel','error','-y','-filter_threads','1','-filter_complex_threads','1',
                    *map(str,args)],
                   check=True)

def probe(p): return json.loads(subprocess.check_output([ffbin('ffprobe'),'-v','error','-show_format','-show_streams','-of','json',str(p)]))

def duration(p): return float(probe(p)['format']['duration'])

def state(p): return read(p/'state.json')

def save(p,s): write(p/'state.json',s)

def defaults(node,data,path=''):
    # Preenche opcionais ausentes com o 'default' do schema e devolve o que foi aplicado.
    applied=[]
    for k,sub in node.get('properties',{}).items():
        if k not in data and 'default' in sub:
            data[k]=copy.deepcopy(sub['default'])
            applied.append(path+k) if not isinstance(sub['default'],dict) else None
        if isinstance(data.get(k),dict) and 'properties' in sub: applied+=defaults(sub,data[k],path+k+'.')
    return applied

PRESETS={'subtitles':'subtitles','thumbnail_style':'thumbnail'}  # campo do brief → grupo de configs/presets.json

def presets():
    """Modelos de legenda e capa (configs/presets.json), validados pelo próprio schema, que reaproveita as definições do brief."""
    import jsonschema
    data=config('presets')
    errors=list(jsonschema.Draft202012Validator(config('presets.schema'),registry=schemas()).iter_errors(data))
    require(not errors,'configs/presets.json inválido — '+'; '.join(e.message for e in errors[:3]))
    return data

def briefdefaults(b):
    # Modelo escolhido (o que o brief informa vence o modelo) + padrões do schema + regras combinadas do brief.
    applied=[]
    for field,group in PRESETS.items():
        name=(b.get(field) or {}).get('preset')
        if not name: continue
        models=presets()[group]
        require(name in models,f'Modelo desconhecido em {field}.preset: {name} (opções: {", ".join(models)})')
        for k,v in models[name]['style'].items():
            if k not in b[field]:
                b[field][k]=copy.deepcopy(v)
                applied.append(f'{field}.{k} (modelo {name})')
    applied+=defaults(schema('brief'),b)
    if b['voices']==[] and 'subtitles.enabled' in applied: b['subtitles']['enabled']=False  # sem fala e legenda não pedida
    sub=b['subtitles']
    require(not sub['enabled'] or sub['burn_in'] or sub['file'],
            'Legenda ligada sem destino: grave no vídeo (burn_in) e/ou exporte o arquivo (file), ou desligue (enabled false)')
    require(b['narration_text'] is None or b['voices']!=[],'Texto de narração exige fala: voices não pode ser []')
    return applied

def production(p):
    # Fonte única da produção: brief (requisitos), plan (plano), quote (cotação) e assets (catálogo). Execução fica em state.json.
    # Só o brief é obrigatório desde o início; plan, quote e assets entram conforme a produção avança.
    from .validation import validate
    require(all(not (p/x).is_symlink() for x in ('assets',*LAYOUT)),'Pasta de produção insegura (link simbólico)')
    require((p/'production.json').is_file(),'Produção não encontrada: '+p.name)
    d=read(p/'production.json')
    validate('production',d)
    d.setdefault('assets',copy.deepcopy(schema('assets')['default']))
    return d

@contextmanager
def production_lock(p):
    p.parent.mkdir(parents=True,exist_ok=True)
    with (p.parent/('.'+p.name+'.lock')).open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        try: yield
        finally: fcntl.flock(f,fcntl.LOCK_UN)


def edit_contract(p,change):
    """Aplica change ao production.json gravado e valida antes de gravar.

    Parte do texto em disco, não da cópia em memória: padrões do schema e parâmetros derivados nunca entram no contrato.
    """
    from .validation import validate
    d=read(p/'production.json')
    change(d)
    validate('production',d)
    write(p/'production.json',d)


USER_AGENT='7vid'  # downloads públicos (fontes, mídia adquirida): sem User-Agent o Wikimedia e o Pexels recusam (403)
FONT_NAME=r'[A-Za-z0-9][A-Za-z0-9 ]{0,63}'  # família do Google Fonts, como aparece no site (ex.: Bebas Neue)

@functools.lru_cache(maxsize=64)
def fetch(url):
    """Baixa uma URL pública (Google Fonts) sem identificar o usuário; cada URL uma vez por processo."""
    import urllib.request
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':USER_AGENT}),timeout=30) as r: return r.read()

def font_dir(p,family):
    """Pasta da família em caches/fonts/ da produção. Quando falta, baixa do Google Fonts os TTF estáticos (regular e bold,
    quando a família tem); sem navegador no User-Agent, a API css2 entrega TTF, que o libass lê pelo nome da família."""
    import urllib.error, urllib.parse
    require(re.fullmatch(FONT_NAME,family),'Nome de fonte inválido: '+family)
    d=p/'caches/fonts'/family.lower().replace(' ','-')
    require(not any(x.is_symlink() for x in (p/'caches',d.parent,d)),'Pasta de fontes insegura')
    if list(d.glob('*.ttf')): return d
    base='https://fonts.googleapis.com/css2?family='+urllib.parse.quote_plus(family)
    css=None
    for url in (base+':wght@400;700',base):  # família sem 400 ou 700 recusa a lista de pesos
        try: css=fetch(url).decode(); break
        except urllib.error.HTTPError: continue
        except urllib.error.URLError as e: raise ValueError(f'Sem acesso ao Google Fonts para baixar {family}: {e.reason}')
    require(css,f'Fonte {family} não encontrada no Google Fonts')
    faces={}
    for block in css.split('@font-face')[1:]:
        style,weight,url=(re.search(x,block) for x in (r'font-style:\s*(\w+)',r'font-weight:\s*(\d+)',r"url\((https://fonts\.gstatic\.com/[^)]+\.ttf)\)"))
        if style and weight and url and style[1]=='normal': faces[weight[1]]=url[1]
    require(faces,f'Fonte {family} sem arquivo TTF no Google Fonts')
    tmp=d.with_name(d.name+'.part')
    shutil.rmtree(tmp,ignore_errors=True)
    tmp.mkdir(parents=True)
    for weight,url in faces.items():
        data=fetch(url)
        require(data[:4] in (b'\x00\x01\x00\x00',b'true',b'OTTO'),f'Arquivo de fonte inválido: {family} {weight}')
        (tmp/f'{weight}.ttf').write_bytes(data)
    shutil.rmtree(d,ignore_errors=True)
    os.replace(tmp,d)
    return d
