"""Regressões locais; mídia sintética e registros simulados nunca são amostras de voz reais."""
import copy, datetime as dt, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import approvals, assets, production, rendering, timeline, validation
import isolation  # noqa: F401  vinhetas reais fora dos testes
from core import production as storage
from core import budget as finance
from core import cli
FIXTURE=Path(__file__).parent/'fixtures/production.json'
from provider_fixture import ai_speech, node_for
class Consolidation(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.p=Path(self.tmp.name); self.d=production.read(FIXTURE); self.b=self.d['brief']; self.a=self.d['plan']; self.cat=self.d['assets']; production.briefdefaults(self.b)
        self.d['quote'].update(expires_at=(production.now()+dt.timedelta(hours=1)).isoformat(),available_credits=10000)
    def tearDown(self): self.tmp.cleanup()
    def op(self,kind='image',target='assets/images/scene_001.png',id='image-1',**params):
        defaults={'prompt':'Teste','resolution':'1K','aspect_ratio':'16:9','generations_count':1}
        defaults.update(params); return {'id':id,'kind':kind,'target':target,'parameters':defaults}
    def image(self,path,source='local'):
        f=self.p/path; f.parent.mkdir(parents=True,exist_ok=True); production.execff('-f','lavfi','-i','color=c='+('teal' if path.endswith('002.png') else 'navy')+':s=64x64','-frames:v',1,'-threads',1,f); e={'path':path,'source':source,'license':'synthetic test','sha256':production.filehash(f)}; self.cat['images'].append(e); return e
    def audio(self,path='assets/audios/voice.wav',length=1):
        f=self.p/path; f.parent.mkdir(parents=True,exist_ok=True); production.execff('-f','lavfi','-i','sine=frequency=440:sample_rate=48000','-t',length,f); e={'path':path,'source':'local','license':'synthetic test','sha256':production.filehash(f)}; self.cat['audios'].append(e); return e
    def quote(self,ops,credits=100):
        self.d['quote']['items']=[{'id':o['id'],'credits':credits,'evidence':'synthetic estimate','operation_hash':finance.operation_hash(o),'provider_node':node_for(o)} for o in ops];return self.d['quote']
    def test_closed_parameters(self):
        self.a['operations']=[self.op()]; validation.validate('plan',self.a)
        for field,value in [('settings',{'generations_count':99}),('text','extra'),('resolution',4),('generations_count',2)]:
            bad=copy.deepcopy(self.a);bad['operations'][0]['parameters'][field]=value
            with self.subTest(field=field), self.assertRaises(ValueError): validation.validate('plan',bad)
        # Opções do modelo ficam em models.json: o schema aceita o texto e plan recusa o valor fora do modelo.
        bad=copy.deepcopy(self.a);bad['operations']=[self.op(target='assets/images/novo.png',resolution='1080p')];validation.validate('plan',bad)
        self.assertRaisesRegex(ValueError,'fora do aceito',validation.checkplan,self.p,self.b,bad,self.cat)
    def test_missing_reference_destination(self):
        self.a['operations']=[self.op(kind='reference')]; self.assertRaisesRegex(ValueError,'sem destino',validation.checkplan,self.p,self.b,self.a,self.cat)
    def test_circular_operations(self):
        self.a['scenes'][0]['visuals'][0]['image_prompt']='Teste'; self.a['scenes'][1]['visuals'][0]['image_prompt']='Teste'
        self.a['operations']=[self.op(reference_paths=['assets/images/scene_002.png']),self.op(target='assets/images/scene_002.png',id='image-2',reference_paths=['assets/images/scene_001.png'])]
        self.assertRaisesRegex(ValueError,'circular',validation.checkplan,self.p,self.b,self.a,self.cat)
    def test_budget_limit_and_history(self):
        op=self.op(); self.a['operations']=[op]; self.b['max_budget_brl']=.01; q=self.quote([op]); self.assertRaisesRegex(ValueError,'Teto monetário',finance.quote_budget,q,self.b,self.a)
        self.b['max_budget_brl']=20; q['credit_cost_brl']=.01; q['local_cost_brl']=.5; budget=finance.quote_budget(q,self.b,self.a)
        def spent(): return {'operations':{op['id']:{'status':'settled','credits':80,'credit_cost_brl':.01}},'budget':budget,'budget_approval':production.digest(budget)}
        # Substituído antes da entrega: só os créditos cobrados; a nova cotação traz o custo operacional do escopo inteiro.
        replaced=spent(); finance.close_budget(replaced); self.assertAlmostEqual(finance.financial_history(replaced)['historical_cost_brl'],.8)
        # Na entrega: créditos e custo operacional, lançados uma única vez.
        s=spent(); finance.close_budget(s,delivered=True); finance.close_budget(s,delivered=True); self.assertEqual(len(s['cost_history']),1); self.assertEqual(finance.financial_history(s)['historical_credits'],80); self.assertAlmostEqual(finance.financial_history(s)['historical_cost_brl'],1.3)
        second=self.op(target='assets/images/new.png',id='image-2'); self.a['operations']=[op,second]; q=self.quote([second]); q['credit_cost_brl']=.02; b2=finance.quote_budget(q,self.b,self.a,s); self.assertEqual(b2['historical_credits'],80); self.assertGreater(b2['cumulative_price_brl'],b2['price_brl']); self.assertRaises(ValueError,finance.quote_budget,self.quote([op,second]),self.b,self.a,s)
    def test_approval_scope(self):
        op=self.op(); self.a['operations']=[op]; sh=approvals.planhash(self.b,self.a); bh=finance.budgethash(self.b,self.a,[op['id']]); self.b['subtitles']['primary']='#00FF00'; self.assertEqual(sh,approvals.planhash(self.b,self.a));self.assertEqual(bh,finance.budgethash(self.b,self.a,[op['id']]))
        op['parameters']['resolution']='2K';self.assertEqual(sh,approvals.planhash(self.b,self.a));self.assertNotEqual(bh,finance.budgethash(self.b,self.a,[op['id']]))
    def test_historical_prompt_and_remote(self):
        self.image('assets/images/scene_002.png'); e=self.image('assets/images/scene_001.png','ai'); op=self.op();self.a['scenes'][0]['visuals'][0]['image_prompt']='Teste';e.update(provider='elevenlabs',model=production.config('models')['image'],operation=op['id'],generation_id='synthetic',generated_at='2026-12-04'); s={'operations':{op['id']:{'status':'settled','credits':100,'operation':finance.effective_operation(op),'artifact':{'path':e['path'],'sha256':e['sha256']},'remote_id':'synthetic','input_hashes':{}}}};production.save(self.p,s);validation.checkplan(self.p,self.b,self.a,self.cat)
        self.a['scenes'][0]['visuals'][0]['image_prompt']='changed';self.assertRaisesRegex(ValueError,'histórico',validation.checkplan,self.p,self.b,self.a,self.cat)
        self.a['scenes'][0]['visuals'][0]['image_prompt']='Teste';e['generation_id']='other'; self.assertRaisesRegex(ValueError,'ID remoto',validation.checkplan,self.p,self.b,self.a,self.cat)
    def test_global_pending(self):
        other=self.p/'test/episodes/other'; other.mkdir(parents=True);production.save(other,{'operations':{'o':{'status':'reserved'}}});
        with patch.object(storage,'PROD',self.p),patch.object(sys,'argv',['vid.py','reserve','test/new']):
            self.assertRaisesRegex(ValueError,'pendente na conta',cli.main)
    def test_motion_requires_motion(self):
        for sc in self.a['scenes']:sc['visuals'][0]['motion']='static'
        self.assertRaisesRegex(ValueError,'Motion exige',validation.checkplan,self.p,self.b,self.a,self.cat)
    def test_voices_without_speech(self):
        self.b['voices']=['aline']; self.assertRaisesRegex(ValueError,'Vozes selecionadas',validation.checkplan,self.p,self.b,self.a,self.cat)
    def test_overlays_not_captions(self):
        self.a['captions']=[{'speech_id':'unknown','words':[{'text':'Título','start':0,'end':1,'highlight':False}]}];self.b['subtitles']['enabled']=True;self.assertRaisesRegex(ValueError,'Legenda sem fala',validation.checkplan,self.p,self.b,self.a,self.cat)
    def test_free_and_license(self):
        e=self.audio('assets/audios/music.wav'); e.update(source='acquired',cost_brl=2,url='https://example.invalid',author='test',permitted_uses=['all']); self.a['soundtrack']=[{'path':e['path'],'start':0,'volume':.1,'role':'music'}];self.assertRaisesRegex(ValueError,'gratuito',validation.checkplan,self.p,self.b,self.a,self.cat)
        e['cost_brl']=0;e['permitted_uses']=['other'];self.assertRaisesRegex(ValueError,'Licença',validation.checkplan,self.p,self.b,self.a,self.cat)
    def test_track_end(self):
        e=self.audio('assets/audios/music.wav');self.a['soundtrack']=[{'path':e['path'],'start':1,'end':1.5,'source_start':.1,'volume':.1,'role':'music'}];timeline.validate_audio(self.p,self.b,self.a,self.cat);self.assertIn('atrim=start=0.1:duration=0.5',timeline.audio_graph(self.p,self.a,4)[1]);self.a['soundtrack'][0]['end']=5;self.assertRaisesRegex(ValueError,'Faixa fora',validation.checkplan,self.p,self.b,self.a,self.cat)
    def test_transitions_combined(self):
        self.b['duration_seconds']=None; self.a['scenes'][1]['transition']['duration']=1.5; third=copy.deepcopy(self.a['scenes'][1]);third['id']='003';third['transition']['duration']=1.5;self.a['scenes'].append(third);self.assertRaisesRegex(ValueError,'Transições sobrepostas',validation.checkplan,self.p,self.b,self.a,self.cat)
    def test_thumbnail_type_and_independence(self):
        self.a['thumbnail']['path']='assets/audios/not-image.mp3';self.assertRaisesRegex(ValueError,'Capa precisa',validation.checkplan,self.p,self.b,self.a,self.cat)
        th=rendering.thumbnail_ass(self.p,self.b,self.a);self.b['subtitles'].update(animation='karaoke',highlight_style='box',accent='#FF0000');self.assertEqual(th,rendering.thumbnail_ass(self.p,self.b,self.a))
    def test_catalog_hashes_and_orphans(self):
        e=self.image('assets/images/scene_001.png');e2=self.image('assets/images/rejected.png');production.save(self.p,{'operations':{}}); orphan=self.p/'assets/images/unknown.png';orphan.write_bytes(b'unknown origin');part=self.p/'assets/images/download.png.part';part.write_bytes(b'partial');production.write(self.p/'production.json',self.d);assets.cleanup_assets(self.p,self.d,self.b,self.a);self.assertFalse(part.exists())
        self.assertEqual([x['path'] for x in production.read(self.p/'production.json')['assets']['images']],[e['path']]);self.assertFalse((self.p/e2['path']).exists());self.assertTrue(orphan.exists());self.assertIn('assets/images/unknown.png',production.state(self.p)['orphan_assets']);e.pop('sha256');self.assertRaises(ValueError,validation.validate,'assets',self.cat)
    def test_real_local_render_clip_audio_captions_webm(self):
        # Audio is a synthetic tone, not speech; declared words are test fixtures for synchronization.
        self.b.update(visual_mode='hybrid',voices=['aline'],aspect_ratio='9:16');self.b['subtitles']['enabled']=True;self.b['subtitles']['highlight']='none';self.b['formats']['video']='webm';self.b['formats']['subtitle']='vtt';self.b['thumbnail_style']['aspect_ratio']='1:1'
        for i in ('001','002'):self.image(f'assets/images/scene_{i}.png')
        clip=self.p/'assets/videos/clip.mp4';clip.parent.mkdir();production.execff('-f','lavfi','-i','color=c=teal:s=64x64:r=30','-t',2.3,'-c:v','libx264','-pix_fmt','yuv420p',clip);self.cat['videos'].append({'path':'assets/videos/clip.mp4','source':'local','license':'synthetic test','sha256':production.filehash(clip)})
        self.a['scenes'][1]['visuals'][0]={'kind':'video','path':'assets/videos/clip.mp4','duration':2.25}
        e=self.audio();e.update(words=[{'text':'Olá','start':0,'end':.45},{'text':'mundo','start':.5,'end':.95}]);ops=ai_speech(e,'speech','aline','Olá mundo',self.b['language'],self.p);self.a['scenes'][0]['narration']=[{'id':'speech','voice':'aline','text':'Olá mundo'}];self.a['soundtrack']=[{'path':e['path'],'role':'narration','speech_id':'speech','scene_id':'001','start':0,'volume':1}];self.a['captions']=timeline.sync_captions(self.p,self.b,self.a,self.cat)
        validation.validate('production',self.d);validation.checkplan(self.p,self.b,self.a,self.cat);rendering.storyboard(self.p,self.b,self.a,self.cat);manifest=production.read(self.p/'caches/storyboard.json');self.assertIn('assets/videos/clip.mp4',[t['path'] for page in manifest['tiles'].values() for t in page]);timeline.validate_audio(self.p,self.b,self.a,self.cat);e['words'][0]['text']='Errado';self.assertRaisesRegex(ValueError,'Texto dos tempos',timeline.validate_audio,self.p,self.b,self.a,self.cat);e['words'][0]['text']='Olá';
        production.write(self.p/'production.json',self.d);budget=finance.quote_budget(self.d['quote'],self.b,self.a);production.save(self.p,{'operations':ops,'script_approval':approvals.planhash(self.b,self.a),'budget':budget,'budget_approval':production.digest(budget),'storyboard_approval':approvals.storyboard_hash(self.p,self.b,self.a)});rendering.render(self.p,self.b,self.a,self.cat); files=rendering.verify(self.p,self.b,self.a);self.assertEqual(set(files),{'video.webm','thumbnail.png','subtitles.vtt','publishing.md'})
        # Arquivo de legenda escolhível: gravada sem arquivo não gera VTT; só arquivo, sai o VTT pedido.
        self.b['subtitles']['file']=False;rendering.render(self.p,self.b,self.a,self.cat);files=rendering.verify(self.p,self.b,self.a);self.assertEqual(set(files),{'video.webm','thumbnail.png','publishing.md'})
        self.b['subtitles'].update(file=True,burn_in=False);rendering.render(self.p,self.b,self.a,self.cat);files=rendering.verify(self.p,self.b,self.a);self.assertEqual(set(files),{'video.webm','thumbnail.png','subtitles.vtt','publishing.md'});self.assertIn('Olá mundo',(self.p/'outputs/subtitles.vtt').read_text()); (self.p/'outputs/subtitles.vtt').write_text('WEBVTT\n\n');self.assertRaisesRegex(ValueError,'Conteúdo da legenda',rendering.verify,self.p,self.b,self.a)
if __name__=='__main__': unittest.main()
