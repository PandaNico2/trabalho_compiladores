"""Testes de integração do compilador e do simulador BIP para T5 e T6."""

import ast
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from textwrap import dedent
import unittest


TESTES = Path(__file__).resolve().parent
COMPILADOR = TESTES.parent / "compilador_sueco_go"


def executar(*comando):
    return subprocess.run(
        comando, capture_output=True, encoding="utf-8", timeout=5, check=False
    )


class CasoBIP(unittest.TestCase):
    def setUp(self):
        temporario = tempfile.TemporaryDirectory()
        self.addCleanup(temporario.cleanup)
        self.fonte = Path(temporario.name) / "programa.swgo"
        self.assembly = self.fonte.with_suffix(".asm")

    def compilar(self, fonte, modo_ide=False):
        self.assembly.unlink(missing_ok=True)
        if isinstance(fonte, Path):
            self.fonte.write_bytes(fonte.read_bytes())
        else:
            self.fonte.write_text(dedent(fonte).strip() + "\n", encoding="latin-1")
        argumentos = ["--ide"] if modo_ide else []
        return executar(COMPILADOR, *argumentos, self.fonte)

    def conferir_saida(self, fonte, esperada, entradas=(), aviso=None):
        compilacao = self.compilar(fonte)
        self.assertEqual(compilacao.returncode, 0, compilacao.stdout + compilacao.stderr)
        self.assertTrue(self.assembly.is_file(), compilacao.stdout)
        if aviso:
            self.assertRegex(compilacao.stdout, aviso)

        simulacao = executar(
            sys.executable, TESTES / "bipsim.py", self.assembly, *map(str, entradas)
        )
        self.assertEqual(simulacao.returncode, 0, simulacao.stdout + simulacao.stderr)
        saida = re.search(r"^saida: (.+)$", simulacao.stdout, re.MULTILINE)
        self.assertIsNotNone(saida, simulacao.stdout)
        self.assertEqual(ast.literal_eval(saida[1]), esperada, compilacao.stdout)
        return self.assembly.read_text()

    def conferir_erro(self, fonte, mensagem):
        compilacao = self.compilar(fonte)
        self.assertNotEqual(compilacao.returncode, 0, compilacao.stdout)
        self.assertRegex(
            compilacao.stdout,
            r"Erro semantico \(linha \d+, coluna \d+\): " + mensagem,
        )
        self.assertFalse(self.assembly.exists(), compilacao.stdout)


class T5(CasoBIP):
    def test_operadores_relacionais_em_desvios(self):
        fonte = """
            variabel a heltal = std_läsa();
            variabel b heltal = std_läsa();
        """
        operadores = ("större", "mindre", "störrelika", "mindrelika", "lika", "olika")
        for operador in operadores:
            fonte += f"\nom a {operador} b {{ std_skriva(1); }} annars {{ std_skriva(0); }}"

        for entradas, esperada in (
            ((-2, 3), [0, 1, 0, 1, 0, 1]),
            ((3, 3), [0, 0, 1, 1, 1, 0]),
            ((3, -2), [1, 0, 1, 0, 0, 1]),
        ):
            with self.subTest(entradas=entradas):
                self.conferir_saida(fonte, esperada, entradas)

    def test_desvio_sem_else(self):
        self.conferir_saida("""
            variabel n heltal = 2;
            om n större 0 { std_skriva(1); }
            om n mindre 0 { std_skriva(99); }
            std_skriva(2);
        """, [1, 2])

    def test_desvio_com_else(self):
        self.conferir_saida("""
            variabel n heltal = 2;
            om n större 0 { std_skriva(1); } annars { std_skriva(99); }
            om n mindre 0 { std_skriva(99); } annars { std_skriva(2); }
            std_skriva(3);
        """, [1, 2, 3])

    def test_while_pode_executar_zero_vezes(self):
        self.conferir_saida("""
            variabel n heltal = 0;
            medan n mindre 0 { std_skriva(99); n++; }
            medan n mindre 3 { std_skriva(n); n++; }
            std_skriva(n);
        """, [0, 1, 2, 3])

    def test_do_while_executa_ao_menos_uma_vez(self):
        self.conferir_saida("""
            variabel n heltal = 0;
            gör { std_skriva(n); n++; } medan n mindre 0;
            gör { std_skriva(n); n++; } medan n mindre 3;
            std_skriva(n);
        """, [0, 1, 2, 3])

    def test_for_checa_condicao_e_atualiza_depois_do_corpo(self):
        self.conferir_saida("""
            för variabel i heltal = 0; i mindre 0; i++ { std_skriva(99); }
            för variabel i heltal = 0; i mindre 3; i++ { std_skriva(i); }
            för variabel i heltal = 2; i större 0; i-- { std_skriva(i); }
        """, [0, 1, 2, 2, 1])

    def test_lacos_e_desvios_aninhados(self):
        self.conferir_saida(TESTES / "27_desvios_lacos.swgo", [6, 4, 222], (3, 2, -3, 5))

    def test_comparacao_como_valor_booleano(self):
        self.conferir_saida("""
            variabel menor intelagom = 1 mindre 2;
            std_skriva(menor);
            menor = 2 mindre 1;
            std_skriva(menor);
        """, [1, 0])

    def test_operadores_logicos_em_atribuicao_com_curto_circuito(self):
        self.conferir_saida("""
            variabel resultado intelagom = nej och (std_läsa() lika 0);
            std_skriva(resultado);
            resultado = ja eller (std_läsa() lika 0);
            std_skriva(resultado);
            resultado = ja och (inte (std_läsa() lika 0));
            std_skriva(resultado);
            std_skriva(std_läsa());
        """, [0, 1, 1, 42], (3, 42))

    def test_comparacao_atribuida_a_elemento_de_vetor(self):
        self.conferir_saida("""
            variabel dados [2]heltal;
            dados[0] = 3;
            variabel resultados [2]intelagom;
            resultados[1] = dados[0] större 2;
            std_skriva(resultados[0]);
            std_skriva(resultados[1]);
            resultados[1] = dados[0] mindre 2;
            std_skriva(resultados[1]);
        """, [0, 1, 0])


class T6(CasoBIP):
    def test_chamada_de_procedimento_e_rotulo(self):
        assembly = self.conferir_saida("""
            funktion mostrar() { std_skriva(7); }
            std_skriva(1);
            mostrar();
            std_skriva(2);
        """, [1, 7, 2])
        chamada = re.search(r"(?m)^[ \t]*CALL[ \t]+(\w+)[ \t]*$", assembly)
        self.assertIsNotNone(chamada, assembly)
        self.assertRegex(assembly, rf"(?m)^{re.escape(chamada[1])}:$")

    def test_copia_escalar_e_vetor(self):
        self.conferir_saida("""
            funktion alterar(n heltal, v [2]heltal) {
                n = n plus 10;
                v[0] = v[0] plus 20;
                std_skriva(n);
                std_skriva(v[0]);
                std_skriva(v[1]);
            }
            variabel original heltal = 2;
            variabel dados [2]heltal;
            dados[0] = 3;
            dados[1] = 4;
            alterar(original, dados);
            std_skriva(original);
            std_skriva(dados[0]);
            std_skriva(dados[1]);
            alterar(dados[1], dados);
        """, [12, 23, 4, 2, 3, 4, 14, 23, 4])

    def test_retorno_em_atribuicao_expressao_e_chamada_aninhada(self):
        self.conferir_saida(TESTES / "28_subrotinas.swgo", [11, -1, 21, 10], (3, 8))
        self.conferir_saida("""
            funktion diferenca(a heltal, b heltal) heltal { ge a minus b; }
            variabel resultado heltal = diferenca(10, diferenca(6, 2));
            std_skriva(resultado);
            std_skriva(diferenca(8, 3) plus diferenca(5, 1));
        """, [6, 9])

    def test_tipos_e_ordem_compativeis(self):
        self.conferir_saida("""
            funktion mostrar(n heltal, ativo intelagom) {
                om ativo { std_skriva(n); } annars { std_skriva(0); }
            }
            mostrar(7, ja);
            mostrar(9, nej);
        """, [7, 0])

    def test_quantidade_incorreta(self):
        self.conferir_erro(
            TESTES / "12_argumentos.swgo",
            r"A sub-rotina 'f' esperava 2 parametro\(s\) e foram passados 1",
        )
        self.conferir_erro(
            "funktion f(a heltal) { std_skriva(a); }\nf(1, 2);",
            r"A sub-rotina 'f' esperava 1 parametro\(s\) e foram passados 2",
        )

    def test_tipo_incompativel(self):
        self.conferir_erro(
            'funktion f(n heltal) { std_skriva(n); }\nf("texto");',
            r"Tipos incompativeis em parametro 1 de 'f':.*text.*heltal",
        )
        self.conferir_erro(
            TESTES / "19_vetor_como_parametro.swgo",
            r"Tipos incompativeis em parametro 1 de 'f':.*esperado.*recebido",
        )

    def test_argumentos_invertidos(self):
        self.conferir_erro(
            "funktion f(n heltal, ativo intelagom) {}\nf(ja, 7);",
            r"Tipos incompativeis em parametro 1 de 'f':.*intelagom.*heltal",
        )

    def test_sub_rotina_inexistente(self):
        self.conferir_erro(
            "coisa();",
            r"Sub-rotina 'coisa' nao foi declarada",
        )

    def test_aviso_de_argumento_nao_inicializado(self):
        self.conferir_saida("""
            funktion mostrar(n heltal) { std_skriva(n); }
            variabel x heltal;
            mostrar(x);
        """, [0], aviso=r"Aviso \(linha 3, coluna \d+\): 'x' .*sem ter sido inicializado")

    def test_procedimento_usado_como_valor(self):
        self.conferir_erro(
            TESTES / "14_procedimento_em_expressao.swgo",
            r"Sub-rotina sem retorno nao produz valor",
        )

    def test_vetor_com_tamanho_incompativel(self):
        for tamanho in (1, 3):
            with self.subTest(tamanho=tamanho):
                self.conferir_erro(f"""
                    funktion mostrar(v [2]heltal) {{ std_skriva(v[1]); }}
                    variabel dados [{tamanho}]heltal;
                    dados[0] = 7;
                    mostrar(dados);
                """, rf"Tamanho de vetor incompativel no parametro 1 de 'mostrar': "
                     rf"esperado 2 elemento\(s\), recebido {tamanho}")


if __name__ == "__main__":
    if not COMPILADOR.is_file():
        sys.exit("Compile com make -C compilador_sueco_go antes de rodar os testes.")
    unittest.main()
