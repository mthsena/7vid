"""7VID: assets."""
import copy, os, re, shutil, urllib.request
from pathlib import Path

def used(b,a):
    # Todo arquivo que a produção usa, por papel.
    x=set(f for r in a['visual_bible'] for f in r['references'])|{r['path'] for r in b['references']}
    for s in a['scenes']:
        x.update(v['path'] for v in s['visuals'])
        x.update(v['still'] for v in s['visuals'] if v.get('still'))
    x.update(t['path'] for t in a.get('soundtrack',[]))
    if a['thumbnail']: x.add(a['thumbnail']['path'])
    return x

KINDS={'images':({'.png','.jpg','.jpeg','.webp'},5e7),'audios':({'.mp3','.wav','.m4a'},1e8),'videos':({'.mp4','.webm','.mov'},1e9)}

MEDIA_KIND = {'voice':'audios','music':'audios','sfx':'audios','image':'images','reference':'images','thumbnail':'images','video':'videos'}

LICENSES = {'client':'Fornecido pelo cliente para esta produção','local':'Produzido localmente para esta produção'}  # padrão de import


def clear_cache(p):
    from .production import require
    path = p/'caches'
    require(not path.is_symlink(), 'Pasta caches insegura')
    if path.exists():
        shutil.rmtree(path)


def validate_license(b, asset):
    from .production import require
    require('all' in asset['permitted_uses'] or b['purpose'] in asset['permitted_uses'], 'Licença não permite a finalidade')


def media_streams(info, kind):
    from .production import require
    videos = [s for s in info['streams'] if s['codec_type']=='video' and not s.get('disposition',{}).get('attached_pic')]
    audios = [s for s in info['streams'] if s['codec_type']=='audio']
    image_codecs = ('png','mjpeg','webp')
    require((kind=='images' and len(videos)==1 and not audios and videos[0]['codec_name'] in image_codecs)
            or (kind=='videos' and bool(videos) and videos[0]['codec_name'] not in image_codecs)
            or (kind=='audios' and bool(audios) and not videos),
            'Conteúdo de mídia inválido: '+kind)
    return videos, audios


def admit(p,rel,copy_into):
    # Traz um arquivo para assets/ com segurança: nome descritivo, sem sobrescrever, limite de tamanho e conteúdo conferido pelo ffprobe.
    # copy_into(part,limit) grava o conteúdo em part e devolve o número de bytes.
    from .production import filehash, local, probe, require
    m=re.fullmatch(r'assets/(audios|images|videos)/[a-z0-9][a-z0-9_-]*(\.[a-z0-9]+)',rel or '')
    require(m,'Caminho deve ser assets/<audios|images|videos>/<nome_descritivo>.<ext>')
    kind,ext=m.groups()
    exts,limit=KINDS[kind]
    require(ext in exts,f'Extensão {ext} não aceita em {kind}')
    dst=local(p,rel)
    require(not dst.exists(),'Arquivo já existe; use outro nome')
    dst.parent.mkdir(parents=True,exist_ok=True)
    part=dst.with_name(dst.name+'.part')
    try:
        n=copy_into(part,limit)
        info=probe(part)
        videos,_=media_streams(info,kind)
        os.replace(part,dst)
    finally:
        if part.exists(): part.unlink()
    out={'path':rel,'bytes':n,'sha256':filehash(dst)}
    if videos: out['size']=f"{videos[0]['width']}x{videos[0]['height']}"
    if kind!='images': out['duration_s']=round(float(info['format']['duration']),3)
    return out

class HTTPSOnly(urllib.request.HTTPRedirectHandler):
    # Redirecionamento só para HTTPS: o download nunca cai para HTTP no meio do caminho.
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        from .production import require
        require(newurl.startswith('https://'),'Redirecionamento para endereço não HTTPS recusado')
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def opener():
    from .production import USER_AGENT
    o=urllib.request.build_opener(HTTPSOnly)
    o.addheaders=[('User-Agent',USER_AGENT)]
    return o

def fetch(p,url,rel):
    # Arquivo gerado (media[].url do resultado no ElevenCreative) ou adquirido: só HTTPS.
    from .production import require
    require((url or '').startswith('https://'),'Somente URLs HTTPS')
    def download(part,limit):
        n=0
        with opener().open(url,timeout=120) as r, part.open('wb') as f:
            for chunk in iter(lambda:r.read(1<<20),b''):
                n+=len(chunk)
                require(n<=limit,'Arquivo acima do limite de tamanho')
                f.write(chunk)
        return n
    return admit(p,rel,download)

def importfile(p,file,rel):
    # Arquivo local do usuário (ex.: imagem de referência): cópia com as mesmas proteções do fetch.
    from .production import require
    src=Path(file or '').expanduser()
    require(src.is_file() and not src.is_symlink(),f'Arquivo local não encontrado: {file}')
    def copyfile(part,limit):
        n=src.stat().st_size
        require(n<=limit,'Arquivo acima do limite de tamanho')
        shutil.copyfile(src,part)
        return n
    return admit(p,rel,copyfile)

def checkassets(p,cat):
    # Catálogo coerente: arquivo existe na pasta da sua seção, caminho único, geração de IA aponta para operação do plano.
    from .production import config, filehash, local, require, state
    st=state(p) if (p/'state.json').exists() else {}
    ledger=st.get('operations',{})
    seen=set()
    generated={r['operation']['target']:r for r in ledger.values() if r.get('operation',{}).get('target')}
    generated_hashes={r['artifact']['sha256'] for r in generated.values() if r.get('artifact',{}).get('sha256')}
    for kind,items in cat.items():
        for e in items:
            require(e['path'].startswith(f'assets/{kind}/'),'Asset na seção errada: '+e['path'])
            require(e['path'] not in seen,'Asset repetido: '+e['path'])
            seen.add(e['path'])
            require(local(p,e['path']).is_file() and not (p/e['path']).is_symlink(),'Arquivo catalogado não existe ou é link: '+e['path'])
            require(e.get('sha256') and filehash(local(p,e['path']))==e['sha256'],'sha256 obrigatório ou divergente: '+e['path'])
            admission=st.get('imports',{}).get(e['path'])
            if admission:
                require(admission['source']==e['source'] and admission['sha256']==e['sha256'],
                        'Catálogo diverge da origem registrada na admissão')
            receipt=st.get('acquisition_receipts',{}).get(e['path'])
            if receipt:
                require(e['source']=='acquired' and all(e.get(k)==v for k,v in receipt['contract'].items()),
                        'Aquisição difere do registro de admissão')
            if e['source']!='ai':
                require(not any(k in e for k in ('provider','model','operation','generation_id','generated_at')),
                        'Metadados de IA em origem não IA')
            if e['source']!='acquired': require(not e.get('cost_brl',0),'Custo de aquisição exige origem acquired')
            if e['path'] in generated or e['sha256'] in generated_hashes:
                require(e['source']=='ai','Origem de IA não pode ser reclassificada')
            if e['source']=='ai':
                rec=ledger.get(e['operation'],{})
                op=rec.get('operation')
                require(op and rec.get('status')=='settled','Asset de IA sem operação reconciliada: '+e['path'])
                require(e['provider']==config('models')['provider'] and e['model']==op['model'],
                        'Provedor/modelo do asset divergente: '+e['path'])
                if 'target' in op: require(e['path']==op['target'],'Destino da operação divergente')
                require(kind==MEDIA_KIND.get(op['kind']),'Tipo de mídia divergente')
                if rec.get('status')=='settled':
                    require(e['generation_id']==rec['remote_id'],'ID remoto divergente')
                    require(rec.get('artifact',{}).get('path')==e['path'] and rec['artifact'].get('sha256')==e['sha256'],
                            'Arquivo não vinculado à operação por fetch')
    return seen

def requireassets(p,cat,paths):
    from .production import require
    known=checkassets(p,cat)
    missing=sorted(x for x in paths if x not in known)
    require(not missing,'Arquivos sem entrada no catálogo: '+', '.join(missing))

def cleanup_assets(p,d,b,a,final=False):
    from .production import edit_contract, filehash, local, save, state
    keep=set() if final else used(b,a)
    st=state(p)
    admissions=st.get('imports',{})
    removed=[e for entries in d['assets'].values() for e in entries
             if e['path'] not in keep and e['source']!='client' and admissions.get(e['path'],{}).get('source')!='client']
    gone={e['path'] for e in removed}
    catalogued={e['path'] for entries in d['assets'].values() for e in entries}-gone
    orphans=[]
    for kind in KINDS:
        for f in (p/'assets'/kind).glob('*'):
            rel=f.relative_to(p).as_posix()
            if f.is_file() and not f.is_symlink() and rel not in catalogued and rel not in gone:
                if (f.suffix=='.part'
                        or (rel not in keep
                            and admissions.get(rel,{}).get('source') in ('ai','acquired','local')
                            and admissions[rel].get('sha256')==filehash(f))
                        or (rel not in keep
                            and any(x.get('artifact',{}).get('path')==rel and x['artifact'].get('sha256')==filehash(f)
                                    for x in st.get('operations',{}).values()))):
                    f.unlink()
                else: orphans.append(rel)
    st=state(p)
    st['orphan_assets']=orphans
    save(p,st)
    if removed:
        def drop(raw):
            for entries in raw['assets'].values(): entries[:]=[e for e in entries if e['path'] not in gone]
        edit_contract(p,drop)
        st=state(p)
        st.setdefault('removed_assets',[]).extend(removed)
        save(p,st)
        for e in removed: local(p,e['path']).unlink(missing_ok=True)


def speech_words(raw):
    """Tempos da fala como o ElevenCreative devolve (media[].words): mantém só as palavras, com texto, início e fim."""
    from .production import require
    require(isinstance(raw,list),'--words deve ser a lista media[].words do resultado')
    words=[]
    for w in raw:
        require(isinstance(w,dict),'Item inválido em --words')
        if w.get('type','word')!='word': continue  # espaços e eventos sonoros não são palavras
        text,start,end=w.get('text'),w.get('start'),w.get('end')
        require(isinstance(text,str) and text.strip()
                and all(isinstance(x,(int,float)) and not isinstance(x,bool) for x in (start,end)) and 0<=start<end,
                'Palavra com texto ou tempos inválidos em --words')
        words.append({'text':text.strip(),'start':start,'end':end})
    require(words,'--words sem palavras')
    return words

def catalog_entry(d,source,rec=None,acquisition=None,license=None,speech_id=None,words=None):
    """Ficha de catálogo do arquivo a admitir, com o que o plano e o registro da operação já sabem.

    Os dados do arquivo (bytes, sha256, size, duration_s) entram depois da admissão.
    """
    from .production import config, require
    entry={'source':source}
    if source=='ai':
        op=rec['operation']
        provider=config('models')['provider']
        entry.update(license=f'Gerado via {provider}; uso conforme os termos da conta',provider=provider,model=op['model'],
                     operation=op['id'],generation_id=rec['remote_id'],generated_at=rec.get('settled_at',rec['at']))
        speech_id=op['parameters'].get('speech_id')
    elif source=='acquired':
        entry.update({k:v for k,v in acquisition.items() if k!='path'})
    else:
        entry['license']=license or LICENSES[source]
    if speech_id:
        speech=[n for sc in d.get('plan',{}).get('scenes',[]) for n in sc['narration'] if n['id']==speech_id]
        require(speech,f'Fala {speech_id} não está no roteiro')
        entry['voice']=speech[0]['voice']
        if source!='ai': entry['speech_text']=speech[0]['text']
    if words is not None: entry['words']=speech_words(words)
    return entry

def catalog(p,entry):
    """Acrescenta a ficha ao catálogo de production.json."""
    from .production import edit_contract, schema
    kind=entry['path'].split('/')[1]
    edit_contract(p,lambda d:d.setdefault('assets',copy.deepcopy(schema('assets')['default']))[kind].append(entry))
