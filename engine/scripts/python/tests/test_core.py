import sys, io, contextlib, json, unittest, tempfile, datetime as dt
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import approvals, assets, cli, production, rendering, timeline, validation
import isolation  # noqa: F401  vinhetas reais fora dos testes
from core import production as storage
from core import budget as finance
FIXTURE=Path(__file__).resolve().parent/'fixtures/production.json'  # exemplo técnico, só para testes
from provider_fixture import node_for
class Core(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.p=Path(self.tmp.name); self.t=production.read(FIXTURE); self.b=self.t['brief']; self.a=self.t['plan']; self.applied=production.briefdefaults(self.b)
    def tearDown(self): self.tmp.cleanup()
    def test_plan(self):
        self.seed_images()
        validation.validate('brief',self.b); validation.validate('plan',self.a); self.assertEqual(validation.checkplan(self.p,self.b,self.a,self.t['assets'])['seconds'],4)
    def test_locale(self):
        self.b['language']='es-MX'; self.assertRaises(ValueError,validation.validate,'brief',self.b)
    def test_path(self): self.assertRaises(ValueError,production.local,self.p,'../escape')
    def test_budget(self):
        self.t['quote'].update(expires_at=(production.now()+dt.timedelta(hours=1)).isoformat(),local_cost_brl=20); self.assertEqual(finance.quote_budget(self.t['quote'],self.b,self.a)['price_brl'],57.15)
    def test_expired(self):
        self.assertRaises(ValueError,finance.quote_budget,self.t['quote'],self.b,self.a); self.assertRaises(ValueError,finance.quote_budget,None,self.b,self.a)
    def test_captions(self):
        self.a['captions']=[{'speech_id':'fala','words':[{'text':'Exemplo','start':2.25,'end':2.65,'highlight':False},{'text':'visual','start':2.65,'end':3.25,'highlight':True}]}]
        # Sem gravação no vídeo: arquivo de legenda em outputs/. Gravada: só o .ass de trabalho, sem arquivo à parte.
        self.b['subtitles'].update(enabled=True,burn_in=False)
        rendering.subtitles(self.p,self.b,self.a); text=(self.p/'outputs/subtitles.srt').read_text(); self.assertIn('00:00:02,250',text); self.assertNotIn('*',text)
        self.assertIn(self.p/'outputs/subtitles.srt',rendering.expected(self.p,self.b))
        self.b['subtitles']['burn_in']=True; (self.p/'outputs/subtitles.srt').unlink()
        self.assertEqual(rendering.subtitles(self.p,self.b,self.a),self.p/'caches/subtitles.ass'); self.assertTrue((self.p/'outputs/subtitles.srt').exists()); self.assertIn(self.p/'outputs/subtitles.srt',rendering.expected(self.p,self.b))
    def test_layout(self):
        old=storage.PROD; storage.PROD=self.p
        try:
            # Produção = canal/episódio; o canal precisa do prompt (brandings/branding.md, não vazio) antes da primeira produção.
            full=['--theme',' t ','--audience','a','--purpose','p']
            sys.argv=['vid.py','init','demo',*full]; self.assertRaisesRegex(ValueError,'canal/episódio',cli.main)
            sys.argv=['vid.py','init','test/demo',*full]; self.assertRaisesRegex(ValueError,'Canal não encontrado',cli.main)
            self.assertFalse((self.p/'test').exists())
            # channel monta o esqueleto padrão; branding.md vazio ou em branco bloqueia o init; repetir não sobrescreve nada.
            sys.argv=['vid.py','channel','test']
            with contextlib.redirect_stdout(io.StringIO()): cli.main()
            for x in (*production.CHANNEL_LAYOUT,'brandings/branding.md'): self.assertTrue((self.p/'test'/x).exists(),x)
            sys.argv=['vid.py','init','test/demo',*full]; self.assertRaisesRegex(ValueError,'branding.md',cli.main)
            (self.p/'test/brandings/branding.md').write_text(' \n'); self.assertRaisesRegex(ValueError,'branding.md',cli.main)
            (self.p/'test/brandings/branding.md').write_text('# Canal de testes\n')
            sys.argv=['vid.py','channel','test']
            with contextlib.redirect_stdout(io.StringIO()): cli.main()
            self.assertEqual((self.p/'test/brandings/branding.md').read_text(),'# Canal de testes\n')
            sys.argv=['vid.py','channel','Test X']; self.assertRaisesRegex(ValueError,'Nome de canal',cli.main)
            sys.argv=['vid.py','init','test/demo','--theme','t']; self.assertRaisesRegex(ValueError,'--audience',cli.main)
            self.assertFalse((self.p/'test/episodes/demo').exists())
            sys.argv=['vid.py','init','test/demo',*full]
            with contextlib.redirect_stdout(io.StringIO()): cli.main()
            d=self.p/'test/episodes/demo'
            for x in production.LAYOUT: self.assertTrue((d/x).is_dir(),x)
            # Esqueleto válido desde o início: só os três obrigatórios; o resto vem dos padrões do schema.
            self.assertEqual(production.read(d/'production.json'),{'brief':{'theme':'t','audience':'a','purpose':'p'}})
            self.assertEqual(production.production(d)['assets'],{'audios':[],'images':[],'videos':[]})
            sys.argv=['vid.py','plan','test/demo']; out=io.StringIO()
            with contextlib.redirect_stdout(out): cli.main()  # plano pendente não é erro
            self.assertEqual(json.loads(out.getvalue())['plano'],'pendente')
            sys.argv=['vid.py','docs','test/demo']; self.assertRaises(ValueError,cli.main)
            sys.argv=['vid.py','status','test/inexistente']; self.assertRaisesRegex(ValueError,'Produção não encontrada',cli.main)
        finally: storage.PROD=old
    def test_assets(self):
        img=self.p/'assets/images/scene_001.png'; img.parent.mkdir(parents=True); img.write_bytes(b'x')
        e={'path':'assets/images/scene_001.png','source':'ai','license':'teste','provider':'elevenlabs','model':'flux-3-image','operation':'img-001','generation_id':'g','generated_at':'2026-12-04','sha256':production.filehash(img)}
        self.t['assets']['images']=[e]; validation.validate('production',self.t)
        self.assertRaisesRegex(ValueError,'sem operação reconciliada',assets.checkassets,self.p,self.t['assets'])
        op={'id':'img-001','kind':'image','target':e['path'],'parameters':{'prompt':'d','resolution':'1K','aspect_ratio':'16:9','generations_count':1}}
        self.a['scenes'][0]['visuals'][0]['image_prompt']='d'; self.a['operations']=[op]
        production.save(self.p,{'operations':{'img-001':{'status':'settled','operation':finance.effective_operation(op),'remote_id':'g','credits':1,'artifact':{'path':e['path'],'sha256':e['sha256']}}}})
        assets.checkassets(self.p,self.t['assets']); self.assertRaises(ValueError,assets.requireassets,self.p,self.t['assets'],assets.used(self.b,self.a))
        del e['generation_id']; self.assertRaises(ValueError,validation.validate,'production',self.t)
    def test_configs_match_schema(self):
        # Configs e schema precisam falar a mesma língua.
        br=production.schema('brief')['properties']; ratios=production.schema('common')['$defs']['aspect_ratio']['enum']
        dims=production.config('rendering')['dimensions']; self.assertEqual(set(dims),set(br['resolution']['enum']))
        for r in dims.values(): self.assertEqual(set(r),set(ratios))
        kinds=set(production.schema('operations')['items']['properties']['kind']['enum']); self.assertTrue(kinds<=set(production.config('models')))
    def test_schema_parts(self):
        # Cada parte do contrato é um schema válido, todo $ref aponta para algo existente e a raiz cobre as quatro seções.
        import jsonschema
        registry=production.schemas(); files=production.SCHEMAS; self.assertTrue(all(f.is_file() for f in files))
        self.assertEqual({f.stem for f in files},{'production','brief','plan','operations','quote','assets','common'})
        self.assertEqual(set(production.schema()['properties']),{'brief','plan','quote','assets'})
        def refs(x):
            if isinstance(x,dict): return ([x['$ref']] if '$ref' in x else [])+[r for v in x.values() for r in refs(v)]
            return [r for v in x for r in refs(v)] if isinstance(x,list) else []
        for f in files:
            s=production.read(f); jsonschema.Draft202012Validator.check_schema(s); resolver=registry.resolver(base_uri=f.name)
            for r in refs(s):
                with self.subTest(file=f.name,ref=r): resolver.lookup(r)
        validation.validate('production',self.t)
        for section in ('brief','plan','quote','assets'): validation.validate(section,self.t[section])
    def test_defaults(self):
        # Só tema, público e finalidade são obrigatórios; o resto vem do schema.
        self.assertIn('language',self.applied); self.assertIn('formats.video',self.applied); self.assertEqual(self.b['language'],'pt-BR'); self.assertEqual(self.b['subtitles']['animation'],'fade')
        validation.validate('brief',{'theme':'t','audience':'a','purpose':'p'}); self.assertRaises(ValueError,validation.validate,'brief',{'theme':'t'})
        refs=[{'path':f'assets/images/ref_{i}.png','description':'produto'} for i in range(4)]
        self.assertRaises(ValueError,validation.validate,'brief',{'theme':'t','audience':'a','purpose':'p','references':refs})
    def test_duration_target(self):
        self.b['duration_seconds']=3.5; self.assertRaises(ValueError,validation.checkplan,self.p,self.b,self.a,self.t['assets'])  # 4 s passa do alvo
        self.b['duration_seconds']=8; self.assertRaises(ValueError,validation.checkplan,self.p,self.b,self.a,self.t['assets'])  # muito abaixo
    def test_reference_ids(self):
        self.seed_images()
        self.a['scenes'][0]['reference_ids']=['nao-existe']; self.assertRaises(ValueError,validation.checkplan,self.p,self.b,self.a,self.t['assets'])
        self.a['visual_bible']=[{'id':'aline','description':'mulher, 35 anos','references':[]}]; self.a['scenes'][0]['reference_ids']=['aline']; validation.checkplan(self.p,self.b,self.a,self.t['assets'])
    def test_approval_scope(self):
        # Edição não derruba a aprovação; roteiro e gasto derrubam.
        h=approvals.planhash(self.b,self.a); self.a['captions']=[]; self.a['soundtrack']=[{'path':'assets/audios/x.mp3','start':0,'volume':.3}]; self.a['scenes'][0]['visuals'][0]['duration']=1.5; self.a['scenes'][1]['transition']={'type':'cut','duration':0}
        self.assertEqual(approvals.planhash(self.b,self.a),h)
        self.a['scenes'][0]['visuals'][0]['image_prompt']='outro'; self.assertNotEqual(approvals.planhash(self.b,self.a),h)
    def test_extensions_match(self):
        # fetch e catálogo aceitam os mesmos arquivos.
        e={'sha256':'a'*64,'source':'local','license':'l'}
        for kind,(exts,_) in assets.KINDS.items():
            for x in exts: validation.validate('assets',{'audios':[],'images':[],'videos':[],kind:[{**e,'path':f'assets/{kind}/nome{x}'}]})
        self.assertRaises(ValueError,validation.validate,'assets',{'audios':[],'images':[{**e,'path':'assets/images/a.gif'}],'videos':[]})
    def test_fetch_guards(self):
        self.assertRaises(ValueError,assets.fetch,self.p,'https://x/y.png','images/y.png')  # fora de assets/
        self.assertRaises(ValueError,assets.fetch,self.p,'http://x/y.png','assets/images/y.png')  # sem HTTPS
        self.assertRaises(ValueError,assets.fetch,self.p,'https://x/y.exe','assets/audios/y.exe')  # extensão
    def test_checks(self):
        self.seed_images()
        # Legenda ligada sem fala e sem legendas: erro logo no plano, não no render.
        self.b['subtitles']['enabled']=True; self.a['captions']=[]; self.assertRaisesRegex(ValueError,'Legendas ligadas',validation.checkplan,self.p,self.b,self.a,self.t['assets'])
        self.b['subtitles']['enabled']=False; validation.checkplan(self.p,self.b,self.a,self.t['assets'])
        # Referência do usuário precisa estar catalogada com origem client.
        self.b['references']=[{'path':'assets/images/produto.png','description':'produto'}]; self.assertRaisesRegex(ValueError,'Referência',validation.checkplan,self.p,self.b,self.a,self.t['assets'])
        img=self.p/'assets/images/produto.png'; img.parent.mkdir(parents=True,exist_ok=True); production.execff('-f','lavfi','-i','color=s=64x64','-frames:v',1,'-threads',1,img)
        self.t['assets']['images'].append({'path':'assets/images/produto.png','source':'client','license':'Enviada pelo usuário','sha256':production.filehash(img)}); validation.checkplan(self.p,self.b,self.a,self.t['assets'])
        # Texto da capa pedido no brief precisa ser o do plano; null deixa a IA escolher.
        self.b['thumbnail_text']='Outro'; self.assertRaisesRegex(ValueError,'Texto da capa',validation.checkplan,self.p,self.b,self.a,self.t['assets'])
    def test_aspect_warning(self):
        self.seed_images()
        self.assertTrue(any('bordas' in w for w in validation.checkplan(self.p,self.b,self.a,self.t['assets'])['avisos']))
    def test_messages_pt(self):
        self.b['language']='es-MX'; self.assertRaisesRegex(ValueError,"brief.language: valor 'es-MX' inválido",validation.validate,'brief',self.b)
    def test_fonts_downloaded(self):
        # Fontes do Google Fonts em caches/fonts/ da produção: regular e bold quando a família tem, reaproveitadas e
        # baixadas de novo quando o cache some; família inexistente é recusada (precisa de internet).
        for font in ('Inter','Montserrat','Poppins'):
            d=production.font_dir(self.p,font)
            self.assertEqual(sorted(x.name for x in d.iterdir()),['400.ttf','700.ttf'],font)
        self.assertEqual([x.name for x in production.font_dir(self.p,'Bebas Neue').iterdir()],['400.ttf'])
        (d/'700.ttf').write_bytes(b'x'); self.assertEqual((production.font_dir(self.p,font)/'700.ttf').read_bytes(),b'x')  # cache
        import shutil; shutil.rmtree(self.p/'caches/fonts'); self.assertTrue((production.font_dir(self.p,font)/'400.ttf').is_file())
        self.assertRaisesRegex(ValueError,'não encontrada no Google Fonts',production.font_dir,self.p,'Nonexistent Fontzz')
        self.assertRaisesRegex(ValueError,'Nome de fonte inválido',production.font_dir,self.p,'../x')
        self.b['subtitles'].update(enabled=True,burn_in=True,font='Bebas Neue')
        self.assertEqual(timeline.caption_style(self.b)['font'],'Bebas Neue')
    def test_voice_defaults(self):
        # Voz não respondida: a IA escolhe (null) e o plano exige a escolha. Sem fala: legenda desligada, salvo pedido.
        b={'theme':'t','audience':'a','purpose':'p'}; production.briefdefaults(b); self.assertIsNone(b['voices']); self.assertTrue(b['subtitles']['enabled'])
        b2=dict(self.b,voices=None); self.assertRaisesRegex(ValueError,'Voz ainda não definida',validation.checkplan,self.p,b2,self.a,self.t['assets'])
        b3={'theme':'t','audience':'a','purpose':'p','voices':[]}; production.briefdefaults(b3); self.assertFalse(b3['subtitles']['enabled'])
        b4={'theme':'t','audience':'a','purpose':'p','voices':[],'subtitles':{'enabled':True}}; production.briefdefaults(b4); self.assertTrue(b4['subtitles']['enabled'])
    def seed_images(self):
        for n in ('001','002'):
            img=self.p/f'assets/images/scene_{n}.png'; img.parent.mkdir(parents=True,exist_ok=True); production.execff('-f','lavfi','-i','color=c=navy:s=64x64','-frames:v',1,'-threads',1,img)
        self.t['assets']['images']=[{'path':f'assets/images/scene_{n}.png','source':'local','license':'teste','sha256':production.filehash(self.p/f'assets/images/scene_{n}.png')} for n in ('001','002')]
    def ready(self):
        self.seed_images()
        self.a['operations']=[]
        self.t['quote'].update(expires_at=(production.now()+dt.timedelta(hours=1)).isoformat(),available_credits=100,items=[]); budget=finance.quote_budget(self.t['quote'],self.b,self.a); production.save(self.p,{'operations':{},'script_approval':approvals.planhash(self.b,self.a),'storyboard_approval':approvals.storyboard_hash(self.p,self.b,self.a),'budget':budget,'budget_approval':production.digest(budget)})
    def test_narration_plan(self):
        self.seed_images(); self.b['voices']=['aline']; self.a['scenes'][0]['narration']=[{'id':'speech-1','voice':'aline','text':'Olá'}]
        self.assertRaisesRegex(ValueError,'Narração sem áudio planejado',validation.checkplan,self.p,self.b,self.a,self.t['assets'])
        self.a['soundtrack']=[{'path':'assets/audios/aline_narration.mp3','start':0,'volume':1,'role':'narration','scene_id':'001','speech_id':'speech-1'}]
        self.a['operations']=[{'id':'voice-1','kind':'voice','target':'assets/audios/aline_narration.mp3','parameters':{'speech_id':'speech-1','text':'Olá','voice_id':'aline','locale':'pt-BR','generations_count':1}}]
        validation.checkplan(self.p,self.b,self.a,self.t['assets'])
        self.a['soundtrack']=[]; self.ready(); self.assertRaisesRegex(ValueError,'Narração sem áudio',validation.prerender,self.p,self.b,self.a,self.t['assets'])
    def test_unused_operation(self):
        self.a['operations']=[{'id':'extra','kind':'image','target':'assets/images/unused.png','parameters':{'prompt':'d','resolution':'1K','aspect_ratio':'16:9','generations_count':1}}]
        validation.validate('plan',self.a); self.assertRaisesRegex(ValueError,'sem finalidade',validation.checkplan,self.p,self.b,self.a,self.t['assets'])
    def test_budget_after_expiry(self):
        # Orçamento aprovado continua valendo após a cotação vencer; mudar o roteiro derruba.
        self.a['operations']=[{'id':'img-1','kind':'image','target':'assets/images/scene_001.png','parameters':{'prompt':'d','resolution':'1K','aspect_ratio':'16:9','generations_count':1}}]
        self.t['quote'].update(expires_at=(production.now()+dt.timedelta(hours=1)).isoformat(),available_credits=1000,items=[{'id':'img-1','credits':100,'evidence':'mcp','operation_hash':finance.operation_hash(self.a['operations'][0]),'provider_node':node_for(self.a['operations'][0])}]); budget=finance.quote_budget(self.t['quote'],self.b,self.a); production.save(self.p,{'operations':{},'script_approval':approvals.planhash(self.b,self.a),'budget':budget,'budget_approval':production.digest(budget)})
        self.t['quote']['expires_at']='2000-01-01T00:00:00Z'; self.assertEqual(finance.assertbudget(self.p,self.b,self.a)['limit_credits'],120)
        self.a['scenes'][0]['visuals'][0]['image_prompt']='outro'; self.assertRaises(ValueError,finance.assertbudget,self.p,self.b,self.a)
    def budgeted(self,credits=100,contingency=.2):
        # Roteiro e orçamento aprovados para uma operação de imagem.
        self.a['operations']=[{'id':'img-1','kind':'image','target':'assets/images/scene_001.png','parameters':{'prompt':'d','resolution':'1K','aspect_ratio':'16:9','generations_count':1}},{'id':'img-2','kind':'image','target':'assets/images/scene_002.png','parameters':{'prompt':'d','resolution':'1K','aspect_ratio':'16:9','generations_count':1}}]
        self.t['quote'].update(expires_at=(production.now()+dt.timedelta(hours=1)).isoformat(),available_credits=1000,contingency=contingency,items=[{'id':'img-1','credits':credits,'evidence':'mcp','operation_hash':finance.operation_hash(self.a['operations'][0]),'provider_node':node_for(self.a['operations'][0])},{'id':'img-2','credits':credits,'evidence':'mcp','operation_hash':finance.operation_hash(self.a['operations'][1]),'provider_node':node_for(self.a['operations'][1])}])
        budget=finance.quote_budget(self.t['quote'],self.b,self.a); s={'operations':{},'script_approval':approvals.planhash(self.b,self.a),'budget':budget,'budget_approval':production.digest(budget)}; production.save(self.p,s); return s
    def test_contingency(self):
        # Cada item pode variar até a contingência; o teto total nunca é ultrapassado.
        s=self.budgeted(); self.assertRaisesRegex(ValueError,'contingência',finance.reserve,self.p,self.b,self.a,s,'img-1',121,'mcp',1000,.001,node_for(self.a['operations'][0]))
        finance.reserve(self.p,self.b,self.a,s,'img-1',115,'mcp',1000,.001,node_for(self.a['operations'][0])); finance.settle(s,'img-1',118,'gen-1'); self.assertFalse(s.get('overrun'))  # acima do reservado, dentro do teto: só aviso
        finance.reserve(self.p,self.b,self.a,s,'img-2',102,'mcp',1000,.001,node_for(self.a['operations'][1])); self.assertRaisesRegex(ValueError,'Reconcilie',finance.reserve,self.p,self.b,self.a,s,'img-2',1,'mcp',1000,.001,node_for(self.a['operations'][1]))
    def test_overrun(self):
        # Gasto real acima do teto bloqueia; resolve-overrun libera com evidência e preserva o registro.
        s=self.budgeted(); finance.reserve(self.p,self.b,self.a,s,'img-1',110,'mcp',1000,.001,node_for(self.a['operations'][0])); finance.settle(s,'img-1',250,'gen-1'); self.assertTrue(s['overrun'])
        self.assertRaisesRegex(ValueError,'teto',finance.reserve,self.p,self.b,self.a,s,'img-2',1,'mcp',1000,.001,node_for(self.a['operations'][1]))
        self.assertRaises(ValueError,finance.resolve_overrun,s,None); finance.resolve_overrun(s,'operador revisou a cobrança'); self.assertFalse(s['overrun']); self.assertEqual(s['overrun_resolutions'][0]['spent'],250)
        self.assertEqual(s['operations']['img-1']['credits'],250); self.assertRaisesRegex(ValueError,'Teto',finance.reserve,self.p,self.b,self.a,s,'img-2',1,'mcp',1000,.001,node_for(self.a['operations'][1]))
        self.assertRaises(ValueError,finance.resolve_overrun,s,'de novo')
    def test_models_hash(self):
        op={'id':'img-1','kind':'image','target':'assets/images/scene_001.png','parameters':{'prompt':'d','resolution':'1K','aspect_ratio':'16:9','generations_count':1}}; self.a['operations']=[op]
        h=approvals.planhash(self.b,self.a); bh=finance.budgethash(self.b,self.a,['img-1']); m=production.config('models'); old=storage.config
        try:
            storage.config=lambda n:{**m,'notes':'outra'} if n=='models' else old(n); self.assertEqual(finance.budgethash(self.b,self.a,['img-1']),bh)
            storage.config=lambda n:{**m,'image':'outro-modelo'} if n=='models' else old(n); self.assertNotEqual(finance.budgethash(self.b,self.a,['img-1']),bh); self.assertEqual(approvals.planhash(self.b,self.a),h)
        finally: storage.config=old
    def test_board_paths(self):
        # Storyboard mostra todos os visuais e as referências; o selo cobre exatamente esse conjunto.
        self.a['scenes'][0]['visuals']=[{'path':'assets/images/a.png','duration':1,'motion':'static','kind':'image'},{'path':'assets/videos/b.mp4','duration':1,'kind':'video','still':'assets/images/b.png'}]
        self.a['visual_bible']=[{'id':'x','description':'d','references':['assets/images/ref.png']}]; self.b['references']=[{'path':'assets/images/cliente.png','description':'produto'}]
        scenes,refs=approvals.boardpaths(self.b,self.a); self.assertEqual(scenes,['assets/images/a.png','assets/images/b.png','assets/images/scene_002.png']); self.assertEqual(refs,['assets/images/cliente.png','assets/images/ref.png'])
        for x in scenes+refs: f=self.p/x; f.parent.mkdir(parents=True,exist_ok=True); f.write_bytes(x.encode())
        h=approvals.storyboard_hash(self.p,self.b,self.a); (self.p/'assets/images/b.png').write_bytes(b'outra'); self.assertNotEqual(approvals.storyboard_hash(self.p,self.b,self.a),h)
    def test_docs_cover_approval(self):
        # O roteiro legível mostra tudo o que a aprovação cobre.
        self.a['visual_bible']=[{'id':'aline','description':'mulher, 35 anos','references':[]}]; self.a['operations']=[{'id':'img-1','kind':'image','description':'cena 1','target':'assets/images/scene_001.png','parameters':{'prompt':'demo','resolution':'1K','aspect_ratio':'16:9','generations_count':1}}]
        self.a['sources']=[{'url':'https://exemplo.org','claim':'fato','date':'2026-01-01'}]; approvals.docs(self.p,self.b,self.a); md=(self.p/'caches/screenplay.md').read_text()
        for x in ('Requisitos','Exemplo demonstrativo','sem fala','Bíblia visual','aline','Operações pagas','img-1','Capa','Prompt: Demo','Texto: Exemplo','Fontes','https://exemplo.org'): self.assertIn(x,md)
    def test_sha256(self):
        # Arquivo trocado depois do fetch/import é recusado.
        self.ready(); e=self.t['assets']['images'][0]; e['sha256']=production.filehash(self.p/e['path']); validation.validate('assets',self.t['assets']); validation.prerender(self.p,self.b,self.a,self.t['assets'])
        (self.p/e['path']).write_bytes(b'trocado'); self.assertRaisesRegex(ValueError,'sha256',assets.requireassets,self.p,self.t['assets'],assets.used(self.b,self.a))
    def test_captions_before_render(self):
        self.b['subtitles']['enabled']=True; self.b['voices']=['aline']; self.a['scenes'][0]['narration']=[{'id':'fala','voice':'aline','text':'Olá'}]
        self.ready(); self.assertRaisesRegex(ValueError,'plan.captions',validation.prerender,self.p,self.b,self.a,self.t['assets'])
    def test_capability_without_model(self):
        self.a['operations']=[{'id':'tr-1','kind':'transcription','target':'assets/audios/test.mp3','parameters':{'generations_count':1}}]
        self.assertRaises(ValueError,validation.validate,'plan',self.a)
    def test_visual_fields(self):
        # motion só em imagem; vídeo declara still e não tem motion.
        vis=self.a['scenes'][0]['visuals']; vis[0]={'path':'assets/videos/c.mp4','duration':2,'kind':'video','still':'assets/images/scene_001.png','image_prompt':'d','video_prompt':'d'}; validation.validate('plan',self.a)
        vis[0]['motion']='zoom_in'; self.assertRaisesRegex(ValueError,r'não se aplica a este tipo \(motion\)',validation.validate,'plan',self.a)
        del vis[0]['motion'],vis[0]['still']; validation.validate('plan',self.a)  # clipe externo não precisa de still
        vis[0]={'path':'assets/images/scene_001.png','duration':2,'kind':'image','image_prompt':'d'}; self.assertRaisesRegex(ValueError,'motion',validation.validate,'plan',self.a)
    def test_soundtrack_loop(self):
        self.a['soundtrack']=[{'path':'assets/audios/ambiente.mp3','start':0,'volume':.2,'loop':True,'role':'ambience'}]; validation.validate('plan',self.a)
    def test_import_guards(self):
        self.assertRaisesRegex(ValueError,'não encontrado',assets.importfile,self.p,str(self.p/'nao_existe.png'),'assets/images/ref.png')
        src=self.p/'ref.exe'; src.write_bytes(b'x'); self.assertRaisesRegex(ValueError,'Extensão',assets.importfile,self.p,str(src),'assets/images/ref.exe')
        self.assertRaisesRegex(ValueError,'Caminho',assets.importfile,self.p,str(src),'../ref.png')
if __name__=='__main__': unittest.main()
