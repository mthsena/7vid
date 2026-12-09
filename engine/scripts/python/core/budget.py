"""7VID: budget."""
import datetime as dt, math, sys
from decimal import Decimal, ROUND_CEILING

from .provider import effective_operation, verify_node

ACQUISITION=('path','url','cost_brl','license','author','permitted_uses')  # campos financeiros e de licença de uma aquisição

def operation_hash(o):
    from .production import digest
    return digest({k:v for k,v in effective_operation(o).items() if k!='description'})

def budgethash(b,a,ids):
    from .production import digest
    return digest({'max_budget_brl':b.get('max_budget_brl'),
                   'operations':{o['id']:operation_hash(o) for o in a['operations'] if o['id'] in ids}})

def financial_history(s):
    records=list(s.get('operations',{}).values())
    credits=sum(x['credits'] for x in records if x['status']=='settled')
    credit_cost=sum(Decimal(str(x['credits']))*Decimal(str(x.get('credit_cost_brl',0))) for x in records if x['status']=='settled')
    local_cost=sum(Decimal(str(x.get('local_cost_brl',0))) for x in s.get('cost_history',[]))
    price=sum(Decimal(str(x.get('price_brl',0))) for x in s.get('cost_history',[]))
    return {'historical_credits':credits,'historical_cost_brl':float(credit_cost+local_cost),'historical_price_brl':float(price)}

def acquisition_costs(a,cat,s):
    from .production import digest, require
    entries={e['path']:e for items in (cat or {}).values() for e in items if e['source']=='acquired'}
    planned={x['path']:{k:x[k] for k in ACQUISITION} for x in a.get('acquisitions',[])}
    for path,e in entries.items():
        fields={k:e[k] for k in ACQUISITION}
        require(path not in planned or planned[path]==fields,'Aquisição diverge da cotação')
        planned[path]=fields
    previous={x['path']:x['id'] for h in s.get('cost_history',[]) for x in h.get('acquisitions',[])}
    for path,e in planned.items():
        require(path not in previous or previous[path]==digest(e),'Aquisição histórica alterada: mantenha metadados e destino originais')
    return [{'id':digest(e),'path':path,'cost_brl':e['cost_brl'],
             'admitted':path in entries} for path,e in sorted(planned.items()) if path not in previous]

def require_reconciled(s, message='Há operações pagas não reconciliadas'):
    from .production import require
    require(all(x['status']=='settled' for x in s.get('operations',{}).values()), message)


def quote_budget(q,b,a,s=None,cat=None):
    from .production import digest, now, require
    s=s or {'operations':{}}
    require(q,'Cotação ainda não registrada em production.json')
    expiration=dt.datetime.fromisoformat(q['expires_at'].replace('Z','+00:00'))
    require(expiration.tzinfo and expiration>now(),'Cotação vencida: refaça as estimativas')
    ledger=s['operations']
    require_reconciled(s,'Reconcilie antes de revisar orçamento')
    ids=[x['id'] for x in q['items']]
    pending={o['id'] for o in a['operations'] if o['id'] not in ledger}
    require(len(ids)==len(set(ids)) and set(ids)==pending,'Cotação precisa cobrir exatamente as operações novas')
    require(all(i.get('operation_hash')==operation_hash(next(o for o in a['operations'] if o['id']==i['id'])) for i in q['items']),
            'Cotação não corresponde aos parâmetros da operação; estime de novo')
    for item in q['items']:
        verify_node(next(o for o in a['operations'] if o['id']==item['id']), item.get('provider_node'))
    nodes=[(i['provider_node']['flow_id'],i['provider_node']['node_id']) for i in q['items']]
    require(len(nodes)==len(set(nodes)),'Nó MCP repetido na cotação')
    require(q['margin']+q['fees']<1,'Margem + taxas precisam ser menores que 100%')
    base=sum(Decimal(str(i['credits'])) for i in q['items'])
    ceiling=(base*(1+Decimal(str(q['contingency'])))).to_integral_value(rounding=ROUND_CEILING)
    require(ceiling<=Decimal(str(q['available_credits'])),'Saldo de créditos insuficiente para o teto')
    acquisitions=acquisition_costs(a,cat,s)
    media=sum((Decimal(str(x['cost_brl'])) for x in acquisitions),Decimal(0))
    cost=ceiling*Decimal(str(q['credit_cost_brl']))+Decimal(str(q['local_cost_brl']))+media
    price=(cost/(1-Decimal(str(q['margin']))-Decimal(str(q['fees'])))).quantize(Decimal('.01'),rounding=ROUND_CEILING)
    hist=financial_history(s)
    cumulative=Decimal(str(hist['historical_price_brl']))+price
    require(b.get('max_budget_brl') is None or cumulative<=Decimal(str(b['max_budget_brl'])),'Teto monetário da produção excedido')
    return {'plan_hash':budgethash(b,a,ids),'quote_hash':digest(q),'base_credits':float(base),'contingency':q['contingency'],
            'limit_credits':int(ceiling),'cost_brl':float(cost),'price_brl':float(price),'cumulative_price_brl':float(cumulative),
            'credit_cost_brl':q['credit_cost_brl'],'local_cost_brl':q['local_cost_brl'],'acquisitions':acquisitions,
            'acquisition_cost_brl':float(media),'max_budget_brl':b.get('max_budget_brl'),'margin':q['margin'],'fees':q['fees'],
            'items':q['items'],'expires_at':q['expires_at'],**hist,'cumulative_ceiling_credits':hist['historical_credits']+int(ceiling)}

def close_budget(s,cat=None,delivered=False):
    # Lança o orçamento vigente no histórico: créditos cobrados e aquisições admitidas sempre; o custo operacional local só na
    # entrega. Orçamento substituído antes da entrega não lança esse custo, porque a nova cotação cobre o escopo inteiro.
    from .production import now
    require_reconciled(s,'Reconcilie antes de fechar orçamento')
    old=s.get('budget')
    if not old or any(x['approval']==s.get('budget_approval') for x in s.get('cost_history',[])): return
    admitted={e['path'] for items in (cat or {}).values() for e in items if e['source']=='acquired'}|set(s.get('acquisition_receipts',{}))
    acquisitions=[x for x in old.get('acquisitions',[]) if x.get('admitted') or x['path'] in admitted]
    media=sum((Decimal(str(x['cost_brl'])) for x in acquisitions),Decimal(0))
    local=Decimal(str(old['local_cost_brl'])) if delivered else Decimal(0)
    credits=sum(Decimal(str(x['credits']))*Decimal(str(x.get('credit_cost_brl',old['credit_cost_brl'])))
                for k,x in s['operations'].items() if k in {i['id'] for i in old['items']} and x['status']=='settled')
    price=((credits+local+media)/(1-Decimal(str(old['margin']))-Decimal(str(old['fees'])))).quantize(Decimal('.01'),rounding=ROUND_CEILING)
    s.setdefault('cost_history',[]).append({'approval':s['budget_approval'],'quote_hash':old['quote_hash'],'delivered':delivered,
                                            'local_cost_brl':float(local+media),'acquisitions':acquisitions,
                                            'price_brl':float(price),'at':now().isoformat()})

def assertbudget(p,b,a):
    # Usa o orçamento aprovado guardado: a validade da cotação vale na aprovação; cada reserva traz a estimativa atual.
    from .approvals import approved
    from .production import digest, read, require, state
    approved(p,b,a,'script_approval')
    s=state(p)
    budget=s.get('budget')
    require(budget and s.get('budget_approval')==digest(budget),'Orçamento não aprovado')
    pending=[o for o in a['operations'] if o['id'] not in s['operations']]
    items={x['id']:x for x in budget['items']}
    require(all(o['id'] in items and items[o['id']]['operation_hash']==operation_hash(o) for o in pending),
            'Operações novas ou alteradas exigem orçamento')
    closed=any(h['approval']==s.get('budget_approval') for h in s.get('cost_history',[]))
    cumulative=financial_history(s)['historical_price_brl'] if closed else budget['cumulative_price_brl']
    require(b.get('max_budget_brl') is None or cumulative<=b['max_budget_brl'],'Teto monetário da produção excedido')
    if (p/'production.json').exists():
        d=read(p/'production.json')
        require(digest(d.get('quote'))==budget['quote_hash'],'Cotação mudou após aprovação')
        current=acquisition_costs(a,d.get('assets'),s)
        approved_ids={x['id'] for x in budget.get('acquisitions',[])}
        require(all(x['id'] in approved_ids for x in current) and (not closed or not current),'Aquisição nova exige orçamento')
    require(incremental_spent(s)<=budget['limit_credits'],'Teto do orçamento excedido')
    return budget

def spent(s): return sum(x['credits'] for x in s['operations'].values())

def incremental_spent(s): return spent(s)-(s.get('budget') or {}).get('historical_credits',0)

def reserve(p,b,a,s,opid,credits,evidence,available_credits=None,credit_cost_brl=None,provider_node=None):
    # Antes de cada chamada paga. Cada item pode variar até a contingência; o teto total (com contingência) nunca é ultrapassado.
    from .approvals import storyboard_hash
    from .assets import requireassets
    from .production import filehash, local, now, production, require
    require(not s.get('overrun'),'Gasto acima do teto aprovado: revise e registre com resolve-overrun (e novo orçamento, se preciso)')
    budget=assertbudget(p,b,a)
    require(available_credits is not None and credit_cost_brl is not None,'Informe saldo e preço atuais do crédito')
    # Preço zero só em plano gratuito: o orçamento aprovado também precisa ter crédito a R$ 0.
    require(math.isfinite(available_credits) and math.isfinite(credit_cost_brl) and 0<=credit_cost_brl<=budget['credit_cost_brl']
            and (credit_cost_brl>0)==(budget['credit_cost_brl']>0),
            'Preço atual do crédito excede o aprovado ou é inválido')
    require(not any(x.get('approval')==s.get('budget_approval') for x in s.get('cost_history',[])),
            'Orçamento encerrado: nova geração exige cotação')
    require(opid and credits is not None and math.isfinite(credits) and credits>=0 and evidence,
            'Informe --operation, --credits (estimativa atual) e --evidence')
    require(not any(x['status']=='reserved' for x in s['operations'].values()),'Reconcilie a operação pendente primeiro')
    require(opid not in s['operations'],'Operação já registrada')
    require(opid in {x['id'] for x in a['operations']},f'Operação fora do plano: {opid}')
    op=next(x for x in a['operations'] if x['id']==opid)
    require(not local(p,op['target']).exists(),'Destino já existe: use novo caminho')
    item=next(x for x in budget['items'] if x['id']==opid)
    require(item['operation_hash']==operation_hash(op),'Operação difere da cotada')
    cap=item['credits']*(1+budget['contingency'])
    require(credits<=cap+1e-9,f'Estimativa atual ({credits}) passa do limite do item com contingência ({cap:g})')
    require(incremental_spent(s)+credits<=budget['limit_credits'],'Teto do orçamento excedido')
    require(credits<=available_credits,'Saldo atual insuficiente')
    if op['kind'] in ('video','thumbnail'): require(s.get('storyboard_approval')==storyboard_hash(p,b,a),'Precisa do storyboard aprovado')
    verify_node(op,provider_node)
    require(provider_node==item['provider_node'],'Nó remoto mudou desde a cotação')
    inputs=op.get('parameters',{}).get('reference_paths',[])
    input_hashes={path:filehash(local(p,path)) for path in inputs}
    if inputs and (p/'production.json').is_file(): requireassets(p,production(p)['assets'],set(inputs))
    s['operations'][opid]={'status':'reserved','operation':effective_operation(op),'provider_node':provider_node,
                           'credit_cost_brl':credit_cost_brl,'available_credits_at_reserve':available_credits,'input_hashes':input_hashes,
                           'credits':credits,'evidence':evidence,'at':now().isoformat()}

def remote_ids(s):
    # IDs remotos já usados nesta produção: reconciliados e de reservas liberadas.
    return {x['remote_id'] for x in [*s.get('operations',{}).values(),*s.get('released',[])] if x.get('remote_id')}

def settle(s,opid,credits,remote):
    # Depois da chamada: registra o custo real. Acima do reservado só avisa; acima do teto aprovado bloqueia novas reservas e o render.
    from .production import now, require
    require(opid in s['operations'],f'Operação não reservada: {opid}')
    op=s['operations'][opid]
    require(op['status']=='reserved' and remote and credits is not None and math.isfinite(credits) and credits>=0,
            'Reconciliação inválida (precisa de --remote-id e --credits)')
    require(remote not in remote_ids(s),'ID remoto já registrado em outra operação')
    op.update(status='settled',reserved_credits=op['credits'],credits=credits,remote_id=remote,settled_at=now().isoformat())
    if credits>op['reserved_credits']: print(f'AVISO: o fornecedor cobrou {credits} (reservado {op["reserved_credits"]})',file=sys.stderr)
    limit=(s.get('budget') or {}).get('limit_credits')
    item=next((x for x in (s.get('budget') or {}).get('items',[]) if x['id']==opid),None)
    cap=item['credits']*(1+s['budget']['contingency']) if item else None
    if (limit is not None and incremental_spent(s)>limit) or (cap is not None and credits>cap+1e-9):
        s['overrun']=True
        print('AVISO: gasto passou do teto aprovado; operações pagas e render bloqueados até resolve-overrun',file=sys.stderr)

def release(s,opid,evidence,remote=None):
    # Desfaz a reserva de uma chamada que o fornecedor confirma não ter executado nem cobrado (status do run conferido).
    # A operação volta a ficar pendente no mesmo orçamento; o registro liberado fica em released, sem apagar histórico.
    from .production import now, require
    rec=s['operations'].get(opid)
    require(rec and rec['status']=='reserved','Só uma reserva pendente pode ser liberada; chamada cobrada é reconciliada com settle')
    require(evidence,'Informe a evidência do fornecedor de que não houve execução nem cobrança (--evidence)')
    require(not remote or remote not in remote_ids(s),'ID remoto já registrado em outra operação')
    s.setdefault('released',[]).append({**rec,'id':opid,'remote_id':remote,'release_evidence':evidence,'released_at':now().isoformat()})
    del s['operations'][opid]

def resolve_overrun(s,evidence):
    # Libera o bloqueio após revisão humana; o registro de gastos nunca é apagado. Acima do teto, novas reservas seguem barradas pelo teto.
    from .production import now, require
    require(s.get('overrun'),'Não há gasto acima do teto a resolver')
    require(evidence,'Informe a evidência da revisão (--evidence)')
    s['overrun']=False
    s.setdefault('overrun_resolutions',[]).append({'at':now().isoformat(),'spent':spent(s),'evidence':evidence})
