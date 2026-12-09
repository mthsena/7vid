"""Contrato local com o ElevenCreative MCP: parâmetros nativos, prompt e conferência do nó. Sem chamadas de rede."""
from .production import require

PORTS = {'video': 'start_frame'}  # porta das referências; as demais capacidades usam 'images'


def generation_prompt(op):
    """Texto da porta prompt do nó: a fala literal (voz) ou o prompt criativo do recurso."""
    p = op['parameters']
    return p['text'] if op['kind'] == 'voice' else p['prompt'].strip()


def allowed(kind, name, value):
    """Confere o valor contra os limites do modelo em models.json: lista de opções ou faixa {min, max}."""
    from .production import config
    models = config('models')
    spec = models['native'][kind][name]
    if isinstance(spec, list):
        ok, shown = value in spec, ', '.join(map(str, spec))
    else:
        ok, shown = spec['min'] <= value <= spec['max'], f"{spec['min']:g} a {spec['max']:g}"
    require(ok, f'{name}={value} fora do aceito por {models[kind]} ({shown})')
    return value


def native_parameters(op):
    """model_parameters do nó, com os nomes do schema autenticado de cada modelo (engine/docs/provider.md)."""
    p, kind = op['parameters'], op['kind']
    if kind in ('reference', 'image', 'thumbnail'):
        return {'aspect_ratio': p['aspect_ratio'], 'resolution': allowed(kind, 'resolution', p['resolution'])}
    if kind == 'video':
        require(p.get('audio') is False, 'Vídeo gerado sem áudio: audio deve ser false')
        require(len(p['reference_paths']) == 1, 'Vídeo exige uma imagem inicial aprovada')
        return {'aspect_ratio': p['aspect_ratio'], 'resolution': allowed(kind, 'resolution', p['resolution']),
                'duration_secs': int(allowed(kind, 'duration_secs', p['duration_seconds'])), 'generate_audio': False}
    if kind == 'voice':
        return {'voice_id': p['voice_id']}
    if kind == 'music':
        instrumental = p.get('instrumental', True)
        return {'duration_seconds': allowed(kind, 'duration_seconds', p['duration_seconds']),
                'instrumental': instrumental, 'lyrics_type': 'instrumental' if instrumental else 'auto'}
    return {'duration_seconds': allowed(kind, 'duration_seconds', p['duration_seconds']), 'loop': p.get('loop', False)}


def effective_operation(op):
    """A operação como o nó deve ficar: modelo fixo, parâmetros nativos, conexões de referência e prompt."""
    from .production import config  # importado na chamada, como no resto do motor (testes trocam a configuração)
    port = PORTS.get(op['kind'], 'images')
    refs = [{'path': path, 'input': port} for path in op['parameters'].get('reference_paths', [])]
    return {**op, 'model': config('models')[op['kind']], 'model_parameters': native_parameters(op),
            'reference_inputs': refs, 'generation_prompt': generation_prompt(op)}


def same(a, b):
    """Igualdade da leitura: números pelo valor (5 == 5.0); booleanos e demais tipos, estritos (True != 1)."""
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool):
        return a == b
    return type(a) is type(b) and a == b


def verify_node(op, node):
    """Confere a leitura normalizada do nó real (creative_get_flow_node) contra a operação efetiva.

    Campos extras do nó ficam congelados na cotação; a validade deles depende da consulta ao schema autenticado.
    """
    expected = effective_operation(op)
    require(isinstance(node, dict), 'Registro do nó MCP obrigatório')
    require(all(isinstance(node.get(k), str) and node[k].strip() for k in ('flow_id', 'node_id', 'schema_evidence')),
            'Identificação e evidência do schema MCP obrigatórias')
    require(node.get('model') == expected['model'], 'Modelo do nó remoto divergente')
    actual = node.get('model_parameters')
    require(isinstance(actual, dict) and all(k in actual and same(actual[k], v) for k, v in expected['model_parameters'].items()),
            'Parâmetros nativos do nó remoto divergentes')
    require(node.get('prompt') == expected['generation_prompt'], 'Prompt do nó remoto divergente')
    connections = node.get('connections')
    require(isinstance(connections, list)
            and all(isinstance(c, dict) and set(c) == {'path', 'input', 'source_node_id'}
                    and isinstance(c['source_node_id'], str) and c['source_node_id'].strip() for c in connections),
            'Conexões do nó MCP ausentes ou inválidas')
    require([{k: c[k] for k in ('path', 'input')} for c in connections] == expected['reference_inputs'],
            'Referências do nó remoto divergentes')
    require(type(node.get('generations_count')) is int and node['generations_count'] == 1, 'Uma geração por operação')
    return node
