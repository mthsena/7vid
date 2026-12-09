"""Aparência da legenda (brief.subtitles) e destaque da capa: contrato, segmentação, ASS e render local."""
import copy, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import production, rendering, timeline, validation
import isolation  # noqa: F401  vinhetas reais fora dos testes
from provider_fixture import ai_speech

FIXTURE=Path(__file__).resolve().parent/'fixtures/production.json'
WORDS=[('Você',0,.3),('sabia',.32,.7),('que',.72,.85),('o',.87,.95),('café',.97,1.4),('é',1.42,1.5),('uma',1.52,1.7),('semente?',1.72,2.4)]
LOOKS=production.read(Path(__file__).resolve().parent/'fixtures/caption_looks.json')['looks']


class Text(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.p=Path(self.tmp.name)
        self.d=production.read(FIXTURE)
        self.b,self.a,self.cat=self.d['brief'],self.d['plan'],self.d['assets']
        self.b.update(voices=['aline'],aspect_ratio='9:16')
        self.b['subtitles'].update(enabled=True,highlight='auto')
        production.briefdefaults(self.b)

    def tearDown(self): self.tmp.cleanup()

    def style(self,name,**kw):
        self.b['subtitles'].update(LOOKS[name],**kw)
        return timeline.caption_style(self.b)

    def speech(self,gap=0):
        """Fala sintética de 1 s com os tempos de WORDS (gap separa as duas metades), catalogada e sincronizada."""
        f=self.p/'assets/audios/voz.wav'
        f.parent.mkdir(parents=True,exist_ok=True)
        if not f.exists(): production.execff('-f','lavfi','-i','sine=frequency=440:sample_rate=48000','-t',3.5,f)
        words=[{'text':t,'start':s+(gap if i>3 else 0),'end':e+(gap if i>3 else 0)} for i,(t,s,e) in enumerate(WORDS)]
        self.cat['audios']=[{'path':'assets/audios/voz.wav','sha256':production.filehash(f),'words':words}]
        ai_speech(self.cat['audios'][0],'fala','aline',' '.join(w['text'] for w in words),self.b['language'])
        self.a['scenes'][0]['narration']=[{'id':'fala','voice':'aline','text':' '.join(w['text'] for w in words)}]
        self.a['soundtrack']=[{'path':'assets/audios/voz.wav','role':'narration','speech_id':'fala','scene_id':'001','start':0,'volume':1}]
        self.a['captions']=timeline.sync_captions(self.p,self.b,self.a,self.cat)
        return self.a['captions']

    def test_look_options(self):
        # A aparência vem do brief, com padrões do schema; cada combinação dos testes é válida no contrato.
        props=production.schema('brief')['properties']['subtitles']['properties']
        self.assertEqual(set(LOOKS['classic']),set(timeline.LOOK))
        self.assertTrue(set(timeline.LOOK)<=set(props))
        for name,look in LOOKS.items():
            with self.subTest(name): validation.validate('brief',{**self.b,'subtitles':{**self.b['subtitles'],**look}})
        self.style('boxed',highlight_style='box')  # a faixa do bloco cobriria a caixa do destaque
        self.speech()
        self.seed_images()
        self.assertRaisesRegex(ValueError,'não combinam',validation.checkplan,self.p,self.b,self.a,self.cat)

    def test_effective_style(self):
        st=self.style('minimal')
        self.assertEqual((st['outline'],st['shadow'],st['size']),(False,True,'small'))
        self.assertEqual(self.style('minimal',outline=True)['outline'],True)
        self.b['subtitles']['burn_in']=False  # SRT sem estilo visual: segmentação com os padrões do schema
        st=self.style('single_word',size='large')
        self.assertEqual((st['font'],st['max_words'],st['size']),('Inter',None,'medium'))
        self.assertFalse(timeline.needs_highlight_review(self.b))

    def test_words_per_block(self):
        for name,most in (('single_word',1),('dynamic',3),('karaoke_box',3),('classic',None)):
            with self.subTest(name):
                self.style(name)
                captions=self.speech()
                self.assertTrue(all(len(c['words'])<=(most or 99) for c in captions))
                self.assertEqual([w['text'] for c in captions for w in c['words']],[w[0] for w in WORDS])
        self.style('dynamic')  # 8 palavras sem pausa em 3+3+2, sem palavra solta no fim
        self.assertEqual([len(c['words']) for c in self.speech()],[3,3,2])
        self.assertEqual([len(c['words']) for c in self.speech(gap=1)],[2,2,2,2])  # cada trecho entre pausas equilibrado à parte
        self.style('classic')
        self.speech()
        self.style('single_word')  # palavras por vez trocadas depois do sync: blocos grandes demais são recusados
        self.seed_images()
        self.assertRaisesRegex(ValueError,'sync-captions',validation.checkplan,self.p,self.b,self.a,self.cat)

    def test_blocks_hold_until_next(self):
        self.style('single_word')
        spans=timeline.caption_spans(self.speech())
        self.assertTrue(all(a[1]==b[0] for a,b in zip(spans,spans[1:])))  # pausas curtas: sem piscar entre palavras
        self.style('classic')
        captions=self.speech(gap=1)
        spans=timeline.caption_spans(captions)
        self.assertEqual(len(captions),2)
        self.assertEqual(spans[0][1],timeline.caption_bounds(captions[0])[1])  # pausa real: o bloco sai antes
        srt=rendering.subtitle_contents(self.p,self.b,self.a)['srt']
        self.assertIn('00:00:00,000 --> 00:00:00,950',srt)

    def test_karaoke_box(self):
        self.style('karaoke_box')
        self.speech()
        self.assertFalse(timeline.needs_highlight_review(self.b))
        ass=rendering.subtitle_contents(self.p,self.b,self.a)['ass']
        events=[x for x in ass.splitlines() if x.startswith('Dialogue:')]
        marks=[x for x in events if ',Mark,' in x]
        self.assertEqual(len(marks),len(WORDS))  # uma caixa por palavra falada, na camada de baixo
        self.assertTrue(all(x.startswith('Dialogue: 0,') for x in marks))
        self.assertIn(r'\c&H00000000&',ass)  # texto preto sobre o amarelo padrão
        self.b['subtitles']['highlight']='emotion'
        self.seed_images()
        self.assertRaisesRegex(ValueError,'karaoke aceita',validation.checkplan,self.p,self.b,self.a,self.cat)

    def test_reveal_and_box(self):
        self.style('typewriter')
        self.speech()
        events=[x for x in rendering.subtitle_contents(self.p,self.b,self.a)['ass'].splitlines() if x.startswith('Dialogue:')]
        self.assertEqual(len(events),len(WORDS))
        self.assertTrue(all(r'\alpha&HFF&' in x for x in events[:-1]))  # palavras ainda não faladas ficam transparentes
        self.assertNotIn(r'\alpha&HFF&',events[-1])
        self.assertTrue(timeline.needs_highlight_review(self.b))
        self.style('boxed')
        style=next(x for x in rendering.subtitle_contents(self.p,self.b,self.a)['ass'].splitlines() if x.startswith('Style: Default'))
        self.assertEqual(style.split(',')[15],'4')  # uma faixa por bloco, sem emendas entre trechos coloridos

    def test_contrast(self):
        self.assertEqual(rendering.contrast('#FDE047'),'#000000')
        self.assertEqual(rendering.contrast('#1E3A8A'),'#FFFFFF')
        self.assertEqual(rendering.acol('#FDE047',255),'&HFF47E0FD&')

    def test_thumbnail_highlight(self):
        th=self.a['thumbnail']
        th.update(text='O grão de CAFÉ é uma semente!',highlight=['café','uma semente'])
        self.assertEqual(rendering.thumbnail_marks(th),{3,5,6})  # sem diferenciar maiúsculas e pontuação
        ass=rendering.thumbnail_ass(self.p,self.b,self.a)
        self.assertIn(',Mark,',ass)
        self.assertIn('Style: Default,Montserrat',ass)
        self.b['thumbnail_style']['highlight_style']='color'
        ass=rendering.thumbnail_ass(self.p,self.b,self.a)
        self.assertNotIn(',Mark,',ass)
        self.assertIn(r'{\c&H0047E0FD&}CAFÉ',ass)
        th['highlight']=['chá']
        self.assertRaisesRegex(ValueError,'não aparece no texto',rendering.thumbnail_marks,th)
        th.update(text='',highlight=[])
        self.assertIsNone(rendering.thumbnail_ass(self.p,self.b,self.a))

    def test_thumbnail_highlight_contract(self):
        self.seed_images()
        self.b['subtitles']['enabled']=False
        self.b['voices']=[]
        self.a['thumbnail']['highlight']=['Exemplo']
        validation.checkplan(self.p,self.b,self.a,self.cat)
        self.b['thumbnail_highlight']=[]
        self.assertRaisesRegex(ValueError,'Destaque da capa diferente',validation.checkplan,self.p,self.b,self.a,self.cat)
        self.b['thumbnail_highlight']=None
        self.a['thumbnail']['highlight']=['ausente']
        self.assertRaisesRegex(ValueError,'não aparece no texto',validation.checkplan,self.p,self.b,self.a,self.cat)
        bad=copy.deepcopy(self.d['brief'])
        bad['thumbnail_style']['highlight_style']='glow'
        self.assertRaisesRegex(ValueError,'highlight_style',validation.validate,'brief',bad)

    def test_rendered_thumbnail(self):
        self.seed_images()
        self.b['thumbnail_style'].update(aspect_ratio='1:1')
        (self.p/'outputs').mkdir()
        rendering.thumbnail(self.p,self.b,self.a)
        out=self.p/'outputs/thumbnail.png'
        self.assertEqual(production.probe(out)['streams'][0]['width'],rendering.frames(self.b,'1:1')[0])
        self.assertTrue((self.p/'caches/thumbnail.ass').read_text().count(',Mark,')>=1)

    def seed_images(self):
        for n in ('001','002'):
            f=self.p/f'assets/images/scene_{n}.png'
            f.parent.mkdir(parents=True,exist_ok=True)
            if not f.exists(): production.execff('-f','lavfi','-i','color=c=navy:s=64x64','-frames:v',1,'-threads',1,f)
        self.cat['images']=[{'path':f'assets/images/scene_{n}.png','source':'local','license':'teste',
                             'sha256':production.filehash(self.p/f'assets/images/scene_{n}.png')} for n in ('001','002')]


if __name__=='__main__': unittest.main()
