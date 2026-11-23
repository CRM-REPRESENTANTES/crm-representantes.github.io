# Reclamação de Qualidade

Formulário da "Solicitação de Atendimento" (modelo Capricórnio, mercado interno) dentro do site da carteira.

- **Pesquisa por cliente**: digite parte do nome; ao escolher, aparecem as notas fiscais do cliente.
- **Nº da nota fiscal**: carrega cliente, artigo, pedido, metragem, preço e data de faturamento a partir da carteira.
- **Carteira usada**: a do site (se a senha já foi digitada nesta aba, abre sozinha), ou um arquivo `.xls/.xlsx` carregado aqui (fica guardado no navegador). Se o arquivo tiver colunas de cadastro (CNPJ, Endereço, Bairro, Cidade, UF, Telefone, E-mail, Contato), elas também são preenchidas.
- **Motivo / Descrição detalhada**: o motivo vai no campo "Motivo da reclamação"; a descrição detalhada sai abaixo do parecer técnico, um parágrafo por linha.
- **Fotos**: até 12, reduzidas no próprio navegador; saem no fim do Word, uma por vez, com a legenda embaixo.
- **Gerar Word (.docx)**: preenche o próprio formulário "Solicitação de Atendimento" (cópia em branco em `modelo-solicitacao.docx`). O técnico recebe um Word editável, idêntico ao padrão. A reclamação é salva neste navegador (lista "Reclamações salvas").

Arquivos: `index.html` (página), `docx-rq.js` (preenche o modelo), `modelo-solicitacao.docx` (formulário em branco com marcadores `{{campo}}`). Usa `../lib/jszip.min.js`; o leitor de Excel é o de `../representantes/`.

**Formato .doc (Word 97-2003)**: escolha no seletor "Formato" ao lado de "Gerar Word" (a escolha fica lembrada). O CRM usa `modelo-solicitacao.doc` — o mesmo formulário salvo em Word 97-2003, com espaços reservados em branco em cada campo — e `modelo-solicitacao.doc.json` (posição de cada campo no arquivo). Os valores são escritos por cima, com o mesmo tamanho, então o arquivo é um .doc verdadeiro. O .doc não leva fotos: quando houver, elas descem junto num `_fotos.zip`.

Se o `modelo-solicitacao.docx` mudar, gere de novo o .doc e o mapa (precisa de LibreOffice e `pip install olefile`):

    python3 tools/gerar_modelo_doc97.py reclamacao/modelo-solicitacao.docx /tmp/doc97
    cp /tmp/doc97/modelo-solicitacao.doc /tmp/doc97/modelo-solicitacao.doc.json reclamacao/
