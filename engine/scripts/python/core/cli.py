"""7VID: cli."""
import argparse, copy, json, shutil, sys

COMMANDS=['channel','init','import','plan','docs','budget','approve-script','approve-budget','reserve','settle','release','fetch',
          'storyboard','approve-storyboard','sync-captions','approve-highlights','render','verify','approve-quality','deliver',
          'finalize','resolve-overrun','status']
PAID=('reserve','settle','release')  # mexem em chamadas pagas: uma reserva pendente por instalação, sob trava global

def main():
    from .budget import remote_ids
    from .production import PROD, channel_dir, directory, production_lock, read, require, states
    class Fmt(argparse.HelpFormatter):
        def add_usage(self,usage,actions,groups,prefix=None): super().add_usage(usage,actions,groups,'uso: ')
    parser=argparse.ArgumentParser(prog='vid.py',formatter_class=Fmt,add_help=False,
                                   description='Motor local do 7VID: valida, orça, monta e entrega a produção em production/<canal>/episodes/<episódio>/.')
    parser.error=lambda m:(print('7VID: uso incorreto; veja vid.py --help',file=sys.stderr),sys.exit(2))
    parser._positionals.title='argumentos'
    parser._optionals.title='opções'
    parser.add_argument('-h','--help',action='help',help='mostra esta ajuda')
    parser.add_argument('command',metavar='comando',help=', '.join(COMMANDS)+' (detalhes no README)')
    parser.add_argument('id',help='ID da produção: canal/episódio (production/<canal>/episodes/<episódio>/); no comando channel, só o canal')
    parser.add_argument('--theme',help='tema do vídeo (init)')
    parser.add_argument('--audience',help='público do vídeo (init)')
    parser.add_argument('--purpose',help='finalidade do vídeo (init)')
    parser.add_argument('--file',help='arquivo local (import)')
    parser.add_argument('--url',help='endereço HTTPS do arquivo (fetch)')
    parser.add_argument('--path',help='destino em assets/ (fetch, import)')
    parser.add_argument('--source',choices=['client','local'],default='client',
                        help='origem de import: cliente (padrão) ou mídia produzida localmente')
    parser.add_argument('--license',help='licença do arquivo importado (padrão conforme a origem)')
    parser.add_argument('--speech-id',help='fala do roteiro contida no áudio importado ou adquirido')
    parser.add_argument('--words',help='JSON com os tempos da fala: a lista media[].words do resultado (fetch, import)')
    parser.add_argument('--operation',help='ID da operação paga (reserve, settle, release, fetch de IA)')
    parser.add_argument('--credits',type=float,help='créditos estimados (reserve) ou cobrados (settle)')
    parser.add_argument('--remote-id',help='ID da geração no fornecedor (settle, release, fetch de IA)')
    parser.add_argument('--available-credits',type=float,help='saldo atual verificado na conta (reserve)')
    parser.add_argument('--credit-cost-brl',type=float,help='custo atual verificado do crédito em BRL (reserve)')
    parser.add_argument('--provider-node',help='JSON normalizado da leitura atual do nó MCP (reserve)')
    parser.add_argument('--evidence',help='evidência da aprovação, revisão ou liberação')
    args=parser.parse_args()
    c=args.command
    require(c in COMMANDS,'Comando desconhecido: '+c+'. Veja vid.py --help')
    if c=='channel':
        from .production import create_channel
        print(create_channel(args.id))
        return
    p=directory(args.id)
    require(channel_dir(p).is_dir(),f'Canal não encontrado: production/{channel_dir(p).name}/ (crie com vid.py channel {channel_dir(p).name})')
    if c in PAID:
        with production_lock(PROD/'_paid_global'):
            if c=='reserve':
                for st in states():
                    require(not any(x['status']=='reserved' for x in read(st).get('operations',{}).values()),
                            'Existe operação paga pendente na conta local: '+st.parent.name)
            if args.remote_id:
                for st in states():
                    if st.parent!=p: require(args.remote_id not in remote_ids(read(st)),'ID remoto já registrado em outra produção')
            with production_lock(p): run_command(c,p,args)
    else:
        with production_lock(p): run_command(c,p,args)

def admit_file(c,p,args):
    # fetch (HTTPS) ou import (arquivo local): admite o arquivo, registra a admissão em state.json e cataloga em production.json.
    from .assets import catalog, catalog_entry, fetch, importfile
    from .budget import assertbudget
    from .production import briefdefaults, now, production, reject_constant, require, save, state
    from .validation import checkplan
    s=state(p)
    d=production(p)
    require(args.path not in s.get('imports',{}),'Destino já admitido anteriormente; use um nome novo')
    require(args.path not in {e['path'] for items in d['assets'].values() for e in items},'Destino já catalogado; use um nome novo')
    require(not args.license or c=='import','--license vale só para import; aquisição usa a licença do plano')
    require(not (args.speech_id and args.operation),'--speech-id não se aplica a mídia de IA: a fala vem da operação')
    words=json.loads(args.words,parse_constant=reject_constant) if args.words else None
    rec=planned=None
    if args.operation:
        require(c=='fetch','Mídia de IA deve entrar por fetch')
        rec=s['operations'].get(args.operation,{})
        require(rec.get('status')=='settled' and rec.get('remote_id')==args.remote_id,
                'Fetch exige operação reconciliada e ID remoto correspondente')
        require(rec['operation']['target']==args.path,'Destino diferente da operação')
        require(not rec.get('artifact'),'Operação já possui arquivo')
        source='ai'
    elif c=='fetch':
        a=d.get('plan',{})
        b=d['brief']
        briefdefaults(b)
        require(a,'Planeje a obtenção externa antes do fetch')
        planned=next((x for x in a.get('acquisitions',[]) if x['path']==args.path),None)
        require(planned and planned['url']==args.url,'Fetch externo exige aquisição planejada e URL correspondente')
        checkplan(p,b,a,d['assets'])
        if planned['cost_brl']>0: assertbudget(p,b,a)
        source='acquired'
    else:
        source=args.source
    # A ficha é montada antes da cópia: fala desconhecida ou tempos inválidos param antes de qualquer arquivo entrar.
    entry=catalog_entry(d,source,rec,planned,args.license,args.speech_id,words)
    out=fetch(p,args.url,args.path) if c=='fetch' else importfile(p,args.file,args.path)
    if rec: rec['artifact']=out
    if planned: s.setdefault('acquisition_receipts',{})[args.path]={'contract':planned,'sha256':out['sha256'],'at':now().isoformat()}
    s.setdefault('imports',{})[args.path]={**out,'source':source}
    save(p,s)
    catalog(p,{'path':args.path,**entry,**{k:v for k,v in out.items() if k!='path'}})
    print(json.dumps(out,ensure_ascii=False))

def run_command(c,p,args):
    from .approvals import approved, approved_board_files, docs, planhash, render_signature, storyboard_hash
    from .assets import cleanup_assets, clear_cache
    from .budget import (assertbudget, close_budget, financial_history, incremental_spent, quote_budget, release, require_reconciled,
                         reserve, resolve_overrun, settle)
    from .production import LAYOUT, branding_dir, briefdefaults, channel_dir, digest, edit_contract, now, production, reject_constant, require, save, state, write
    from .rendering import render, storyboard, verify
    from .timeline import normalize_timing, sync_captions, validate_audio
    from .validation import checkplan, resolve_operations, textcheck, validate
    if c=='init':
        require(not p.exists(),'Produção já existe')
        prompt=branding_dir(p)/'branding.md'
        require(prompt.is_file() and not prompt.is_symlink() and prompt.read_text(encoding='utf8').strip(),
                f'Canal sem prompt: preencha production/{channel_dir(p).name}/brandings/branding.md antes da primeira produção')
        brief={k:(v or '').strip() for k,v in (('theme',args.theme),('audience',args.audience),('purpose',args.purpose))}
        require(all(brief.values()),'Informe --theme, --audience e --purpose: os três requisitos obrigatórios')
        validate('brief',brief)
        for d in LAYOUT: (p/d).mkdir(parents=True)
        # Esqueleto só com os três obrigatórios; o resto vem do padrão do schema ou do plano.
        write(p/'production.json',{'brief':brief})
        save(p,{'operations':{},'created_at':now().isoformat()})
        print(p)
        return
    require((p/'state.json').is_file(),f'Produção não encontrada: {p.name} (crie com init)')
    if c=='status':
        st=state(p)
        st['financial_history']=financial_history(st)
        print(json.dumps(st,indent=2,ensure_ascii=False))
        return
    if c=='finalize':
        s=state(p)
        require(s.get('delivery') and not s.get('closed_at'),'Finalize somente após entrega e uma única vez')
        require(args.evidence,'Informe confirmação explícita de encerramento')
        require_reconciled(s,'Operação pendente')
        d=production(p)
        b=d['brief']
        briefdefaults(b)
        a=d['plan']
        a.setdefault('overlays',[])
        a.setdefault('captions',[])
        resolve_operations(b,a)
        require(s.get('render_signature')==render_signature(p,b,a,d['assets']) and s['delivery']['outputs']==verify(p,b,a,decode=False),
                'A última entrega não corresponde ao plano atual')
        cleanup_assets(p,d,b,a,final=True)
        s=state(p)
        clear_cache(p)
        s['closed_at']=now().isoformat()
        s['close_evidence']=args.evidence
        save(p,s)
        print(c,'ok')
        return
    require(not state(p).get('closed_at'),'Produção encerrada; crie outra para novas revisões')
    if c in ('resolve-overrun','settle','release'):
        s=state(p)
        if c=='resolve-overrun': resolve_overrun(s,args.evidence)
        elif c=='settle': settle(s,args.operation,args.credits,args.remote_id)
        else: release(s,args.operation,args.evidence,args.remote_id)
        save(p,s)
        print(c,'ok')
        return
    if c in ('fetch','import'):
        admit_file(c,p,args)
        return
    d=production(p)
    b,cat=d['brief'],d['assets']
    applied=briefdefaults(b)
    if 'plan' not in d:
        require(c=='plan','Plano ainda não escrito em production.json')
        print(json.dumps({'plano':'pendente','defaults_applied':applied,'avisos':textcheck(b)},ensure_ascii=False,indent=2))
        return
    a=d['plan']
    a.setdefault('overlays',[])
    a.setdefault('captions',[])
    if c=='sync-captions':
        st=state(p)
        st.pop('highlight_review',None)
        a['captions']=sync_captions(p,b,a,cat)
        checkplan(p,b,a,cat)
        validate_audio(p,b,normalize_timing(a),cat)
        edit_contract(p,lambda raw:raw['plan'].update(captions=a['captions']))
        save(p,st)
        print(json.dumps({'captions':len(a['captions'])}))
        return
    s=state(p)
    if c!='render':
        summary=checkplan(p,b,a,cat)
        summary['defaults_applied']=applied
    if c=='plan':
        print(json.dumps(summary,ensure_ascii=False,indent=2))
        return
    if c=='approve-highlights':
        from .timeline import highlight_signature, needs_highlight_review
        require(needs_highlight_review(b),'Destaque semântico não se aplica (sem estilo visual, destaque none ou modelo karaoke)')
        require(args.evidence,'Informe evidência da revisão semântica')
        require(a['captions'],'Sincronize legendas primeiro')
        s['highlight_review']={'signature':highlight_signature(b,a),'evidence':args.evidence,'at':now().isoformat()}
        save(p,s)
        print(c,'ok')
        return
    if c=='docs':
        print(docs(p,b,a))
        return
    if c=='budget':
        if s.get('budget') and s['budget'].get('quote_hash')==digest(d.get('quote')):
            budget=assertbudget(p,b,a)
            print(json.dumps({**budget,'financial_history':financial_history(s),
                              'remaining_credits':budget['limit_credits']-incremental_spent(s)},
                             indent=2,ensure_ascii=False))
            return
        prospective=copy.deepcopy(s)
        close_budget(prospective,cat)
        print(json.dumps(quote_budget(d.get('quote'),b,a,prospective,cat),indent=2,ensure_ascii=False))
        return
    if c=='approve-script':
        require(args.evidence,'Informe a evidência da aprovação do usuário (--evidence)')
        s['script_approval']=planhash(b,a)
        s['script_evidence']=args.evidence
    elif c=='approve-budget':
        approved(p,b,a,'script_approval')
        require(args.evidence,'Informe a evidência da aprovação do usuário (--evidence)')
        require(not s.get('budget') or s['budget']['quote_hash']!=digest(d.get('quote')),
                'Cotação já aprovada: altere a cotação para revisar')
        close_budget(s,cat)
        budget=quote_budget(d.get('quote'),b,a,s,cat)
        if s.get('budget'):
            s.setdefault('budget_history',[]).append({'budget':s['budget'],'approval':s.get('budget_approval'),
                                                      'evidence':s.get('budget_evidence'),'replaced_at':now().isoformat()})
        s['budget']=budget
        s['budget_approval']=digest(budget)
        s['budget_evidence']=args.evidence
    elif c=='storyboard':
        print(storyboard(p,b,a,cat))
        return
    elif c=='approve-storyboard':
        approved(p,b,a,'script_approval')
        require(args.evidence,'Informe a evidência da aprovação do storyboard (--evidence)')
        approved_board_files(p,b,a)
        s['storyboard_approval']=storyboard_hash(p,b,a)
        s['storyboard_evidence']=args.evidence
    elif c=='reserve':
        require(args.provider_node,'Reserve exige leitura atual do nó MCP (--provider-node)')
        reserve(p,b,a,s,args.operation,args.credits,args.evidence,args.available_credits,args.credit_cost_brl,
                json.loads(args.provider_node,parse_constant=reject_constant))
    elif c=='render':
        s.pop('quality_approval',None)
        s.pop('render_signature',None)
        save(p,s)
        render(p,b,a,cat)
        verify(p,b,a)
        s['render_signature']=render_signature(p,b,a,cat)
        closed=any(h['approval']==s['budget_approval'] for h in s.get('cost_history',[]))
        s.setdefault('render_history',[]).append({'at':now().isoformat(),'signature':s['render_signature'],
                                                  'budget_approval':s['budget_approval'],
                                                  'included_revision':bool(s.get('delivery') and closed)})
        save(p,s)
        return
    elif c=='verify':
        print(verify(p,b,a))
        return
    elif c=='approve-quality':
        require(args.evidence,'Informe a evidência da revisão (--evidence)')
        require(s.get('render_signature')==render_signature(p,b,a,cat),'Render desatualizado')
        s['quality_approval']=digest({'render':s['render_signature'],'outputs':verify(p,b,a,decode=False)})
        s['quality_evidence']=args.evidence
    elif c=='deliver':
        assertbudget(p,b,a)
        require(not s.get('overrun'),'Gasto acima do teto aprovado')
        hashes=verify(p,b,a,decode=False)
        require(s.get('render_signature')==render_signature(p,b,a,cat)
                and s.get('quality_approval')==digest({'render':s['render_signature'],'outputs':hashes}),
                'Aprovação de qualidade ausente ou arquivos finais mudaram')
        require_reconciled(s,'Há operação pendente')
        s['delivery']={'at':now().isoformat(),'outputs':hashes}
        close_budget(s,cat,delivered=True)
        save(p,s)
        # Mantém fontes pagas, plano e assets para revisões baratas; remove caches reconstruíveis e sobras de outputs/ fora da entrega.
        clear_cache(p)
        for x in (p/'outputs').iterdir():
            if x.name not in hashes: x.unlink() if x.is_symlink() or x.is_file() else shutil.rmtree(x)
        cleanup_assets(p,d,b,a)
        print(p/'outputs')
        return
    save(p,s)
    print(c,'ok')
