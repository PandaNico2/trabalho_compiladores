"""Testes de regressão para o léxico, a sintaxe, a semântica e o assembly BIP."""

from test_t5_t6 import CasoBIP, TESTES


class T1(CasoBIP):
    def test_comentarios(self):
        self.conferir_saida(TESTES / "24_comentarios.swgo", [1])

    def test_identificadores_e_literais_inteiros(self):
        self.conferir_saida("""
            variabel _värde2, hex_1, bin_2 heltal = 12, 0xA, 0b101;
            std_skriva(_värde2 plus hex_1 plus bin_2);
        """, [27])

    def test_literais_real_caractere_texto_e_booleano(self):
        compilacao = self.compilar("""
            variabel altura flyttal = 1.75;
            variabel letra tecken = 'Å';
            variabel frase text = "variabel // /*";
            variabel ativo intelagom = ja;
        """)
        self.assertEqual(compilacao.returncode, 0, compilacao.stdout)
        for nome, tipo in (
            ("altura", "flyttal"), ("letra", "tecken"), ("frase", "text"), ("ativo", "intelagom")
        ):
            with self.subTest(nome=nome):
                self.assertRegex(compilacao.stdout, rf"(?m)^{nome}\s+{tipo}\s+variavel\b")

    def test_operadores_aritmeticos_validos_na_linguagem(self):
        for lexema, nome in (("gånger", "ganger"), ("delat", "delat"), ("rest", "rest")):
            with self.subTest(operador=lexema):
                compilacao = self.compilar(f"variabel n flyttal = 12 {lexema} 3;")
                self.assertEqual(compilacao.returncode, 0, compilacao.stdout)
                self.assertIn(f"operacao '{nome}' nao existe no BIP", compilacao.stdout)

    def test_caractere_invalido_com_posicao(self):
        compilacao = self.compilar("variabel x heltal = 1;\n@")
        self.assertNotEqual(compilacao.returncode, 0, compilacao.stdout)
        self.assertRegex(compilacao.stdout, r"Erro lexico \(linha 2, coluna 1\):.*Caractere: @")
        self.assertFalse(self.assembly.exists())


class T2(CasoBIP):
    def test_programa_completo(self):
        compilacao = self.compilar(TESTES / "00_valido.swgo")
        self.assertEqual(compilacao.returncode, 0, compilacao.stdout)
        self.assertIn("Compilado com sucesso!", compilacao.stdout)
        self.assertTrue(self.assembly.is_file())

    def test_multiplas_variaveis_vetores_e_atribuicoes(self):
        self.conferir_saida("""
            variabel a, b heltal = 1, 2;
            variabel v, w [2]heltal;
            v[0], w[1] = a, b;
            a, b = v[0] plus w[1], (4 plus 2) minus 1;
            std_skriva(a);
            std_skriva(b);
        """, [3, 5])

    def test_sintaxe_invalida_sem_assembly(self):
        for fonte in (
            "variabel x heltal = 1\nstd_skriva(x);",
            "om ja { std_skriva(1);",
            "funktion f(a heltal b heltal) { }",
            "variabel variabel heltal;",
            "variabel n heltal : 1;",
            "std_skriva(1.);",
        ):
            with self.subTest(fonte=fonte):
                compilacao = self.compilar(fonte)
                self.assertNotEqual(compilacao.returncode, 0, compilacao.stdout)
                self.assertRegex(compilacao.stdout, r"Erro sintatico \(linha \d+, coluna \d+\):")
                self.assertFalse(self.assembly.exists())


class T3(CasoBIP):
    def test_identificadores_fora_de_escopo(self):
        for arquivo, nome in (
            ("01_nao_declarado", "b"),
            ("02_vazamento_escopo", "interna"),
            ("03_vazamento_funcao", "local"),
            ("17_vazamento_for", "i"),
        ):
            with self.subTest(arquivo=arquivo):
                self.conferir_erro(
                    TESTES / f"{arquivo}.swgo",
                    rf"Identificador '{nome}' nao foi declarado no escopo 'global'",
                )

    def test_declaracoes_duplicadas(self):
        for arquivo, nome, escopo in (
            ("04_unicidade", "x", "global"), ("05_unicidade_param", "a", "f")
        ):
            with self.subTest(arquivo=arquivo):
                self.conferir_erro(
                    TESTES / f"{arquivo}.swgo",
                    rf"Identificador '{nome}' ja foi declarado no escopo '{escopo}'",
                )

    def test_sombreamento_valido(self):
        self.conferir_saida(TESTES / "23_sombreamento_valido.swgo", [2, 1])

    def test_avisos_sem_interromper_compilacao(self):
        for arquivo, mensagem in (
            ("06_nao_usado", r"'esquecida'.*nao usado"),
            ("07_nao_inicializado", r"'x'.*sem ter sido inicializado"),
            ("10_aviso_precisao", r"flyttal para heltal.*perda de precisao"),
        ):
            with self.subTest(arquivo=arquivo):
                compilacao = self.compilar(TESTES / f"{arquivo}.swgo")
                self.assertEqual(compilacao.returncode, 0, compilacao.stdout)
                self.assertRegex(compilacao.stdout, r"Aviso \(linha \d+, coluna \d+\): .*" + mensagem)
                self.assertTrue(self.assembly.is_file())

    def test_tipos_incompativeis(self):
        for arquivo, mensagem in (
            ("08_tipo_expressao", r"Operacao 'gånger' invalida entre text e heltal"),
            ("09_tipo_atribuicao", r"Tipos incompativeis em atribuicao a 'n':.*text a heltal"),
            ("11_condicao", r"Condicao deve ser do tipo intelagom, recebido heltal"),
            ("13_retorno", r"Tipos incompativeis em retorno de 'f':.*text a heltal"),
            ("15_vetor", r"Indice do vetor 'v' deve ser heltal, recebido flyttal"),
            ("16_texto_mais_numero", r"Operacao 'plus' invalida entre text e heltal"),
            ("20_ge_fora_funcao", r"'ge' usado fora de uma sub-rotina"),
            ("22_bool_aritmetico", r"Operacao 'plus' invalida entre intelagom e heltal"),
        ):
            with self.subTest(arquivo=arquivo):
                self.conferir_erro(TESTES / f"{arquivo}.swgo", mensagem)

    def test_tabela_de_simbolos_fornecida_a_ide(self):
        compilacao = self.compilar("""
            variabel total heltal = 1;
            variabel dados [2]heltal;
            funktion acumular(p heltal) heltal {
                variabel local heltal = total plus p;
                ge local;
            }
            dados[0] = acumular(total);
            std_skriva(dados[0]);
        """, modo_ide=True)
        self.assertEqual(compilacao.returncode, 0, compilacao.stdout)
        tabela = {}
        for linha in compilacao.stdout.splitlines():
            if linha.startswith("@TS|"):
                campos = linha.split("|")[1:]
                self.assertEqual(len(campos), 12, linha)
                tabela[campos[0]] = campos[1:]
        self.assertEqual(tabela, {
            "total": ["heltal", "variavel", "V", "V", "global", "F", "0", "F", "F", "F", "F"],
            "dados": ["heltal[2]", "vetor", "V", "V", "global", "F", "0", "V", "F", "F", "F"],
            "acumular": ["heltal", "funcao", "F", "V", "global", "F", "0", "F", "F", "F", "V"],
            "p": ["heltal", "parametro", "V", "V", "acumular", "V", "1", "F", "F", "F", "F"],
            "local": ["heltal", "variavel", "V", "V", "acumular", "F", "0", "F", "F", "F", "F"],
        })

    def test_recursao_aceita_na_analise_semantica(self):
        compilacao = self.compilar(TESTES / "18_recursao_valida.swgo")
        self.assertEqual(compilacao.returncode, 0, compilacao.stdout)
        self.assertRegex(compilacao.stdout, r"(?m)^fat\s+heltal\s+funcao\s+F\s+V\b")


class T4(CasoBIP):
    def test_declaracoes_entrada_saida_e_expressoes_bip(self):
        assembly = self.conferir_saida(
            TESTES / "25_bip_expressoes.swgo", [4, 14, 44, -3, 12, 5], (3, 8, 4)
        )
        self.assertRegex(assembly, r"(?m)^\.data$")
        self.assertRegex(assembly, r"(?m)^\s*a\s*:\s*0$")
        self.assertRegex(assembly, r"(?m)^\s*v\s*:\s*0, 0, 0, 0, 0$")

    def test_atribuicoes_em_vetores_e_precedencia(self):
        self.conferir_saida(
            TESTES / "26_bip_vetores.swgo", [12, 22, 15, -12, 5, 2, 22], (4, 7),
            aviso=r"Geracao de codigo: operacao 'ganger' nao existe no BIP",
        )

    def test_operadores_logicos_e_bit_a_bit(self):
        self.conferir_saida(TESTES / "21_operadores_validos.swgo", [0, 2])

    def test_assembly_da_ide_igual_ao_do_terminal(self):
        fonte = TESTES / "25_bip_expressoes.swgo"
        normal = self.compilar(fonte)
        self.assertEqual(normal.returncode, 0, normal.stdout)
        esperado = self.assembly.read_text().splitlines()
        ide = self.compilar(fonte, modo_ide=True)
        self.assertEqual(ide.returncode, 0, ide.stdout)
        recebido = [
            linha.split("|", 1)[1] for linha in ide.stdout.splitlines() if linha.startswith("@ASM|")
        ]
        self.assertEqual(recebido, esperado)
        self.assertFalse(self.assembly.exists())

    def test_ide_recebe_diagnostico_sem_assembly_quando_ha_erro(self):
        compilacao = self.compilar(TESTES / "09_tipo_atribuicao.swgo", modo_ide=True)
        self.assertNotEqual(compilacao.returncode, 0, compilacao.stdout)
        self.assertIn("Erro semantico (linha 2, coluna 1)", compilacao.stdout)
        self.assertIn("@TS|n|heltal|", compilacao.stdout)
        self.assertNotIn("@ASM|", compilacao.stdout)
