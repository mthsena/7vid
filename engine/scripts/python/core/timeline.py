"""7VID: timeline."""
import copy, unicodedata

def framecount(t):
    from .production import config
    return round(t*config('rendering')['fps'])

def scene_duration(s):
    from .production import config
    return sum(framecount(v['duration']) for v in s['visuals'])/config('rendering')['fps']

PAUSE=.6  # silêncio que encerra um bloco de legenda; abaixo dele o bloco fica na tela até o seguinte

def caption_bounds(c): return c['words'][0]['start'],c['words'][-1]['end']

def caption_spans(captions):
    """Intervalo exibido de cada bloco: da primeira à última palavra; numa pausa curta, até o bloco seguinte (sem piscar)."""
    spans=[]
    for i,c in enumerate(captions):
        start,end=caption_bounds(c)
        if i+1<len(captions) and captions[i+1]['words'][0]['start']-end<=PAUSE: end=max(end,captions[i+1]['words'][0]['start'])
        spans.append((start,end))
    return spans

def timeline(a):
    from .production import config
    fps=config('rendering')['fps']
    offset=0
    result=[]
    for i,s in enumerate(a['scenes']):
        if i: offset-=framecount(s['transition']['duration'])
        result.append((s,offset/fps))
        offset+=sum(framecount(v['duration']) for v in s['visuals'])
    return result,offset/fps

def bookends(p):
    """Abertura e encerramento do canal (production/<canal>/brandings/bookends/intro.mp4 e outro.mp4): [(nome, arquivo, segundos)], só os presentes.

    A duração é a da imagem, cortada para baixo em quadros inteiros."""
    from .production import bookends_dir, config, probe, require
    fps=config('rendering')['fps']
    found=[]
    for name in ('intro','outro'):
        f=bookends_dir(p)/f'{name}.mp4'
        if not f.exists() and not f.is_symlink(): continue
        require(f.is_file() and not f.is_symlink(),'Vinheta insegura: '+f.name)
        info=probe(f)
        v=next((x for x in info['streams'] if x['codec_type']=='video'),None)
        require(v,'Vinheta sem imagem: '+f.name)
        n=int(float(v.get('duration',info['format']['duration']))*fps+1e-6)
        require(n>0,'Vinheta vazia: '+f.name)
        found.append((name,f,n/fps))
    return found

def bookend_seconds(p,name): return next((t for n,_,t in bookends(p) if n==name),0)

def final_length(p,a):
    """Duração do arquivo final: timeline das cenas mais abertura e encerramento."""
    return timeline(a)[1]+sum(t for _,_,t in bookends(p))

def normalize_timing(a):
    from .production import config
    a=copy.deepcopy(a)
    fps=config('rendering')['fps']
    for s in a['scenes']:
        for v in s['visuals']: v['duration']=framecount(v['duration'])/fps
        s['transition']['duration']=framecount(s['transition']['duration'])/fps
    return a

def audio_graph(p,a,total,post=''):
    # A única timeline de áudio, com silêncio base e precisão em amostras (sem recodificações por cena); post entra depois do
    # limitador (medição e normalização de loudness).
    from .production import duration, hz, local
    args=['-f','lavfi','-t',str(total),'-i',f'anullsrc=r={hz()}:cl=stereo']
    labels=['[a0]']
    filters=[f'[1:a]atrim=end_sample={round(total*hz())},asetpts=PTS-STARTPTS[a0]']
    for i,tr in enumerate(a.get('soundtrack',[]),2):
        if tr.get('loop'): args+=['-stream_loop','-1']
        args+=['-i',str(local(p,tr['path']))]
        d=tr.get('end',total)-tr['start']
        ss=tr.get('source_start',0)
        f=(f'[{i}:a]aformat=sample_rates={hz()}:channel_layouts=stereo,atrim=start={ss}:duration={d},asetpts=PTS-STARTPTS,'
           f'volume={tr["volume"]}')
        if tr.get('fade_in'): f+=f',afade=t=in:d={tr["fade_in"]}'
        if tr.get('fade_out'):
            effective=d if tr.get('loop') else min(d,duration(local(p,tr['path']))-ss)
            f+=f',afade=t=out:st={max(0,effective-tr["fade_out"])}:d={tr["fade_out"]}'
        filters.append(f+f',adelay={round(tr["start"]*hz())}S:all=1[s{i}]')
        labels.append(f'[s{i}]')
    filters.append(''.join(labels)+f'amix=inputs={len(labels)}:duration=first:normalize=0,alimiter=limit=0.95:latency=1{post},apad,'
                   f'atrim=end_sample={round(total*hz())}[a]')
    return args,';'.join(filters)

def normalized_text(text):
    return "".join(c for c in unicodedata.normalize("NFKC",text).casefold() if c.isalnum())

# Artigos e preposições (com contrações) por idioma do brief: sem pontuação depois, não fecham bloco nem linha de legenda.
WEAK_ENDINGS={
    'pt-BR':{'o', 'a', 'os', 'as', 'um', 'uma', 'uns', 'umas', 'de', 'do', 'da', 'dos', 'das', 'dum', 'duma', 'em', 'no', 'na', 'nos', 'nas', 'num', 'numa', 'nuns', 'numas', 'por', 'pelo', 'pela', 'pelos', 'pelas', 'para', 'pra', 'pro', 'pras', 'pros', 'ao', 'aos', 'à', 'às', 'com', 'sem', 'sob', 'sobre', 'entre', 'desde', 'contra', 'perante', 'após', 'ante'},
    'en-US':{'a', 'an', 'the', 'of', 'to', 'for', 'with', 'from', 'by', 'into', 'onto', 'upon', 'at', 'via', 'per', 'toward', 'towards', 'between'},
    'es-ES':{'el', 'la', 'los', 'las', 'un', 'una', 'unos', 'unas', 'lo', 'de', 'del', 'a', 'al', 'en', 'con', 'por', 'para', 'sin', 'sobre', 'entre', 'hasta', 'desde', 'hacia', 'según', 'tras', 'contra', 'ante', 'bajo', 'mediante'},
}

def weak_ending(w,b):
    """Artigo ou preposição sem pontuação depois: a palavra passa para o bloco ou a linha seguinte."""
    return w['text'][-1:].isalnum() and normalized_text(w['text']) in WEAK_ENDINGS[b['language']]

def display_words(words,display):
    """Palavras com tempos, com cada trecho falado de display (da fala no roteiro) trocado pelo texto exibido.

    O texto exibido ocupa do início da primeira ao fim da última palavra substituída e herda a pontuação final dela."""
    keys=sorted((([normalized_text(x) for x in spoken.split()],shown) for spoken,shown in (display or {}).items()),
                key=lambda k:-len(k[0]))  # trecho mais longo primeiro
    out,i=[],0
    while i<len(words):
        for spoken,shown in keys:
            n=len(spoken)
            if [normalized_text(w['text']) for w in words[i:i+n]]==spoken:
                last=words[i+n-1]['text']
                k=len(last)
                while k and not last[k-1].isalnum(): k-=1
                out.append({**words[i],'text':shown+last[k:],'end':words[i+n-1]['end']})
                i+=n
                break
        else:
            out.append(words[i])
            i+=1
    return out

def validate_words(e,length):
    from .production import require
    words=e.get('words',[])
    require(words,'Tempos originais da fala ausentes ou incompletos')
    last=0
    for word in words:
        require(last<=word['start']<word['end']<=length+.002,'Tempos originais inválidos')
        require(word['text'].strip() and '\n' not in word['text'],'Palavra inválida')
        last=word['end']
    return words

LOOK=('size','font','bold','uppercase','max_words','animation','box','highlight_style','outline','shadow')  # aparência da legenda

def caption_style(b):
    """Aparência efetiva da legenda: a do brief. Arquivo SRT/VTT não tem aparência: segmenta com os padrões do schema."""
    from .production import schema
    sub=dict(b['subtitles'])
    if not styled_captions(b):
        props=schema('brief')['properties']['subtitles']['properties']
        sub.update({k:props[k]['default'] for k in LOOK})
    return sub

def caption_limit(b):
    # Limite conservador de caracteres por linha, menor nos modelos ampliados; a revisão visual continua obrigatória.
    st=caption_style(b)
    base={'small':38,'medium':32,'large':24,'xlarge':19} if b['aspect_ratio'] in ('9:16','1:1') else {'small':48,'medium':42,'large':32,'xlarge':26}
    return base[st['size']]

def caption_lines(words,b):
    # Linhas pelo limite de caracteres; artigo ou preposição no fim de uma linha desce para a seguinte quando cabe.
    from .production import require
    lines=[[]]
    count=0
    limit=caption_limit(b)
    for i,w in enumerate(words):
        n=len(w['text'])
        require(n<=limit,'Palavra maior que o limite de legenda; reduza o tamanho ou revise a segmentação')
        if lines[-1] and count+1+n>limit:
            cut=len(lines[-1])
            while cut>1 and weak_ending(words[lines[-1][cut-1]],b): cut-=1
            carry=lines[-1][cut:]
            if sum(len(words[j]['text'])+1 for j in carry)+n>limit: carry=[]
            lines[-1]=lines[-1][:len(lines[-1])-len(carry)]
            lines.append(carry)
            count=sum(len(words[j]['text'])+1 for j in carry)-1 if carry else 0
        lines[-1].append(i)
        count+=n+(1 if count else 0)
    return lines

def speech_words(p,tr,e,n):
    """Palavras de uma faixa de fala na timeline final, como a legenda mostra (display da fala aplicado)."""
    from .production import duration, local
    words=[{**w,'start':round(w['start']+tr['start'],6),'end':round(w['end']+tr['start'],6)}
           for w in validate_words(e,duration(local(p,tr['path'])))]
    return display_words(words,n.get('display'))

def sync_captions(p,b,a,cat):
    from .production import require
    if not b['subtitles']['enabled']: return []
    assets={e['path']:e for e in cat['audios']}
    speech={n['id']:n for sc in a['scenes'] for n in sc['narration']}
    most=caption_style(b)['max_words']
    result=[]
    for tr in sorted(a.get('soundtrack',[]),key=lambda x:x['start']):
        if tr['role'] not in ('narration','dialogue'): continue
        e=assets.get(tr['path'])
        require(e and tr['speech_id'] in speech,'Áudio sem catálogo')
        runs=[]
        for w in speech_words(p,tr,e,speech[tr['speech_id']]):
            x={**w,'highlight':False}
            if runs and x['start']-runs[-1][-1]['end']<=PAUSE: runs[-1].append(x)
            else: runs.append([x])
        for part in (c for run in runs for c in segment(run,most,b)):
            block=[]
            for x in part:
                if block and (len(caption_lines(block+[x],b))>2 or x['end']-block[0]['start']>5):
                    cut=len(block)
                    while cut>1 and weak_ending(block[cut-1],b): cut-=1
                    result.append({'speech_id':tr['speech_id'],'words':block[:cut]})
                    block=block[cut:]
                block.append(x)
            result.append({'speech_id':tr['speech_id'],'words':block})
    return result

WEAK=10  # custo de um bloco terminar em artigo ou preposição: vale mais que um bloco a mais

def segment(run,most,b):
    """Trecho de fala sem pausa longa em blocos de até most palavras (programação dinâmica).

    Custo: (most − tamanho)² por bloco, o que equilibra os tamanhos (10 palavras em 3+3+2+2, não 3+3+3+1), mais WEAK quando o
    bloco termina em artigo ou preposição antes do fim do trecho; no empate, blocos maiores primeiro."""
    if not most: return [run]
    n=len(run)
    best=[(0,())]+[None]*n
    for j in range(1,n+1):
        best[j]=min((best[i][0]+(most-(j-i))**2+(WEAK if j<n and weak_ending(run[j-1],b) else 0),best[i][1]+(-j,))
                    for i in range(max(0,j-most),j))
    cuts=[0]+[-x for x in best[n][1]]
    return [run[x:y] for x,y in zip(cuts,cuts[1:])]

def validate_source(b,tr,e):
    from .production import require
    role=tr['role']
    source=e['source']
    if role in ('music','ambience','sfx'):
        mode=b['music_source' if role=='music' else 'sfx_source']
        require(mode!='none','Áudio desativado no brief: '+role)
        require(mode!='paid' or source=='ai','Fonte paid exige recurso gerado por IA')
        require(mode!='free' or (source!='ai' and e.get('cost_brl',0)==0),'Fonte free exige recurso gratuito sem IA')
    if source=='acquired':
        from .assets import validate_license
        validate_license(b,e)

def styled_captions(b):
    return b['subtitles']['enabled'] and (b['subtitles']['burn_in'] or b['formats']['subtitle']=='ass')

def needs_highlight_review(b):
    # Revisão semântica registrada: legenda com estilo visual, destaque ligado e modelo que não segue a palavra falada.
    return styled_captions(b) and b['subtitles']['highlight']!='none' and caption_style(b)['animation']!='karaoke'

def highlight_signature(b,a):
    from .production import digest
    return digest({'mode':b['subtitles']['highlight'],'captions':a['captions']})

def validate_audio(p,b,a,cat):
    from .production import duration, local, require, state
    assets={e['path']:e for e in cat['audios']}
    speech={n['id']:(sc,n,offset) for sc,offset in timeline(a)[0] for n in sc['narration']}
    found={}
    total=timeline(a)[1]
    for tr in a.get('soundtrack',[]):
        e=assets.get(tr['path'])
        require(e,'Áudio não catalogado')
        role=tr['role']
        source=e['source']
        if role in ('music','ambience','sfx'):
            validate_source(b,tr,e)
            if source=='ai':
                require(state(p)['operations'][e['operation']]['operation']['kind']==('music' if role=='music' else 'sfx'),
                        'Capacidade do áudio não corresponde ao papel')
            length=duration(local(p,tr['path']))
            require(0<=tr.get('source_start',0)<length,'Início de origem fora do áudio')
            effective=(min(tr.get('end',total)-tr['start'],length-tr.get('source_start',0)) if not tr.get('loop')
                       else tr.get('end',total)-tr['start'])
            require(tr.get('fade_in',0)+tr.get('fade_out',0)<=effective+.001,'Fades excedem duração da faixa')
        else:
            sid=tr['speech_id']
            require(sid in speech and sid not in found,'Fala desconhecida ou duplicada')
            sc,n,offset=speech[sid]
            require(tr['scene_id']==sc['id'] and e.get('voice')==n['voice'],'Cena/voz da fala divergente')
            require(not tr.get('source_start',0)
                    and tr.get('end',total)>=tr['start']+duration(local(p,tr['path']))-.001
                    and not tr.get('loop')
                    and tr['volume']>0
                    and not tr.get('fade_in')
                    and not tr.get('fade_out'),
                    'Fala não pode repetir, ficar muda ou sofrer fades')
            length=duration(local(p,tr['path']))
            require(offset-0.001<=tr['start'] and tr['start']+length<=min(total,offset+scene_duration(sc))+.001,
                    'Fala cortada ou fora da cena')
            found[sid]=(tr,e)
            original=validate_words(e,length)
            require(normalized_text(n['text'])==normalized_text(' '.join(w['text'] for w in original)),
                    'Texto dos tempos difere da fala aprovada')
            require(e['source']=='ai' or e.get('speech_text')==n['text'],'Áudio externo sem declaração do texto aprovado')
            if e['source']=='ai':
                op=state(p)['operations'][e['operation']]['operation']
                require(op['kind']=='voice'
                        and op['parameters']['speech_id']==sid
                        and op['parameters']['voice_id']==n['voice']
                        and op['parameters']['text']==n['text']
                        and op['parameters']['locale']==b['language'],
                        'Síntese divergente da fala aprovada')
    require(set(found)==set(speech),'Narração sem áudio correspondente')
    intervals=sorted((tr['start'],tr['start']+duration(local(p,tr['path']))) for tr,e in found.values())
    require(all(x[1]<=y[0]+.001 for x,y in zip(intervals,intervals[1:])),'Falas sobrepostas')
    if b['subtitles']['enabled'] and speech:
        for sid,(tr,e) in found.items():
            shown=speech_words(p,tr,e,speech[sid][1])
            captions=[w for c in a['captions'] if c.get('speech_id')==sid for w in c['words']]
            require(shown and len(shown)==len(captions),'Tempos originais da fala ausentes ou incompletos')
            for x,y in zip(shown,captions):
                require(x['text']==y['text'] and abs(x['start']-y['start'])<.002 and abs(x['end']-y['end'])<.002,
                        'Legenda não corresponde aos tempos originais: execute sync-captions')
        require(all(c.get('speech_id') in speech for c in a['captions']),'Legenda sem fala correspondente')
