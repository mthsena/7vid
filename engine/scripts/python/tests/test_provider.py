"""Contrato MCP: parâmetros nativos, prompt e leitura do nó. Todos os registros remotos são sintéticos."""
import copy
import unittest
from pathlib import Path
from core import production, provider, rendering, validation
import isolation  # noqa: F401  vinhetas reais fora dos testes
from provider_fixture import node_for

class ProviderContract(unittest.TestCase):
    def op(self, kind='video', **changes):
        p={'prompt':'Move','duration_seconds':5,'resolution':'1080p','aspect_ratio':'9:16','audio':False,
           'reference_paths':['assets/images/still.png'],'generations_count':1}
        p.update(changes)
        return {'id':'clip','kind':kind,'target':'assets/videos/clip.mp4','parameters':p}

    def test_native_video_parameters(self):
        x=provider.effective_operation(self.op())
        self.assertEqual(x['model_parameters'],{'aspect_ratio':'9:16','resolution':'1080p','duration_secs':5,'generate_audio':False})
        self.assertEqual(x['reference_inputs'],[{'path':'assets/images/still.png','input':'start_frame'}])
        self.assertEqual(x['generation_prompt'],'Move')
        for changes in ({'duration_seconds':2},{'duration_seconds':16},{'duration_seconds':4.5},{'resolution':'1K'},{'audio':True}):
            with self.subTest(changes=changes), self.assertRaises(ValueError): provider.effective_operation(self.op(**changes))

    def test_native_image_parameters(self):
        for kind,resolution,bad in [('image','4K','1080p'),('reference','1K','8K'),('thumbnail','2K','4K')]:
            op={'id':kind,'kind':kind,'parameters':{'prompt':'  Floresta  ','resolution':resolution,'aspect_ratio':'1:1',
                                                    'reference_paths':['assets/images/ref.png']}}
            x=provider.effective_operation(op)
            self.assertEqual(x['model_parameters'],{'aspect_ratio':'1:1','resolution':resolution})
            self.assertEqual(x['generation_prompt'],'Floresta')
            self.assertEqual(x['reference_inputs'],[{'path':'assets/images/ref.png','input':'images'}])
            op['parameters']['resolution']=bad
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError,'fora do aceito'): provider.effective_operation(op)

    def test_music_sfx_voice(self):
        voice={'text':'Olá','voice_id':'v','locale':'pt-BR'}
        cases=[('music',{'prompt':'Trilha','duration_seconds':5},{'duration_seconds':5,'instrumental':True,'lyrics_type':'instrumental'}),
               ('music',{'prompt':'Trilha','duration_seconds':5,'instrumental':False},
                {'duration_seconds':5,'instrumental':False,'lyrics_type':'auto'}),
               ('sfx',{'prompt':'Chuva','duration_seconds':.5,'loop':True},{'duration_seconds':.5,'loop':True}),
               ('voice',voice,{'voice_id':'v'})]
        for kind,par,expected in cases:
            with self.subTest(kind=kind,par=par):
                self.assertEqual(provider.effective_operation({'id':'t','kind':kind,'parameters':par})['model_parameters'],expected)
        self.assertEqual(provider.effective_operation({'id':'t','kind':'voice','parameters':voice})['generation_prompt'],'Olá')
        for kind,seconds in [('sfx',31),('sfx',.4),('music',2),('music',601)]:
            with self.subTest(kind=kind,seconds=seconds), self.assertRaises(ValueError):
                provider.effective_operation({'id':'t','kind':kind,'parameters':{'prompt':'x','duration_seconds':seconds}})

    def test_node_readback(self):
        op=self.op()
        node=node_for(op)
        provider.verify_node(op,node)
        # Número vale pelo valor (5 == 5.0); campo extra do schema real fica congelado na cotação.
        same=copy.deepcopy(node)
        same['model_parameters'].update(duration_secs=5.0,negative_prompt='')
        provider.verify_node(op,same)
        for k,v in [('resolution','4K'),('generate_audio',True),('generate_audio',0),('duration_secs',10),('aspect_ratio','16:9')]:
            bad=copy.deepcopy(node)
            bad['model_parameters'][k]=v
            with self.subTest(k=k,v=v), self.assertRaises(ValueError): provider.verify_node(op,bad)
        for change in ({'prompt':'Outro'},{'prompt':None},{'generations_count':2},{'model':'outro'},{'connections':None}):
            with self.subTest(change=change), self.assertRaises(ValueError): provider.verify_node(op,{**node,**change})
        bad=copy.deepcopy(node)
        bad['connections'][0]['input']='images'
        with self.assertRaises(ValueError): provider.verify_node(op,bad)
        with self.assertRaises(ValueError): provider.verify_node(op,None)

    def test_quote_node_schema(self):
        item={'id':'clip','credits':10,'evidence':'synthetic','operation_hash':'0'*64,'provider_node':node_for(self.op())}
        quote={'source':'synthetic','expires_at':'2030-01-01T00:00:00Z','available_credits':100,'credit_cost_brl':.01,
               'local_cost_brl':0,'contingency':.2,'margin':.5,'fees':.05,'items':[item]}
        validation.validate('quote',quote)
        for change in ({'prompt':None},{'speech':{'text':'Olá'}}):
            bad=copy.deepcopy(quote)
            bad['items'][0]['provider_node'].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError): validation.validate('quote',bad)

    def test_caption_optional(self):
        d=production.read(Path(__file__).parent/'fixtures/production.json')
        d['plan'].pop('captions')
        validation.validate('production',d)

    def test_attribution_only_used(self):
        d=production.read(Path(__file__).parent/'fixtures/production.json')
        production.briefdefaults(d['brief'])
        cat={'images':[{'path':'assets/images/scene_001.png','attribution':'Author A — CC BY 4.0'},
                       {'path':'assets/images/unused.png','attribution':'Unused B'}]}
        self.assertEqual(rendering.credit_text(d['brief'],d['plan'],cat),'assets/images/scene_001.png — Author A — CC BY 4.0\n')
