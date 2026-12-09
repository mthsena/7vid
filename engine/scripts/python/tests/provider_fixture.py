"""Leituras sintéticas de nó, nunca evidência real do fornecedor."""
from core.provider import effective_operation

def node_for(op):
    x=effective_operation(op)
    return {'flow_id':'synthetic-flow','node_id':'node-'+op['id'],'schema_evidence':'synthetic schema','model':x['model'],
            'model_parameters':x['model_parameters'],'prompt':x['generation_prompt'],
            'connections':[{**r,'source_node_id':'synthetic-'+str(i)} for i,r in enumerate(x['reference_inputs'])],
            'generations_count':1}

def ai_speech(entry,speech_id,voice,text,locale='pt-BR',p=None):
    """Fala sintética catalogada como síntese de IA (a narração só entra assim): completa a ficha e devolve o registro
    reconciliado para state['operations'] (com p, já gravado em state.json). Tom de teste, não fala real; sem custo."""
    from core.production import config, read, save
    op_id='voice-'+speech_id
    op=effective_operation({'id':op_id,'kind':'voice','target':entry['path'],
                            'parameters':{'speech_id':speech_id,'voice_id':voice,'text':text,'locale':locale,'generations_count':1}})
    at='2026-12-05T10:00:00+00:00'
    entry.update(source='ai',license='Gerado via elevenlabs; uso conforme os termos da conta',provider=config('models')['provider'],
                 model=op['model'],operation=op_id,generation_id='gen-'+op_id,generated_at=at,voice=voice)
    ops={op_id:{'status':'settled','operation':op,'credits':0,'remote_id':'gen-'+op_id,'at':at,'settled_at':at,
                'artifact':{'path':entry['path'],'sha256':entry['sha256']}}}
    if p:
        s=read(p/'state.json') if (p/'state.json').exists() else {'operations':{}}
        s.setdefault('operations',{}).update(ops)
        save(p,s)
    return ops
