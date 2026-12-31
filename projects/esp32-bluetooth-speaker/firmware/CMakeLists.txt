cmake_minimum_required(VERSION 3.16)

# Emulator build with scripted Bluetooth and ADC, see test/qemu/run.sh
if(SPEAKER_QEMU)
    set(EXTRA_COMPONENT_DIRS test/qemu/fakes)
endif()

include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(bt_speaker)
