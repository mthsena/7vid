"""Idioma das vozes e prompt efetivo por capacidade."""
import unittest
from unittest.mock import patch
from core import budget, production, provider, timeline, validation
import isolation  # noqa: F401  vinhetas reais fora dos testes

class LocalePrompt(unittest.TestCase):
    def test_weak_endings_cover_locales(self):
        # Cada idioma do contrato (common.json) tem artigos e preposições para a quebra da legenda.
        self.assertEqual(set(timeline.WEAK_ENDINGS),set(production.schema('common')['$defs']['locale']['enum']))

    def test_voice_id_from_script(self):
        # A fala leva o voice_id do provedor; a operação deriva texto, voz e idioma do roteiro e do brief.
        a={'scenes':[{'visuals':[],'narration':[{'id':'line','voice':'us-voice','text':'Hello'}]}],
           'operations':[{'kind':'voice','target':'assets/audios/line.mp3','parameters':{'speech_id':'line','generations_count':1}}]}
        validation.resolve_operations({'language':'en-US','voices':['us-voice']},a)
        params=a['operations'][0]['parameters']
        self.assertEqual((params['voice_id'],params['text'],params['locale']),('us-voice','Hello','en-US'))
        self.assertEqual(provider.generation_prompt(a['operations'][0]),'Hello')

    def test_prompt_is_the_creative_text(self):
        # Proporção, duração, áudio e letra vão nos parâmetros nativos; o prompt leva só o texto criativo.
        for kind in ('reference','image','thumbnail','video','music','sfx'):
            op={'kind':kind,'parameters':{'prompt':' A forest ','aspect_ratio':'9:16','duration_seconds':5}}
            self.assertEqual(provider.generation_prompt(op),'A forest')

    def test_video_ratio_and_hash(self):
        op={'id':'clip','kind':'video','target':'assets/videos/clip.mp4',
            'parameters':{'prompt':'Move','duration_seconds':5,'resolution':'1080p','audio':False,'generations_count':1,
                          'reference_paths':['assets/images/still.png']}}
        a={'scenes':[{'narration':[],'visuals':[{'path':op['target'],'video_prompt':'Move'}]}],'operations':[op]}
        validation.resolve_operations({'language':'pt-BR','aspect_ratio':'9:16'},a)
        self.assertEqual(provider.effective_operation(op)['model_parameters']['aspect_ratio'],'9:16')
        old=budget.operation_hash(op)
        op['parameters']['duration_seconds']=6
        self.assertNotEqual(old,budget.operation_hash(op))
        self.assertEqual(op['parameters']['prompt'],'Move')
