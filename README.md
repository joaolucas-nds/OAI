# Organizador de Arquivos Inteligente (OAI)

Programa de Windows que renomeia, copia e move imagens de produtos em massa, usando uma planilha como fonte dos nomes. Ele descobre a qual linha da planilha cada arquivo pertence, mostra o resultado numa tabela para você conferir e só mexe nos arquivos depois da sua confirmação.

| | |
|---|---|
| Arquivo na pasta | `HB - 5149 - PORTA POSTIGO BRANCA (A).webp` |
| Linha da planilha | HB · 18500 · 5149 · PORTA POSTIGO 85X215X60 ALUM DIR/BRANCA |
| Novo nome | `HB - 18500 - 5149 - PORTA POSTIGO 85X215X60 ALUM DIR BRANCA (Ambiente).webp` |

## Instalação

Precisa do [Python](https://www.python.org/downloads/) 3.11 ou mais novo e do [Git](https://git-scm.com/).

```
git clone https://github.com/joaolucas-nds/OAI.git
cd OAI
python -m pip install PySide6 pandas openpyxl xlrd rapidfuzz chardet
python main.py
```

## Como usar

1. **Carregar CSV / XLSX / XLS**: escolha a planilha.
2. **Selecionar pasta raiz**: escolha a pasta das imagens. As subpastas entram também.
3. **Mapeamento de colunas**: deixe «Col. matching» no automático. Em «Col. novo nome», `(nenhuma)` faz o programa montar o nome. «Col. pasta destino» é opcional e cria uma subpasta por valor, como `Grupo`.
4. **Escanear e simular**: nada é alterado. A tabela mostra cada arquivo, a linha encontrada, a nota e o motivo.
5. **Confira**: desmarque o que não quiser e corrija o «Novo nome» direto na tabela.
6. **Escolha a ação**: uma janela mostra o que será feito e pede confirmação.

| Ação | O que acontece |
|---|---|
| Renomear | Troca o nome, na mesma pasta |
| Copiar para pasta | Copia com o nome atual; o original fica |
| Mover para pasta | Move com o nome atual |
| Renomear + Copiar | Renomeia o original e copia para o destino |
| Renomear + Mover | Move para o destino já com o novo nome |

Se o nome já existir, o arquivo ganha `_01`, `_02`; nenhum é sobrescrito. A aba **Log** guarda o que foi feito, exporta para Excel e desfaz a última operação. Desfazer remove as pastas que a ação criou, se ficarem vazias, mas não apaga cópias. O log some ao fechar o programa.

## A planilha

O automático precisa destas colunas, com estes nomes:

| Coluna | |
|---|---|
| `Marca` | obrigatória |
| `Código Referência` | obrigatória |
| `Descrição` | obrigatória |
| `Interno` ou `Código` | opcional: código do sistema da loja |

Com outros nomes, escolha as colunas à mão. Os marcadores `*`, `#`, `+` e `!` no fim de um valor são ignorados.

## Como ele encontra o produto

1. **Pelo código.** Funciona melhor com arquivos no formato `MARCA - INTERNO - CÓDIGO - DESCRIÇÃO` ou `MARCA - CÓDIGO - DESCRIÇÃO`. Medidas e unidades, como `85X215X60` e `30MA`, não contam como código.
2. **Pela semelhança do texto**, só quando o arquivo não tem código. O «Threshold fuzzy» é a nota mínima aceita.

Se o arquivo tem um código que não está na planilha, o programa não arrisca um produto parecido: ele vai para a aba **Sem correspondência**.

Letras como `(A)` ou `v2` no fim do nome são separadas antes da busca e voltam depois, no formato definido na aba **Configurações**.

### Avisos na tabela

| Aviso | O que quer dizer |
|---|---|
| `⚠ ambíguo` | Mais de uma linha serve. Pare o mouse em «Por quê» para ver os detalhes |
| `⚠ nome montado` | A coluna do novo nome está sem descrição nessa linha; o programa montou o nome |
| `⚠ nome mantido` | A planilha não tem descrição para o produto; o arquivo mantém o nome |

As linhas com aviso continuam marcadas. Confira antes de executar.

## Testes

```
python UTILITÁRIOS\test_matching.py
python UTILITÁRIOS\test_gui.py
python UTILITÁRIOS\test_actions.py
```

O primeiro confere o motor contra casos curados à mão, o segundo a janela e o terceiro as ações sobre arquivos, numa pasta temporária. Cada um termina com código de saída 0 quando tudo passa.

## Gerar o executável

```
python -m pip install pyinstaller
python -m PyInstaller --onefile --windowed --name OrganizadorArquivos --paths UTILITÁRIOS main.py
```

O resultado sai em `dist\`. As preferências ficam em `config.json`, na mesma pasta do executável; deixe-o numa pasta em que você possa gravar.

## Estrutura

| Caminho | Conteúdo |
|---|---|
| `main.py` | A janela e as ações sobre arquivos |
| `UTILITÁRIOS/matching_engine.py` | O motor que liga arquivo e linha da planilha |
| `UTILITÁRIOS/spreadsheet_loader.py` | A leitura da planilha |
| `test/` | Catálogos e casos de teste |
| `meta/` | Documentação do projeto: [decisões](meta/DECISIONS.md), [versões](meta/CHANGELOG.md) e [estado atual](meta/STATUS.md) |

## Licença

[MIT](LICENSE).
