"""Regras do brief: modelos de legenda e capa, destino da legenda e texto de narração do usuário. Sem rede nem custo."""
import copy, sys, tempfile, unittest, unittest.mock
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import production, validation
import isolation  # noqa: F401  vinhetas reais fora dos testes
FIXTURE=Path(__file__).parent/'fixtures/production.json'
BASE={'theme':'Tema','audience':'Público','purpose':'Teste'}

class Brief(unittest.TestCase):
    def brief(self,**extra):
        b={**copy.deepcopy(BASE),**extra}
        return b,production.briefdefaults(b)

    def test_presets_file_is_valid_and_has_six_of_each(self):
        data=production.presets()
        self.assertEqual((len(data['subtitles']),len(data['thumbnail'])),(6,6))
        broken=copy.deepcopy(data); broken['subtitles']['classic']['style']['size']='giant'
        with unittest.mock.patch.object(production,'config',lambda n:broken if n=='presets' else production.read(production.ROOT/'configs'/f'{n}.json')):
            self.assertRaisesRegex(ValueError,'presets.json inválido',production.presets)

    def test_every_preset_is_a_valid_brief(self):
        # Cada modelo aplicado sozinho gera um brief válido e respeita as combinações do motor (karaokê, faixa x caixa).
        for name,model in production.presets()['subtitles'].items():
            b,_=self.brief(voices=['v'],subtitles={'preset':name})
            validation.validate('brief',b)
            self.assertEqual({k:b['subtitles'][k] for k in model['style']},model['style'],name)
            self.assertFalse(b['subtitles']['box'] and b['subtitles']['highlight_style']=='box',name)
            if b['subtitles']['animation']=='karaoke': self.assertIn(b['subtitles']['highlight'],('auto','none'),name)
        for name,model in production.presets()['thumbnail'].items():
            b,_=self.brief(thumbnail=True,thumbnail_style={'preset':name})
            validation.validate('brief',b)
            self.assertEqual({k:b['thumbnail_style'][k] for k in model['style']},model['style'],name)

    def test_explicit_field_beats_preset_and_preset_beats_default(self):
        b,applied=self.brief(voices=['v'],subtitles={'preset':'impact','font':'Roboto'})
        self.assertEqual((b['subtitles']['font'],b['subtitles']['max_words'],b['subtitles']['animation']),('Roboto',3,'none'))
        self.assertIn('subtitles.max_words (modelo impact)',applied)
        self.assertEqual(b['subtitles']['burn_in'],True)  # fora do modelo: padrão do schema
        self.assertRaisesRegex(ValueError,'Modelo desconhecido',self.brief,subtitles={'preset':'nada'})
        self.assertRaisesRegex(ValueError,'Modelo desconhecido',self.brief,thumbnail_style={'preset':'nada'})

    def test_subtitle_destination_is_a_choice(self):
        for burn,file in ((True,True),(True,False),(False,True)):
            b,_=self.brief(voices=['v'],subtitles={'burn_in':burn,'file':file})
        self.assertRaisesRegex(ValueError,'sem destino',self.brief,voices=['v'],subtitles={'burn_in':False,'file':False})
        b,_=self.brief(voices=['v'],subtitles={'enabled':False,'burn_in':False,'file':False})  # desligada não precisa de destino

    def test_narration_text_needs_speech(self):
        self.assertIsNone(self.brief()[0]['narration_text'])  # padrão: a IA escreve
        self.assertRaisesRegex(ValueError,'exige fala',self.brief,voices=[],narration_text='Olá')
        self.assertRaises(ValueError,validation.validate,'brief',{**BASE,'narration_text':'   '})

    def test_narration_follows_user_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); d=production.read(FIXTURE); b,a=d['brief'],d['plan']
            for sc in a['scenes']:
                for v in sc['visuals']:
                    f=p/v['path']; f.parent.mkdir(parents=True,exist_ok=True)
                    production.execff('-f','lavfi','-i','color=c=navy:s=64x64','-frames:v',1,f)
            b.update(voices=['v'],narration_text='Corra a 170 km/h.  Agora!')
            production.briefdefaults(b)
            a['scenes'][0]['narration']=[{'id':'a','voice':'v','text':'Corra a cento e setenta quilômetros por hora.',
                                          'display':{'cento e setenta quilômetros por hora':'170 km/h'}}]
            a['scenes'][1]['narration']=[{'id':'b','voice':'v','text':'Agora!'}]
            self.assertEqual(validation.narration_tokens(a),['corra','a','170','kmh','agora'])
            check=lambda:validation.checkplan(p,b,a,d['assets'])
            def fails_on_text():
                try: check()
                except ValueError as e: return 'difere do texto enviado' in str(e)
                return False
            self.assertFalse(fails_on_text())  # mesmo texto, distribuído pelas cenas
            a['scenes'][1]['narration'][0]['text']='Já!'
            self.assertTrue(fails_on_text())   # palavra trocada
            a['scenes'][1]['narration'][0]['text']='Agora!'
            x,y=a['scenes'][0],a['scenes'][1]; x['narration'],y['narration']=y['narration'],x['narration']
            self.assertTrue(fails_on_text())   # ordem trocada
            b['narration_text']=None
            self.assertFalse(fails_on_text())  # sem texto do usuário, a narração é livre

if __name__=='__main__': unittest.main()
