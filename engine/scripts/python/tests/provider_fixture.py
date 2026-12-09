"""Leituras sintéticas de nó, nunca evidência real do fornecedor."""
from core.provider import effective_operation

def node_for(op):
    x=effective_operation(op)
    return {'flow_id':'synthetic-flow','node_id':'node-'+op['id'],'schema_evidence':'synthetic schema','model':x['model'],
            'model_parameters':x['model_parameters'],'prompt':x['generation_prompt'],
            'connections':[{**r,'source_node_id':'synthetic-'+str(i)} for i,r in enumerate(x['reference_inputs'])],
            'generations_count':1}
