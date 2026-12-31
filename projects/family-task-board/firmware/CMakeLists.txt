cmake_minimum_required(VERSION 3.16)
set(COMPONENTS main)
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
# 只编译用到的组件
idf_build_set_property(MINIMAL_BUILD ON)
project(family_board)
