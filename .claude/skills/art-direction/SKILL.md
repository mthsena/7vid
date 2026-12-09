---
name: art-direction
description: Monta a bíblia visual, referências, composição das cenas e o storyboard aprovado.
---
# art-direction

Partir das imagens de referência do usuário (`brief.references`) quando houver: elas fixam produto, pessoa, estilo ou local na bíblia visual. Definir personagens, ambientes, objetos, continuidade, roupa, iluminação, paleta e estilo. Referência neutra de corpo inteiro (expressão relaxada, boca fechada, sem sorriso, olhar fora da câmera); rosto e perfil derivados da primeira quando necessários, não gerar pessoas diferentes só com texto. POV ou plano externo conforme a cena pede; continuidade entre a imagem e o clipe que a anima. Planejar composição para proporção final e margens de legenda. Cada cena cita em `reference_ids` os IDs da bíblia visual presentes nela e preserva descrição fixa. Evitar texto legível gerado por IA; quando necessário, inserir na edição ou revisar rigorosamente o idioma.

## Naturalidade: parecer filmado, não gerado

Quando o estilo é realista, cinematográfico ou documental, o objetivo é que ninguém perceba IA:
- Expressão coerente com o que a pessoa vive naquele instante, nunca desconexa (sorriso num momento tenso, rosto vazio num momento forte, susto numa cena calma).
- Expressão contida: a emoção aparece nos olhos, na testa, no maxilar, nos lábios, nos ombros e nas mãos. Evitar olho arregalado, boca escancarada, careta, choro exagerado, braços para o alto e pose teatral. Contido não é neutro: a emoção continua legível.
- Olhar para algo que faz sentido (uma pessoa, um objeto, a origem do som ou do evento), nunca perdido no vazio. Em plano externo, ninguém olha para a câmera; em POV (a câmera é o protagonista), quem fala com ele pode olhar para a câmera.
- Gesto, postura, mãos e interação entre as pessoas de acordo com a ação; quantidade exata de pessoas.
- Cenário com a cara do público e do idioma do vídeo: arquitetura, ruas, casas, tomadas, placas, embalagens, dinheiro, veículos, vegetação, clima, roupas e a diversidade de pessoas do lugar. Um vídeo para o público brasileiro se passa num Brasil reconhecível, salvo quando a história pede outro lugar.
- Luz e cor do mundo real, coerentes com a hora e o lugar; imperfeições plausíveis (desgaste, objetos do dia a dia, um pouco de desordem). Evitar pele de plástico, simetria perfeita, brilho excessivo, fundo genérico e estética de banco de imagem.
- Texto visível só no idioma do vídeo; na dúvida, tela ou papel fora de foco ou de costas.

Produzir a folha de contato com `storyboard`: páginas ordenadas dos visuais (recorte do render, início e fim do movimento local, quadros próprios dos clipes externos) e páginas separadas de referências, com manifesto de cenas, transições e tiles. Examinar todas as páginas e o manifesto, inclusive ordem e IDs estáveis. Reprovar imagem com texto em outro idioma, fuga da bíblia visual (outro rosto, outra roupa, outro objeto), expressão desconexa ou exagerada, olhar para a câmera fora do POV, pose de estúdio, mãos ou corpo artificiais ou cenário que não combina com o público. Erros pequenos que não quebram a história podem passar, anotados: cada regeneração custa. Corrigir só as imagens reprovadas e apresentar ao usuário para aprovação.
