idf_component_register(
    SRCS
        "src/ahrs.cpp"
        "src/gesture.cpp"
        "src/mapper.cpp"
        "src/midi_codec.cpp"
        "src/osc_codec.cpp"
    INCLUDE_DIRS "include"
)
target_compile_features(${COMPONENT_LIB} PUBLIC cxx_std_17)
