"""7VID: validation."""
import re, subprocess
from pathlib import Path
import jsonschema

def explain(e,prefix=()):
    # Traduz o erro do schema para português, apontando o campo.
    v,x=e.validator,e.validator_value
    where='.'.join(map(str,(*prefix,*e.absolute_path))) or 'raiz'
    if v=='required': return f"{where}: falta o campo obrigatório {e.message.split(chr(39))[1]}"
    if v=='additionalProperties': return f"{where}: campo não permitido ({e.message.split('(')[-1].rstrip(')')})"
    if v=='enum': return f"{where}: valor {e.instance!r} inválido; opções: {', '.join(map(str,x))}"
    msg={'minLength':'não pode ficar vazio','pattern':'formato inválido','type':f'tipo inválido (esperado {x})',
         'maxItems':f'no máximo {x} itens','minItems':f'pelo menos {x} item(ns)','minimum':f'mínimo {x}','maximum':f'máximo {x}',
         'exclusiveMinimum':f'precisa ser maior que {x}','exclusiveMaximum':f'precisa ser menor que {x}','uniqueItems':'itens repetidos',
         'not':'campo não se aplica a este tipo'}.get(v,'valor inválido')
    if v=='not' and isinstance(e.instance,dict):  # aponta os campos proibidos (ex.: motion em vídeo, speech_id em música)
        def required(s): return set(s.get('required',[])).union(*(required(x) for x in s.get('anyOf',[]))) if isinstance(s,dict) else set()
        msg+=f" ({', '.join(sorted(required(x)&set(e.instance)))})"
    return f'{where}: {msg}'

def validate(n,d):
    # Contrato modular em engine/configs/: n='production' valida o documento todo; brief, plan, quote ou assets validam só a seção.
    from .production import require, schema, schemas
    errors=sorted(jsonschema.Draft202012Validator(schema(n),registry=schemas()).iter_errors(d),key=lambda e:list(map(str,e.absolute_path)))
    require(not errors,'production.json inválido — '+'; '.join(explain(e,() if n=='production' else (n,)) for e in errors))

def libass():
    from .production import ffbin
    out=subprocess.run([ffbin('ffmpeg'),'-hide_banner','-filters'],capture_output=True,text=True).stdout
    return any(l.split()[1:2]==['ass'] for l in out.splitlines())

def textcheck(b,a=None):
    # Legenda gravada, textos na tela e texto na capa usam o libass do FFmpeg; as fontes vêm do Google Fonts no render.
    sub=b['subtitles']
    th=a.get('thumbnail') if a else None
    text=th['text'] if th else ('' if b['thumbnail_text']=='' else 'a definir')
    if not ((sub['enabled'] and sub['burn_in']) or (b['thumbnail'] and text.strip()) or (a and a.get('overlays'))): return []
    return [] if libass() else ['Dependência ausente: FFmpeg com libass (grava a legenda e o texto da capa). Instale e deixe no PATH']

def resolve_operations(b,a):
    """Resolve dados derivados do roteiro, sem sobrescrever valores contraditórios."""
    from .production import require
    voices=set(b.get('voices') or [])
    visuals=[v for sc in a['scenes'] for v in sc['visuals']]
    speech={n['id']:n for sc in a['scenes'] for n in sc['narration']}
    for o in a['operations']:
        p=o['parameters']
        k=o['kind']
        target=o['target']
        values={}
        if k=='voice':
            n=speech.get(p['speech_id'])
            require(n and n['voice'] in voices,'Fala ou voz desconhecida na operação')
            values={'text':n['text'],'voice_id':n['voice'],'locale':b['language']}
        elif k!='reference':
            if k=='image': matches=[v.get('image_prompt') for v in visuals if v.get('still',v['path'])==target]
            elif k=='video': matches=[v.get('video_prompt') for v in visuals if v['path']==target]
            elif k=='thumbnail': matches=[(a.get('thumbnail') or {}).get('prompt')]
            else: matches=[t.get('prompt') for t in a.get('soundtrack',[]) if t['path']==target]
            prompts=set(x for x in matches if x)
            require(len(prompts)<=1,'Prompts divergentes para o mesmo recurso')
            if prompts: values['prompt']=next(iter(prompts))
            if k=='video': values['aspect_ratio']=b['aspect_ratio']
            require('prompt' in values or p.get('prompt'),'Operação precisa de prompt')
        for name,value in values.items():
            require(name not in p or p[name]==value,'Parâmetro derivado divergente: '+name)
            p[name]=value
    return a

def validate_operation(p,b,a,o):
    from .assets import KINDS, MEDIA_KIND, used
    from .production import local, require
    from .provider import effective_operation
    params=o['parameters']
    kind=o['kind']
    target=o['target']
    local(p,target)
    effective_operation(o)  # recusa parâmetros nativos fora dos limites do modelo (models.json)
    section=MEDIA_KIND[kind]
    require(re.fullmatch(r'assets/'+section+r'/[a-z0-9][a-z0-9_-]*\.[a-z0-9]+',target) and Path(target).suffix in KINDS[section][0],
            'Destino inválido para '+kind)
    declared=used(b,a)
    for ref in params.get('reference_paths',[]):
        local(p,ref)
        require(ref.startswith('assets/images/') and ref in declared and ref!=target,'Referência não declarada ou circular')
    visuals=[v for sc in a['scenes'] for v in sc['visuals']]
    tracks=[t for t in a.get('soundtrack',[]) if t['path']==target]
    if kind in ('music','sfx'):
        roles=('music',) if kind=='music' else ('ambience','sfx')
        require(tracks and all(t['role'] in roles and t.get('prompt',params['prompt'])==params['prompt'] for t in tracks),
                'Operação sonora sem finalidade ou prompt divergente')
        require(any(t['volume']>0 for t in tracks),'Geração sonora sem faixa audível')
        from .timeline import timeline
        total=timeline(a)[1]
        needed=max(t.get('source_start',0)+(t.get('end',total)-t['start']) for t in tracks if t['volume']>0)
        require(params['duration_seconds']<=needed+1,'Geração sonora maior que o trecho útil (tolerância 1 s)')
        require(all(t.get('loop') or params['duration_seconds']+.01>=t.get('source_start',0)+t.get('end',total)-t['start'] for t in tracks),
                'Geração sonora menor que o trecho planejado')
        require(b['music_source' if kind=='music' else 'sfx_source'] =='paid','Geração de som exige fonte paid no brief')
    if kind=='reference':
        require(any(target in r['references'] for r in a['visual_bible']),'Operação de referência sem destino na bíblia visual')
    if kind=='video':
        require(b['visual_mode'] in ('hybrid','animated'),'Geração de vídeo proibida pelo modo visual')
        matches=[v for v in visuals if v['path']==target and v['kind']=='video']
        require(matches
                and all(v.get('still') in params['reference_paths']
                        and v.get('video_prompt',params['prompt'])==params['prompt']
                        and params['duration_seconds']+1e-9>=v.get('source_start',0)+v['duration'] for v in matches),
                'Operação de vídeo não corresponde ao visual planejado')
    if kind=='image':
        matches=[v for v in visuals if v.get('still',v['path'])==target]
        require(matches and all(v.get('image_prompt',params['prompt'])==params['prompt'] for v in matches),
                'Operação de imagem sem finalidade ou prompt divergente')
    if kind=='voice':
        require(tracks and all(t['role'] in ('narration','dialogue') and t['speech_id']==params['speech_id'] for t in tracks),
                'Operação de voz sem faixa vinculada')
        require(params['locale']==b['language']
                and any(n['id']==params['speech_id']
                        and n['text']==params['text']
                        and n['voice']==params['voice_id']
                        for sc in a['scenes'] for n in sc['narration']),
                'Operação de voz não corresponde ao roteiro')
    if kind=='thumbnail':
        require(b['thumbnail'] and a['thumbnail']['path']==target and a['thumbnail'].get('prompt',params['prompt'])==params['prompt'],
                'Operação de capa difere do plano')
    if kind in ('image','video','thumbnail'):
        require(params.get('aspect_ratio',
                           b['aspect_ratio'])==(b['thumbnail_style']['aspect_ratio'] if kind=='thumbnail' else b['aspect_ratio']),
                'Proporção da geração difere do plano')

def narration_tokens(a):
    """Palavras normalizadas da narração na ordem do roteiro, com cada trecho de display trocado pela forma exibida."""
    from .timeline import normalized_text
    out=[]
    for sc in a['scenes']:
        for n in sc['narration']:
            tokens=[x for x in (normalized_text(w) for w in n['text'].split()) if x]
            for spoken,shown in n.get('display',{}).items():
                t=[x for x in (normalized_text(w) for w in spoken.split()) if x]
                i=next((i for i in range(len(tokens)-len(t)+1) if tokens[i:i+len(t)]==t),None) if t else None
                if i is not None: tokens[i:i+len(t)]=[x for x in (normalized_text(w) for w in shown.split()) if x]
            out+=tokens
    return out

def checkplan(p,b,a,cat):
    from .assets import checkassets, used, validate_license
    from .budget import operation_hash
    from .provider import effective_operation
    from .production import config, filehash, local, require, state
    from .rendering import effect_window, frames, thumbnail_marks
    from .timeline import (caption_bounds, caption_lines, caption_spans, caption_style, framecount, normalized_text, scene_duration,
                           final_length, styled_captions, timeline, validate_source)
    a.setdefault('captions',[])
    resolve_operations(b,a)
    require(len({s['id'] for s in a['scenes']})==len(a['scenes']),'IDs de cena repetidos')
    require(len({o['id'] for o in a['operations']})==len(a['operations']),'IDs de operação repetidos')
    require(len({o['target'] for o in a['operations']})==len(a['operations']),'Destinos de operação repetidos')
    bible=[x['id'] for x in a['visual_bible']]
    require(len(set(bible))==len(bible),'IDs repetidos na bíblia visual')
    require(b['voices'] is not None,
            'Voz ainda não definida (brief.voices): escolha na biblioteca do provedor pelo idioma, mostre a amostra gratuita e registre o voice_id; [] = sem fala')
    models=config('models')
    for o in a['operations']:
        require(models.get(o['kind']),f'Capacidade {o["kind"]} sem modelo fixado em models.json (operação {o["id"]}): decisão do operador')
        validate_operation(p,b,a,o)
    pending_by_path={o['target']:o for o in a['operations']}
    visiting=set()
    done=set()
    def visit(path):
        require(path not in visiting,'Dependência circular entre gerações')
        if path in done or path not in pending_by_path: return
        visiting.add(path)
        for dep in pending_by_path[path]['parameters'].get('reference_paths',[]): visit(dep)
        visiting.remove(path)
        done.add(path)
    for path in pending_by_path: visit(path)
    for i,s in enumerate(a['scenes']):
        t=s['transition']
        require((t['type']=='cut')==(t['duration']==0),'Corte precisa de duração 0; demais transições, duração positiva')
        if i==0: require(t['duration']==0, 'Primeira cena sem transição')
        if i:
            require(framecount(t['duration'])<min(sum(framecount(v['duration']) for v in s['visuals']),
                                                  sum(framecount(v['duration']) for v in a['scenes'][i-1]['visuals']))
                    and ((t['type']=='cut')==(framecount(t['duration'])==0)),
                    'Transição inválida em frames')
        if i+1<len(a['scenes']):
            require(framecount(t['duration'])+framecount(a['scenes'][i+1]['transition']['duration'])
                    <sum(framecount(v['duration']) for v in s['visuals']),
                    'Transições sobrepostas dentro da cena')
        for v in s['visuals']:
            local(p,v['path'])
            require(b['visual_mode']!='static' or (v['kind']=='image' and v['motion']=='static'),'Modo static aceita só imagens paradas')
            require(v['path'].startswith('assets/images/' if v['kind']=='image' else 'assets/videos/'),
                    'Visual aponta para tipo de mídia inválido')
            if v['kind']=='video':
                if v.get('still'):
                    require(v['still'].startswith('assets/images/'),'Still deve ser imagem')
                    local(p,v['still'])
                require(b['visual_mode'] not in ('static','motion'),
                        'Modo visual não admite clipes')  # schema: vídeo declara still e não tem motion
        for n in s['narration']:
            require(n['voice'] in b['voices'],'Narração com voz fora do brief: '+n['voice'])
            tokens=[normalized_text(x) for x in n['text'].split()]
            for spoken in n.get('display',{}):
                t=[normalized_text(x) for x in spoken.split()]
                require(t and all(t) and any(tokens[i:i+len(t)]==t for i in range(len(tokens))),
                        f'Fala {n["id"]}: trecho de display não aparece no texto: {spoken}')
        length=scene_duration(s)
        for e in s.get('effects',[]):
            require(e['type'] not in ('fade_in','fade_out') or 'start' not in e,'fade_in e fade_out não usam start')
            start,end=effect_window(e,length)
            require(0<=start<end<=length+.001 and framecount(end-start)>0,f'Cena {s["id"]}: efeito {e["type"]} fora da cena')
        require(all(framecount(v['duration'])>0 for v in s['visuals']),'Visual menor que um frame')
        for r in s['reference_ids']: require(r in bible,f'Cena {s["id"]}: reference_id {r} não está na bíblia visual')
    visuals=[v for sc in a['scenes'] for v in sc['visuals']]
    clips=sum(framecount(v['duration']) for v in visuals if v['kind']=='video')
    allframes=sum(framecount(v['duration']) for v in visuals)
    require(b['visual_mode']!='motion' or any(v.get('motion') not in (None,'static') for v in visuals),'Motion exige movimento local')
    require(b['visual_mode']!='hybrid' or 0<clips<allframes,'Hybrid exige imagens e clipes')
    require(b['visual_mode']!='animated' or clips>allframes/2,'Animated exige maioria temporal de clipes')
    speech=[n['id'] for sc in a['scenes'] for n in sc['narration']]
    require(len(speech)==len(set(speech)),'IDs de fala repetidos')
    require(set(b['voices'])=={n['voice'] for sc in a['scenes'] for n in sc['narration']},
            'Vozes selecionadas precisam corresponder às falas')
    if b['narration_text'] is not None:
        written=[normalized_text(x) for x in b['narration_text'].split()]
        require(narration_tokens(a)==[x for x in written if x],
                'Narração difere do texto enviado (brief.narration_text): distribua o texto, na ordem e sem mudar palavras, '
                'pelas falas das cenas; números e siglas falados por extenso vão em display')
    total=timeline(a)[1]
    last=0
    require(b['subtitles']['enabled'] or not a['captions'],'Legendas desativadas: captions deve estar vazio')
    require(all(c['speech_id'] in speech for c in a['captions']),'Legenda sem fala correspondente')
    for ov in a.get('overlays',[]): require(0<=ov['start']<ov['end']<=total+.001,'Texto na tela fora da timeline')
    most=caption_style(b)['max_words']
    for c in a['captions']:
        require(not most or len(c['words'])<=most,'Legenda com mais palavras por bloco que o brief permite: execute sync-captions')
        require(len(caption_lines(c['words'],b))<=2,'Legenda excede duas linhas: execute sync-captions')
        # Legendas na timeline final, com os tempos reais da fala.
        cs,ce=caption_bounds(c)
        require(last<=cs<ce<=total+0.001,'Legenda fora de ordem ou além do fim do vídeo')
        last=ce
        wt=cs
        for w in c['words']:
            require(wt<=w['start']<w['end']<=ce+0.001,'Tempo de palavra fora da legenda ou fora de ordem')
            wt=w['end']
    target=b['duration_seconds']
    if target:
        # Nunca passar do alvo pedido (sobra é cortada para baixo); aceitar até 10% (mín. 1 s) a menos. Vinhetas contam.
        full=final_length(p,a)
        require(full<=target+1e-9,f'Duração {full:.2f}s (com vinhetas) passa do alvo de {target}s: encurte as cenas')
        require(full>=target-max(1,0.1*target),f'Duração {full:.2f}s (com vinhetas) muito abaixo do alvo de {target}s')
    # Soundtrack é edição: o arquivo só existe depois da geração; existência e catálogo são exigidos no render.
    for tr in a.get('soundtrack',[]):
        local(p,tr['path'])
        require(tr['path'].startswith('assets/audios/'),'Soundtrack deve apontar para áudio')
        require(tr['start']<total and tr['start']<tr.get('end',total)<=total+.001,'Faixa fora da timeline')
        if tr['role'] in ('narration','dialogue'):
            require(tr['volume']>0,'Fala sem volume')
            require(tr['speech_id'] in speech
                    and any(sc['id']==tr['scene_id'] and any(n['id']==tr['speech_id'] for n in sc['narration']) for sc in a['scenes']),
                    'Faixa de fala não corresponde à cena')
        if tr['role'] in ('music','ambience','sfx'):
            require(b['music_source' if tr['role']=='music' else 'sfx_source']!='none','Áudio desativado no brief')
    if styled_captions(b) and caption_style(b)['animation']=='karaoke':
        require(b['subtitles']['highlight'] in ('auto','none'),'Animação karaoke aceita destaque auto ou none')
    if styled_captions(b):
        require(not (b['subtitles']['box'] and b['subtitles']['highlight_style']=='box'),
                'Faixa (box) e destaque em caixa não combinam: a faixa cobriria a caixa')
    require(not b['subtitles']['enabled'] or a['captions'] or any(s['narration'] for s in a['scenes']),
            'Legendas ligadas, mas o roteiro não tem fala: desligue as legendas ou inclua narração')
    require(b['thumbnail']==bool(a['thumbnail']),'Capa pedida no brief e capa do plano não batem')
    if a['thumbnail']:
        local(p,a['thumbnail']['path'])
        require(a['thumbnail']['path'].startswith('assets/images/'),'Capa precisa ser imagem')
        require(len(a['thumbnail']['text'])<=80,'Texto da capa muito longo: revise legibilidade')
        require(b['thumbnail_text'] is None or a['thumbnail']['text']==b['thumbnail_text'],'Texto da capa diferente do pedido no brief')
        require(b['thumbnail_highlight'] is None or a['thumbnail'].get('highlight',[])==b['thumbnail_highlight'],
                'Destaque da capa diferente do pedido no brief')
        thumbnail_marks(a['thumbnail'])
    k=a.get('publishing')
    require(b['publishing_kit'] or not k,'Kit de publicação desligado no brief: retire plan.publishing')
    if k:
        order=[s['id'] for s in a['scenes']]
        ids=[c['scene_id'] for c in k.get('chapters',[])]
        require(all(x in order for x in ids) and [order.index(x) for x in ids]==sorted({order.index(x) for x in ids}),
                'Capítulos precisam apontar para cenas existentes, sem repetir e na ordem do vídeo')
        crit=[x['criterion'] for x in k.get('assessment',[])]
        require(len(crit)==len(set(crit)),'Critério repetido na avaliação da ideia')
    for ref in a['visual_bible']:
        for f in ref['references']:
            local(p,f)
            require(f.startswith('assets/images/'),'Referência precisa ser imagem')
    available=checkassets(p,cat)
    ledger=state(p).get('operations',{}) if (p/'state.json').exists() else {}
    entries={e['path']:e for items in cat.values() for e in items}
    for tr in a.get('soundtrack',[]):
        e=entries.get(tr['path'])
        if e: validate_source(b,tr,e)
    for e in entries.values():
        if e['source']=='acquired' and e['path'] in used(b,a): validate_license(b,e)
    for o in a['operations']:
        rec=ledger.get(o['id'])
        e=entries.get(o['target'])
        require(not rec
                or {k:v for k,v in rec['operation'].items() if k!='description'}
                ==({k:v for k,v in effective_operation(o).items() if k!='description'}),
                'Operação histórica alterada: retire a operação concluída do plano ativo e preserve o histórico; se precisar regenerar, use novo ID')
        require(not e or (e['source']=='ai' and e['operation']==o['id']),'Operação aponta para arquivo já disponível: use novo destino')
    active_ids={o['id'] for o in a['operations']}
    for e in entries.values():
        if e['source']=='ai' and e['path'] in used(b,a):
            hist=ledger[e['operation']]['operation']
            require(hist['model']==models[hist['kind']],'Asset histórico usa modelo diferente do atual')
            if e['operation'] not in active_ids:
                try: validate_operation(p,b,a,hist)
                except ValueError as exc: raise ValueError('Asset histórico incompatível: '+str(exc)) from exc
            require(all(filehash(local(p,x))==h for x,h in ledger[e['operation']].get('input_hashes',{}).items()),
                    'Referências históricas alteradas')
    client={e['path'] for e in cat['images'] if e['source']=='client'}
    for r in b['references']: require(r['path'] in client,'Referência do usuário não catalogada com origem client: '+r['path'])
    # Referência paga precisa alimentar uma geração ou aparecer no vídeo/capa.
    direct=({v['path'] for v in visuals}
            |{v['still'] for v in visuals if v.get('still')}
            |({a['thumbnail']['path']} if a['thumbnail'] else set()))
    referenced=({path for o in a['operations'] for path in o['parameters'].get('reference_paths',[])}
                |{path for e in entries.values() if e['source']=='ai' and e['path'] in used(b,a)
                  for path in ledger[e['operation']].get('input_hashes',{})})
    require(all(o['target'] in direct|referenced for o in a['operations'] if o['kind']=='reference' and o['id'] not in ledger),
            'Referência paga sem uso nas gerações ou no vídeo')
    planned={o['target'] for o in a['operations'] if o['id'] not in ledger}
    acquisitions={x['path']:x for x in a.get('acquisitions',[])}
    require(len(acquisitions)==len(a.get('acquisitions',[])),'Aquisições repetidas')
    for path,x in acquisitions.items():
        local(p,path)
        require(re.fullmatch(r'assets/(images|audios|videos)/[a-z0-9][a-z0-9_-]*\.[a-z0-9]+',path),'Caminho de aquisição inválido')
        require(path in used(b,a) and path not in planned,'Aquisição sem finalidade ou duplicada')
        validate_license(b,x)
        if path in entries:
            e=entries[path]
            require(e['source']=='acquired' and all(e.get(k)==x[k] for k in ('url','cost_brl','license','author','permitted_uses')),
                    'Aquisição diverge do plano')
        for t in a.get('soundtrack',[]):
            if t['path']==path: validate_source(b,t,{**x,'source':'acquired'})
    missing=used(b,a)-available-planned-set(acquisitions)
    require(not missing,'Recursos sem arquivo ou obtenção planejada: '+', '.join(sorted(missing)))
    speech_tracks=[t['speech_id'] for t in a.get('soundtrack',[]) if t['role'] in ('narration','dialogue')]
    require(len(speech_tracks)==len(set(speech_tracks)),'Faixas de fala duplicadas')
    require(set(speech_tracks)==set(speech),'Narração sem áudio planejado')
    for v in visuals:
        if v['kind']=='video' and (v['path'] in acquisitions or (v['path'] in entries and entries[v['path']]['source']!='ai')):
            require(not v.get('still'),'Clipe externo usa quadro próprio, não still')
    if b['subtitles']['enabled'] and b['subtitles']['burn_in']:
        for ov in a.get('overlays',[]):
            if ov.get('position','center')==b['subtitles']['position']:
                require(not any(ov['start']<end and ov['end']>start for start,end in caption_spans(a['captions'])),
                        'Overlay conflita com legenda na mesma posição')
    # Imagem/vídeo fora da proporção final é ajustado no render (aumenta/diminui e recorta ao centro): avisar para não perder bordas.
    w,h=frames(b)
    metadata=verify_media(p,cat,used(b,a)&available)
    sizes={path:info['size'] for path,info in metadata.items() if 'size' in info}
    warn=[]
    for t in a.get('soundtrack',[]):
        if t['path'] in metadata and t['role'] in ('music','ambience','sfx') and entries[t['path']]['source']=='ai' and not t.get('loop'):
            require(metadata[t['path']]['duration_s']+.02>=t.get('source_start',0)+t.get('end',total)-t['start'],
                    'Áudio gerado não cobre o trecho planejado')
    for s in a['scenes']:
        for v in s['visuals']:
            if v['kind']=='video' and v['path'] in metadata:
                require(metadata[v['path']]['duration_s']+.001>=v.get('source_start',0)+framecount(v['duration'])/config('rendering')['fps'],
                        'Clipe mais curto que o planejado')
            if v['path'] in sizes:
                vw,vh=map(int,sizes[v['path']].split('x'))
                if abs(vw/vh-w/h)>0.02*w/h:
                    warn.append(f'{v["path"]} ({vw}x{vh}) tem proporção diferente de {w}x{h}: bordas serão cortadas')
    return {'seconds':round(total,3),'target_seconds':target,'operation_hashes':{o['id']:operation_hash(o) for o in a['operations']},
            'effective_operations':[effective_operation(o) for o in a['operations']],
            'avisos':warn+textcheck(b,a)+(['Kit de publicação pendente: preencha plan.publishing antes do render']
                                         if b['publishing_kit'] and not k else [])}

def verify_media(p,cat,paths):
    from .assets import media_streams
    from .production import local, probe, require
    metadata={}
    for kind,entries in cat.items():
        for e in entries:
            if e['path'] not in paths: continue
            info=probe(local(p,e['path']))
            videos,_=media_streams(info,kind)
            m={'bytes':local(p,e['path']).stat().st_size}
            if videos: m['size']=f"{videos[0]['width']}x{videos[0]['height']}"
            if kind!='images': m['duration_s']=float(info['format']['duration'])
            if e.get('size'): require(e['size']==m.get('size'),'Dimensões declaradas divergem do arquivo')
            if e.get('bytes'): require(e['bytes']==m['bytes'],'Tamanho declarado diverge do arquivo')
            if e.get('duration_s') is not None:
                require('duration_s' in m and abs(e['duration_s']-m['duration_s'])<=.005,'Duração declarada diverge do arquivo')
            metadata[e['path']]=m
    return metadata

def prerender(p,b,a,cat):
    # Tudo o que precisa estar pronto antes de montar. Todas as operações ativas precisam estar reconciliadas.
    from .approvals import approved, storyboard_hash
    from .assets import used
    from .budget import assertbudget, require_reconciled
    from .production import require, state
    from .timeline import highlight_signature, needs_highlight_review, normalize_timing, validate_audio
    a.setdefault('captions',[])
    resolve_operations(b,a)
    s=state(p)
    paths=used(b,a)
    require(not s.get('overrun'),'Gasto acima do teto aprovado: revise e registre com resolve-overrun')
    assertbudget(p,b,a)
    require(not b['subtitles']['enabled'] or a['captions'],'Legendas ligadas exigem plan.captions com os tempos reais da fala')
    require(not b['publishing_kit'] or a.get('publishing'),'Kit de publicação ligado: preencha plan.publishing')
    checkplan(p,b,a,cat)
    problems=textcheck(b,a)
    require(not problems,'; '.join(problems))
    available={e['path'] for entries in cat.values() for e in entries}
    require(paths<=available,'Arquivos sem entrada no catálogo: '+', '.join(sorted(paths-available)))
    approved(p,b,a,'script_approval')
    require(s.get('storyboard_approval')==storyboard_hash(p,b,a),'Storyboard não aprovado ou alterado')
    require_reconciled(s)
    require(all(o['id'] in s['operations'] for o in a['operations']),'Operação planejada ainda não executada')
    validate_audio(p,b,normalize_timing(a),cat)
    if needs_highlight_review(b):
        require(s.get('highlight_review',{}).get('signature')==highlight_signature(b,a),'Revise os destaques e execute approve-highlights')
