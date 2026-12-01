cmake_minimum_required(VERSION 3.19)
project(ide_compiladores LANGUAGES CXX)

find_package(Qt6 6.5 REQUIRED COMPONENTS Core Widgets LinguistTools)

qt_standard_project_setup()

set(IDE_WINDOW_SOURCES
    mainwindow.cpp
    mainwindow.h
    mainwindow.ui
    settingsdialog.h settingsdialog.cpp settingsdialog.ui
)

qt_add_executable(ide_compiladores
    WIN32 MACOSX_BUNDLE
    main.cpp
    ${IDE_WINDOW_SOURCES}
)

qt_add_translations(
    TARGETS ide_compiladores
    TS_FILES ide_compiladores_pt_BR.ts
)

target_link_libraries(ide_compiladores
    PRIVATE
        Qt::Core
        Qt::Widgets
)

option(IDE_BUILD_TESTS "Build the IDE integration tests" OFF)
if(IDE_BUILD_TESTS)
    find_package(Qt6 6.5 REQUIRED COMPONENTS Test)
    enable_testing()
    qt_add_executable(test_ide testes/test_ide.cpp ${IDE_WINDOW_SOURCES})
    target_include_directories(test_ide PRIVATE ${CMAKE_CURRENT_SOURCE_DIR})
    target_link_libraries(test_ide PRIVATE Qt::Widgets Qt::Test)
    add_test(NAME ide_compilacao COMMAND test_ide)
    set_tests_properties(ide_compilacao PROPERTIES
        ENVIRONMENT "QT_QPA_PLATFORM=offscreen;SWGO_COMPILER=${CMAKE_CURRENT_SOURCE_DIR}/../compilador_sueco_go/compilador_sueco_go${CMAKE_EXECUTABLE_SUFFIX}"
        TIMEOUT 20
    )
endif()

install(TARGETS ide_compiladores
    BUNDLE  DESTINATION .
    RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR}
    LIBRARY DESTINATION ${CMAKE_INSTALL_LIBDIR}
)

qt_generate_deploy_app_script(
    TARGET ide_compiladores
    OUTPUT_SCRIPT deploy_script
    NO_UNSUPPORTED_PLATFORM_ERROR
)
install(SCRIPT ${deploy_script})
