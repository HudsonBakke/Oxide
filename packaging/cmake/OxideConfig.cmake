# C ABI integration. DLL and notices are staged by generated build rules.
get_filename_component(_OXIDE_SDK "${CMAKE_CURRENT_LIST_DIR}/.." ABSOLUTE)
if(NOT TARGET Oxide::Oxide)
add_library(Oxide::Oxide SHARED IMPORTED GLOBAL)
set_target_properties(Oxide::Oxide PROPERTIES
    IMPORTED_LOCATION "${_OXIDE_SDK}/bin/oxide.dll"
    IMPORTED_IMPLIB "${_OXIDE_SDK}/lib/oxide.dll.lib"
    INTERFACE_INCLUDE_DIRECTORIES "${_OXIDE_SDK}/include")
endif()

function(oxide_add_game target)
    add_executable(${target} ${ARGN})
    set_target_properties(${target} PROPERTIES C_STANDARD 11 C_STANDARD_REQUIRED YES CXX_STANDARD 17 CXX_STANDARD_REQUIRED YES)
    target_link_libraries(${target} PRIVATE Oxide::Oxide)
    if(MSVC)
        set_property(TARGET ${target} PROPERTY MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")
    endif()
    add_custom_command(TARGET ${target} POST_BUILD
        COMMAND "${CMAKE_COMMAND}" -E copy_if_different "$<TARGET_FILE:Oxide::Oxide>" "$<TARGET_FILE_DIR:${target}>"
        COMMAND "${CMAKE_COMMAND}" -E copy_directory "${_OXIDE_SDK}/licenses" "$<TARGET_FILE_DIR:${target}>/oxide-licenses"
        VERBATIM)
endfunction()
