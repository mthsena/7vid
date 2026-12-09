"""7VID: approvals."""
import json

SCRIPT=('title','strategy','summary','sources','visual_bible','thumbnail')
SCENE=('id','name','narration','reference_ids')

def script(a):
    # Parte aprovada (roteiro e gasto). Edição (durações, visuais, transições, sons, soundtrack, legendas) fica fora:
    # conferida por plan, storyboard e QA.
    prompts={o['target']:o['parameters'].get('prompt') for o in a['operations'] if o.get('parameters',{}).get('prompt')}
    def visual(v):
        result={k:v[k] for k in ('path','kind','still','image_prompt','video_prompt') if k in v}
        for key,path in [('image_prompt',v.get('still',v['path'])),('video_prompt',v['path'] if v['kind']=='video' else None)]:
            if path in prompts: result.setdefault(key,prompts[path])
        return result
    return {**{k:a[k] for k in SCRIPT},
            'scenes':[{**{k:s[k] for k in SCENE},'visual_prompts':[visual(v) for v in s['visuals']]} for s in a['scenes']]}

def modelids():
    # Só os modelos por capacidade entram na aprovação; notas e datas de verificação não.
    from .production import config, schema
    m=config('models')
    return {k:m.get(k) for k in schema('operations')['items']['properties']['kind']['enum']}

def planhash(b,a):
    from .production import digest
    keys=('theme','audience','purpose','language','visual_style','voices','references')
    return digest({'brief':{k:b[k] for k in keys},'script':script(a),'overlay_texts':[o['text'] for o in a.get('overlays',[])]})

def approved(p,b,a,key):
    from .production import require, state
    require(state(p).get(key)==planhash(b,a),f'Aprovação ausente ou desatualizada (plano mudou): {key}')

def boardpaths(b,a):
    # O que o storyboard mostra e o que a aprovação cobre: todos os visuais de cada cena, na ordem (vídeo entra pela imagem de origem),
    # e depois as referências (do usuário e da bíblia visual).
    scenes=[v.get('still',v['path']) for s in a['scenes'] for v in s['visuals']]
    refs=list(dict.fromkeys([r['path'] for r in b['references']]+[f for x in a['visual_bible'] for f in x['references']]))
    return scenes,refs

def storyboard_hash(p,b,a):
    from .production import config, digest, engine_hash, filehash, local, require
    from .rendering import frames
    scenes,refs=boardpaths(b,a)
    paths=set(scenes)|set(refs)
    require(paths,'Storyboard precisa de imagens')
    return digest({'frames':frames(b),'fps':config('rendering')['fps'],'engine':engine_hash(),
                   'scenes':[{'id':s['id'],'visuals':s['visuals'],'transition':s['transition'],'effects':s.get('effects',[])}
                             for s in a['scenes']],
                   'ordered_images':[(x,filehash(local(p,x))) for x in scenes],'references':[(x,filehash(local(p,x))) for x in refs],
                   'reference_roles':{'brief':b['references'],'bible':a['visual_bible']}})

def docs(p,b,a):
    # Roteiro legível com tudo o que a aprovação cobre: requisitos, roteiro, fontes, bíblia visual, operações pagas e capa.
    from .production import config
    from .provider import effective_operation
    from .rendering import CRITERIA, effect_window
    from .timeline import scene_duration, styled_captions, timeline
    rows=[f'# {a["title"]}',a['summary'],a['strategy']]
    sub=b['subtitles']
    dur=f'até {b["duration_seconds"]} s' if b['duration_seconds'] else 'duração livre'
    leg=('sem legendas' if not sub['enabled'] else
         ' e '.join(x for x in ('legendas gravadas no vídeo' if sub['burn_in'] else '',
                                f'{"" if sub["burn_in"] else "legendas "}em arquivo {b["formats"]["subtitle"].upper()}' if sub['file'] else '') if x))
    if styled_captions(b):
        leg+=(f' (fonte {sub["font"]}{" em negrito" if sub["bold"] else ""}, tamanho {sub["size"]}, '
              f'{sub["max_words"] or "frase inteira"}{" palavra(s)" if sub["max_words"] else ""} por vez, animação {sub["animation"]}, '
              f'destaque {sub["highlight"]} em {sub["highlight_style"]})')
    rows.append(f'## Requisitos\n{b["theme"]} — para {b["audience"]}; finalidade: {b["purpose"]}.\n'
                f'{b["language"]}, {b["resolution"]} {b["aspect_ratio"]}, {dur}; estilo {b["visual_style"]}, modo {b["visual_mode"]}; '
                f'vozes: {", ".join(b["voices"]) or "sem fala"}; {leg}; efeitos {b["sfx_source"]}, música {b["music_source"]}; '
                f'formatos {"/".join(b["formats"].values())}.'
                +''.join(f'\nReferência do usuário: {r["path"]} — {r["description"]}' for r in b['references']))
    if a['sources']:
        rows.append('## Fontes\n'+'\n'.join(f'- {x["claim"]} — {x["url"]} ({x["date"]}'
                                            f'{", fato: "+x["fact_date"] if x.get("fact_date") else ""}'
                                            f'{", confiabilidade: "+x["reliability"] if x.get("reliability") else ""})'
                                            for x in a['sources']))
    if a['visual_bible']:
        rows.append('## Bíblia visual\n'+'\n'.join(f'- {x["id"]}: {x["description"]}'
                                                   +(f' (referências: {", ".join(x["references"])})' if x['references'] else '')
                                                   for x in a['visual_bible']))
    rows.append('## Cenas')
    for s,offset in timeline(a)[0]:
        text=(f'### {s["id"]} — {s["name"]}\nTempo: {offset:.2f}–{offset+scene_duration(s):.2f}s\n'
              +'\n'.join(f'- {n["voice"]}: {n["text"]}' for n in s['narration'])+'\n'
              +'\n'.join(f'{v["path"]}: {v.get("image_prompt","")} / {v.get("video_prompt","")}' for v in s['visuals'])+'\n'
              +(f'Referências: {", ".join(s["reference_ids"])}\n' if s['reference_ids'] else '')
              +f'Edição: transição {s["transition"]["type"]} ({s["transition"]["duration"]} s)'
              +''.join(f'; {e["type"]} {effect_window(e,scene_duration(s))[0]:.2f}–{effect_window(e,scene_duration(s))[1]:.2f}s'
                       for e in s.get('effects',[]))+'\n'
              +''.join(f'Legenda mostra "{v}" no lugar de "{k}"\n' for n in s['narration'] for k,v in n.get('display',{}).items()))
        rows.append(text)
    rows.append('## Operações pagas\n'+('\n'.join(f'- {o["id"]} ({o["kind"]}, {effective_operation(o)["model"]}): '
                                                  f'{o.get("description", "")} → {o.get("target","")}\n'
                                                  f'  Metas internas: `{json.dumps(o.get("parameters",{}),ensure_ascii=False)}`\n'
                                                  f'  Prompt efetivo: `{json.dumps(effective_operation(o).get("generation_prompt"),ensure_ascii=False)}`'
                                                  for o in a['operations'])
                                        or 'Nenhuma.'))
    th=a['thumbnail']
    t=b['thumbnail_style']
    rows.append('## Capa\n'+(f'Prompt: {th.get("prompt", "")}\nTexto: {th["text"] or "(sem texto)"} (posição {t["position"]}, letra {t["size"]})'
                              +(f'\nDestaque: {", ".join(th["highlight"])} (cor {t["accent"]})' if th.get('highlight') else '') if th else 'Sem capa.'))
    k=a.get('publishing')
    if k:
        rows.append('## Publicação\nTítulos: '+' | '.join(k['titles'])
                    +''.join(f'\n- {CRITERIA[x["criterion"]]}: {x["score"]}/5 — {x["note"]}' for x in k.get('assessment',[])))
    elif b['publishing_kit']: rows.append('## Publicação\nKit de publicação pendente (plan.publishing).')
    (p/'caches').mkdir(exist_ok=True)
    out=p/'caches/screenplay.md'
    out.write_text('\n\n'.join(rows)+'\n',encoding='utf8')
    return out

def render_signature(p,b,a,cat):
    from .assets import requireassets, used
    from .production import config, digest, engine_hash, filehash, local, watermark
    from .rendering import expected
    from .timeline import bookends
    paths=used(b,a)
    requireassets(p,cat,paths)
    return digest({'brief':b,'plan':a,'config':{'rendering':config('rendering'),'models':modelids()},
                   'engine':engine_hash(),'bookends':[(n,filehash(f)) for n,f,_ in bookends(p)],
                   'watermark':filehash(watermark(p)) if watermark(p) else None,
                   'assets':[(e,filehash(local(p,e['path'])))
                             for kind in sorted(cat) for e in sorted(cat[kind],key=lambda x:x['path']) if e['path'] in paths],
                   'outputs':{f.name:filehash(f) for f in expected(p,b)}})

def approved_board_files(p,b,a):
    from .production import filehash, read, require
    manifest=p/'caches/storyboard.json'
    require(manifest.is_file(),'Gere o storyboard primeiro')
    data=read(manifest)
    require(data['assets']==storyboard_hash(p,b,a),'Imagens mudaram: gere o storyboard de novo')
    require(data['pages'] and all((p/'caches'/name).is_file() and filehash(p/'caches'/name)==sha for name,sha in data['pages'].items()),
            'Páginas do storyboard ausentes ou alteradas')
