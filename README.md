# Trabalhos de Compiladores: linguagem "Sueco Go"

Compilador e IDE para uma linguagem de programação com palavras reservadas em sueco (inspirada no Go).
O compilador faz análise léxica, sintática e semântica, monta a tabela de símbolos e gera código assembly
para o processador BIP (Bipide 3.0).

Este repositório tem dois projetos:

| Pasta | O que é |
|---|---|
| `compilador_sueco_go/` | Compilador em C++. Léxico e sintático gerados pelo WebGALS; semântico, tabela de símbolos e gerador de código BIP escritos à mão. |
| `ide_compiladores/` | IDE em Qt6 (C++). Editor, botão Compilar, saída do compilador, tabela de símbolos e código BIP. |

A IDE chama o compilador como um programa externo: ela salva o código do editor num arquivo temporário,
executa o compilador sobre ele e mostra o resultado nas abas.

## Como rodar

Requisitos (macOS ou Linux): `g++` com C++17, `make`, `unzip`, `cmake` (3.19 ou mais novo) e Qt 6.5 ou mais novo.
No macOS: `brew install cmake qt`.

### 1. Compilador

```bash
cd compilador_sueco_go
make update-generated
make
./compilador_sueco_go testes/00_valido.swgo
```

- `make update-generated` descompacta o código gerado pelo WebGALS (`compilador_sueco_go - C++.zip`) na pasta
  `GalsGenerated/`. Só é preciso na primeira vez. Sem esse passo o `make` dá erro de `Token.h` não encontrado.
- O compilador imprime os avisos e erros (com linha e coluna), a tabela de símbolos e o código BIP.
  Quando compila, também salva o assembly em `arquivo.asm`, ao lado do código-fonte.
- A pasta `testes/` tem programas de exemplo: `00_valido` compila; os outros provocam de propósito um erro ou
  aviso específico (identificador não declarado, tipos incompatíveis, número errado de argumentos etc.).

### 2. IDE

```bash
cd ide_compiladores
cmake -S . -B build -DCMAKE_PREFIX_PATH="/opt/homebrew/opt/qt"
cmake --build build
open build/ide_compiladores.app
```

Troque `/opt/homebrew/opt/qt` pelo caminho do seu Qt (no macOS com Homebrew: `brew --prefix qt`).
No Linux, execute `build/ide_compiladores` no lugar do `open`.

Na primeira vez, configure o compilador: **Editar > Preferências** e escolha o executável
`compilador_sueco_go/compilador_sueco_go` (gerado no passo 1; na janela de escolha, use "Todos os Arquivos").

Depois é só escrever o programa no editor e clicar em **Compilar**. O resultado aparece em três abas:

- **Saída**: mensagens, avisos e erros com linha e coluna.
- **Tabela de Símbolos**: um símbolo por linha, com tipo, modalidade (variável, vetor, parâmetro, função), escopo e se foi inicializado e usado.
- **Código BIP**: o assembly gerado. O botão **Salvar .asm** grava o arquivo para abrir no Bipide.

## A linguagem

```
funktion soma(a heltal, b heltal) heltal {
  ge a plus b;
}

variabel x heltal = 0;
x = soma(2, 3);
om x större 4 {
  std_skriva(x);
}
```

| Conceito | Palavras |
|---|---|
| Tipos | `heltal` (inteiro), `flyttal` (real), `tecken` (caractere), `text` (texto), `intelagom` (booleano: `ja` e `nej`) |
| Declaração | `variabel nome tipo = valor;`, com vários nomes `variabel a, b heltal;` e vetor `variabel v [5]heltal;` |
| Condição | `om condição { } annars { }` |
| Laços | `medan condição { }`, `gör { } medan condição;`, `för variabel i heltal = 0; i mindre 5; i++ { }` |
| Sub-rotinas | `funktion nome(p tipo) tipo { ge valor; }`; sem o tipo no fim é um procedimento |
| Entrada e saída | `x = std_läsa();` e `std_skriva(x);` |
| Aritméticos | `plus` `minus` `gånger` `delat` `rest` |
| Relacionais | `större` `mindre` `störrelika` `mindrelika` `lika` `olika` |
| Lógicos | `och` `eller` `inte` |
| Bit a bit | `bitoch` `biteller` `bitxor` `bitinte` `vänster` `höger` |
| Comentários | `// uma linha` e `/* várias linhas */` |

Os arquivos de código-fonte usam a codificação **ISO-8859-1 (Latin-1)**, por causa de `ä`, `ö` e `å`.
A IDE já salva assim. Se editar um `.swgo` em outro editor, salve nessa codificação.

## Limitações da geração de código (BIP)

- O BIP só trabalha com inteiros: `flyttal`, `tecken` e `text` geram um aviso e o comando é ignorado.
- Multiplicação, divisão e resto (`gånger`, `delat`, `rest`) não existem no BIP: aviso e o comando é ignorado.
- Comparações e os operadores `och`, `eller` e `inte` podem ser usados em desvios e em atribuições a `intelagom`. O assembly grava `1` para verdadeiro e `0` para falso.
- Recursão com valor de retorno não funciona: os parâmetros ficam em posições fixas de memória.

## Testes de regressão

Depois de compilar o Sueco Go, rode a suíte do T1 ao T6 a partir da raiz do repositório:

```bash
python3 -B -m unittest discover -s compilador_sueco_go/testes -v
```

Use `-k T3`, por exemplo, para selecionar um trabalho. A suíte cobre os programas de exemplo,
os diagnósticos, a integração do compilador com a IDE e a execução do assembly no simulador local.

O teste da interface Qt usa o compilador real, roda sem precisar de monitor e usa preferências temporárias.
Para habilitá-lo, use o mesmo caminho do Qt da compilação da IDE:

```bash
cmake -S ide_compiladores -B ide_compiladores/build-testes -DIDE_BUILD_TESTS=ON -DCMAKE_PREFIX_PATH="<caminho-do-Qt>"
cmake --build ide_compiladores/build-testes
(cd ide_compiladores/build-testes && ctest --output-on-failure)
```

## Teste sem o Bipide

`compilador_sueco_go/testes/bipsim.py` é um simulador simples do BIP, para conferir a saída de um `.asm`:

```bash
python3 compilador_sueco_go/testes/bipsim.py arquivo.asm 3 8
```

Os números depois do arquivo são as entradas que `std_läsa()` vai ler.
