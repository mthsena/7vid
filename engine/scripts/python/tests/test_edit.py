"""Edição local: legenda exibida (display e quebras), efeitos, transições, volume final, kit de publicação e opções da capa."""
import copy, datetime as dt, json, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import approvals, budget, production, rendering, timeline, validation
import isolation  # noqa: F401  vinhetas reais fora dos testes
from provider_fixture import ai_speech

FIXTURE=Path(__file__).resolve().parent/'fixtures/production.json'
LOOKS=production.read(Path(__file__).resolve().parent/'fixtures/caption_looks.json')['looks']
NEW_TRANSITIONS=['fadegrays','wiperight','slideleft','slideright','zoomin','hblur','radial','circleopen','pixelize']
EFFECTS=['shake','flash','flash_red','glitch','blur','grayscale','vignette','grain','darken','fade_in','fade_out']


class Edit(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.p=Path(self.tmp.name)
        self.d=production.read(FIXTURE)
        self.d['quote'].update(expires_at=(production.now()+dt.timedelta(hours=1)).isoformat(),available_credits=1000)
        self.b,self.a,self.cat=self.d['brief'],self.d['plan'],self.d['assets']
        production.briefdefaults(self.b)

    def tearDown(self): self.tmp.cleanup()

    def image(self,path,color='navy'):
        f=self.p/path
        f.parent.mkdir(parents=True,exist_ok=True)
        production.execff('-f','lavfi','-i',f'color=c={color}:s=64x64','-frames:v',1,'-threads',1,f)
        self.cat['images'].append({'path':path,'source':'local','license':'teste','sha256':production.filehash(f)})

    def speech(self,words,display=None,style=LOOKS['dynamic']):
        """Fala sintética com os tempos dados (0,3 s por palavra, sem pausa), catalogada e sincronizada."""
        self.b.update(voices=['aline'],aspect_ratio='9:16')
        self.b['subtitles'].update(enabled=True,highlight='none',**style)
        f=self.p/'assets/audios/voz.wav'
        f.parent.mkdir(parents=True,exist_ok=True)
        production.execff('-f','lavfi','-i','sine=frequency=440:sample_rate=48000','-t',3.9,f)
        timed=[{'text':w,'start':round(i*.3,3),'end':round(i*.3+.25,3)} for i,w in enumerate(words.split())]
        self.cat['audios']=[{'path':'assets/audios/voz.wav','sha256':production.filehash(f),'words':timed}]
        self.ops=ai_speech(self.cat['audios'][0],'fala','aline',words,self.b['language'],self.p)
        self.a['scenes'][0]['narration']=[{'id':'fala','voice':'aline','text':words,**({'display':display} if display else {})}]
        self.a['scenes'][0]['visuals'][0]['duration']=4
        self.a['soundtrack']=[{'path':'assets/audios/voz.wav','role':'narration','speech_id':'fala','scene_id':'001','start':0,'volume':1}]
        self.a['captions']=timeline.sync_captions(self.p,self.b,self.a,self.cat)
        return [' '.join(w['text'] for w in c['words']) for c in self.a['captions']]

    def render(self):
        budget_=budget.quote_budget(self.d['quote'],self.b,self.a,cat=self.cat)
        production.write(self.p/'production.json',self.d)  # verify lê o catálogo gravado (mídia de IA entra no kit)
        production.save(self.p,{'operations':getattr(self,'ops',{}),'script_approval':approvals.planhash(self.b,self.a),'budget':budget_,
                                'budget_approval':production.digest(budget_),'storyboard_approval':approvals.storyboard_hash(self.p,self.b,self.a)})
        rendering.render(self.p,self.b,self.a,self.cat)
        return rendering.verify(self.p,self.b,self.a)

    def test_blocks_never_end_on_article_or_preposition(self):
        self.assertEqual(self.speech('Sabia que o grão de café é uma semente?'),
                         ['Sabia que','o grão','de café é','uma semente?'])  # e não "Sabia que o / grão de café / é uma semente?"
        self.assertEqual(self.speech('Ela nasce dentro de uma fruta, a cereja do café.'),
                         ['Ela nasce dentro','de uma fruta,','a cereja','do café.'])
        words=[{'text':w} for w in 'Quando a luz voltou ele ainda estava sentado no chão da cozinha com a lanterna'.split()]
        self.b['subtitles'].update(LOOKS['classic'])
        rows=timeline.caption_lines(words,self.b)
        self.assertGreater(len(rows),1)
        self.assertFalse(any(timeline.weak_ending(words[r[-1]],self.b) for r in rows[:-1]))
        self.assertTrue(timeline.weak_ending({'text':'de'},self.b))
        self.assertFalse(timeline.weak_ending({'text':'de,'},self.b))  # pontuação já fecha o trecho

    def test_display_shows_digits(self):
        captions=self.speech('A cento e setenta quilômetros por hora.',{'cento e setenta quilômetros por hora':'170 km/h'},LOOKS['classic'])
        self.assertEqual(captions,['A 170 km/h.'])
        shown=self.a['captions'][0]['words'][1]
        self.assertEqual((shown['start'],shown['end']),(.3,2.05))  # do início de "cento" ao fim de "hora."
        timeline.validate_audio(self.p,self.b,timeline.normalize_timing(self.a),self.cat)
        self.image('assets/images/scene_001.png')
        self.image('assets/images/scene_002.png')
        self.a['scenes'][0]['narration'][0]['display']={'duzentos':'200'}
        self.assertRaisesRegex(ValueError,'display não aparece',validation.checkplan,self.p,self.b,self.a,self.cat)
        h=approvals.planhash(self.b,self.a)
        self.a['scenes'][0]['narration'][0]['display']={'setenta':'70'}
        self.assertNotEqual(approvals.planhash(self.b,self.a),h)  # texto exibido faz parte do roteiro aprovado

    def test_effects_and_transitions_render(self):
        self.b.update(duration_seconds=None,thumbnail=False,publishing_kit=False)
        self.a.update(thumbnail=None,overlays=[])
        self.a.pop('publishing')
        self.image('assets/images/scene_001.png')
        self.image('assets/images/scene_002.png','teal')
        effects=[{'type':t,'start':i*.3,'duration':.3} if t not in ('fade_in','fade_out') else {'type':t} for i,t in enumerate(EFFECTS)]
        scenes=[{'id':'efeitos','name':'Efeitos','narration':[],'reference_ids':[],'effects':effects,'transition':{'type':'cut','duration':0},
                 'visuals':[{'kind':'image','path':'assets/images/scene_001.png','duration':3.3,'motion':'zoom_in'}]}]
        for i,t in enumerate(NEW_TRANSITIONS):
            scenes.append({'id':t,'name':t,'narration':[],'reference_ids':[],'transition':{'type':t,'duration':.2},
                           'visuals':[{'kind':'image','path':f'assets/images/scene_00{1+i%2}.png','duration':.6,'motion':'static'}]})
        self.a['scenes']=scenes
        validation.validate('plan',self.a)
        original=production.config
        def small(name):
            c=original(name)
            if name=='rendering': c['dimensions']['hd']['16:9']=[160,90]
            return c
        with patch.object(production,'config',side_effect=small):
            self.assertEqual(set(self.render()),{'video.mp4'})
        bad=copy.deepcopy(self.a)
        bad['scenes'][0]['effects']=[{'type':'flash','start':3.2}]  # 3,2 + 0,3 passa do fim da cena
        self.assertRaisesRegex(ValueError,'fora da cena',validation.checkplan,self.p,self.b,bad,self.cat)
        bad['scenes'][0]['effects']=[{'type':'fade_out','start':1}]
        self.assertRaisesRegex(ValueError,'não usam start',validation.checkplan,self.p,self.b,bad,self.cat)
        self.assertAlmostEqual(rendering.effect_window({'type':'fade_out'},3.3)[0],2.7)

    def test_cut_between_fades_render(self):
        # concat e xfade no mesmo grafo exigem a mesma base de tempo nas entradas; imagem e clipe com marcações de cor
        # diferentes na mesma cena não podem reiniciar o grafo (o xfade seguinte terminava no meio da cena).
        self.b.update(duration_seconds=None,thumbnail=False,publishing_kit=False,visual_mode='hybrid')
        self.a.update(thumbnail=None,overlays=[])
        self.a.pop('publishing')
        self.image('assets/images/scene_001.png')
        self.image('assets/images/scene_002.png','teal')
        clip=self.p/'assets/videos/clip.mp4'
        clip.parent.mkdir()
        production.execff('-f','lavfi','-i','color=c=maroon:s=64x64:r=30','-t',1.2,'-c:v','libx264','-pix_fmt','yuv420p',
                          '-colorspace','bt470bg','-color_range','tv',clip)
        self.cat['videos'].append({'path':'assets/videos/clip.mp4','source':'local','license':'teste','sha256':production.filehash(clip)})
        self.a['scenes']=[{'id':f's{i}','name':f'Cena {i}','narration':[],'reference_ids':[],'transition':tr,
                           'visuals':[{'kind':'image','path':f'assets/images/scene_00{1+i%2}.png','duration':1,'motion':'zoom_in'}]}
                          for i,tr in enumerate([{'type':'cut','duration':0},{'type':'fade','duration':.3},{'type':'cut','duration':0},{'type':'fadeblack','duration':.3}])]
        self.a['scenes'][1]['visuals'].append({'kind':'video','path':'assets/videos/clip.mp4','duration':1})
        original=production.config
        def small(name):
            c=original(name)
            if name=='rendering': c['dimensions']['hd']['16:9']=[160,90]
            return c
        with patch.object(production,'config',side_effect=small):
            self.assertEqual(set(self.render()),{'video.mp4'})

    def test_clip_source_start(self):
        # source_start escolhe o trecho do clipe (pula a abertura): render, folha de contato e limite de duração.
        clip=self.p/'assets/videos/clip.mp4'
        clip.parent.mkdir(parents=True)
        production.execff('-f','lavfi','-i','color=c=red:s=64x64:r=30:d=1','-f','lavfi','-i','color=c=blue:s=64x64:r=30:d=1',
                          '-filter_complex','[0][1]concat=n=2','-c:v','libx264','-pix_fmt','yuv420p',clip)
        s={'id':'s','name':'Cena','narration':[],'reference_ids':[],'transition':{'type':'cut','duration':0},
           'visuals':[{'kind':'video','path':'assets/videos/clip.mp4','duration':.5,'source_start':1.2}]}
        self.b['aspect_ratio']='1:1'
        out=rendering.render_scene(self.p,self.b,s)
        r,g,bl=subprocess.run(['ffmpeg','-v','error','-i',str(out),'-frames:v','1','-vf','scale=1:1','-f','rawvideo','-pix_fmt','rgb24','-'],
                              capture_output=True,check=True).stdout
        self.assertGreater(bl,200); self.assertLess(r,60)
        s['visuals'][0]['source_start']=1.6
        self.assertRaisesRegex(ValueError,'mais curto',rendering.render_scene,self.p,self.b,s)
        self.a['scenes'][0]['visuals']=[{'kind':'image','path':'x.png','duration':1,'motion':'static','source_start':1}]
        self.assertRaises(Exception,validation.validate,'plan',self.a)

    def test_scene_color_tags_uniform(self):
        # Imagem e clipe marcado em BT.709 na mesma cena saem com as mesmas propriedades de cor em todos os quadros.
        self.image('assets/images/scene_001.png')
        clip=self.p/'assets/videos/clip.mp4'
        clip.parent.mkdir(parents=True)
        production.execff('-f','lavfi','-i','color=c=blue:s=64x64:r=30:d=1','-c:v','libx264','-pix_fmt','yuv420p',
                          '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',clip)
        s={'id':'s','name':'Cena','narration':[],'reference_ids':[],'transition':{'type':'cut','duration':0},
           'visuals':[{'kind':'image','path':'assets/images/scene_001.png','duration':.5,'motion':'static'},
                      {'kind':'video','path':'assets/videos/clip.mp4','duration':.5}]}
        self.b['aspect_ratio']='1:1'
        out=rendering.render_scene(self.p,self.b,s)
        tags=subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','frame=color_primaries,color_transfer,chroma_location',
                             '-of','csv=p=0',str(out)],capture_output=True,text=True,check=True).stdout.split()
        self.assertEqual(set(tags),{'bt709,bt709,left'})

    def test_loudness_and_publishing_kit(self):
        self.image('assets/images/scene_001.png')
        self.image('assets/images/scene_002.png','teal')
        f=self.p/'assets/audios/trilha.wav'
        f.parent.mkdir()
        production.execff('-f','lavfi','-i','sine=frequency=330:sample_rate=48000','-t',4.25,'-af','volume=0.05',f)  # bem baixo
        self.cat['audios']=[{'path':'assets/audios/trilha.wav','source':'local','license':'teste','sha256':production.filehash(f)}]
        self.a['soundtrack']=[{'path':'assets/audios/trilha.wav','role':'music','start':0,'volume':.5}]
        self.a['publishing']['chapters']=[{'scene_id':'001','title':'Começo'},{'scene_id':'002','title':'Final'}]
        self.assertEqual(set(self.render()),{'video.mp4','thumbnail.png','publishing.md'})
        target=production.config('rendering')['loudness']
        measured=rendering.loudness('-i',self.p/'outputs/video.mp4','-vn','-af',rendering.loudnorm_filter()[1:])
        self.assertLessEqual(abs(float(measured['input_i'])-target['integrated_lufs']),target['tolerance_lu'])
        kit=(self.p/'outputs/publishing.md').read_text()
        for text in ('Exemplo técnico','- Teste local do 7VID','0:00 Começo','0:01 Final','#teste','Nenhuma mídia do vídeo foi gerada por IA',
                     'video.mp4: 1280×720 (16:9), 4,0 s','thumbnail.png: capa','| Curiosidade | 3 |'):
            self.assertIn(text,kit)
        (self.p/'outputs/publishing.md').write_text(kit.replace('Exemplo técnico','Outro título'))
        self.assertRaisesRegex(ValueError,'Kit de publicação divergente',rendering.verify,self.p,self.b,self.a)
        self.a['publishing']['chapters'].reverse()
        self.assertRaisesRegex(ValueError,'Capítulos',validation.checkplan,self.p,self.b,self.a,self.cat)
        self.b['publishing_kit']=False
        self.assertRaisesRegex(ValueError,'retire plan.publishing',validation.checkplan,self.p,self.b,self.a,self.cat)

    def test_bookends(self):
        # Abertura e encerramento do operador entram só quando existem: recorte ao quadro, volume no alvo, duração final,
        # legenda em arquivo e capítulos deslocados pela abertura; contam na duração pedida.
        ends=self.p/'bookends'
        ends.mkdir()
        self.image('assets/images/scene_001.png')
        self.image('assets/images/scene_002.png','teal')
        self.b.update(duration_seconds=None)
        self.b['subtitles']['burn_in']=False
        self.speech('Um ponto azul')
        self.a['publishing']['chapters']=[{'scene_id':'001','title':'Começo'},{'scene_id':'002','title':'Final'}]
        with patch.object(production,'bookends_dir',lambda p:ends):
            self.assertEqual(timeline.bookends(self.p),[])
            production.execff('-f','lavfi','-i','testsrc=s=320x240:r=25','-f','lavfi','-i','sine=frequency=600:sample_rate=44100',
                              '-t',1.5,'-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac',ends/'intro.mp4')
            production.execff('-f','lavfi','-i','color=c=red:s=100x200:r=30','-t',1,'-c:v','libx264','-pix_fmt','yuv420p',ends/'outro.mp4')
            self.assertEqual([(n,t) for n,_,t in timeline.bookends(self.p)],[('intro',1.5),('outro',1.0)])
            body=timeline.timeline(self.a)[1]
            self.assertEqual(timeline.final_length(self.p,self.a),body+2.5)
            self.assertEqual(set(self.render()),{'video.mp4','subtitles.srt','thumbnail.png','publishing.md'})  # verify: duração e volume
            self.assertIn('00:00:01,500 --> ',(self.p/'outputs/subtitles.srt').read_text())
            kit=(self.p/'outputs/publishing.md').read_text()
            self.assertIn('0:00 Começo',kit)
            self.assertIn(rendering.clock(timeline.timeline(self.a)[0][1][1]+1.5)+' Final',kit)
            last=subprocess.run(['ffmpeg','-loglevel','error','-sseof','-0.2','-i',str(self.p/'outputs/video.mp4'),'-frames:v','1',
                                 '-vf','scale=1:1','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True,check=True).stdout
            self.assertTrue(last[0]>200 and last[1]<60)  # termina no encerramento
            self.b['duration_seconds']=int(body)+1
            self.assertRaisesRegex(ValueError,'com vinhetas',validation.checkplan,self.p,self.b,self.a,self.cat)

    def test_watermark(self):
        # Marca d'água do canal no canto configurado, sobre o vídeo; sem o arquivo, o vídeo sai sem ela.
        self.image('assets/images/scene_001.png')
        self.image('assets/images/scene_002.png')
        wm=self.p/'watermark.png'
        production.execff('-f','lavfi','-i','color=c=red:s=64x64','-frames:v',1,'-pix_fmt','rgba',wm)
        pixel=lambda x,y:subprocess.run(['ffmpeg','-loglevel','error','-ss','1','-i',str(self.p/'outputs/video.mp4'),'-frames:v','1',
                                         '-vf',f'crop=2:2:{x//2*2}:{y//2*2}','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True,check=True).stdout
        with patch.object(production,'watermark',lambda p:wm):
            self.render()
            w,h=rendering.frames(self.b)
            size,m=round(min(w,h)*.16),round(min(w,h)*.04)
            self.assertGreater(pixel(w-m-size//2,m+size//2)[0],150)  # canto superior direito: vermelho, quase opaco
            self.assertLess(pixel(w//4,m+size//2)[0],60)  # resto do quadro: a cena (azul-marinho)
        self.render()
        self.assertLess(pixel(w-m-size//2,m+size//2)[0],60)

    def test_thumbnail_position_accent_and_size(self):
        self.image('assets/images/scene_001.png','red')
        self.b['thumbnail_style'].update(position='bottom_left',accent='auto')
        ass=rendering.thumbnail_ass(self.p,self.b,self.a)
        style=next(x for x in ass.splitlines() if x.startswith('Style: Default')).split(',')
        w=rendering.frames(self.b,'16:9')[0]
        self.assertEqual(style[18:21],['1',str(round(w*.06)),str(round(w*.42))])  # alinhamento e margens: canto esquerdo livre à direita
        self.assertEqual(style[2],str(round(min(rendering.frames(self.b,'16:9'))*.13)))  # letra medium por padrão
        self.b['thumbnail_style']['size']='xlarge'
        big=next(x for x in rendering.thumbnail_ass(self.p,self.b,self.a).splitlines() if x.startswith('Style: Default')).split(',')
        self.assertEqual(int(big[2]),round(min(rendering.frames(self.b,'16:9'))*.26))  # xlarge: o dobro
        self.assertEqual(int(big[16]),round(int(big[2])*rendering.THUMB_OUTLINE))  # contorno da capa proporcional à letra
        self.b['thumbnail_style']['size']='medium'
        self.assertRegex(rendering.accent(self.p,self.a,'auto'),'^#F[0-9A-F]0000$')  # vermelho da própria imagem da capa
        self.assertEqual(rendering.accent(self.p,self.a,'#123456'),'#123456')
        self.image('assets/images/gray.png','gray')
        self.a['thumbnail']['path']='assets/images/gray.png'
        self.assertEqual(rendering.accent(self.p,self.a,'auto'),'#FDE047')  # sem cor vívida: padrão
        f=self.p/'assets/images/noise.png'
        production.execff('-f','lavfi','-i','nullsrc=s=640x360,geq=random(1)*255:128:128','-frames:v',1,f)
        self.a['thumbnail']['path']='assets/images/noise.png'
        (self.p/'outputs').mkdir()
        self.b['formats']['thumbnail']='jpg'
        rendering.thumbnail(self.p,self.b,self.a)
        full=(self.p/'outputs/thumbnail.jpg').stat().st_size
        self.b['thumbnail_style']['max_mb']=full*.6/1e6
        rendering.thumbnail(self.p,self.b,self.a)
        self.assertLessEqual((self.p/'outputs/thumbnail.jpg').stat().st_size,full*.6)  # baixou a qualidade até caber
        self.b['formats']['thumbnail']='png'
        self.b['thumbnail_style']['max_mb']=.001
        self.assertRaisesRegex(ValueError,'use jpg ou webp',rendering.thumbnail,self.p,self.b,self.a)
        bad=copy.deepcopy(self.d['brief'])
        bad['thumbnail_style']['position']='left'
        self.assertRaisesRegex(ValueError,'position',validation.validate,'brief',bad)

    def test_rounded_highlight_box(self):
        # A caixa de destaque tem bordas retas no lugar e cantos levemente arredondados (capa e legenda usam assfilter).
        st=rendering.text_styles('Poppins',80,'#FFFFFF','#FF0000',True,5,40,40,False,False)
        layers=rendering.marked_text(['UM','AZUL'],{1},{'primary':'#FFFFFF','accent':'#FF0000','highlight_style':'box'})
        f=self.p/'t.ass'
        f.write_text(rendering.ass_document(640,360,st,[(l,0,10,n,t) for l,n,t in layers]),encoding='utf8')
        raw=subprocess.run(['ffmpeg','-loglevel','error','-f','lavfi','-i','color=black:s=640x360','-vf',rendering.assfilter(self.p,f,'Poppins'),
                            '-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True,check=True).stdout
        red=lambda x,y:raw[3*(y*640+x)]>200 and raw[3*(y*640+x)+1]<80
        box=[(i%640,i//640) for i in range(640*360) if red(i%640,i//640)]
        x0,x1,y0,y1=min(x for x,_ in box),max(x for x,_ in box),min(y for _,y in box),max(y for _,y in box)
        self.assertLess(x1-x0,320)  # só a palavra em destaque, não o texto todo
        self.assertTrue(red((x0+x1)//2,y0+1) and red(x0+1,(y0+y1)//2))  # bordas retas
        self.assertFalse(red(x0+1,y0+1) or red(x1-1,y1-1))  # cantos arredondados

if __name__=='__main__': unittest.main()
