idf_component_register(
    SRCS
        "src/color_pipeline.cpp"
        "src/adalight.cpp"
        "src/network_sync.cpp"
        "src/effects.cpp"
        "src/audio_dsp.cpp"
    INCLUDE_DIRS "include"
)
target_compile_features(${COMPONENT_LIB} PUBLIC cxx_std_17)
