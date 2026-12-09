"""Regression tests for the stabilization contract; no provider calls or real purchases."""
import datetime as dt, tempfile, unittest, sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import approvals, assets, budget, production, rendering, timeline, validation
import isolation  # noqa: F401  vinhetas reais fora dos testes

from provider_fixture import ai_speech, node_for
class Stabilization(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.p=Path(self.tmp.name)
        self.d=production.read(Path(__file__).parent/'fixtures/production.json'); self.b=self.d['brief']; self.a=self.d['plan']; self.cat=self.d['assets']; production.briefdefaults(self.b)
        self.d['quote'].update(expires_at=(production.now()+dt.timedelta(hours=1)).isoformat(),available_credits=1000)
    def tearDown(self): self.tmp.cleanup()
    def image(self,path,color='navy'):
        f=self.p/path; f.parent.mkdir(parents=True,exist_ok=True); production.execff('-f','lavfi','-i',f'color=c={color}:s=64x64','-frames:v',1,'-threads',1,f)
        e={'path':path,'source':'local','license':'synthetic test','sha256':production.filehash(f)}; self.cat['images'].append(e); return e
    def seed(self):
        self.image('assets/images/scene_001.png'); self.image('assets/images/scene_002.png','teal')
    def op(self):
        self.a['scenes'][0]['visuals'][0]['image_prompt']='Teste'
        return {'id':'image-1','kind':'image','target':'assets/images/scene_001.png','parameters':{'prompt':'Teste','resolution':'1K','aspect_ratio':'16:9','generations_count':1}}
    def quote(self,ops=()):
        q=self.d['quote']; q['items']=[{'id':o['id'],'credits':10,'evidence':'synthetic','operation_hash':budget.operation_hash(o),'provider_node':node_for(o)} for o in ops];return q
    def approve(self,ops=()):
        q=self.quote(ops); approval=budget.quote_budget(q,self.b,self.a,cat=self.cat); s={'operations':dict(getattr(self,'ops',{})),'script_approval':approvals.planhash(self.b,self.a),'budget':approval,'budget_approval':production.digest(approval)}; production.save(self.p,s);return s
    def acquisition(self,path='assets/images/scene_001.png',cost=99):
        return {'path':path,'url':'https://example.invalid/image.png','license':'synthetic','author':'test','cost_brl':cost,'permitted_uses':['all']}
    def test_missing_resource(self):
        with self.assertRaisesRegex(ValueError,'Recursos sem arquivo'): validation.checkplan(self.p,self.b,self.a,self.cat)
        self.a['operations']=[self.op()]; self.a['acquisitions']=[self.acquisition('assets/images/scene_002.png',0)]
        validation.validate('production',self.d); validation.checkplan(self.p,self.b,self.a,self.cat)
    def test_laundered_ai_origin(self):
        e=self.image('assets/images/scene_001.png'); op=self.op(); rec={'status':'settled','operation':budget.effective_operation(op),'remote_id':'synthetic','credits':1,'artifact':{'path':e['path'],'sha256':e['sha256']}}; production.save(self.p,{'operations':{op['id']:rec}})
        with self.assertRaisesRegex(ValueError,'Origem de IA'): assets.checkassets(self.p,self.cat)
        rec.pop('artifact');production.save(self.p,{'operations':{op['id']:rec}})
        with self.assertRaisesRegex(ValueError,'Origem de IA'): assets.checkassets(self.p,self.cat)
    def test_automatic_acquisition_cost_and_cap(self):
        self.a['acquisitions']=[self.acquisition()]; self.b['max_budget_brl']=1
        with self.assertRaisesRegex(ValueError,'Teto monetário'): budget.quote_budget(self.quote(),self.b,self.a)
        self.b['max_budget_brl']=None; q=budget.quote_budget(self.quote(),self.b,self.a);self.assertEqual(q['acquisition_cost_brl'],99)
        e=self.image('assets/images/scene_001.png');e.update(self.acquisition(),source='acquired');self.a['acquisitions']=[]
        q=budget.quote_budget(self.quote(),self.b,self.a,cat=self.cat);self.assertEqual(q['acquisition_cost_brl'],99)
        s={'operations':{},'budget':q,'budget_approval':production.digest(q)};budget.close_budget(s,self.cat);self.assertAlmostEqual(budget.financial_history(s)['historical_cost_brl'],99);self.assertEqual(budget.quote_budget(self.quote(),self.b,self.a,s,self.cat)['acquisition_cost_brl'],0)
    def test_cancelled_acquisition_not_actual_cost(self):
        self.a['acquisitions']=[self.acquisition()]; q=budget.quote_budget(self.quote(),self.b,self.a);s={'operations':{},'budget':q,'budget_approval':production.digest(q)};budget.close_budget(s);self.assertEqual(budget.financial_history(s)['historical_cost_brl'],0)
    def test_inaudible_and_excessive_music(self):
        self.b['music_source']='paid';self.a['soundtrack']=[{'path':'assets/audios/music.wav','role':'music','prompt':'Música','volume':0,'start':0,'end':3}]; self.a['operations']=[{'id':'music','kind':'music','target':'assets/audios/music.wav','parameters':{'duration_seconds':3,'generations_count':1}}]
        with self.assertRaisesRegex(ValueError,'audível'):validation.checkplan(self.p,self.b,self.a,self.cat)
        self.a['soundtrack'][0]['volume']=.3;self.a['operations'][0]['parameters']['duration_seconds']=100
        with self.assertRaisesRegex(ValueError,'trecho útil'):validation.checkplan(self.p,self.b,self.a,self.cat)
    def test_historical_operation_removed_without_requote(self):
        op=self.op();self.a['operations']=[op];s=self.approve([op]);s['operations'][op['id']]={'status':'settled','credits':8,'credit_cost_brl':.001};production.save(self.p,s);self.a['operations']=[];self.assertEqual(budget.assertbudget(self.p,self.b,self.a)['limit_credits'],12)
    def test_fresh_price_and_balance(self):
        op=self.op();self.a['operations']=[op];s=self.approve([op]);s['budget']['expires_at']='2000-01-01T00:00:00Z';s['budget_approval']=production.digest(s['budget']);production.save(self.p,s)
        with self.assertRaisesRegex(ValueError,'saldo e preço'):budget.reserve(self.p,self.b,self.a,s,op['id'],10,'synthetic')
        with self.assertRaisesRegex(ValueError,'Preço atual'):budget.reserve(self.p,self.b,self.a,s,op['id'],10,'synthetic',100,.002)
        with self.assertRaisesRegex(ValueError,'Saldo atual'):budget.reserve(self.p,self.b,self.a,s,op['id'],10,'synthetic',1,.001)
        budget.reserve(self.p,self.b,self.a,s,op['id'],10,'fresh synthetic',100,.001,node_for(op));self.assertEqual(s['operations'][op['id']]['status'],'reserved')
    def test_free_plan_zero_credit_cost(self):
        # Plano gratuito: crédito a R$ 0 só com orçamento aprovado a R$ 0; plano pago continua recusando preço zero.
        op=self.op();self.a['operations']=[op]
        with self.assertRaisesRegex(ValueError,'Preço atual'):budget.reserve(self.p,self.b,self.a,self.approve([op]),op['id'],10,'synthetic',100,0,node_for(op))
        self.d['quote']['credit_cost_brl']=0;s=self.approve([op]);validation.validate('quote',self.d['quote'])
        with self.assertRaisesRegex(ValueError,'Preço atual'):budget.reserve(self.p,self.b,self.a,s,op['id'],10,'synthetic',100,.001,node_for(op))
        budget.reserve(self.p,self.b,self.a,s,op['id'],10,'plano gratuito',100,0,node_for(op));self.assertEqual(s['operations'][op['id']]['status'],'reserved')
    def test_release_reserved_call(self):
        # Chamada que o fornecedor confirma sem execução nem cobrança: a reserva é desfeita e a operação volta a ficar pendente.
        op=self.op();self.a['operations']=[op];s=self.approve([op])
        budget.reserve(self.p,self.b,self.a,s,op['id'],10,'synthetic',100,.001,node_for(op))
        with self.assertRaisesRegex(ValueError,'evidência'):budget.release(s,op['id'],None)
        budget.release(s,op['id'],'run sem execução, 0 créditos','run-falho')
        self.assertEqual(s['operations'],{});self.assertEqual(s['released'][0]['remote_id'],'run-falho');self.assertEqual(budget.spent(s),0)
        budget.reserve(self.p,self.b,self.a,s,op['id'],10,'nova estimativa',100,.001,node_for(op))
        with self.assertRaisesRegex(ValueError,'já registrado'):budget.settle(s,op['id'],9,'run-falho')
        budget.settle(s,op['id'],9,'run-ok');self.assertTrue(s['operations'][op['id']]['settled_at'])
        with self.assertRaisesRegex(ValueError,'Só uma reserva pendente'):budget.release(s,op['id'],'tarde demais')
    def test_node_changed_after_quote(self):
        op=self.op();self.a['operations']=[op];s=self.approve([op]);node=node_for(op)
        node['node_id']='another-node'
        with self.assertRaisesRegex(ValueError,'Nó remoto mudou'):budget.reserve(self.p,self.b,self.a,s,op['id'],10,'synthetic',100,.001,node)
        with self.assertRaisesRegex(ValueError,'Registro do nó'):budget.reserve(self.p,self.b,self.a,s,op['id'],10,'synthetic',100,.001)
        self.assertEqual(s['operations'],{})
    def test_scene_ids_and_metadata(self):
        self.seed();self.a['scenes'][0]['id']='intro-stable';self.a['scenes'][1]['id']='closing-stable';validation.validate('production',self.d);self.assertEqual(validation.checkplan(self.p,self.b,self.a,self.cat)['seconds'],4)
        self.cat['images'][0]['size']='1x1'
        with self.assertRaisesRegex(ValueError,'Dimensões declaradas'): validation.checkplan(self.p,self.b,self.a,self.cat)
    def test_derived_voice_and_prompt(self):
        self.b['voices']=['aline'];self.a['scenes'][0]['narration']=[{'id':'n','voice':'aline','text':'Olá'}];self.a['soundtrack']=[{'path':'assets/audios/voice.wav','role':'narration','speech_id':'n','scene_id':'001','start':0,'volume':1}];op={'id':'voice','kind':'voice','target':'assets/audios/voice.wav','parameters':{'speech_id':'n','generations_count':1}};self.a['operations']=[op]
        validation.validate('plan',self.a);validation.resolve_operations(self.b,self.a);self.assertEqual(op['parameters']['text'],'Olá');self.assertEqual(op['parameters']['locale'],'pt-BR');self.assertTrue(op['parameters']['voice_id'])
        op['parameters']['text']='Errado'
        with self.assertRaisesRegex(ValueError,'derivado divergente'):validation.resolve_operations(self.b,self.a)
    def test_edit_contract_keeps_written_text(self):
        # Edições do motor partem do texto gravado: padrões do schema e dados derivados em memória não entram no contrato.
        production.write(self.p/'production.json',{'brief':{'theme':'t','audience':'a','purpose':'p'}})
        d=production.production(self.p);production.briefdefaults(d['brief'])
        production.edit_contract(self.p,lambda raw:raw['brief'].update(language='en-US'))
        self.assertEqual(production.read(self.p/'production.json'),{'brief':{'theme':'t','audience':'a','purpose':'p','language':'en-US'}})
        with self.assertRaises(ValueError): production.edit_contract(self.p,lambda raw:raw['brief'].update(language='xx'))
        self.assertEqual(production.read(self.p/'production.json')['brief']['language'],'en-US')  # inválido não grava
    def test_unconsumed_reference_generation(self):
        self.seed();self.a['visual_bible']=[{'id':'ref','description':'test','references':['assets/images/ref.png']}];self.a['operations']=[{'id':'ref','kind':'reference','target':'assets/images/ref.png','parameters':{'prompt':'ref','resolution':'1K','aspect_ratio':'16:9','generations_count':1}}]
        with self.assertRaisesRegex(ValueError,'Referência paga sem uso'):validation.checkplan(self.p,self.b,self.a,self.cat)
    def spoken(self):
        self.seed();self.b['voices']=['aline'];self.b['subtitles']['enabled']=True;self.b['subtitles']['highlight']='action';f=self.p/'assets/audios/voice.wav';f.parent.mkdir();production.execff('-f','lavfi','-i','sine=frequency=440:sample_rate=48000','-t',1,f);self.cat['audios']=[{'path':'assets/audios/voice.wav','sha256':production.filehash(f),'words':[{'text':'Faça','start':0,'end':.4},{'text':'agora','start':.5,'end':.95}]}];self.ops=ai_speech(self.cat['audios'][0],'fala','aline','Faça agora',self.b['language'],self.p);self.a['scenes'][0]['narration']=[{'id':'fala','voice':'aline','text':'Faça agora'}];self.a['soundtrack']=[{'path':'assets/audios/voice.wav','role':'narration','speech_id':'fala','scene_id':'001','start':0,'volume':1}];self.a['captions']=timeline.sync_captions(self.p,self.b,self.a,self.cat)
    def test_semantic_review_invalidated(self):
        self.spoken();s=self.approve();s['storyboard_approval']=approvals.storyboard_hash(self.p,self.b,self.a);production.save(self.p,s)
        with self.assertRaisesRegex(ValueError,'Revise os destaques'):validation.prerender(self.p,self.b,self.a,self.cat)
        self.a['captions'][0]['words'][0]['highlight']=True;s['highlight_review']={'signature':timeline.highlight_signature(self.b,self.a),'evidence':'synthetic semantic review'};production.save(self.p,s);validation.prerender(self.p,self.b,self.a,self.cat)
        self.b['subtitles']['highlight']='evidence'
        with self.assertRaisesRegex(ValueError,'Revise os destaques'):validation.prerender(self.p,self.b,self.a,self.cat)
    def test_overlay_collision_and_plain_export(self):
        self.spoken();self.a['overlays']=[{'text':'Título','position':'bottom','start':0,'end':1}]
        with self.assertRaisesRegex(ValueError,'Overlay conflita'):validation.checkplan(self.p,self.b,self.a,self.cat)
        self.b['subtitles']['burn_in']=False;validation.checkplan(self.p,self.b,self.a,self.cat);original=rendering.subtitle_contents(self.p,self.b,self.a)['srt'];self.b['subtitles'].update(size='large',primary='#FF0000',style='karaoke');self.assertEqual(original,rendering.subtitle_contents(self.p,self.b,self.a)['srt'])
    def test_sixty_second_local_render(self):
        self.seed();self.b.update(duration_seconds=60,visual_mode='static',thumbnail=False);self.a['thumbnail']=None;self.a['overlays']=[];self.a['scenes']=[{'id':f'stable-{i}','name':f'Cena {i}','narration':[],'reference_ids':[],'visuals':[{'kind':'image','path':f'assets/images/scene_{1+i%2:03d}.png','duration':5,'motion':'static'}],'transition':{'type':'cut','duration':0}} for i in range(12)]
        original=production.config
        def low_res(name):
            c=original(name)
            if name=='rendering':c['dimensions']['hd']['16:9']=[160,90]
            return c
        with patch.object(production,'config',side_effect=low_res):
            s=self.approve();s['storyboard_approval']=approvals.storyboard_hash(self.p,self.b,self.a);production.save(self.p,s);rendering.render(self.p,self.b,self.a,self.cat);self.assertEqual(set(rendering.verify(self.p,self.b,self.a)),{'video.mp4','publishing.md'});self.assertAlmostEqual(production.duration(self.p/'outputs/video.mp4'),60,places=1)
if __name__=='__main__': unittest.main()
