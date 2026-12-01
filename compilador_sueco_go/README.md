# Compilador Sueco Go

## Build

Na primeira vez (e sempre que o `.zip` do WebGALS for trocado), descompacte o código gerado e depois compile:

```bash
make update-generated
make
```

Nas próximas vezes basta `make`. Precisa de `g++` (C++17), `make` e `unzip`.

## Rodar

```bash
./compilador_sueco_go arquivo.swgo
```

## Atualizar o código gerado

Com o ZIP padrão:

```bash
make update-generated
```

Com outro ZIP:

```bash
make update-generated ZIP="caminho/pacote.zip"
```

## Geração de código BIP (T4)

Quando a compilação dá certo, o compilador gera o assembly do BIP (Bipide 3.0) e salva em `arquivo.asm`
(na IDE ele aparece na aba "Código BIP" e pode ser salvo com o botão "Salvar .asm").

- `.data`: variáveis e vetores da tabela de símbolos (`x : 0`, `v : 0, 0, 0`) e temporários `_tempN`.
- Atribuição, `plus`, `minus`, `bitoch`, `biteller`, `bitxor`, `bitinte`, `vänster`/`höger` (por constante), `++`/`--`.
- Vetores com `$indr` + `LDV`/`STOV`; entrada `std_läsa()` com `$in_port`; saída `std_skriva()` com `$out_port`.
- Só inteiros. O que o BIP não tem (gånger, delat, rest) gera um aviso e o comando é ignorado.
- Comparações, `och`, `eller` e `inte` funcionam em desvios e em atribuições a `intelagom`. A atribuição grava `1` ou `0`. Em ambos os usos, `och` e `eller` avaliam o segundo operando apenas quando o primeiro ainda deixa o resultado indefinido.

## Desvios e laços (T5)

- Comparação vira `SUB` + desvio (`BGT`, `BGE`, `BLT`, `BLE`, `BEQ`, `BNE`).
- `om`/`annars`, `medan`, `gör ... medan` e `för` usam rótulos numerados (`FIMSE1`, `ENQUANTO2`, `PARA3`...),
  guardados numa pilha, então funcionam aninhados.
- No `för`, o código do incremento é guardado e colocado no fim do laço.

## Sub-rotinas (T6)

- Cada `funktion` vira um rótulo (`_somar:`) com `RETURN 0` no fim; o programa começa com `JMP _PRINCIPAL`.
- Parâmetros por cópia: cada argumento é copiado para a variável do parâmetro antes do `CALL` (vetores são copiados posição por posição).
- O valor de `ge` fica no acumulador, então a chamada pode ser usada em expressões e atribuições.
- Quantidade, ordem e tipo dos parâmetros são conferidos na análise semântica, com mensagens de erro.
- Um argumento vetorial deve ter o tamanho declarado no parâmetro. Por exemplo, um parâmetro `[2]heltal`
  exige um vetor de dois elementos.
- Limitação: como os parâmetros ficam em posições fixas de memória, recursão não funciona no BIP.

## Testes de T1 a T6

Com o compilador construído, rode a suíte com Python 3 a partir desta pasta:

```bash
python3 -B -m unittest discover -s testes -v
```

A suíte compila os exemplos em arquivos temporários, executa o assembly no simulador local
e confere a saída. Os casos de erro também verificam a mensagem, a posição no código-fonte
e o código de saída do compilador. Use `-k T5` ou `-k T6` para executar um trabalho por vez.
O [README da raiz](../README.md#testes-de-regressão) explica como executar o teste da janela Qt.

Para testar os exemplos integrados manualmente:

```bash
./compilador_sueco_go testes/27_desvios_lacos.swgo
python3 testes/bipsim.py testes/27_desvios_lacos.asm 3 2 -3 5
./compilador_sueco_go testes/28_subrotinas.swgo
python3 testes/bipsim.py testes/28_subrotinas.asm 3 8
```

A saída esperada do T5 é `[6, 4, 222]` e a do T6 é `[11, -1, 21, 10]`.
