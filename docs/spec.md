# Spec: Bancada de Modelos

Situação: rascunho para revisão. Os números são metas iniciais e podem mudar depois da primeira medição.

## Problema
Equipes escolhem o modelo de IA pela fama e pagam caro sem saber se um menor bastaria.

## Objetivo
Enviar a mesma tarefa a vários modelos e comparar acerto, tempo e custo, para escolher com base em números.

## Fora do escopo
- Interface visual elaborada, login e publicação em nuvem
- Treinar ou ajustar modelos
- Escolher o modelo automaticamente (isso fica no projeto Central de Atendimento)
- LangChain: aqui o objetivo é entender a chamada direta

## Requisitos
- **R1. Extração:** receber o texto de uma nota e devolver fornecedor, CNPJ, data e valor em formato validado.
- **R2. Comparação:** enviar a tarefa a dois ou mais modelos ao mesmo tempo, com limite de chamadas simultâneas.
- **R3. Correção:** se a resposta vier em formato inválido, tentar mais uma vez informando o erro.
- **R4. Medição:** registrar tempo, tokens e custo estimado de cada chamada.
- **R5. Modelo local:** funcionar com um modelo do Ollama além de um de nuvem.
- **R6. Streaming:** oferecer uma rota que mostra a resposta aos poucos e mede o tempo até o primeiro trecho.
- **R7. Imagem:** extrair os mesmos campos de uma nota fictícia em imagem.
- **R8. Avaliação:** rodar um conjunto de notas conferidas e gerar uma tabela comparativa.

## Interface
Porta 8001.
- `POST /comparacoes` com `{"texto": "...", "modelos": ["..."]}` devolve um resultado por modelo.
- `POST /respostas/stream` envia a resposta aos poucos. O cabeçalho `X-Tempo-Primeiro-Trecho` traz os segundos até o primeiro trecho. Se o modelo falhar antes dele, devolve 502.
- `uv run start.py` prepara o `.env` e inicia a API; também aceita `verificar`, `avaliar` e `testar`.
- `python -m bancada_de_modelos.avaliar` gera a tabela em Markdown.

## Critérios de aceite
- **R1:** dada uma nota com valor negativo, quando a resposta é validada, então ela é marcada como inválida.
- **R2:** dados dois modelos simulados que levam 1 segundo cada, quando comparo, então o total fica abaixo de 1,5 segundo.
- **R2:** dado um limite de 2, quando chegam 10 chamadas, então nunca há mais de 2 ativas.
- **R3:** dada uma primeira resposta inválida e uma segunda válida, então o resultado é aceito e registra 2 tentativas.
- **R4:** dada uma chamada concluída, então o resultado traz tempo, tokens e custo, ou `null` se o custo for desconhecido.
- **R5:** dada a troca do modelo na configuração, então nenhum código precisa mudar.
- **R6:** dada uma resposta em streaming, então o cliente recebe o primeiro trecho antes do fim da geração.
- **R7:** dada a imagem de uma nota, então o resultado usa o mesmo formato do texto.
- **R8:** dado o conjunto de avaliação, então a tabela mostra acerto por campo, falhas, tempo e custo de cada modelo.

## Erros e limites
- Se um modelo falhar, o resultado dos outros ainda é devolvido.
- Tempo máximo de 60 segundos por chamada.
- Usar apenas notas fictícias. Nunca enviar documentos reais.
- Os testes automáticos usam modelos simulados e não gastam dinheiro.
- Por enquanto, uso 100% gratuito: Ollama local e camada gratuita do Gemini, com chave de um projeto sem faturamento.
- O custo exibido é uma simulação do preço na camada paga, não uma cobrança.
- A avaliação faz uma pausa entre as notas no Gemini para respeitar o limite por minuto.
- Preços ficam em um arquivo de configuração com a data da consulta.

## Métricas
- 20 notas fictícias, conferidas por mim.
- Acerto por campo, percentual de formato inválido, tempo mediano e custo por 100 notas.
- Não há meta de acerto: o resultado é a comparação honesta.

## Tarefas sugeridas
1. ~~Formato da nota em Pydantic, com testes.~~ ✓
2. ~~Chamada direta a um modelo e validação.~~ ✓
3. ~~Nova tentativa e tratamento de erros.~~ ✓
4. ~~Comparação simultânea e rota da API.~~ ✓
5. ~~Medição de tempo, tokens e custo.~~ ✓
6. ~~Modelo local.~~ ✓
7. ~~Streaming.~~ ✓
8. ~~Imagem.~~ ✓
9. ~~Conjunto de avaliação, tabela e README.~~ ✓
10. ~~Avaliação confiável: comparar valores pelo tipo e continuar quando uma chamada falhar.~~ ✓
11. ~~Trocar o modelo desligado, atualizar os preços e usar `MODELO_PADRAO`.~~ ✓
12. ~~Pedir JSON ao Ollama e limitar o Gemini a 60 segundos.~~ ✓
13. ~~Medir o tempo até o primeiro trecho no streaming.~~ ✓
14. ~~CI, `.env.example` e README.~~ ✓
15. **Pendente:** rodar as 20 notas com modelos reais e publicar a tabela no README.
    - [x] Criar a chave do Gemini em um projeto sem faturamento e colocá-la no `.env`.
    - [x] Rodar o Ollama (no Docker) e baixar o `gemma3:1b`.
    - [x] Conferir os dois com `uv run start.py verificar`.
    - [x] Medir o `gemma3:1b` e publicar a tabela no README.
    - [ ] Medir o Gemini. Em 27/12/2026, a camada gratuita estava sobrecarregada e limitava o `gemini-3.6-flash` a 20 chamadas por dia.
16. ~~Uso gratuito: pausa entre as notas e custo identificado como simulação.~~ ✓
17. ~~`start.py` e README para uso público.~~ ✓

## Decisões minhas em aberto
- [x] Qual provedor de nuvem usar? → **Gemini** (google-generativeai), pela camada gratuita.
- [x] Qual modelo local cabe na minha GTX 1650? → **gemma3:1b** via Ollama (~1 GB VRAM).
- [x] Os 4 campos bastam? → Sim: fornecedor, CNPJ, data e valor.
