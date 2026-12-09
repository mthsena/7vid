"""Admissão pela CLI: init, import, fetch (com download simulado), catálogo automático e release. Sem rede nem custo."""
import contextlib, io, json, sys, tempfile, unittest, urllib.request
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import assets, cli, production, rendering, validation
import isolation  # noqa: F401  vinhetas reais fora dos testes
from core import production as storage
from core.provider import effective_operation
FIXTURE=Path(__file__).parent/'fixtures/production.json'

class FakeOpener:
    # Substitui o download HTTPS: devolve bytes locais e guarda os endereços pedidos.
    def __init__(self,data): self.data,self.urls=data,[]
    def open(self,url,timeout): self.urls.append(url); return io.BytesIO(self.data)

class Admission(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name); self.p=self.root/'test/episodes/demo'
        (self.root/'test/brandings').mkdir(parents=True); (self.root/'test/brandings/branding.md').write_text('# Canal de testes\n')  # canal fixo dos testes
        self.src=self.root/'src'; self.src.mkdir()
        self.vid('init','--theme','Tema','--audience','Público','--purpose','Teste')
    def tearDown(self): self.tmp.cleanup()
    def vid(self,*args,pid='test/demo'):
        out=io.StringIO()
        with patch.object(storage,'PROD',self.root),patch.object(sys,'argv',['vid.py',args[0],pid,*args[1:]]),contextlib.redirect_stdout(out):
            cli.main()
        return out.getvalue()
    def media(self,name,source,*extra):
        f=self.src/name; production.execff('-f','lavfi','-i',source,*extra,f); return f
    def contract(self): return production.read(self.p/'production.json')
    def entry(self,path): return next(e for items in self.contract()['assets'].values() for e in items if e['path']==path)
    def with_plan(self,**brief):
        d=production.read(FIXTURE); d['brief'].update(brief); d['assets']=self.contract().get('assets',d['assets'])
        production.write(self.p/'production.json',d); return d

    def test_import_catalogs_client_and_local(self):
        img=self.media('ref.png','color=c=navy:s=64x48','-frames:v',1)
        self.vid('import','--file',str(img),'--path','assets/images/ref.png')
        e=self.entry('assets/images/ref.png')
        self.assertEqual((e['source'],e['license'],e['size'],e['sha256']),
                         ('client',assets.LICENSES['client'],'64x48',production.filehash(self.p/'assets/images/ref.png')))
        self.assertEqual(self.contract()['brief'],{'theme':'Tema','audience':'Público','purpose':'Teste'})  # sem padrões gravados
        self.vid('import','--file',str(img),'--path','assets/images/quadro.png','--source','local','--license','CC0')
        self.assertEqual((self.entry('assets/images/quadro.png')['source'],self.entry('assets/images/quadro.png')['license']),('local','CC0'))
        self.assertRaisesRegex(ValueError,'já admitido',self.vid,'import','--file',str(img),'--path','assets/images/ref.png')
        assets.checkassets(self.p,self.contract()['assets'])

    def test_speech_only_from_ai(self):
        # Narração é sempre sintetizada: import de fala com tempos é recusado; o fetch de IA cataloga voz e tempos da operação.
        d=self.with_plan(voices=['aline']); d['plan']['scenes'][0]['narration']=[{'id':'n','voice':'aline','text':'Olá mundo'}]
        production.write(self.p/'production.json',d)
        wav=self.media('fala.wav','sine=frequency=440:sample_rate=48000','-t',1)
        words=[{'text':'Olá','type':'word','start':0,'end':.4},{'text':' ','type':'spacing','start':.4,'end':.5},
               {'text':'mundo','type':'word','start':.5,'end':.9}]
        self.assertRaisesRegex(SystemExit,'2',self.vid,'import','--file',str(wav),'--path','assets/audios/x.wav','--speech-id','n')
        self.assertRaisesRegex(ValueError,'nunca importada',self.vid,'import','--file',str(wav),'--path','assets/audios/x.wav',
                               '--words',json.dumps(words))
        self.assertFalse((self.p/'assets/audios/x.wav').exists())
        op={'id':'voice-n','kind':'voice','target':'assets/audios/fala.mp3',
            'parameters':{'speech_id':'n','voice_id':'aline','text':'Olá mundo','locale':'pt-BR','generations_count':1}}
        s=production.state(self.p)
        s['operations']['voice-n']={'status':'settled','operation':effective_operation(op),'credits':5,'remote_id':'gen-v',
                                    'at':'2026-12-05T10:00:00+00:00','settled_at':'2026-12-05T10:01:00+00:00'}
        production.save(self.p,s)
        fake=FakeOpener(wav.read_bytes())
        with patch.object(assets,'opener',return_value=fake):
            self.vid('fetch','--url','https://example.invalid/fala.mp3','--path','assets/audios/fala.mp3','--operation','voice-n',
                     '--remote-id','gen-v','--words',json.dumps(words))
        e=self.entry('assets/audios/fala.mp3')
        self.assertEqual((e['source'],e['voice'],e['operation']),('ai','aline','voice-n'))
        self.assertEqual(e['words'],[{'text':'Olá','start':0,'end':.4},{'text':'mundo','start':.5,'end':.9}])
        self.assertNotIn('speech_text',e)
        bad={**e,'source':'local'}
        for k in ('provider','model','operation','generation_id','generated_at'): bad.pop(k)
        self.assertRaisesRegex(ValueError,'source',validation.validate,'assets',{'images':[],'videos':[],'audios':[bad]})

    def test_fetch_ai_catalogs_from_ledger(self):
        self.with_plan()
        op={'id':'image-1','kind':'image','target':'assets/images/scene_001.png',
            'parameters':{'prompt':'Teste','resolution':'1K','aspect_ratio':'16:9','generations_count':1}}
        s=production.state(self.p)
        s['operations']['image-1']={'status':'settled','operation':effective_operation(op),'credits':10,'remote_id':'gen-1',
                                    'at':'2026-12-05T10:00:00+00:00','settled_at':'2026-12-05T10:01:00+00:00'}
        production.save(self.p,s)
        fake=FakeOpener(self.media('gerada.png','color=c=teal:s=64x64','-frames:v',1).read_bytes())
        args=('fetch','--url','https://example.invalid/gerada.png','--path','assets/images/scene_001.png','--operation','image-1')
        self.assertRaisesRegex(ValueError,'ID remoto',self.vid,*args,'--remote-id','outro')
        self.assertRaisesRegex(ValueError,'--license',self.vid,*args,'--remote-id','gen-1','--license','x')
        with patch.object(assets,'opener',return_value=fake): self.vid(*args,'--remote-id','gen-1')
        self.assertEqual(fake.urls,['https://example.invalid/gerada.png'])
        e=self.entry('assets/images/scene_001.png')
        expected={'source':'ai','provider':'elevenlabs','model':production.config('models')['image'],'operation':'image-1',
                  'generation_id':'gen-1','generated_at':'2026-12-05T10:01:00+00:00'}
        self.assertEqual({k:e[k] for k in expected},expected)
        self.assertEqual(production.state(self.p)['operations']['image-1']['artifact']['sha256'],e['sha256'])
        assets.checkassets(self.p,self.contract()['assets'])

    def test_fetch_acquired_copies_plan(self):
        d=self.with_plan()
        x={'path':'assets/images/scene_002.png','url':'https://example.invalid/b.png','cost_brl':0,'license':'CC BY 4.0',
           'author':'Autora','permitted_uses':['all'],'attribution':'Foto: Autora (CC BY 4.0)'}
        d['plan']['acquisitions']=[x]; production.write(self.p/'production.json',d)
        self.vid('import','--file',str(self.media('a.png','color=c=navy:s=64x64','-frames:v',1)),'--path',
                 'assets/images/scene_001.png','--source','local')
        fake=FakeOpener(self.media('b.png','color=c=teal:s=64x64','-frames:v',1).read_bytes())
        with patch.object(assets,'opener',return_value=fake):
            self.vid('fetch','--url',x['url'],'--path',x['path'])
        e=self.entry(x['path'])
        self.assertEqual({k:e[k] for k in x if k!='path'},{k:v for k,v in x.items() if k!='path'})
        self.assertEqual(e['source'],'acquired')
        cat=self.contract()['assets']; assets.checkassets(self.p,cat)
        b=self.contract()['brief']; production.briefdefaults(b)
        self.assertIn('Foto: Autora (CC BY 4.0)',rendering.credit_text(b,self.contract()['plan'],cat))

    def test_release_command(self):
        s=production.state(self.p); s['operations']['op']={'status':'reserved','credits':10,'at':'2026-12-05T10:00:00+00:00'}
        production.save(self.p,s)
        self.assertRaisesRegex(ValueError,'evidência',self.vid,'release','--operation','op')
        self.vid('release','--operation','op','--evidence','run sem execução nem cobrança')
        s=production.state(self.p)
        self.assertEqual((s['operations'],s['released'][0]['id']),({},'op'))

    def test_remote_id_unique_across_productions(self):
        # Um ID remoto vale para uma só operação na instalação, inclusive o de reservas liberadas.
        self.vid('init','--theme','Tema','--audience','Público','--purpose','Teste',pid='test/outra')
        s=production.state(self.root/'test/episodes/outra'); at='2026-12-05T10:00:00+00:00'
        s['operations']['a']={'status':'settled','credits':5,'remote_id':'gen-1','at':at}
        s['released']=[{'id':'b','status':'reserved','credits':5,'remote_id':'gen-2','at':at}]
        production.save(self.root/'test/episodes/outra',s)
        s=production.state(self.p); s['operations']['op']={'status':'reserved','credits':10,'at':at}
        production.save(self.p,s)
        for remote in ('gen-1','gen-2'):
            self.assertRaisesRegex(ValueError,'outra produção',self.vid,'settle','--operation','op','--credits','9','--remote-id',remote)
            self.assertRaisesRegex(ValueError,'outra produção',self.vid,'release','--operation','op','--evidence','sem cobrança',
                                   '--remote-id',remote)
        self.vid('settle','--operation','op','--credits','9','--remote-id','gen-3')
        self.assertEqual(production.state(self.p)['operations']['op']['remote_id'],'gen-3')

    def test_https_only_redirect(self):
        h=assets.HTTPSOnly(); req=urllib.request.Request('https://example.invalid/a.png')
        self.assertRaisesRegex(ValueError,'não HTTPS',h.redirect_request,req,None,302,'Found',{},'http://example.invalid/a.png')
        self.assertEqual(h.redirect_request(req,None,302,'Found',{},'https://cdn.example.invalid/a.png').full_url,
                         'https://cdn.example.invalid/a.png')
        self.assertRaisesRegex(ValueError,'HTTPS',assets.fetch,self.p,'http://example.invalid/a.png','assets/images/a.png')

    def test_download_identifies_client(self):
        # Wikimedia e Pexels recusam (403) downloads sem User-Agent.
        self.assertIn(('User-Agent',production.USER_AGENT),assets.opener().addheaders)

if __name__=='__main__': unittest.main()
