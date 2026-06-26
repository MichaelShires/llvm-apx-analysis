cmake_minimum_required(VERSION 3.16)
project(ApxIntrospectionPlugin)

# Point CMake towards Homebrew's LLVM installation natively
set(LLVM_DIR "/opt/homebrew/opt/llvm/lib/cmake/llvm")

find_package(LLVM REQUIRED CONFIG)
message(STATUS "Found LLVM ${LLVM_PACKAGE_VERSION}")
message(STATUS "Using LLVMConfig.cmake in: ${LLVM_DIR}")

include_directories(${LLVM_INCLUDE_DIRS})
add_definitions(${LLVM_DEFINITIONS})
link_directories(${LLVM_LIBRARY_DIRS})

# We create a shared library / plugin module
add_library(ApxIntrospection MODULE ApxIntrospectionPass.cpp)
set_target_properties(ApxIntrospection PROPERTIES
        POSITION_INDEPENDENT_CODE ON
        CXX_STANDARD 17)

# We do not link against LLVM shared libraries directly if building as a module,
# but can optionally depending on macOS flat namespace linking preferences.
if(APPLE)
  set_target_properties(ApxIntrospection PROPERTIES LINK_FLAGS "-undefined dynamic_lookup")
endif()
