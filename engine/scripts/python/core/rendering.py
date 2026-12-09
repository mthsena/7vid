"""7VID: rendering."""
import json, os, subprocess
from pathlib import Path

OVERLAY_FONT='Inter'  # textos na tela (overlays), independentes do modelo de legenda
ALIGN={'bottom':2,'center':5,'top':8}
THUMB_SIZE={'small':.09,'medium':.13,'large':.19,'xlarge':.26}  # altura da letra da capa em relação ao menor lado
THUMB_OUTLINE=.07  # contorno da capa: mais grosso que o da legenda, fecha as frestas entre contorno e sombra nas letras grandes
THUMB_ALIGN={'bottom_left':1,'bottom':2,'bottom_right':3,'center':5,'top_left':7,'top':8,'top_right':9}  # teclado numérico do ASS
SIZE={'small':.032,'medium':.042,'large':.055,'xlarge':.07}  # altura da letra da legenda em relação ao menor lado do quadro
OUTLINE,SHADOW,BOX,MARK=.05,.04,.25,.1  # contorno, sombra, folga da faixa e folga lateral da caixa de destaque, em relação à letra

def frames(b,ratio=None):
    from .production import config
    return config('rendering')['dimensions'][b['resolution']][ratio or b['aspect_ratio']]

def stamp(t,sep=','):
    n=round(t*1000)
    h,n=divmod(n,3600000)
    m,n=divmod(n,60000)
    s,n=divmod(n,1000)
    return f'{h:02}:{m:02}:{s:02}{sep}{n:03}'

def assstamp(t):
    n=round(t*100)
    h,n=divmod(n,360000)
    m,n=divmod(n,6000)
    s,n=divmod(n,100)
    return f'{h}:{m:02}:{s:02}.{n:02}'

def acol(hex,alpha=0):
    """Cor ASS (&HAABBGGRR&) a partir de #RRGGBB; alpha 0 = opaca, 255 = transparente."""
    return f'&H{alpha:02X}{hex[5:7]}{hex[3:5]}{hex[1:3]}&'

def contrast(hex):
    """Preto ou branco, o que contrastar mais com a cor (luminância relativa da WCAG)."""
    def lin(x):
        c=int(x,16)/255
        return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
    return '#000000' if .2126*lin(hex[1:3])+.7152*lin(hex[3:5])+.0722*lin(hex[5:7])>.179 else '#FFFFFF'

def dominant_color(p,paths,fallback):
    """Cor de destaque tirada das imagens: o matiz vívido que mais pesa (saturação × brilho), deixado vivo e claro para ler bem.

    Imagens sem cor vívida (cinza, preto e branco) ficam com fallback."""
    import colorsys
    from .production import ffbin, local
    weight,total=[0.0]*24,[[0.0]*3 for _ in range(24)]
    for path in paths:
        raw=subprocess.run([ffbin('ffmpeg'),'-v','error','-i',str(local(p,path)),'-frames:v','1','-vf','scale=48:48:flags=area',
                            '-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True,check=True).stdout
        for i in range(0,len(raw)-2,3):
            rgb=[x/255 for x in raw[i:i+3]]
            h,sat,val=colorsys.rgb_to_hsv(*rgb)
            if sat<.35 or val<.3: continue
            k=int(h*24)%24
            weight[k]+=sat*val
            total[k]=[t+c*sat*val for t,c in zip(total[k],rgb)]
    if not any(weight): return fallback
    k=max(range(24),key=lambda i:weight[i])
    h,sat,val=colorsys.rgb_to_hsv(*(t/weight[k] for t in total[k]))
    return '#'+''.join(f'{round(c*255):02X}' for c in colorsys.hsv_to_rgb(h,max(sat,.65),max(val,.9)))

def accent(p,a,value):
    """Cor de destaque efetiva: a cor pedida ou, em auto, a da imagem da capa (sem capa, a das imagens das cenas)."""
    from .production import schema
    if value!='auto': return value
    th=a.get('thumbnail')
    paths=[th['path']] if th else [v.get('still',v['path']) for s in a['scenes'] for v in s['visuals'] if v['kind']=='image' or v.get('still')]
    return dominant_color(p,paths,schema('brief')['properties']['thumbnail_style']['properties']['accent']['default'])

def aesc(s): return s.replace('\\','／').replace('{','(').replace('}',')').replace('\n',r'\N')

def ass_style(name,font,size,primary,bold,align,margin_h,margin_v,outline=0,shadow=0,border=1,outline_color='&H00000000&',
              back_color='&H00000000&',text_alpha=0):
    # border 1: contorno e sombra; 3: caixa por trecho na cor do contorno; 4 (libass): uma caixa por bloco na cor de fundo.
    # Nas caixas, outline é a folga em volta do texto. margin_h: a mesma nos dois lados ou (esquerda, direita).
    left,right=margin_h if isinstance(margin_h,tuple) else (margin_h,margin_h)
    return (f'Style: {name},{font},{size},{acol(primary,text_alpha)},{acol(primary,text_alpha)},{outline_color},{back_color},'
            f'{-1 if bold else 0},0,0,0,100,100,0,0,{border},{outline},{shadow},{align},{left},{right},{margin_v},1')

def ass_document(w,h,styles,events):
    """Documento ASS no tamanho do quadro; events: (camada, início, fim, estilo, texto)."""
    return (f'[Script Info]\nScriptType: v4.00+\nPlayResX: {w}\nPlayResY: {h}\nWrapStyle: 0\n'
            '[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, '
            'Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, '
            'Encoding\n'+''.join(s+'\n' for s in styles)
            +'[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n'
            +''.join(f'Dialogue: {layer},{assstamp(st)},{assstamp(en)},{style},,0,0,0,,{text}\n' for layer,st,en,style,text in events if en>st))

def text_styles(font,size,primary,accent,bold,align,margin_h,margin_v,outline,shadow,box=False):
    """Estilos de um texto com destaque: Default (o texto, com contorno ou sobre faixa escura) e Mark (caixa do destaque).

    outline: True usa OUTLINE; um número é a espessura em relação à letra.

    Mark tem a mesma fonte, tamanho e margens, então a caixa cai exatamente sob a palavra; o texto de Mark é transparente.
    """
    if box: default=ass_style('Default',font,size,primary,bold,align,margin_h,margin_v,round(size*BOX),0,4,acol('#000000',255),
                              acol('#000000',0x40))
    else: default=ass_style('Default',font,size,primary,bold,align,margin_h,margin_v,round(size*(OUTLINE if outline is True else outline)) if outline else 0,
                            round(size*SHADOW) if shadow else 0)
    return [default,ass_style('Mark',font,size,primary,bold,align,margin_h,margin_v,round(size*MARK),0,3,acol(accent,255),text_alpha=255)]

def marked_text(words,marks,style,visible=None,rows=None):
    """Camadas (camada, estilo, texto) de um texto com palavras em destaque, para legendas e capa.

    words: textos já na caixa final; marks: índices em destaque; style: primary, accent e highlight_style (color pinta a palavra;
    box acende a caixa de Mark embaixo e deixa a palavra em preto ou branco); visible: quantas palavras aparecem (revelação; as
    demais ficam transparentes, sem mudar o layout); rows: índices das palavras de cada linha.
    """
    n=len(words) if visible is None else visible
    marks={j for j in marks if j<n}
    box=style['highlight_style']=='box'
    primary,accent=acol(style['primary']),acol(style['accent'])
    under,text=[],[]
    for j,w in enumerate(words):
        t=aesc(w)
        under.append(r'{\3a&H00&}'+t+r'{\3a&HFF&}' if j in marks else t)
        if j in marks and box: t=r'{\c'+acol(contrast(style['accent']))+r'\3a&HFF&\4a&HFF&}'+t+r'{\c'+primary+r'\3a&H00&\4a&H00&}'
        elif j in marks: t=r'{\c'+accent+'}'+t+r'{\c'+primary+'}'
        text.append((r'{\alpha&HFF&}' if j==n else '')+t)
    join=lambda parts:r'\N'.join(' '.join(parts[j] for j in row) for row in (rows or [range(len(parts))]))
    return ([(0,'Mark',join(under))] if box and marks else [])+[(1,'Default',join(text))]

def subtitle_contents(p,b,a,burned=False):
    """Legenda nos três formatos: SRT e VTT limpos e ASS com o modelo (fonte, palavras, animação e destaque).

    burned: tempos do corpo do vídeo, onde a legenda é gravada; senão, tempos do vídeo final (a abertura atrasa tudo).
    """
    from .timeline import bookend_seconds, caption_lines, caption_spans, caption_style, styled_captions
    st=caption_style(b)
    if styled_captions(b): st['accent']=accent(p,a,st['accent'])
    w,h=frames(b)
    size=round(min(w,h)*SIZE[st['size']])
    styles=text_styles(st['font'],size,st['primary'],st['accent'],st['bold'],ALIGN[st['position']],round(w*.08),
                       round(h*(.15 if b['aspect_ratio']=='9:16' else .08)),st['outline'],st['shadow'],st['box'])
    fade=r'{\fad(120,120)}' if st['animation']=='fade' else ''
    srt,vtt,events=[],['WEBVTT\n'],[]
    # Legendas já na timeline das cenas; ordem e sobreposição conferidas por checkplan.
    shift=0 if burned else bookend_seconds(p,'intro')
    for i,(c,(start,end)) in enumerate(zip(a['captions'],caption_spans(a['captions'])),1):
        words=[{**x,'start':x['start']+shift} for x in c['words']]
        start,end=start+shift,end+shift
        rows=caption_lines(words,b)
        plain='\n'.join(' '.join(words[j]['text'] for j in row) for row in rows)
        srt.append(f'{i}\n{stamp(start)} --> {stamp(end)}\n{plain}\n')
        vtt.append(f'{stamp(start,".")} --> {stamp(end,".")}\n{plain}\n')
        shown=[x['text'].upper() if st['uppercase'] else x['text'] for x in words]
        semantic={j for j,x in enumerate(words) if x['highlight']} if st['highlight']!='none' else set()
        steps=[(x['start'],words[j+1]['start'] if j+1<len(words) else end) for j,x in enumerate(words)]  # palavra falada
        if st['animation']=='karaoke' and st['highlight']!='none': parts=[(s,e,{j},None) for j,(s,e) in enumerate(steps)]
        elif st['animation']=='reveal': parts=[(s,e,semantic,j+1) for j,(s,e) in enumerate(steps)]
        else: parts=[(start,end,semantic,None)]
        events+=[(layer,s,e,name,fade+text) for s,e,marks,visible in parts for layer,name,text in marked_text(shown,marks,st,visible,rows)]
    return {'srt':'\n'.join(srt),'vtt':'\n'.join(vtt),'ass':ass_document(w,h,styles,events)}

def subtitles(p,b,a):
    # Arquivo de legenda em outputs/ no formato pedido (subtitles.file); gravada no vídeo, o .ass de trabalho em caches/, que é devolvido.
    out=None
    if sidecar(b):
        ext=b['formats']['subtitle']
        out=p/'outputs'/f'subtitles.{ext}'
        out.parent.mkdir(exist_ok=True)
        out.write_text(subtitle_contents(p,b,a)[ext],encoding='utf8')
    if b['subtitles']['burn_in']:
        out=p/'caches'/'subtitles.ass'
        out.parent.mkdir(exist_ok=True)
        out.write_text(subtitle_contents(p,b,a,burned=True)['ass'],encoding='utf8')
    return out

def overlays(p,b,a):
    w,h=frames(b)
    size=round(min(w,h)*.055)
    style=ass_style('Default',OVERLAY_FONT,size,'#FFFFFF',True,5,round(w*.08),round(h*.08),round(size*OUTLINE),round(size*SHADOW))
    events=[(0,o['start'],o['end'],'Default',
             r'{\an'+str(ALIGN[o.get('position','center')])+r'\c'+acol(o.get('color','#FFFFFF'))+'}'+aesc(o['text']))
            for o in a.get('overlays',[])]
    out=p/'caches/overlays.ass'
    out.write_text(ass_document(w,h,[style],events),encoding='utf8')
    return out

TRIM,ROUND=.2,.14  # caixa de destaque: aparo em cima e embaixo (a do libass tem a altura da linha) e arredondamento dos cantos

def assfilter(p,path,font):
    """Filtro que grava o ASS no quadro. O libass só desenha caixa de canto reto; com caixa de destaque (estilo Mark), a caixa
    vira máscara branca sobre preto, um desfoque com corte no meio do degradê arredonda os cantos sem mover as bordas retas, a
    máscara recorta uma camada na cor de destaque e o texto vem por cima. Antes de arredondar, um desfoque só vertical com corte
    no topo do degradê apara a caixa em cima e embaixo, para ela ficar retangular e justa nas letras. O libass não procura em subpastas: aponta para a pasta
    da família da fonte, baixada para caches/fonts/ da produção quando falta."""
    from .production import font_dir
    q=lambda x:str(x).replace(chr(39),chr(92)+chr(39))
    fonts=font_dir(p,font)
    burn=lambda f:f"ass='{q(f)}':fontsdir='{q(fonts)}'"
    path=Path(path)
    lines=path.read_text(encoding='utf8').splitlines()
    mark=lambda x:x.startswith('Dialogue:') and x.split(',')[3]=='Mark'
    if not any(map(mark,lines)): return burn(path)
    style=next(x for x in lines if x.startswith('Style: Mark,')).split(',')
    color,size=style[5],float(style[2])  # contorno da caixa em &HAABBGGRR&
    r,g,b=(int(color[i:i+2],16) for i in (8,6,4))
    white=','.join(style[:5]+[color[:4]+'FFFFFF&']+style[6:])  # mesma transparência: só a palavra em destaque acende
    mask,text=path.with_suffix('.mask.ass'),path.with_suffix('.text.ass')
    mask.write_text('\n'.join(white if x.startswith('Style: Mark,') else x for x in lines
                              if not x.startswith('Dialogue:') or mark(x))+'\n',encoding='utf8')
    text.write_text('\n'.join(x for x in lines if not mark(x))+'\n',encoding='utf8')
    return (f"split=3[base][mask][color];[mask]lutrgb=r=0:g=0:b=0,{burn(mask)},format=gbrp,extractplanes=g,lut=y='if(gte(val\\,128)\\,255\\,0)',avgblur=sizeX=1:sizeY={round(size*TRIM)},"
            f"lut=y='if(gte(val\\,250)\\,255\\,0)',gblur=sigma={size*ROUND:.2f},"
            f"lut=y='clip((val-128)*3+128\\,0\\,255)'[round];[color]lutrgb=r={r}:g={g}:b={b}[fill];[fill][round]alphamerge[box];"
            f"[base][box]overlay,{burn(text)}")

def crop_filter(w,h):
    return f'scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1'


ZOOM=.12  # aproximação máxima do movimento de imagem; a panorâmica usa essa sobra para andar de lado

def image_motion_filter(w,h,fps,n,motion):
    """Same crop, zoom and pan for both preview endpoints and the actual render."""
    base=crop_filter(w,h)
    z={'static':'1','zoom_in':f'1+{ZOOM}*on/{max(1,n-1)}','zoom_out':f'{1+ZOOM}-{ZOOM}*on/{max(1,n-1)}','pan_left':f'{1+ZOOM}',
       'pan_right':f'{1+ZOOM}'}[motion]
    x={'pan_left':f'(iw-iw/zoom)*(1-on/{max(1,n-1)})','pan_right':f'(iw-iw/zoom)*on/{max(1,n-1)}'}.get(motion,'(iw-iw/zoom)/2')
    return base+f',scale={w*2}:{h*2},zoompan=z={z}:x={x}:y=(ih-ih/zoom)/2:d={n}:s={w}x{h}:fps={fps}'

EFFECT_DURATION={'flash':.3,'flash_red':.4,'fade_in':.6,'fade_out':.6}  # padrão; os demais vão até o fim da cena

def effect_window(e,length):
    """Início e fim do efeito em segundos desde o início da cena; fade_in começa no início e fade_out termina no fim."""
    d=e.get('duration',EFFECT_DURATION.get(e['type']))
    if e['type']=='fade_out': return length-d,length
    start=0 if e['type']=='fade_in' else e.get('start',0)
    return start,start+(d if d is not None else length-start)

def effect_filter(e,length,w,h):
    """Filtro FFmpeg do efeito, ligado só na janela dele (enable) e sem mudar o tamanho do quadro."""
    s,end=effect_window(e,length)
    on=f"enable='between(t,{s:.3f},{end:.3f})'"
    box=lambda color,steps:','.join(f"drawbox=x=0:y=0:w=iw:h=ih:color={color}@{alpha}:t=fill:enable='between(t,{s+i*(end-s)/len(steps):.3f},"
                                    f"{s+(i+1)*(end-s)/len(steps):.3f})'" for i,alpha in enumerate(steps))  # clarão que se apaga
    shift=max(2,w//160)
    return {
        'shake':f"crop=w=iw*0.96:h=ih*0.96:x='(iw-ow)/2*(1+(0.6*sin(t*41)+0.4*sin(t*97))*between(t,{s:.3f},{end:.3f}))'"
                f":y='(ih-oh)/2*(1+(0.6*sin(t*53+1.3)+0.4*sin(t*89))*between(t,{s:.3f},{end:.3f}))',scale={w}:{h},setsar=1",
        'flash':box('white',(.85,.45,.15)),
        'flash_red':box('0xE02020',(.5,.3,.12)),
        'glitch':f"rgbashift=rh=-{shift}:bh={shift}:gv={shift//2}:enable='between(t,{s:.3f},{end:.3f})*lt(mod(n,5),3)',"
                 f"noise=alls=30:allf=t:{on}",
        'blur':f'gblur=sigma={max(2,w/160):.1f}:{on}',
        'grayscale':f'hue=s=0:{on}',
        'vignette':f'vignette=angle=PI/4:{on}',
        'grain':f'noise=alls=14:allf=t:{on}',
        'darken':f'eq=brightness=-0.08:saturation=0.9:{on}',
        'fade_in':f'fade=t=in:st={s:.3f}:d={end-s:.3f}',
        'fade_out':f'fade=t=out:st={s:.3f}:d={end-s:.3f}',
    }[e['type']]

# Mesma matriz, faixa e marcação de cor em todo trecho: marcações diferentes na mesma cena reiniciam o grafo da junção.
# Mesmas propriedades de cor em todo quadro (imagem e clipe diferem em primárias, transferência e posição do croma): se mudarem
# no meio, o FFmpeg reinicia o grafo de transições e o vídeo sai cortado.
SEGMENT_COLOR=(',scale=out_color_matrix=bt601:out_range=tv,format=yuv420p,'
               'setparams=range=tv:colorspace=bt470bg:color_primaries=bt709:color_trc=bt709:chroma_location=left')

def render_scene(p,b,s):
    from .production import config, digest, duration, engine_hash, execff, filehash, local, read, require, write
    w,h=frames(b)
    fps=config('rendering')['fps']
    work=p/'caches'/f'scene_{s["id"]}'
    work.mkdir(parents=True,exist_ok=True)
    clips=[]
    key=digest({'engine':engine_hash(),'scene':{'id':s['id'],'visuals':s['visuals'],'effects':s.get('effects',[])},'frames':[w,h],
                'render':config('rendering'),
                'inputs':[(v['path'],filehash(local(p,v['path']))) for v in s['visuals']]})
    marker=work/'signature.json'
    cached=work/'output.mp4'
    if marker.is_file() and cached.is_file() and read(marker)=={'key':key,'file':filehash(cached)}: return cached
    for i,v in enumerate(s['visuals']):
        src=local(p,v['path'])
        dst=work/f'visual_{i}.mp4'
        d=v['duration']
        n=max(1,round(d*fps))
        if v['kind']=='image':
            vf=image_motion_filter(w,h,fps,n,v['motion'])+SEGMENT_COLOR
            execff('-i',src,'-vf',vf,'-frames:v',n,'-an','-c:v','libx264','-pix_fmt','yuv420p',dst)
        else:
            ss=v.get('source_start',0)
            require(duration(src)+.001>=ss+d,'Vídeo mais curto que o planejado: '+str(src))
            execff(*(['-ss',ss] if ss else []),'-i',src,'-frames:v',n,'-vf',crop_filter(w,h)+f',fps={fps}'+SEGMENT_COLOR,'-an','-c:v','libx264','-pix_fmt','yuv420p',dst)
        clips.append(dst)
    concat=work/'concat.txt'
    concat.write_text(''.join(f"file '{x.name}'\n" for x in clips))
    visual=work/'visual.mp4'
    execff('-f','concat','-safe','1','-i',concat,'-c','copy',visual)
    out=work/'output.mp4'
    if s.get('effects'):
        from .timeline import scene_duration
        chain=','.join(effect_filter(e,scene_duration(s),w,h) for e in s['effects'])
        execff('-i',visual,'-vf',chain,'-an','-c:v','libx264','-pix_fmt','yuv420p',out)
    else: os.replace(visual,out)
    write(marker,{'key':key,'file':filehash(out)})
    return out

def render(p,b,a,cat):
    from .production import config, execff, require
    from .timeline import audio_graph, bookends, caption_style, normalize_timing, scene_duration, timeline
    from .validation import prerender
    prerender(p,b,a,cat)
    a=normalize_timing(a)
    outs=[render_scene(p,b,x) for x in a['scenes']]
    work=p/'caches'
    current=outs[0]
    length=scene_duration(a['scenes'][0])
    if len(outs)>1 and all(x['transition']['type']=='cut' for x in a['scenes']):
        current=work/'joined.mp4'
        listing=work/'join.txt'
        listing.write_text(''.join(f"file '{x.relative_to(work).as_posix()}'\n" for x in outs))
        execff('-f','concat','-safe','1','-i',listing,'-c','copy',current)
    elif len(outs)>1:
        current=work/'joined.mp4'
        # xfade exige a mesma base de tempo nas duas entradas e o concat sai em AVTB: base de um quadro em tudo
        # mantém os tempos exatos (com AVTB o arredondamento desloca a fusão em um quadro).
        tb=f'settb=1/{config("rendering")["fps"]}'
        filters=[f'[{i}:v]{tb}[t{i}]' for i in range(len(outs))]
        vl='[t0]'
        for i in range(1,len(outs)):
            tr=a['scenes'][i]['transition']
            d=tr['duration']
            nv=f'[v{i}]'
            if d==0: filters.append(f'{vl}[t{i}]concat=n=2:v=1:a=0,{tb}{nv}')
            else: filters.append(f'{vl}[t{i}]xfade=transition={tr["type"]}:duration={d}:offset={length-d}{nv}')
            vl=nv
            length+=scene_duration(a['scenes'][i])-d
        execff(*sum((['-i',str(x)] for x in outs),[]),'-filter_complex',';'.join(filters),'-map',vl,'-an','-c:v','libx264','-pix_fmt',
               'yuv420p',current)
    output=p/'outputs'
    require(not output.is_symlink(),'Pasta outputs insegura')
    output.mkdir(exist_ok=True)
    ext=b['formats']['video']
    vf=[]
    if b['subtitles']['enabled']:
        out=subtitles(p,b,a)
        if b['subtitles']['burn_in']: vf=['-vf',assfilter(p,out,caption_style(b)['font'])]
    if a.get('overlays'):
        filt=assfilter(p,overlays(p,b,a),OVERLAY_FONT)
        vf=['-vf',vf[1]+','+filt] if vf else ['-vf',filt]
    mark=watermark_filter(p,b,vf[1] if vf else None)
    if mark: vf=['-vf',mark]
    codecs=(['-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart'] if ext=='mp4'
            else ['-c:v','libvpx-vp9','-crf','30','-b:v','0','-c:a','libopus'])
    ends=bookends(p)
    final=output/f'video.{ext}'
    if ends: target,body_codecs=work/'body.mkv',['-c:v','libx264','-crf','10','-pix_fmt','yuv420p','-c:a','pcm_s16le']
    else: target,body_codecs=final,codecs
    if not vf: body_codecs=['-c:v','copy',*body_codecs[body_codecs.index('-c:a'):]]  # sem texto gravado, a imagem já está pronta
    length=timeline(a)[1]
    args,probe_graph=audio_graph(p,a,length,loudnorm_filter())  # 1ª passada mede, 2ª normaliza (loudnorm linear)
    graph=audio_graph(p,a,length,loudnorm_filter(loudness('-i',current,*args,'-filter_complex',probe_graph,'-map','[a]')))[1]
    execff('-i',current,*args,'-filter_complex',graph,'-map','0:v','-map','[a]',*vf,'-t',length,*body_codecs,target)
    if ends: join_bookends(p,b,ends,target,final,codecs)
    if b['thumbnail']: thumbnail(p,b,a)
    credits = credit_text(b,a,cat)
    path = output/'credits.txt'
    if credits: path.write_text(credits,encoding='utf8')
    elif path.exists(): path.unlink()
    kit=output/'publishing.md'
    if b['publishing_kit']: kit.write_text(publishing_text(p,b,a,cat),encoding='utf8')
    elif kit.exists(): kit.unlink()
    return output

def watermark_filter(p,b,chain):
    """Grafo do -vf com a marca d'água do canal por cima de chain (legendas e textos gravados); chain quando o canal não tem
    marca d'água. Só no vídeo: abertura, encerramento e capa ficam sem ela."""
    from .production import config, watermark
    f=watermark(p)
    if not f: return chain
    t=config('rendering')['watermark']
    w,h=frames(b)
    size,m=round(min(w,h)*t['size']),round(min(w,h)*t['margin'])
    v,hz_=t['position'].split('_')
    x,y={'left':str(m),'right':f'W-w-{m}'}[hz_],{'top':str(m),'bottom':f'H-h-{m}'}[v]
    q=lambda s:str(s).replace(chr(92),chr(92)*2).replace(chr(39),chr(92)+chr(39)).replace(':',chr(92)+':')
    return (f"[in]{chain or 'null'}[wmbase];movie='{q(f)}',scale={size}:-1,format=rgba,colorchannelmixer=aa={t['opacity']}[wm];"
            f"[wmbase][wm]overlay={x}:{y}:format=auto[out]")

def bookend_segment(p,b,name,src,seconds):
    """Vinheta no quadro (recorte central), no fps e no volume final do vídeo; sem áudio próprio, silêncio."""
    from .production import config, execff, hz, probe
    w,h=frames(b)
    fps=config('rendering')['fps']
    out=p/'caches'/f'bookend_{name}.mkv'
    vf=crop_filter(w,h)+f',fps={fps}'+SEGMENT_COLOR
    pcm=['-c:v','libx264','-crf','10','-pix_fmt','yuv420p','-c:a','pcm_s16le','-ar',hz(),'-ac',2]
    if any(x['codec_type']=='audio' for x in probe(src)['streams']):
        af=f'aformat=sample_rates={hz()}:channel_layouts=stereo,apad,atrim=duration={seconds}'
        af+=loudnorm_filter(loudness('-i',src,'-vn','-af',af+loudnorm_filter()))
        execff('-i',src,'-map','0:v:0','-map','0:a:0','-vf',vf,'-af',af,'-frames:v',round(seconds*fps),'-t',seconds,*pcm,out)
    else:
        execff('-i',src,'-f','lavfi','-t',seconds,'-i',f'anullsrc=r={hz()}:cl=stereo','-map','0:v:0','-map','1:a','-vf',vf,
               '-frames:v',round(seconds*fps),'-t',seconds,*pcm,out)
    return out

def join_bookends(p,b,ends,body,final,codecs):
    """Abertura, vídeo e encerramento em sequência, com corte seco, no formato final."""
    from .production import config, execff, hz
    parts=[bookend_segment(p,b,n,f,t) for n,f,t in ends if n=='intro']+[body]
    parts+=[bookend_segment(p,b,n,f,t) for n,f,t in ends if n=='outro']
    tb=f'settb=1/{config("rendering")["fps"]}'
    graph=''.join(f'[{i}:v]{SEGMENT_COLOR[1:]},setsar=1,{tb},setpts=PTS-STARTPTS[v{i}];'
                  f'[{i}:a]aformat=sample_rates={hz()}:channel_layouts=stereo,asetpts=PTS-STARTPTS[a{i}];' for i in range(len(parts)))
    graph+=''.join(f'[v{i}][a{i}]' for i in range(len(parts)))+f'concat=n={len(parts)}:v=1:a=1[v][a]'
    execff(*sum((['-i',str(x)] for x in parts),[]),'-filter_complex',graph,'-map','[v]','-map','[a]',*codecs,final)

def loudness(*args):
    """Medição EBU R128 (loudnorm em análise) do áudio de args; None quando é silêncio (abaixo do portão de -70 LUFS)."""
    from .production import ffbin
    err=subprocess.run([ffbin('ffmpeg'),'-hide_banner','-nostats','-filter_threads','1','-filter_complex_threads','1',*map(str,args),
                        '-f','null','-'],capture_output=True,text=True,check=True).stderr
    data=json.loads(err[err.rindex('{'):err.rindex('}')+1])
    return None if data['input_i'] in ('-inf','inf') or float(data['input_i'])<-70 else data

def loudnorm_filter(measured=False):
    """Trecho do grafo de áudio: sem argumento, mede; com a medição, normaliza ao alvo de rendering.json (linear quando cabe
    no pico, senão o loudnorm comprime); None (silêncio) não mexe."""
    from .production import config, hz
    t=config('rendering')['loudness']
    base=f",loudnorm=I={t['integrated_lufs']}:TP={t['true_peak_db']}:LRA={t['range_lu']}"
    if measured is False: return base+':print_format=json'
    if measured is None: return ''
    return (base+f":measured_I={measured['input_i']}:measured_TP={measured['input_tp']}:measured_LRA={measured['input_lra']}"
            f":measured_thresh={measured['input_thresh']}:offset={measured['target_offset']}:linear=true,aresample={hz()}")

CRITERIA={'curiosity':'Curiosidade','visual_impact':'Impacto visual','emotion':'Emoção','value':'Valor para quem assiste',
          'click_potential':'Potencial de clique'}
AI_MEDIA={'voice':'voz','image':'imagens','reference':'imagens','video':'vídeo','thumbnail':'capa','music':'música','sfx':'efeitos sonoros'}

def clock(t):
    t=int(t)
    return f'{t//3600}:{t//60%60:02}:{t%60:02}' if t>=3600 else f'{t//60}:{t%60:02}'

def ai_media(p,a,cat):
    # O que aparece ou se ouve no resultado e foi gerado por IA, pelo tipo da operação registrada.
    from .production import state
    shown=({v['path'] for s in a['scenes'] for v in s['visuals']}|{t['path'] for t in a.get('soundtrack',[])}
           |({a['thumbnail']['path']} if a['thumbnail'] else set()))
    ops=state(p).get('operations',{}) if (p/'state.json').exists() else {}
    kinds={AI_MEDIA[ops[e['operation']]['operation']['kind']] for entries in cat.values() for e in entries
           if e['path'] in shown and e['source']=='ai' and e.get('operation') in ops}
    return [x for x in dict.fromkeys(AI_MEDIA.values()) if x in kinds]

def publishing_text(p,b,a,cat):
    """Kit de publicação (outputs/publishing.md), genérico para qualquer plataforma: textos do plano e dados que o motor deriva
    (capítulos, aviso de IA, créditos e arquivos)."""
    from .timeline import bookend_seconds, final_length, timeline
    k=a['publishing']
    rows=['# Kit de publicação','Gerado pelo 7VID a partir do plano. Revise antes de postar; nada é publicado automaticamente.',
          '## Título\n'+k['titles'][0]+('\n\nAlternativas para testar:\n'+'\n'.join('- '+x for x in k['titles'][1:]) if k['titles'][1:] else ''),
          '## Descrição\n'+k['description'].strip()]
    intro=bookend_seconds(p,'intro')
    starts={s['id']:t+intro if t else 0 for s,t in timeline(a)[0]}  # a abertura fica no primeiro capítulo, que começa em 0:00
    if k.get('chapters'): rows.append('## Capítulos\n'+'\n'.join(f'{clock(starts[c["scene_id"]])} {c["title"]}' for c in k['chapters']))
    if k.get('tags'): rows.append('## Tags\n'+', '.join(k['tags']))
    if k.get('hashtags'): rows.append('## Hashtags\n'+' '.join(k['hashtags']))
    if k.get('comments'): rows.append('## Comentários prontos\n'+'\n'.join('- '+x for x in k['comments']))
    media=ai_media(p,a,cat)
    rows.append('## Conteúdo gerado por IA\n'+(f'Gerado por IA neste vídeo: {", ".join(media[:-1])+" e "+media[-1] if len(media)>1 else media[0]}. '
                                               'Quando a plataforma pedir, marque a opção de conteúdo alterado ou sintético.'
                                               if media else 'Nenhuma mídia do vídeo foi gerada por IA.'))
    credits=credit_text(b,a,cat)
    if credits: rows.append('## Créditos\nInclua na descrição quando a licença pedir:\n'+credits.strip())
    mb=lambda f:f'{f.stat().st_size/1e6:.1f} MB'.replace('.',',')
    seconds=f'{final_length(p,a):.1f}'.replace('.',',')
    notes={'video':lambda f:f'{"×".join(map(str,frames(b)))} ({b["aspect_ratio"]}), {seconds} s, {mb(f)}'
                           +('; legenda gravada no vídeo' if b['subtitles']['enabled'] and b['subtitles']['burn_in'] else ''),
           'thumbnail':lambda f:f'capa {"×".join(map(str,frames(b,b["thumbnail_style"]["aspect_ratio"])))} '
                               f'({b["thumbnail_style"]["aspect_ratio"]}), {mb(f)}',
           'subtitles':lambda f:'legenda em arquivo, para enviar junto com o vídeo',
           'credits':lambda f:'créditos de terceiros'}
    rows.append('## Arquivos\n'+'\n'.join(f'- {f.name}: {notes[f.stem](f)}' for f in expected(p,b) if f.stem in notes))
    if k.get('assessment'):
        scores=[x['score'] for x in k['assessment']]
        rows.append('## Avaliação da ideia\nOpinião editorial de 1 a 5, registrada antes de gastar; não é métrica de audiência.\n\n'
                    '| Critério | Nota | Por quê |\n|---|---|---|\n'
                    +'\n'.join(f'| {CRITERIA[x["criterion"]]} | {x["score"]} | {x["note"]} |' for x in k['assessment'])
                    +f'\n\nSoma: {sum(scores)} de {5*len(scores)}.')
    if k.get('tips'): rows.append('## Dicas para postar\n'+'\n'.join('- '+x for x in k['tips']))
    return '\n\n'.join(rows)+'\n'


def thumbnail_marks(th):
    """Índices das palavras da capa em destaque: cada trecho de highlight casa com palavras seguidas do texto,
    sem diferenciar maiúsculas nem pontuação; todas as ocorrências ficam em destaque."""
    from .production import require
    from .timeline import normalized_text
    words=[normalized_text(x) for x in th['text'].split()]
    marks=set()
    for phrase in th.get('highlight',[]):
        target=[normalized_text(x) for x in phrase.split()]
        found=[i for i in range(len(words)-len(target)+1) if all(target) and words[i:i+len(target)]==target]
        require(target and found,'Destaque da capa não aparece no texto: '+phrase)
        for i in found: marks.update(range(i,i+len(target)))
    return marks

def thumbnail_ass(p,b,a):
    """Texto da capa em ASS, com destaque, na posição e na proporção da capa; None quando a capa não tem texto.

    Nos cantos, a margem do lado oposto deixa o bloco com cerca de metade da largura (mais largo em capa quadrada ou vertical)."""
    th,t=a['thumbnail'],b['thumbnail_style']
    lines=[x.split() for x in th['text'].split('\n') if x.split()]
    if not lines: return None
    w,h=frames(b,t['aspect_ratio'])
    size=round(min(w,h)*THUMB_SIZE[t['size']])
    words=[x.upper() if t['uppercase'] else x for line in lines for x in line]
    rows=[range(sum(map(len,lines[:i])),sum(map(len,lines[:i+1]))) for i in range(len(lines))] if len(lines)>1 else None
    near,far=round(w*.06),round(w*(.42 if w>h else .2))
    margin={'left':(near,far),'right':(far,near)}.get(t['position'].split('_')[-1],round(w*.08))
    style={**t,'accent':accent(p,a,t['accent'])}
    styles=text_styles(t['font'],size,t['primary'],style['accent'],True,THUMB_ALIGN[t['position']],margin,round(h*.12),THUMB_OUTLINE,True)
    return ass_document(w,h,styles,[(layer,0,10,name,text) for layer,name,text in marked_text(words,thumbnail_marks(th),style,rows=rows)])

QUALITY={'jpg':[['-q:v',q] for q in (2,3,4,6,8,11,15,20,25,31)],'webp':[['-quality',q] for q in (90,80,70,60,50,40,30)],
         'png':[[],['-pred','mixed']]}  # da melhor para a menor; o PNG só tenta a compressão sem perdas mais forte

def thumbnail(p,b,a):
    # Capa na proporção própria (aumenta/diminui e recorta ao centro); texto curto composto localmente, nunca gerado pela IA.
    # Com max_mb, JPG e WebP baixam a qualidade até caber; PNG que não couber é recusado.
    from .production import execff, local, require
    t=b['thumbnail_style']
    ext=b['formats']['thumbnail']
    vf=crop_filter(*frames(b,t['aspect_ratio']))
    text=thumbnail_ass(p,b,a)
    if text:
        f=p/'caches/thumbnail.ass'
        f.parent.mkdir(exist_ok=True)
        f.write_text(text,encoding='utf8')
        vf+=','+assfilter(p,f,t['font'])
    out=p/'outputs'/f'thumbnail.{ext}'
    for quality in QUALITY[ext] if t['max_mb'] else QUALITY[ext][:1]:
        execff('-i',local(p,a['thumbnail']['path']),'-vf',vf,'-frames:v','1',*quality,out)
        if not t['max_mb'] or out.stat().st_size<=t['max_mb']*1e6: return
    require(False,f'Capa com {out.stat().st_size/1e6:.1f} MB passa do limite de {t["max_mb"]} MB'+(': use jpg ou webp' if ext=='png' else ''))

def credit_text(b,a,cat):
    from .assets import used
    paths=used(b,a)
    return ''.join(f"{e['path']} — {e['attribution']}\n"
                   for entries in cat.values() for e in sorted(entries,key=lambda x:x['path'])
                   if e['path'] in paths and e.get('attribution'))


def sidecar(b):
    # Arquivo de legenda à parte: escolha do usuário (subtitles.file), gravada ou não no vídeo.
    return b['subtitles']['enabled'] and b['subtitles']['file']

def expected(p,b):
    from .production import require
    require((p/'outputs').is_dir() and not (p/'outputs').is_symlink(),'Pasta outputs insegura')
    files=[p/'outputs'/f'video.{b["formats"]["video"]}']
    if b['thumbnail']: files.append(p/'outputs'/f'thumbnail.{b["formats"]["thumbnail"]}')
    if sidecar(b): files.append(p/'outputs'/f'subtitles.{b["formats"]["subtitle"]}')
    if (p/'outputs/credits.txt').exists(): files.append(p/'outputs/credits.txt')
    if b['publishing_kit']: files.append(p/'outputs/publishing.md')
    return files

def verify(p,b,a,decode=True):
    from .production import config, ffbin, filehash, probe, read, require
    from .timeline import final_length, framecount
    cat=read(p/'production.json').get('assets',{}) if (p/'production.json').exists() else None
    if cat is not None:
        credits=credit_text(b,a,cat)
        credit_path=p/'outputs/credits.txt'
        require((not credits and not credit_path.exists())
                or (bool(credits)
                    and credit_path.is_file()
                    and not credit_path.is_symlink()
                    and credit_path.read_text(encoding='utf8')==credits),
                'Atribuição final ausente ou divergente')
    files=expected(p,b)
    require(all(f.is_file() and not f.is_symlink() and f.stat().st_size>0 for f in files),'Arquivos finais ausentes ou inseguros')
    info=probe(files[0])
    v=next(x for x in info['streams'] if x['codec_type']=='video')
    require([v['width'],v['height']]==frames(b),'Dimensões do vídeo erradas')
    require(any(x['codec_type']=='audio' for x in info['streams']),'Vídeo sem áudio')
    d=float(info['format']['duration'])
    length=final_length(p,a)
    require(abs(d-length)<=1/config('rendering')['fps']+.002,'Duração final diferente da timeline')
    fps=config('rendering')['fps']
    rate=v['avg_frame_rate'].split('/')
    require(int(rate[1]) and abs(int(rate[0])/int(rate[1])-fps)<.05,'FPS diferente do esperado')
    n=v.get('nb_frames')
    if not n or n=='N/A':
        n=json.loads(subprocess.check_output([ffbin('ffprobe'),'-v','error','-select_streams','v:0','-count_frames','-show_entries',
                                              'stream=nb_read_frames','-of','json',str(files[0])]))['streams'][0]['nb_read_frames']
    require(int(n)==framecount(length),'Número de quadros diferente da timeline')
    require(not b['duration_seconds'] or int(n)/fps<=b['duration_seconds']+1e-9,'Vídeo final passa da duração pedida')
    if b['thumbnail']:
        t=next(x for x in probe(files[1])['streams'] if x['codec_type']=='video')
        require([t['width'],t['height']]==frames(b,b['thumbnail_style']['aspect_ratio']),'Dimensões da capa erradas')
        limit=b['thumbnail_style']['max_mb']
        require(not limit or files[1].stat().st_size<=limit*1e6,f'Capa passa do limite de {limit} MB')
    if sidecar(b):
        ext=b['formats']['subtitle']
        require((p/'outputs'/f'subtitles.{ext}').read_text(encoding='utf8')==subtitle_contents(p,b,a)[ext],
                'Conteúdo da legenda exportada divergente')
    if b['publishing_kit']:
        require((p/'outputs/publishing.md').read_text(encoding='utf8')==publishing_text(p,b,a,cat or {}),
                'Kit de publicação divergente do plano')
    if decode:
        subprocess.run([ffbin('ffmpeg'),'-v','error','-xerror','-i',str(files[0]),'-f','null','-'],check=True)
        t=config('rendering')['loudness']
        m=loudness('-i',files[0],'-vn','-af',loudnorm_filter()[1:])
        require(not m or (abs(float(m['input_i'])-t['integrated_lufs'])<=t['tolerance_lu']
                          and float(m['input_tp'])<=t['true_peak_db']+t['tolerance_lu']),
                f'Volume final fora do alvo de {t["integrated_lufs"]} LUFS'+(f' (medido {m["input_i"]} LUFS, pico {m["input_tp"]} dBTP)' if m else ''))
    return {f.name:filehash(f) for f in files}

def storyboard(p,b,a,cat):
    from .approvals import boardpaths, storyboard_hash
    from .assets import requireassets
    from .production import config, execff, filehash, local, write
    from .timeline import framecount
    from .validation import verify_media
    scenes,refs=boardpaths(b,a)
    requireassets(p,cat,set(scenes)|set(refs))
    verify_media(p,cat,set(scenes)|set(refs))
    work=p/'caches'
    work.mkdir(exist_ok=True)
    fw,fh=frames(b)
    cw=320 if fw>=fh else 240
    ch=2*round(cw*fh/fw/2)
    cols=4 if fw>=fh else 3
    page_size=cols*4
    pages=[]
    for old in work.glob('storyboard_*.png'): old.unlink()
    fps=config('rendering')['fps']
    tiles=[]
    for position,sc in enumerate(a['scenes'],1):
        for vi,v in enumerate(sc['visuals'],1):
            path=v.get('still',v['path'])
            n=framecount(v['duration'])
            base={'scene':sc['id'],'position':position,'visual':vi,'path':path}
            if v['kind']=='image' and v.get('motion')!='static' and n>1:
                tiles.extend([{**base,'endpoint':endpoint,'motion':v['motion'],'n':2} for endpoint in ('start','end')])
            elif v['kind']=='video' and not v.get('still') and n>1:
                ss=v.get('source_start',0)
                tiles.extend([{**base,'endpoint':'start','seek':ss},{**base,'endpoint':'end','seek':ss+(n-1)/fps}])
            else: tiles.append({**base,'endpoint':'start'})
    groups=[('scenes',tiles),('references',[{'path':r,'endpoint':'reference'} for r in refs])]
    page_tiles={}
    for group,entries in groups:
        for start in range(0,len(entries),page_size):
            thumbs=[]
            batch=entries[start:start+page_size]
            for i,tile in enumerate(batch):
                dst=work/f'story_{i:04}.png'
                path=tile['path']
                vf=(crop_filter(fw,fh)+f',scale={cw}:{ch}' if group=='scenes'
                    else f'scale={cw}:{ch}:force_original_aspect_ratio=decrease,pad={cw}:{ch}:(ow-iw)/2:(oh-ih)/2')
                if tile.get('motion'):
                    vf=image_motion_filter(fw,fh,fps,tile['n'],
                                           tile['motion'])+f",select=eq(n\\,{0 if tile['endpoint']=='start' else 1}),scale={cw}:{ch}"
                args=['-ss',str(tile['seek'])] if tile.get('seek') else []
                execff(*args,'-i',local(p,path),'-vf',vf,'-frames:v','1',dst)
                thumbs.append(dst)
            layout='|'.join(f'{i%cols*cw}_{i//cols*ch}' for i in range(len(thumbs)))
            inputs=sum((['-i',str(x)] for x in thumbs),[])
            page=work/f'storyboard_{group}_{start//page_size+1:03}.png'
            execff(*inputs,'-filter_complex',f'xstack=inputs={len(thumbs)}:layout={layout}:fill=black' if len(thumbs)>1 else 'null',
                   '-frames:v','1',page)
            pages.append(page)
            page_tiles[page.name]=batch
            for x in thumbs: x.unlink()
    write(work/'storyboard.json',
          {'assets':storyboard_hash(p,b,a),'pages':{x.name:filehash(x) for x in pages},'tiles':page_tiles,
           'scene_order':[{'scene':sc['id'],'name':sc['name'],'transition':sc['transition'],'effects':sc.get('effects',[]),
                           'visuals':sc['visuals']} for sc in a['scenes']],
           'references':refs})
    return [str(x) for x in pages]
