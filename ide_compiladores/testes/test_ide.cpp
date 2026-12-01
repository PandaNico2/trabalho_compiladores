#include "mainwindow.h"

#include <QFileInfo>
#include <QPlainTextEdit>
#include <QPushButton>
#include <QSettings>
#include <QTableWidget>
#include <QTemporaryDir>
#include <QtTest>

class TestIde : public QObject
{
    Q_OBJECT

private slots:
    void compilaEMostraSaidas();
};

void TestIde::compilaEMostraSaidas()
{
    const QTemporaryDir config;
    QVERIFY(config.isValid());
    QSettings::setPath(QSettings::NativeFormat, QSettings::UserScope, config.path());
    QSettings::setPath(QSettings::NativeFormat, QSettings::SystemScope, config.path());
    QSettings settings("Compiladores", "IDE");
    QVERIFY2(settings.fileName().startsWith(config.path() + '/'), qPrintable(settings.fileName()));
    const QString compiler = qEnvironmentVariable("SWGO_COMPILER");
    QVERIFY2(QFileInfo(compiler).isExecutable(), qPrintable("Compile o Sueco Go primeiro. Caminho: " + compiler));
    settings.setValue("compiler_path", compiler);
    settings.sync();
    QCOMPARE(settings.status(), QSettings::NoError);

    MainWindow window;
    window.show();
    auto *editor = window.findChild<QPlainTextEdit *>("code_editor");
    auto *compile = window.findChild<QPushButton *>("compile_button");
    auto *messages = window.findChild<QPlainTextEdit *>("compiler_output");
    auto *symbols = window.findChild<QTableWidget *>("symbol_table");
    auto *assembly = window.findChild<QPlainTextEdit *>("asm_output");
    auto *saveAssembly = window.findChild<QPushButton *>("save_asm_button");
    QVERIFY(editor && compile && messages && symbols && assembly && saveAssembly);
    QCOMPARE(editor->font().pointSize(), 14);

    editor->setPlainText(QStringLiteral(
        "variabel värde_2 heltal = std_läsa();\nstd_skriva(värde_2 plus 1);"));
    QTest::mouseClick(compile, Qt::LeftButton);
    QVERIFY(!compile->isEnabled());
    QTRY_VERIFY_WITH_TIMEOUT(compile->isEnabled(), 5000);
    QVERIFY2(messages->toPlainText().contains("Compilado com sucesso!"),
             qPrintable(messages->toPlainText()));
    QCOMPARE(symbols->columnCount(), 12);
    QCOMPARE(symbols->rowCount(), 1);
    QVERIFY(symbols->item(0, 0) && symbols->item(0, 1) && symbols->item(0, 5));
    QCOMPARE(symbols->item(0, 0)->text(), QStringLiteral("värde_2"));
    QCOMPARE(symbols->item(0, 1)->text(), QString("heltal"));
    QCOMPARE(symbols->item(0, 5)->text(), QString("global"));
    QVERIFY(assembly->toPlainText().contains(".data"));
    QVERIFY(assembly->toPlainText().contains(".text"));
    QVERIFY(assembly->toPlainText().contains("$in_port"));
    QVERIFY(assembly->toPlainText().contains("$out_port"));
    QVERIFY(saveAssembly->isEnabled());

    editor->setPlainText("std_skriva(nao_declarada);");
    QTest::mouseClick(compile, Qt::LeftButton);
    QVERIFY(!compile->isEnabled());
    QTRY_VERIFY_WITH_TIMEOUT(compile->isEnabled(), 5000);
    QVERIFY2(messages->toPlainText().contains("Erro semantico (linha 1, coluna 12)"),
             qPrintable(messages->toPlainText()));
    QCOMPARE(symbols->rowCount(), 0);
    QVERIFY(assembly->toPlainText().isEmpty());
    QVERIFY(!saveAssembly->isEnabled());
}

QTEST_MAIN(TestIde)
#include "test_ide.moc"
