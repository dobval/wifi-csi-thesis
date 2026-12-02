cmake_minimum_required(VERSION 3.16)
add_compile_options(-fdiagnostics-color=always)

# example_connect() lives in the ESP-IDF examples tree.
set(EXTRA_COMPONENT_DIRS $ENV{IDF_PATH}/examples/common_components/protocol_examples_common)

include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(wifi_csi_standalone)
