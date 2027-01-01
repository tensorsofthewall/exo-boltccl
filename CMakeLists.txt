cmake_minimum_required(VERSION 3.20)
project(exo_tbccl LANGUAGES C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)

# Only the installed TBCCL C ABI is linked: TBCCL::tbccl_c. No TBCCL C++ header, source tree or private symbol is used.
if(DEFINED ENV{TBCCL_ROOT} AND NOT TBCCL_ROOT)
    set(TBCCL_ROOT "$ENV{TBCCL_ROOT}")
endif()
if(TBCCL_ROOT)
    list(PREPEND CMAKE_PREFIX_PATH "${TBCCL_ROOT}")
endif()
find_package(Python 3.13 REQUIRED COMPONENTS Interpreter Development.Module)
find_package(TBCCL 0.8.0 CONFIG REQUIRED)
find_package(Threads REQUIRED)
if(NOT TBCCL_c_FOUND)
    message(FATAL_ERROR "this TBCCL install has no C ABI target (TBCCL::tbccl_c); BoltCCL >= 0.8.0 (TBCCL::tbccl_c) is required")
endif()

python_add_library(_native MODULE src/native/exo_tbccl_native.c WITH_SOABI)
target_compile_options(_native PRIVATE -Wall -Wextra -Wpedantic -Wno-missing-field-initializers)
target_link_libraries(_native PRIVATE TBCCL::tbccl_c Threads::Threads)
set_target_properties(_native PROPERTIES C_VISIBILITY_PRESET hidden)
message(STATUS "exo_tbccl: TBCCL ${TBCCL_VERSION}, CUDA component: ${TBCCL_cuda_FOUND}")
install(TARGETS _native LIBRARY DESTINATION exo_tbccl)

# Optional second module: the same binding linked against a BoltCCL built with the native Verbs transport. exo_tbccl/_loader.py loads it only where the system RDMA
# library loads (libibverbs.so.1 on Linux, librdma.dylib on macOS), so the wheel still imports on a host without it. It is configured in its own directory scope
# because imported targets of the two prefixes have the same names (TBCCL::tbccl_c); the scope also picks up the CUDA component of that prefix when it has one.
if(DEFINED ENV{TBCCL_NATIVE_ROOT} AND NOT TBCCL_NATIVE_ROOT)
    set(TBCCL_NATIVE_ROOT "$ENV{TBCCL_NATIVE_ROOT}")
endif()
if(TBCCL_NATIVE_ROOT)
    set(EXO_TBCCL_CORE_TCP_VERSION "${TBCCL_VERSION}")
    set(EXO_TBCCL_CORE_TCP_HAS_CUDA "${TBCCL_cuda_FOUND}")
    add_subdirectory(cmake/native)
endif()
