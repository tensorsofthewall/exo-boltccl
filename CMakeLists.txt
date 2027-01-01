cmake_minimum_required(VERSION 3.20)
project(exo_boltccl LANGUAGES C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)

# Only the installed BoltCCL C ABI is linked: BoltCCL::boltccl_c. No BoltCCL C++ header, source tree or private symbol is used.
if(DEFINED ENV{BOLTCCL_ROOT} AND NOT BOLTCCL_ROOT)
    set(BOLTCCL_ROOT "$ENV{BOLTCCL_ROOT}")
endif()
if(BOLTCCL_ROOT)
    list(PREPEND CMAKE_PREFIX_PATH "${BOLTCCL_ROOT}")
endif()
find_package(Python 3.13 REQUIRED COMPONENTS Interpreter Development.Module)
find_package(BoltCCL 0.9.0 CONFIG QUIET)
if(NOT BoltCCL_FOUND)
    message(FATAL_ERROR "exo-boltccl builds only against an installed BoltCCL >= 0.9.0 (C ABI 2) and ships no source distribution for that reason: install a prebuilt wheel (Linux x86-64 or macOS arm64, CPython 3.13), or set BOLTCCL_ROOT to an installed BoltCCL prefix (see docs/getting-started/install.md, 'Build from source').")
endif()
find_package(Threads REQUIRED)
if(NOT BoltCCL_c_FOUND)
    message(FATAL_ERROR "this BoltCCL install has no C ABI target (BoltCCL::boltccl_c); BoltCCL >= 0.9.0 (BoltCCL::boltccl_c) is required")
endif()

python_add_library(_native MODULE src/native/exo_boltccl_native.c WITH_SOABI)
target_compile_options(_native PRIVATE -Wall -Wextra -Wpedantic -Wno-missing-field-initializers)
target_link_libraries(_native PRIVATE BoltCCL::boltccl_c Threads::Threads)
set_target_properties(_native PROPERTIES C_VISIBILITY_PRESET hidden)
message(STATUS "exo_boltccl: BoltCCL ${BoltCCL_VERSION}, CUDA component: ${BoltCCL_cuda_FOUND}")
install(TARGETS _native LIBRARY DESTINATION exo_boltccl)

# Optional second module: the same binding linked against a BoltCCL built with the native Verbs transport. exo_boltccl/_loader.py loads it only where the system RDMA
# library loads (libibverbs.so.1 on Linux, librdma.dylib on macOS), so the wheel still imports on a host without it. It is configured in its own directory scope
# because imported targets of the two prefixes have the same names (BoltCCL::boltccl_c); the scope also picks up the CUDA component of that prefix when it has one.
if(DEFINED ENV{BOLTCCL_NATIVE_ROOT} AND NOT BOLTCCL_NATIVE_ROOT)
    set(BOLTCCL_NATIVE_ROOT "$ENV{BOLTCCL_NATIVE_ROOT}")
endif()
if(BOLTCCL_NATIVE_ROOT)
    set(EXO_BOLTCCL_CORE_TCP_VERSION "${BoltCCL_VERSION}")
    set(EXO_BOLTCCL_CORE_TCP_HAS_CUDA "${BoltCCL_cuda_FOUND}")
    add_subdirectory(cmake/native)
endif()
